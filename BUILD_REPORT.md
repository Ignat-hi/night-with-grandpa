# BUILD REPORT — NightWithGrandpa (UE **5.8.3** historical · **5.9** at HEAD since `ce1fa9e`)

> ## SESSION RECORD OF 2026-12-17 (w28 wave folded — read-only probes, no `Source/`/`Config/`/`Content/` change) — ⛔ **CURRENT: supersedes the w27 block below on status. No build or suite was run in w28; the build and suite counts of record stay the w25 numbers (407/406/1 `-nullrhi`, 414/413/1 RHI, MISSING 0).**
>
> **Factory rotator census PASS** (`_staging/roadmap/factory_rotator_probe.json` 106 557 B sha256 `08e0f31e…`, pid 6648, nullrhi; `_staging/roadmap/editor/factory_rotator_probe.py` first run via `_staging/roadmap/w28/run_w28_nullrhi.ps1`): actors 227, StaticMeshActor 196, SpotLight 6, `AAA_Task_00..05` 6/6 at (roll −0.0, pitch −62, yaw 18) z 1502.808, 109/109 `AAA_*` StaticMeshActors yaw-only, bounds fit 196/196 (max resid 0.001 cm), 1 suspect `SM_FactoryFloor` roll 90 = the w27 floor flip, errors 0. **Tower 13-rotator post-5.9 liveness PASS** (`_staging/roadmap/w28/w28_tower_rot_probe.json` 11 816 B sha256 `3b278247…`, pid 15748): 13/13 plan labels match `_staging/w42_tower_fix_plan.json` `new` at drot 0.0000 / dloc 0.0000, 77 StaticMeshActors, 0 non-plan tilt, 0 labels removed/added, errors 0 (run 1 compared against the pre-fix w42 census `rot` → 13 false FAILs, kept as `w28_tower_rot_probe_run1_wrongexpect.json`). **Mining R2/R3/R4/R9** resolved as already fixed (`6899209`, `7203739`, `47e974c`; AGENTS §2.5 carries `a2c685c`). **Docs truth:** `docs/topic/known-false-claims.md` §43 + ROADMAP P2 AI bullet rewritten to the w26 GAP-19 attempt-16 certified state; Tower 13-rotator + Factory rotator P2 bullets closed.
>
> **Receipt:** `_staging/roadmap/w28/w28_wave_receipt.md`.

> ## SESSION RECORD OF 2026-12-17 (w27 wave folded — content-only, no `Source/` change) — **History (superseded by the w28 block above on status; counts unchanged). No build or suite was run in w27; the build and suite counts of record stay the w25 numbers (407/406/1 `-nullrhi`, 414/413/1 RHI, MISSING 0).**
>
> **Content fixes (6 files: 2 meshes, 4 maps):** `w27_fix` PASS (pid 28204, `w27_fix_result.json` 129 048 B sha256 `645c9a8e…`) — Nanite disabled on `SM_industrial_wall_lamp` + `SM_modular_factory_facade` (grime slots kept); park 198 `AAA_*` scatter props → roll 0 / pitch 0 / yaw = plan yaw (post-scan nonzero pitch/roll 1 = Moonlight); Factory `AAA_Task_00..03` z −60 → 1502.808, `AAA_Task_00` props 900/1400/22/46/2400/use_temperature/cast_shadows; HomeDawn `BP_Threat_C_0` rot roll 0 / pitch 0 / yaw −50.8. **Factory floor:** `SM_FactoryFloor_v2` roll −90 → +90 (Y-up mesh face-down; single-sided `M_Concrete002_Ground` culled → SkyAtmosphere ground; ablation 8/8; `w27_floor_fix` PASS reload readback roll 90, bounds z [−4.480, 1.082]). **"Preview" watermark:** engine Preview Shadows Indicator (`LightRendering.cpp:1948`, `LightFunctionRendering.cpp:291`, `ShowFlagsValues.inl:343`); all direct lights were STATIONARY with no built lighting → `w27_mobility_fix` PASS changed 52 direct lights → MOVABLE (Factory 19, Park 12, Home 10, Tower 11; skylights stay STATIONARY). **RHI re-captures 4/4 maps PASS** (Factory 3/3, Park 4/4, Home 1/1, Tower 1/1) + native-`Read` PASS; final verify `GAP17PROBE VERDICT PASS ok=1 errors=0 all_maps_identity_ok=True` (pid 7816).
>
> **Receipt:** `_staging/roadmap/w27/w27_wave_receipt.md`.
>
> **History:** w26 — GAP-19 PIE certification PASS (attempt 16, 11/11 arms) + GAP-17 residual probe PASS; w25 407/406/1 and 414/413/1; w24 405/404/1 and 412/411/1; w23 404/403/1 and 411/410/1; w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1.

> ## SESSION RECORD OF 2026-12-17 (w26 wave folded — no `Source/` change) — **History (superseded by the w27 block above on status; counts unchanged). No build or suite was run in w26; the build and suite counts of record stay the w25 numbers (407/406/1 `-nullrhi`, 414/413/1 RHI, MISSING 0).**
>
> **GAP-19 PIE certification PASS — attempt 16:** `GAP19 VERDICT: PASS arms=11 passed=11 failed=0 void=0 heard_mode=sense mismatches=0` (result `_staging/roadmap/w24/gap19/gap19_pie_result.json` 31 763 B sha256 `f8c60ca5…`, log copy `gap19_pie_20261217-104716.log.copy`, wrapper `_staging/roadmap/w25/w25_gap19_wrapper5.log:81`/`:296`; receipt `_staging/roadmap/w26/w26_gap19_receipt.md`). Measured model: walk reach 1650 cm (1625/1675), sprint reach 4950 cm (4925/4975), crouch 742.5 keeps Wander, walk→Stalk only, sprint→Charge, give-up 14.0096 s, blocked noise heard 5/5 of 35/123 blocked bearings (no occlusion). Driver edits: M6A w1 ladder, 20 s plan wait, session-A order `M0, M6A, M7C, M1`, M4 ring + actor-ray probe.
>
> **GAP-17 residual editor probe PASS — read-only:** `verdict=PASS errors=0 all_maps_identity_ok=True`, editor pid 5580, engine `5.9.0-60738873+++UE5+Release-5.9`; result `_staging/roadmap/w26/gap17_probe/gap17_probe_result.json` 88 124 B; receipt `_staging/roadmap/w26/w26_gap17_probe_receipt.md`. Findings: `M_Tower_Glass_Grime` translucent on two Nanite-enabled meshes (real incompatibility); Factory floor bound to `/Game/Art/AC_Concrete002/M_Concrete002_Ground` (unbound-slot attribution refuted); Factory spotlights pitch −62 intentional but `AAA_Task_00..03` at z = −60 and `AAA_Task_00` props deviant; HomeDawn `BP_Threat_C_0` roll 180/yaw 180 delta −129.2°; park 314 scanned / 199 nonzero = 198 `AAA_*` props + Moonlight, all props pure-pitch = plan yaw in pitch from the pre-`a2c685c` positional `Rotator` in `art_pass_park_v2.py`.
>
> **History:** w25 407/406/1 and 414/413/1; w24 405/404/1 and 412/411/1; w23 404/403/1 and 411/410/1; w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1.

> ## SESSION RECORD OF 2026-12-17 (w25 wave folded) — **History (superseded by the w26 block above on status; counts unchanged). The w24/w21/w18 blocks are kept in full as the state they described.**
>
> **Gate (certified, `docs/ROADMAP.md:3-15`; `_staging/roadmap/w25/w25_gate_receipt.md`):** lint PASS 0/77; Editor build `Result: Succeeded` (UBA 253.04 s); `-nullrhi` **407 / 406 / 1**, RHI **414 / 413 / 1**, both MISSING 0, one by-design red each; roster **+2 / 0** (`GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`, green in both populations, each sabotage-proven red; three sabotage arms 407/405/2 each, restored byte-identical).
>
> **Delivered:** difficulty selection row (`EGNSettingKind::Difficulty` after `SubtitleScale`, ordinal 18; EN «Difficulty» / RU «Сложность»; options Easy / Normal (the shipped night) / Horror / Nightmare; the RHI render `Saved/shots/gn_settings_full.png` shows it) + rain-masking wiring (`ResolveRainMaskingFactor`, `GrandpaNightGameMode.cpp:692-704`, 0.75 fallback with null settings); GAP-13 D2 residual (`DestroyIfInWorld(CarouselVoice);`, `GNAudioDirector.cpp:801`); Q8/HUD-clock/D2 comment sweep; byte-level `FScopedSavedLanguage` test guards (`GNNarrativeTests.cpp`, `GNSubtitleWidgetTests.cpp`); 21 stale docs claims applied (AGENTS A1-A7, README R1-R11, BUILD_REPORT B1-B3); GAP-18 provenance tooling (`_staging/roadmap/render_provenance.py`, `scripts/check_render_provenance.py`, 246 legacy waivers, 26 unit tests OK); GAP-17 native-`Read` verdicts (Tower/Home AFTER PASS; Factory floor flat grey FAIL; w20 attribution unsupported).
>
> **History:** w24 405/404/1 and 412/411/1 (+1 `GrandpaNight.Voice.LanguagePersistsToAnIniFile`); w23 404/403/1 and 411/410/1 (+3 `NightWithGrandpa.Cutscene.PlayAnim*`); w22 401/400/1 and 408/407/1 (+5); w21 396/395/1 and 403/402/1 (+5 `GrandpaNight.MetaSound.*`).

> ## SESSION RECORD OF 2026-12-16 (w24 wave folded — commit `9c01e6f`) — **History (superseded 2026-12-17 by the w25 block above): it superseded the w21 block below on status and on every count. The w21/w18 blocks are kept in full, untouched, as the state they described.**
>
> **Gate (certified, `docs/ROADMAP.md:3-15`; `_staging/roadmap/w24/w24_gate_receipt.md`):** lint PASS 0/77; Editor build `Result: Succeeded` (UBA 114.89 s); `-nullrhi` **405 / 404 / 1**, RHI **412 / 411 / 1**, both MISSING 0, one by-design red each; roster **+1 / 0** (`GrandpaNight.Voice.LanguagePersistsToAnIniFile`, green in both populations, sabotage-proven red at `GNSubtitleTests.cpp:1166`; sabotage arm 405/403/2).
>
> **Delivered:** RU/EN voice-language persistence fix — `SetLanguage` creates `Saved/GNVoice.ini` via `GConfig->SetFile` + `SetString` + `Flush` (`Source/GrandpaNight/GNVoiceSubsystem.cpp:322-359`, +1 test; `_staging/roadmap/w24/w24_voice_persist_receipt.md`); GAP-3 sweep — 200 scripts retargeted to `E:\fortnite\UE_5.9`, 30 kept, 0 unresolved (`_staging/roadmap/w24/w24_gap3_receipt.md`); GAP-19 attempt 11 executed and **NOT certified** — PASS 5 / FAIL 1 / VOID 5 (`_staging/roadmap/w24/w24_gap19_receipt.md`).
>
> **History:** w23 404/403/1 and 411/410/1 (+3 `NightWithGrandpa.Cutscene.PlayAnim*`, `_staging/roadmap/w23/w23_editor_receipt.md`, `w23_handler_receipt.md`); w22 401/400/1 and 408/407/1 (+5); w21 396/395/1 and 403/402/1 (+5 `GrandpaNight.MetaSound.*`).

> ## SESSION RECORD OF 2026-12-10 (w21 MetaSound wiring wave) — ⛔ **CURRENT: supersedes the w18 block below on status and on every count. The w18 block is kept in full, untouched, as the state it described.**
>
> **Nature of this pass.** Orchestrator fold of the w21 wave; every number below was produced by
> this wave's own runs in this session and re-read/counted here.
>
> ### The w21 gate (pre-review — 4 tests)
> - **Editor build** `Result: Succeeded` — `_staging/w21gate_build3.log:53` (adaptive non-unity:
>   the three changed TUs compiled individually — `_staging/w21gate_build.log:24-26`
>   `[1/18] GNAudioDirector.cpp`, `[2/18] GNAudioDirectorTests.cpp`,
>   `[3/18] GNAudioMetaSoundTests.cpp`, module linked, `:48` `Result: Succeeded`; UTF-16LE, read
>   with `rg -a`). Build2 failed with
>   `LNK1104` on `UnrealEditor-DLSS.dll` / `StreamlineCore` / `NIS` while the editor lane held the
>   DLLs — **a harness exit code of 0 masked `Result: Failed (OtherCompilationError)`; always read
>   `Result:`** (`_staging/w21gate_build2.log`).
> - **Lint** PASS, 0 findings, 77/77 TUs, exit 0 — `_staging/lint/lint_report.txt:3-4`
>   (`GeneratedUtc: 2026-12-10T04:49:20.3314616Z`, `Verdict: PASS`, `ExitCode: 0`), log
>   `_staging/lint/w21gate3_lint.log` (`LINT: PASS - 0 findings across 77 translation units.`).
>   ⛔ Two earlier `-RefreshDb` runs FAILED CLOSED on a *successful* DB generation because
>   Windows PowerShell 5.1 reads a null `ExitCode` from `Start-Process` on a `.bat` — reproduced
>   with a fast batch (5.1 → empty, pwsh 7.6 → 7). The gate is correct under pwsh; the "editor
>   alive" diagnosis is retracted (wave receipt §5).
> - **Suite `-nullrhi`** 395 found / 394 Success / 1 Fail, MISSING 0 — runner
>   `_staging/w21gate2_suite_nullrhi.log:13-16`; copy `_staging/testrun_w21gate2_nullrhi.log.copy`
>   banner `:2830`, only red `:6175`. **RHI** 402 / 401 / 1, MISSING 0 — runner
>   `_staging/w21gate2_suite_rhi.log:13-16`; copy `_staging/testrun_w21gate2_rhi.log.copy` banner
>   `:3609`, only red `:6975`. The red in each is the by-design chase-geometry test. Roster vs
>   w19: **+4 added / 0 removed**, exactly the four `GrandpaNight.MetaSound.*` tests
>   (`_staging/roadmap/w21_gate_roster_nullrhi.txt` vs `w19_gate_roster_w19_nullrhi.txt`).
>   First run 395/392/3 kept as history (`_staging/testrun_w21gate_nullrhi.log.copy`): both
>   extra reds were test-side preconditions, fixed in the tests (fallback-forcing; explicit
>   `Stop()` because the null audio device never advances a MetaSound clock).
>
> ### Post-review re-gate (w21 history — 5 tests)
> The w21-review pass found 7 findings (a stale `PlaySurfaceStep` comment saying the branch is
> dead; the `DefaultGame.ini:144-146` pointer regressed in six docs; no positive-path test;
> stale config/test comments; a sabotage recipe that could not bite; a line count). All 7 were
> fixed and the tree re-gated:
> - **Build** `Result: Succeeded` — `_staging/w21fix_final_build.log` (whole module recompiled +
>   LTCG link, 763 s; the first attempt `_staging/w21fix_build.log` failed because bash ate the
>   backslashes in the `-Project=` path, giving `E:GNightNightWithGrandpa.uproject` — UBT
>   flagged it itself: "looks mangled by the shell").
> - **Suite `-nullrhi`** **396 / 395 / 1, MISSING 0** — runner `_staging/w21fix2_suite_nullrhi.log:10-13`; *(w21 gate; current counts: 407/406/1 and 414/413/1 — see the 2026-12-17 block above.)*
>   copy `_staging/testrun_w21fix2_nullrhi.log.copy` banner `:2830`, only red `:6197`. **RHI**
>   **403 / 402 / 1, MISSING 0** — runner `_staging/w21fix2_suite_rhi.log:10-13`; copy banner
>   `:3590`, only red `:6975`. Roster vs w19: **+5 / 0**, exactly the five
>   `GrandpaNight.MetaSound.*` tests (`_staging/roadmap/w21fix_roster_nullrhi.txt`).
> - **Sabotage arm** — nulling the `GetUsableMetaSound` branch in `PlaySurfaceStep` turns
>   `FootstepPlaysThroughTheSeam` red (with `FootstepFallsBackWhenAssetMissing`,
>   `FootstepKeepsTheLoosePath` and the by-design chase test): **396 / 392 / 4**,
>   `_staging/w21fix_sab_build.log` + `_staging/w21fix_sab_suite_nullrhi.log:10-13`; reverting
>   restores 396/395/1. The new test is proven non-vacuous in the direction that matters.
> - **Lint** PASS, 0 findings, 77/77 TUs, exit 0 — `_staging/lint/w21fix_lint.log`
>   (`GeneratedUtc: 2026-12-10T06:34:26.4211158Z`), run under pwsh with `-RefreshDb`.
>
> ### What the wave delivered
> `MS_GN_Footstep` authored in place — `UE.Source.OnPlay` + 3 user inputs (InSurface Int32,
> InThreatState Int32, InIntensity Float), 18 waves (6 per surface), 52 nodes, 234 902 B, sha256
> `459851a7…`; four `MS_GN_Stinger_*` assets verified (5 nodes, 1 wave, zero user inputs); the
> C++ seam (family table `GNAudioDirector.cpp:523-529`, route table `:554-560`,
> `ResolveMetaSoundAsset` / `GetUsableMetaSound` / `StartMetaSoundOnVoice`, documented fallback
> policy) + 5 tests (the review pass added the positive-path `FootstepPlaysThroughTheSeam`,
> sabotage-proven); legacy `MS_GN_Stinger` / `MS_GN_Whisper` restored byte-identical to HEAD
> (`2743916a…` / `e03a4930…`) with no code path; the `_LEGACY_w21` in-editor rename artefact
> removed (it was not the original — the original is the HEAD blob `b32782b2…`, preserved in git
> and in `_staging/roadmap/w21/backup/`).
> ✅ **DELIVERED by W12 (2026-12-10):** the cook inclusion (`Config/DefaultGame.ini:209`), the fresh
> Shipping archive **`_ship\W21`** whose pak carries **8** `/Game/Audio/MetaSound` + **46**
> `/Game/Audio/SFX` entries (W18: 0/0; +7 616 146 B total), and **both seam branches proven in
> packaged Development builds** — A `usable=1` + 4 `metasound play` vs 4 real footsteps, B one-shot
> `metasound missing … falling back` + WAV `surface step` (design §5.2 closed). ⛔ **Still owed:** a
> human listen (null device; audible verification UNVERIFIED). Receipts:
> `_staging/roadmap/w21/w21_wave_receipt.md`, `w21_metasound_receipt.md`,
> `w21_metasound_seam_receipt.md`, `_staging/roadmap/w12/w12_release_receipt.md`.
>
> ---
>
> ## SESSION RECORD OF 2026-12-09 (w18 wave · release · merged build+suite; W19 open) — **History: superseded on status and counts by the 2026-12-16 w24 block above (and `docs/ROADMAP.md:3-20`); the 2026-12-10 w21 block between them is itself history.** It supersedes the W17 block below on status and on every count; the W17 block is kept in full, untouched, as the state it described.
>
> **Nature of this pass.** Docs lane `docs-build-report`: read-only except this file and its own
> receipt (`_staging/roadmap/w19_build_report_receipt.md`). No compiler, no UBT, no editor and no
> suite run were performed by this lane. Every number below is quoted from `docs/ROADMAP.md` §2 /
> §3.2 / §4 / §5 (truth-folded 2026-12-09) and the receipts those rows cite; the load-bearing lines
> — the cook logs, the editor build, the lint receipt, both merged-suite runners and their log
> copies, the parent commit's counts, and the `_ship\W18` artefact sizes — were re-read or
> re-measured in this session, and each row says so.
>
> ### The release at this date — `_ship\W18` was the current archive (recook attempt 3; superseded
> 2026-12-10 by `_ship\W21` — see the top block and `_staging/roadmap/w12/w12_release_receipt.md`)
>
> ROADMAP §2's own words at this date (kept as the quote it was — the W12 fold replaced that text):
> **"THE RECOOK LANDED 2026-12-09 — `_ship\W18` is the current archive.
> `BUILD SUCCESSFUL`, `EXITCODE=0`, attempt 3 ran 17:30:34→18:08:54 local (`BuildCookRun time:
> 2299.17 s` …)"**. Re-read this session: `_staging/roadmap/w10a/cook_w10a_Shipping.log:2722`
> `BUILD SUCCESSFUL`, `:2725` `EXITCODE=0 at 2026-12-09T18:08:54.8683732+05:00`; `:36` is the
> cooker line and it carries **both** switches — `-DDC=(ProjectPak,InstalledProjectPak,
> InstalledEnginePak,EnterprisePak,InstalledLocal)` and `-SkipZenStore`; wrapper
> `_staging/w18_cook_w3.log:122` `cook EXITCODE=0`, `:136` `RESULT cook=ok artifacts=ok
> smoke_alive=True menu_lines=0`.
>
> **The two host failures those switches fixed — attempts 1 and 2, exit 25 each.** ROADMAP §4
> records both as environmental; the fix in both cases was on the cook command line, never in
> `Source/` or `Content/`:
> 1. **Attempt 1** (16:57-17:00, `_staging/w18_cook_w1.log`) — UAT's own `-build` stage SUCCEEDED,
>    then the cook's `UnrealEditor-Cmd` died at boot: `Fatal error: [DerivedDataCacheFactory.cpp]
>    [Line: 357] Unable to use cache graph 'Installed' because it has no writable nodes available`,
>    after `ZenLocal: Unable to reach ZenServer HTTP service at [::1]`. **Exit 25**
>    (`Error_UnknownCookFailure`); both artefacts MISSING. Cause, per ROADMAP: the Installed
>    graph's only writable nodes are Zen, and **the host's IPv6 loopback stack is down** (`ping -6
>    ::1` → `General failure`, 100 % loss; measured 2026-12-09) — the same host defect the editor
>    lanes hit. Fix: `-AdditionalCookerOptions=-DDC=(ProjectPak,InstalledProjectPak,
>    InstalledEnginePak,EnterprisePak,InstalledLocal)`, the graph list every passing editor run
>    already used — PAK nodes still serve the prebuilt engine shader cache, no Zen, no IPv6.
> 2. **Attempt 2** (17:11-17:12, `_staging/w18_cook_w2.log`) — the DDC fatal was gone and the
>    **full cook** died in the pak stage at `ZenStoreWriter.cpp:497` `Failed to delete oplog on the
>    ZenServer`: the IoStore writer talks to the auto-launched ZenServer at `[::1]:8558`. **Exit
>    25.** Fix: add `-SkipZenStore` — a real cooker switch (ROADMAP cites
>    `E:\fortnite\UE_5.9\Engine\Source\Editor\UnrealEd\Private\Commandlets\CookCommandlet.cpp:474`,
>    `!Switches.Contains(TEXT("SkipZenStore")) && (…)`), which drops
>    `ECookByTheBookOptions::ZenStore` and cooks IoStore locally, the engine's own supported legacy
>    path (`CopyBuildToStagingDirectory.Automation.cs:6565`). ⛔ **`au.compression.AsyncCompression=0`
>    was measured NOT to be the fix** for a related crash band — it was already applied and the
>    crash still occurred; it is retained only as a serialiser, with that status in its comment.
> 3. **Attempt 3** — both switches on the cooker line; `BUILD SUCCESSFUL`, `EXITCODE=0`,
>    `BuildCookRun time: 2299.17 s`.
>
> **Artefacts, re-measured on disk this session (all match ROADMAP §2):** launcher
> `_ship/W18/Windows/GrandpaNight.exe` **174 080 B**; staged
> `…/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 000 064 B**, sha256
> `a47b7fe91d702ae732a78e332784c614756a153b71ddfa5090b51d3d7ba2e99f` — **byte-identical to the
> built `Binaries/Win64/GrandpaNight-Win64-Shipping.exe`** (same hash, measured here);
> `pakchunk0-Windows.pak` **12 544 539 B**; `.ucas` **737 215 904 B** / `.utoc` **507 016 B**; all
> four map names grep **1 hit each** in the `.utoc` (measured here). ROADMAP §2 also records the
> pak sha256 `236f06d3…9bb7d` and the launcher sha256 `dafbe108…e3f25`.
> ⛔ **What the release does NOT prove: a packaged NIGHT over `_ship\W18`.** The packaged smoke is
> `alive_after_60s=True`, `menu_lines=0`, window title empty, abslog absent (Shipping compiles
> logging out → `UNVERIFIED`, not a failure) — the launcher starts, survives 60 s and owns a GUI
> subsystem, nothing more. Driving a night needs the w92 desktop-use pattern and is **owed**. The
> 2026-12-07 waypoint `_ship\Roadmap` is superseded and **must not ship**.
>
> ### The merged build + suite at HEAD `820b5bf` — green, and suite-neutral
>
> **Tree identity, measured here:** `git diff --stat 6950778..820b5bf` touches **7 files, all under
> `_staging/`** (`run_suite.ps1` +10 and the receipts/log copies) and **0 files under `Source/`,
> `Config/` or `Content/`** — so the counts measured on the merged w18 tree are `820b5bf`'s counts.
>
> **Editor build:** `_staging/w18_build_editor_w1.log:178` `Result: Succeeded` (re-read here); the
> log opens on the clang-tidy gate (`:2` `=== clang-tidy lint gate ===`), whose receipt is
> `_staging/lint/lint_report.txt`.
> **Lint gate:** `_staging/lint/lint_report.txt:3-4` `GeneratedUtc: 2026-12-09T11:44:31.1880770Z` /
> `Verdict: PASS`, `:6` `Findings: 0`, `:7` `OutOfScope: 0`, `:18` `FilesLinted: 73` (of `:17`
> `SourceFiles: 73`), `:19` `ResponseFiles: 184` — **PASS, 0 findings, 73 TUs**, re-read here.
> **Suite — both populations, each counted from its own `Test Completed` lines, never paired:**
> `-nullrhi` **356 found / 355 Success / 1 Fail, MISSING 0** — runner
> `_staging/w18merged_nullrhi_runner2.log:27-34` reads `found 356 / verdict 356 (Success 355 +
> Fail 1) / no verdict 0 / MISSING 0`; log copy `_staging/testrun_w18merged_nullrhi.log.copy`
> banner `:2842` `Found 356 automation tests based on 'GrandpaNight+NightWithGrandpa'`, the only
> red `:5792`. RHI **363 found / 362 Success / 1 Fail, MISSING 0** — runner
> `_staging/w18merged_rhi_runner2.log:43-50`, copy `_staging/testrun_w18merged_rhi.log.copy`
> banner `:3646`, only red `:6637`. The one red in each is the documented by-design
> `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.
> **Suite-neutral, checked against the parent's own files:** both counts are **equal to HEAD
> `29ec890`'s exactly** — re-counted here from
> `_staging/testrun_w20final_nullrhi_nullrhi.log.copy` (`:2875` `Found 356`; 355
> `Result={Success}` + 1 `Result={Fail}`) and `_staging/testrun_w20final_rhi_rhi.log.copy`
> (`:3636` `Found 363`; 362 + 1). The honest statement is **"the merged tree measures the same
> suite as its parent"**, not "+45 tests": the w17/w20 expected-test arithmetic had already landed
> in the waves that produced those counts. ⛔ **The 363−356 gap is the render roster, absent from
> `-nullrhi`, not skipped; never pair the two populations.**
> **One environment fatal precedes the green run and is kept, not smoothed:** attempt 1 measured
> **zero on both populations (exit 3 EMPTY)** because the editor died ~35 s in at
> `DerivedDataCacheFactory.cpp:357` — ZenLocal unreachable at `[::1]`
> (`_staging/testrun_w18merged_nullrhi_ddcfatal.log.copy:1419-1430`, re-read here), the same
> IPv6/Zen host defect as cook attempt 1. Fixed by adding the `-DDC=(…)` graph to
> `_staging/run_suite.ps1` (+10 lines). A zero from a dead editor is not a test result.
>
> ### Wave outcomes that closed product gaps
>
> **P1-3 staged hold (w17; carried into w18).** `AGNThreat::BeginStagedHold` / `EndStagedHold`
> (`GNThreat.h:219` / `:225`; impl `GNThreat.cpp:1547` / `:1594`),
> `AGrandpaNightGameMode::StageThreatForCutscene` / `ReleaseStagedThreat`
> (`GrandpaNightGameMode.h:1381` / `:1385`), `CS03StageMark(624.0f, 1197.0f, 348.2f)` with yaw
> −50.8 and `CS03DawnName = "CS_03_Dawn"` (`GrandpaNightGameMode.cpp:1083-1099`); **4 tests + 9
> sabotage recipes** (A1 + 8, all predictions at lane time — ROADMAP §7). The semantics are
> pause-don't-hide: perception is deactivated **and** a `bStagedHold` term gates
> `OnPerceptionUpdated`, because `UAIPerceptionComponent::Deactivate` alone leaves the listener
> registered on this engine. Receipt `_staging/roadmap/w17_gameplay_receipt.md`.
>
> **P1-3 HOOD beat (w18 E3) — authored, played and render-proven; the LIGHT fallback is not
> needed.** E3A: `GN_TurnHeadBack` exists on `GN_Grandpa_Skeleton` with a live `head` track and **3
> authored keys** — `set_bone_track_keys('head', 3 keys) -> True`, `save_loaded_asset -> True`,
> disk scan `{'bytes': 9888, 'tok_head': 1}`. E3P: the real product path (`gn.night.autoplay` →
> endpoint auto-cue → staged hold `seen=True after 0.0s`), `play_animation(GN_TurnHeadBack) -> None
> on mesh CharacterMesh0`, 4K frame 4 594 969 B. The content verdict is a **comparison against a
> neutral control**, not an assertion: at the identical head crop box `(1030,470,440,440)` the
> tilted frame shows "skin brow band clearly exposed above the eyes" and "two round white
> pupil-less eyes, fully visible", while the neutral frame shows "hood front rim sits AT the brow
> line" and "narrow light slits". Frames `_staging/shots/w18/hood_gate_cs03_station_4k.png` /
> `hood_gate_cs03_neutral_4k.png` (neutral 4 544 361 B). Receipt
> `_staging/roadmap/w18/w18_wave_receipt.md` §E3. ⚠ Two false greens are preserved in that
> receipt (attempt 3 passed on `add_bone_curve`'s 31 identity defaults; attempt 4 read the model's
> frame count instead of the track's 3 keys) — the gate was hardened to require `keys == 3` before
> it was allowed to pass. ⛔ Scope: the clip is a 1.0 s 3-key tilt whose 28° key sits at t=0.5 s,
> so it must be **played** at the beat; nothing yet wires it into `CS_FINALE` shot 3, and the
> credits screen / explicit skip is still owed.
>
> **P1-9 PhysicsAsset (w18 E4) — CLOSED: `GN_Grandpa_v43_PhysicsAsset` exists with 18 bodies / 17
> constraints, read back in a fresh process.** E4W: `MESH height=181.865129 cm capsule=196.000
> S=1.077722 table_S=1.077722 drift=0.000000 PASS` (S derived in-process, not inherited), `APPLY
> via=batch/list passed=True shaped=18 emptied=0 created=3 missing_required=0`, `VERIFY PASS
> bodies=18 constraints=17`, `SAVED asset=…/GN_Grandpa_v43_PhysicsAsset ok=True`; the mesh's
> physics-asset link moved (`linked=True`) and the E1 cloth repair survived (`cloth=3`, unchanged
> from the before-line). E4R: fresh editor process, `RESULT rc=0 READBACK-PASS`. ⛔ **The design's
> "17 required QAP bodies" premise was refuted by measurement, and this is the part worth
> keeping:** attempt 1 aborted correctly with `ROSTER bodies=15 … neck=absent` and `ABORT generator
> did not produce required bodies: hand_L,hand_R … nothing saved`, because the hands are welded by
> the same `MinBoneSize=20` rule that welded the neck; the two hands were re-derived onto the
> neck's Plan-B path, giving **15 generated + 3 created = 18 bodies / 17 constraints**. Receipt
> `w18_wave_receipt.md` §E4. ⚠ Still open: the `GN_Endoskeleton` collision-profile line in
> `Config/` and the `GNThreat.cpp` profile-name flip — `CharacterMesh` remains `QueryOnly` and
> would still ignore the player.
>
> **The rest of w18, each gate from its own log (ROADMAP §5 W18 row):** E2 render gates PASS —
> `UMG front-end=4/4 (scroll_proof=True) hud=4/4`, closing the settings-bottom scroll proof and
> the loading-screen capture P0-2 listed as owed (frames
> `_staging/shots/w18/{menu_main_win,menu_settings_bottom_win,loading_screen_win}.png`; the loading
> frame is **captured, not yet judged** by native `Read`); E5 four stinger MetaSounds saved +
> wave-bound, fresh-process read 4/4, footstep inputs **recorded NOT delivered**; E6 physmat
> `SLOT_DUMP VERDICT: PASS … physmat=4/4 problems=0` after an instrument fix; E7 `ROTATORS PASS
> ok=13 bad=0` and tower nav re-measured `tested=441 on_mesh=0` at z=1050 with an explicit
> `query_extent=300`; E8 carousel audio `accepted=64 refused=0 postcheck=6/6`,
> `carousel_found=3/3`, after a four-run native crash band (pass requires a warmed DDC;
> `au.compression.AsyncCompression=0` refuted as the fix); E9 park carousel anchor written to
> `StaticMeshActor_9`, saved and re-read in a new process (`changed=False save=not needed`).
> Receipt `_staging/roadmap/w18/w18_wave_receipt.md`.
>
> ✅ **CLOSED after this wave:** the packaged **night** over `_ship\W18` (2026-12-09,
> packaged-night lane, §4 release row); the PIE night resolving `Carousel_Running` with the
> anchor live (w19 editor pack `pie_carousel` PASS); the CS_03 **eyes count** (2026-12-10:
> `EYES_COUNT VERDICT: PASS eyes_clearly=43 eyes_incl_slivers=43 N_unique=44`, W19 block below);
> and the `GN_Endoskeleton` profile line (landed in `Config/DefaultEngine.ini`, checkpoint
> `7203739`).
> ✅ **CLOSED after this wave:** the native-`Read` verdict on `loading_screen_win.png`
> (2026-12-10: PASS on the three §4.1 questions — title/status/percent legible, no clipping,
> no light-on-light — E2 addendum in `_staging/roadmap/w18/w18_wave_receipt.md`).
> ✅ **CLOSED after this wave:** the MetaSound **footstep input contract** — w21 authored the
> 3-input graph and W12 proved it in a packaged build (`declared_by_graph=3
> present=[InSurface InThreatState InIntensity ] usable=1`, `_staging/roadmap/w12/w12_release_receipt.md`).
> ⛔ **Still owed (ROADMAP §5/§6.4):** a human listen.
>
> ### W19 — DELIVERED 2026-12-10: the tree below is now compiled, suite-green, lint-clean and committed
>
> The 2026-12-09 "W19 open" note above is **superseded** (kept as history): the working tree that
> carried the uncommitted w17/w19 source lanes has since been through the merged gate and
> **committed as `7203739`**. Receipts: `_staging/roadmap/w19_gate_receipt.md`.
>
> - **Editor build:** `Result: Succeeded`, fully gated (no `-SkipLint`) —
>   `_staging/roadmap/w19_gate_build3.log:201`; lint inside the build at `:9`.
> - **Lint gate:** **PASS, 0 findings, 76/76 TUs, exit 0** — `_staging/lint/lint_report.txt`
>   (`GeneratedUtc 2026-12-09T21:23:28Z`), `-RefreshDb` run `_staging/lint/w19_lint_refresh.log:9-12`.
>   ⚠ An earlier lint run exited 3 while printing PASS: 66/76 clang-tidy jobs died OOM behind a
>   stray clangd indexer — instrument failure, resolved by `-RefreshDb` at Jobs 8.
> - **Merged suite, each counted from its own `Test Completed.` lines:** `-nullrhi`
>   **391 found / 390 Success / 1 Fail** (`_staging/testrun_w19gate2_nullrhi.log.copy`, banner
>   `:2835`, only red `:6125`) and RHI **398 / 397 / 1** (`_staging/testrun_w19gate2_rhi_rhi.log.copy`,
>   banner `:3605`, red `:6929`) — both **MISSING 0**; wrappers
>   `_staging/w19gate2_suite_{nullrhi,rhi}.log`. Roster vs the w18 baseline: **+35 added /
>   0 removed, all 35 green** (`_staging/roadmap/w19_gate_roster_*.txt`). Never pair the two
>   populations; the 7-test gap is the render roster.
> - **W19 editor pack** (`_staging/roadmap/w19_editor_receipt.md`): 10 bounded stages, one editor
>   process each — **9 PASS / 1 UNVERIFIED** (`credits_capture`: page reached and Back returns to
>   MainMenu, but the MCP UMG route returned no image payload, so no `menu_credits.png` exists).
>   `pie_carousel` PASS (`Carousel_Running` played at the anchor); `cs03_reshoot` PASS (44/44
>   frames, span 10.91 s); footstep import+verify PASS (18→24 clips, 6 `StandingWater`).
> - **CS_03 eyes count — PASS** (`_staging/roadmap/w19_cs03_eyes_receipt.md`): every one of the
>   44 unique frames labelled by the lead with `Read`; `EYES_COUNT VERDICT: PASS eyes_clearly=43
>   eyes_incl_slivers=43 N_unique=44 bar=17/20`.
> - **The pack found and the w20 lane fixed a real product defect:** 14 LevelMats failed
>   `PCD3D_SM6` compile (Color sampler type on every `TextureSampleParameter2D` → Default
>   Material). Generator root cause fixed (+21 lines), 14 assets repaired live
>   (`W20 LMATS VERDICT: PASS fixed_materials=14 nodes_changed=39 saved=14 compiled_failures=0`),
>   fresh-process verify `nodes=53 bad=0`, after-fix compile failures **0/0/0/0** vs
>   **15/23/29/73**, checkerboard gone on Home/Tower in the `AFTER_*` frames. Receipt
>   `_staging/roadmap/w20/w20_levelmats_receipt.md`.
> - **Checkpoint:** `7203739` — 289 files, pushed to `origin/main` (verified
>   `820b5bf..7203739 main -> main`).
>
> **Done criteria for this block:** every number traces to a `file:line` or receipt re-read in
> the session that wrote it; no suite count is quoted from memory; the W17 block below is left
> untouched as history.

> ## W17 IMPLEMENTATION WAVE — 2026-12-08 (working tree, **no build, no suite, no editor for the source lanes**)
>
> **Nature of this block.** Folded by the docs-integration lane from the w17 lane receipts. Nine
> source lanes plus a GDD-amendment lane wrote into the **working tree only**. ⛔ **No compiler, no
> UBT, no suite run and no render followed them.** Every status below reads **"implementation landed
> in working tree; merged build+suite pending"** — the merged build+suite lane is the gate, and its
> own log is the only source a new count may come from.
>
> | Lane | What landed (working tree) | Receipt |
> |---|---|---|
> | gameplay | P1-2 night **EIGHT** — `GrandpaNightGameMode.h:516` `RealSecondsPerGameHour = 80.0f` (480 s), `GNVerbDriver.h:1067` `NightDurationSeconds = 480.0f`, verb script retimed to t=82, **13 timing assertions** re-derived, battery 480 units = zero headroom (accepted); P1-3 **staged hold** — `BeginStagedHold`/`EndStagedHold` + game-mode seam + `CS03StageMark(624, 1197, 348.2)`; **4 tests + 9 recipes** | `_staging/roadmap/w17_gameplay_receipt.md` |
> | HUD | G-2 battery gauge (5 cells, ceil, 7/12 Hz), listen vignette (0.82 / 0.18-0.30 s / 12 % letterbox / 0.55 Hz), crouch line `[DRAFT]`, stamina scale 1.0→1.06; **8 tests + R1-R9 recipes**; 3 files, +1690/−27 | `_staging/roadmap/w17_hud_receipt.md` |
> | narrative | G-5 — 10 new files under `Narrative/`, 7-note RU/EN table, `AGNNoteActor` + subsystem, 4 phone beats (`ignat_09` 330→450), `R` interact key (**11 actions / 18 MapKey / 15 BindAction**); **11 tests**; ✅ the legend handoff was absorbed by w-ui2 (`Tests/GNMenuWidgetTests.cpp:4735` `CDO->InteractAction`, `:5031-5033` 336 px) — **no expected reds** | `_staging/roadmap/w17_narr_receipt.md` |
> | difficulty | G-4 data layer — `UGNDifficultyProfile`, 4 presets × 22 fields (Normal = shipped), 4 phase rows; **5 tests**; AI consumption / UI / persistence are the follow-up lane | `_staging/roadmap/w17_diff_receipt.md` |
> | physics | P1-9 Plan B-C++ — `UGNPhysicsAssetLibrary` + `rebuild_physics_v3.py`; **17 headless tests**; real-asset rebuild still needs an editor lane | `_staging/roadmap/w17_physlib_receipt.md` |
> | cloth tests | Q1-Q4 closed (object-anchored tripwire, parsed-JSON checks, live `counts.verts/tris`, `#endif` label); S1-S7 recipes recorded | `_staging/roadmap/w17_clothfix_receipt.md` |
> | materials (**editor lane**) | 13 `SM_Tower_*` rows added (47 meshes / 69 slots), dry preflight PASS, **real ingest PASS `mode=REAL` 47/47** (`ingest_real_20261208-091211Z.log.copy:7232`), fresh slot dump PASS (`:4525`); residuals `affected_mismatch=3` + `affected_engine=6` → `run_real.ps1` exits 1 with `conformance=NOT-YET`; V5.5 eyes gate not run | `_staging/roadmap/w17_materials_receipt.md` |
> | licences (read-only) | Fab Standard License **summary** read; Fab-era Megascans free again 2026-11-05; legacy Epic Content License plan-dependent (no-plan DO-NOT-SHIP); 3/17 sellers verified, 13 unread; **shipped tree 672 `.uasset`, 0 Fab/third-party, CC0/own work** | `_staging/roadmap/w17_licences_receipt.md` |
> | ensure triage (read-only) | G-10 — **84 bundle files / 58 processes / 7 defects** (81 Ensure, 2 Crash, 1 OutOfMemory), all engine 5.8.4; **D2 OPEN product defect** (`GNAudioDirector.cpp:2213`), D3 fixed-in-source unproven; inherited 36 **pruned, not triaged** | `_staging/roadmap/ensure_triage_2026-12-08.md` |
> | GDD amendments | **G-1 CLOSED** (`GDD.md:95` now states the shipped death presentation); P1-3 **HOOD** wording at `GDD.md:79/:208/:227`; `CUTSCENE_SPECS.md` shot-3 blocker closed | `_staging/roadmap/w17_gdd_receipt.md` |
>
> **Counts do NOT move.** The suite receipts of record remain `-nullrhi` **302 / 301 / 1** and RHI
> **309 / 308 / 1** (gate lane, `MISSING 0`, one by-design chase red in each) — but they were
> measured **before** this wave, and `Source/` has changed since, so **neither certifies the current
> tree**. Expected new tests in the merged run are **arithmetic only: +45** (+4 staging · +8 HUD ·
> +11 narrative · +5 difficulty · +17 physics; the w-ui2 lane's four new tests are additional and not
> counted here). The menu-legend edits landed in w-ui2 on disk, so **no expected reds remain** — the
> merged suite must still prove it. The merged build itself failed once on a real UHT error (duplicate
> `UFUNCTION` name, `GNGameUserSettings.h:1892`) plus a second compile error; both are fixed in source
> (`GNGameUserSettings.h:1888-1896`; `Tests/GNMenuWidgetTests.cpp:5346`), uncompiled — the retry
> follows (`_staging/roadmap/w17_ui2_receipt.md` §9).
>
> ✅ **Landed after this block:** **G-3 controls rebind + subtitle scale (w-ui2 lane, working tree,
> uncompiled and unrendered — merged build+suite pending; its legend edits are on disk:
> `Tests/GNMenuWidgetTests.cpp:4735` `CDO->InteractAction`, `:5031-5033` 336 px)**.
> **Still OPEN / RULED-BUT-NOT-BUILT:** P2-10 MetaSound wiring (ruled WIRE, no lane yet) · V5.5 render gates for
> the new HUD/menu widgets · the CS_03 re-shoot · the PhysicsAsset real-asset rebuild · the 7
> `AGNNoteActor` level placements. Release remains a **WAYPOINT** — older than every w17 write lane.

> ## SESSION RECEIPT OF 2026-12-08 (editor wave · gate lane · docs integration) — ⛔ **SUPERSEDED ON STATUS BY THE W17 BLOCK ABOVE (the items the wave landed are no longer "blocked/pending"); its suite numbers remain the counts of record but PREDATE the w17 tree and do not certify it. Below this line it still wins on every older fact.**
>
> **Nature of this pass.** Docs-integration lane: this file, `AGENTS.md`, `README.md` and
> `docs/ROADMAP.md` are the only files written. No compiler, no editor, no UBT invocation and no
> test run were performed by this lane; every number below is quoted from a log or receipt the
> editor wave / gate lane produced, with its pointer, and was re-read while writing this block.
>
> **P0-2 — UE 5.9 runtime acceptance: DELIVERED 2026-12-08 (night run 2).** A **360.010 s** PIE
> night on `L_ParkNight` reached `OnNightSurvived` with the **authored pawn** and a genuinely
> evasive driver: `move_ticks=28465 walk_ticks=19939 sprint_ticks=8526 idle_ticks=0
> min_dist_cm=336.3`; both chase beats resolve against a **moving** threat (threat travel
> **4 628.8 cm** / **3 124.4 cm**); `Charge` and `Stalk` are observed live at **58.1 s** and
> **82.4 s**; cutscene mirror `mirrored_events=7`. Pointers: outcome
> `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:4607` `night survived state=Win
> trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.010 event=OnNightSurvived`;
> pawn `:3678` `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1) …
> engine_would_have_picked=PlayerStart_1`; pre-PIE nav race caught at `:3563`
> `ok=False (point is off the navmesh)`, cleared at `:3612` `ok=True`, PIE-world `:3728` `ok=True`.
> JSON `_staging/roadmap/w10a/w10a_night2.json` (93 769 B, finished 2026-12-08 05:35:02); wrapper
> `_staging/roadmap/w10a/w10a_night2_wrapper_run2.log:150` `driver_finished=True night_ok=True`;
> receipt `_staging/roadmap/editor_wave_receipt.md`. ⛔ **Run 1 is kept as history and is not a
> win**: it produced an outcome line while the threat never moved (60/60 nav projections failed,
> `idle_ticks=34724`) — a degenerate win, superseded by run 2.
>
> **Stage A (same wave).** Four map identities asserted three ways — park **314**, factory
> **227**, tower **108**, home **51** actors. Navmesh at the authored 44/196: park **441/441**
> islands 1, tower **441/441** islands 1, home **418/441** islands 1; the tower bake-band question
> is answered (ground planes z=0/100/200/280 each project 441/441 onto the navmesh at z=-20; the
> recorded z 280..2210 band is the upper islands only). Renders **PARTIAL**: menu and
> settings-top **PASS** by native `Read`; settings-bottom **NOT PROVEN**
> (`scroller_found=false`); the loading screen **not instantiated**
> (`could not instantiate GNLoadingScreen by either route`).
>
> **Suite — populations counted separately, from each log's own lines.** `-nullrhi`:
> **302 found / 301 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_baseline_nullrhi.log.copy`,
> banner `:2833`, only red `:5359`). RHI: **309 / 308 / 1, MISSING 0**
> (`_staging/testrun_gate_final_rhi.log.copy`, banner `:3587`, only red `:6131`). The one red in
> both is the by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.
> Gate lane: **43** sabotage arms, **41** red as designed, 2 original recipes corrected by
> follow-ups W9-04b/W9-11b → **0 named tests unproven**; final gated build lint PASS
> (`_staging/gate_final_build.log:7`) and `Result: Succeeded` (`:210`)
> (`_staging/roadmap/gate_receipt.md`, `gate_ledger.md`). ⛔ **Never pair a nullrhi count with an
> RHI count** — the 7-test render roster is absent from `-nullrhi`, not skipped.
>
> **Blocked, each with a measured cause — nothing was written.**
> (a) **PhysicsAsset** editor phase: **rc=4**, `ABORT post-create read failed:
> skeletal_body_setups unreadable`; `PhysicsAsset.h:212` is `UPROPERTY(instanced)` with no editor
> specifier and `:213` holds the array, so the 5.9 Python channel cannot write body setups. Target
> `GN_Grandpa_v43_PhysicsAsset` does not exist. ~~Plan B-C++ pending research.~~ → **SUPERSEDED: the C++ library landed in the w17 block above; the real-asset rebuild is still owed.**
> (b) **Level materials `--real`**: dry preflight `INGEST_LEVEL_MATERIALS VERDICT: FAIL  mode=DRY
> exit=1 failures=13 unfilled=0 engine_slots=0 -- dry run: 13 preflight failure(s)` — **47
> `SM_*.obj` on disk vs 34 in the tables**, 13
> `SM_Tower_*` meshes missing from the ASSIGN tables
> (`_staging/roadmap/materials/logs/dry_preflight_20261208-055534Z.log:155`, `:156-168`, `:681`,
> `:693`, `:697`, `:699`). All 13 `.uasset` exist on disk; `run_real.ps1` was **not run**. → **SUPERSEDED: the w17 materials lane added the 13 rows and the real ingest ran PASS 47/47 (w17 block above).**
> (c) **Unitsfix reimport NOT owed**: the live v43 chain already measures clean — `bone_count=25`,
> every bone `local_scale [1.0,1.0,1.0]`, mesh **181.8651 cm** (`_staging/unitsfix_probe_before.json`),
> `refbone scale gate: … bones_not_one=0 of 25` and `threat mesh scale 1.0777` in the RHI run
> (`:4755`, `:4832`). What removed the 100× between 2026-10-16 and 2026-11-07 stays `UNVERIFIED`.
>
> **Release stays a WAYPOINT.** A build lane is recooking in this wave; no partial build log is a
> release fact. `_ship\Roadmap` (w8b) remains the last complete archive and predates the w12 render
> fix and every later write lane.
>
> **Still owed:** a human listen (the `voice_play=15 music_bed=2 subtitle=18` fields are log
> claims, not ears); settings-bottom and loading-screen renders; packaged settings/calibration
> coverage.

> ## TRUTH PASS OF 2026-12-07 (HEAD `b0cb55e`) — ⛔ **SUPERSEDED BY THE 2026-12-08 SESSION RECEIPT ABOVE; kept in full as history.** Its suite of record **270/269/1** is superseded by **302/301/1 `-nullrhi`** and **309/308/1 RHI**
>
> **Horizon.** The project is on **UE 5.9** (`ce1fa9e`; `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`). The `5.8.3` title and every receipt below it are **history** — correct for their dates, hypotheses on 5.9 until re-run.
> **Suite of record:** **270 found / 269 Success / 1 Fail, `-nullrhi`, MISSING 0** (`_staging\testrun_w99e1_nullrhi.log.copy:2850`). The only red is the documented by-design chase-geometry test (`:4942`, `Tests\GNChaseTests.cpp:2164`); the cloth repair `SimConstraintsAreAuthored` is **Success** (`:3864`, `:3866` `untethered=0 bad_anchor=0`). The w99w5 run (270/268/2, cloth red) is the **pre-E1** receipt, retained as history. No post-migration RHI count exists — the last is **263/262/1** on the pre-5.9 tree (`_staging\testrun_w91e_rhi.log`), and the two populations are never paired.
> **Status and plan of record: `docs\ROADMAP.md`.** `§0.13.9` — cited nine times across four docs and **absent from this file** at HEAD — is **restored below**.
>
> ## RECEIPT OF 2026-10-04 (21:34, EVENING — post-`ee3cd5c`) — **SUPERSEDED 2026-12-07 — history; the block above wins. Kept in full per §0.4 trap 16**
>
> **Nature of this pass.** Documentation lane `W4-L2`, **strictly read-only**: no compiler ran, no
> editor was launched, no UBT invocation was made, no test was run, `Config\` was not modified, and
> **no `.uasset`/`.umap` was written**. I own exactly one file — this one. Every number below was
> counted by a command run while writing this block with `[System.IO.File]::ReadAllLines` — **lines**,
> never `.Matches.Count`, never `Measure-Object -Line`. `rg` is not installed on this box. Where a
> figure is inherited rather than measured it says **`UNVERIFIED (inherited)`** in the row, because
> §0.4 trap 2 makes an inherited line number a claim with a file attached.
>
> ### 0. THE GAP, AND WHY THE PREVIOUS BLOCK IS ALSO STALE
>
> | | |
> |---|---|
> | `git log -1 --format=%H%n%ci -- BUILD_REPORT.md` | **`8c00cdf82bab8906992f271c5141ded94025f8e6`**, **`2026-10-02 20:27:13 +0500`** |
> | `git rev-list --count 8c00cdf..HEAD` | **73** |
> | `HEAD` at the time of writing | **`ee3cd5c`**, `2026-10-04 21:31:46 +0500` — *"A checkout already ate BUILD_REPORT.md, so 201 receipts land before the next one"* |
> | `HEAD` total commits in repo | **188** |
>
> So this file's own last commit is **73 commits stale**, and the block immediately below (the
> 14:23→15:23 pass) measured **64** of them and described only **10**. **This block re-measures; the
> two below are history and are kept in full.**
>
> ⛔ **And the previous block's own figures have already moved — again, in the same direction.**
> Four LTO census figures, the Shipping and Editor binary sizes, the level sizes, the test counts and
> every `DefaultEngine.ini` line number moved inside the six hours since it was written. That is not
> a criticism of it; it is the reason this file exists. Each superseded figure is marked in place
> below rather than erased, per §0.4 trap 16.
>
> ### ⭐ THE TEST BASELINE — re-derived, both populations, and the FOUR reds are now NAMED
>
> Re-derived from the logs on disk, **not inherited**. Each log was copied with a bounded retry
> before reading, because the engine holds `-abslog` open until it is fully dead and reading it
> straight after `Kill()` throws *"being used by another process"* — **and a swallowed throw makes
> every count 0 from a null array, which looks exactly like a clean run.** Counts come from **each
> population's own** `Test Completed` lines. **Never pair a count from one population with a delta
> from the other.**
>
> | Measure | `-nullrhi` | RHI up |
> |---|---|---|
> | Receipt | **`_staging\testrun_affilcrouch_nullrhi.log`** | **`_staging\testrun_clothrender2_rhi.log`** |
> | Bytes / lines | **862 391** / **5 937** | **964 413** / **6 554** |
> | `:1` opens | `Log file open, 10/04/26 20:37:08` | `Log file open, 10/04/26 20:38:53` |
> | Invocation, as the engine received it | **`:569`** — `-unattended -nopause -nosplash -log -NoLiveCoding -nullrhi -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -abslog=…` | **`:590`** — same, **without** `-nullrhi` |
> | `Found N automation tests` | **207** at **`:2672`** | **213** at **`:3186`** |
> | `Test Completed.` lines | **207** | **213** |
> | `Result={Success}` | **203** | **209** |
> | `Result={Fail}` | **4** | **4** |
> | Completed without a verdict | **0** | **0** |
> | `**** TEST COMPLETE ****` marker | **1**, at **`:5935`** | **1**, at **`:6552`** |
> | Exit code | **`-1`** | **`-1`** |
> | Why non-zero | **`:5933`** `Setting GIsCriticalError due to test failures (will cause non-zero exit code).` | **`:6550`** — same string |
>
> `:2672` verbatim: `Found 207 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
> `:3186` verbatim: `Found 213 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
> **A non-zero automation exit here is UE working correctly, not an abort.**
>
> #### 🚨 A FAILED RUN THAT LOOKS LIKE A PASSING ONE — same minute, one directory away
>
> ⛔ **`_staging\testrun_clothrender_rhi.log` (20:37:04) is NOT a receipt. It was killed mid-run.**
> Measured: it announces `Found 213 automation tests`, completes **117**, and its **last line is
> `:5003` `Received RunTests EV100Reference from B607E5F154FDD…`** — a test that never reported a
> verdict. It carries **zero** `**** TEST COMPLETE ****` markers where both complete logs carry
> exactly one. A file whose name ends `_rhi.log`, sits in the same directory as two valid receipts,
> and starts with the right `Found 213` line will be quoted by the next pass as the RHI baseline.
> **It has the right prefix and no terminator; a receipt needs the terminator.**
> The complete RHI receipt from the same minute is **`testrun_clothrender2_rhi.log`**, and that is
> the one cited above. **Neither file is this lane's to delete** — recorded, not cleaned.
>
> #### The FOUR failures — the identical set in BOTH populations, so they are product, not harness
>
> | # | Test path | `-nullrhi` line | RHI line |
> |---:|---|---:|---:|
> | 1 | `GrandpaNight.Cloth.AssetHasSimulationData` | `:3441` | `:3959` |
> | 2 | **`GrandpaNight.Cloth.RenderMeshIsPopulatedAndSkinned`** | `:3479` | `:3997` |
> | 3 | **`GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones`** | `:3498` | `:4016` |
> | 4 | **`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`** | `:4144` | `:4672` |
>
> **Rows 1-3 are one cause: `CA_GN_Cloak` is still a stub.** `Content\GN_Character\CA_GN_Cloak.uasset`
> is **5 279 B** (mtime `04.10.2026 12:59:00`) — `UNVERIFIED (inherited)` from the block below, which
> measured it with `Get-Item`; the file was not re-measured this pass. **Rows 2 and 3 are NEW since
> the 14:23 block**, which listed six cloth reds; the sixth, `SuspensionFlagRoundTrips`, is now
> **green** at `:4037` — that is `35c3bda`, *"SuspensionFlagRoundTrips asserted the opposite of its
> own precondition"*, and it is a **test** fix, not a product fix.
> **Row 4 is not cloth.** It landed with `9593010` and is diagnosed in neither the block below nor
> here. ⛔ **A documentation lane does not decide whether a test or a product is wrong**, and
> `AGENTS.md` §3 trap 8 is the standing warning that four of this project's tests asserted the
> opposite of their own stated design. **Left OPEN, named, not guessed.**
>
> #### The 6-test delta is measured WITHIN this pair — they are ABSENT under `-nullrhi`, not skipped
>
> `213 − 207 = 6`, and a **set difference on `Path={…}`**, not a subtraction, puts all six in the
> RHI log and in **neither** `-nullrhi` path set. The reverse difference is **empty**, so the
> asymmetry is exact in both directions:
>
> | Absent under `-nullrhi` | Its line in `testrun_clothrender2_rhi.log` |
> |---|---:|
> | `NightWithGrandpa.Calibration.Widget.RendersThePatch` | `:4344` |
> | `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` | `:6141` |
> | `NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState` | `:6221` |
> | `NightWithGrandpa.Menu.Widget.PausePageRenders` | `:6273` |
> | `NightWithGrandpa.Menu.Widget.RendersPixels` | `:6293` |
> | `NightWithGrandpa.Menu.Widget.SettingsRenders` | `:6434` |
>
> **A test that is never listed cannot appear in any count.** That is why a `-nullrhi` figure and an
> RHI figure are two populations and not one suite with a tolerance.
>
> #### The supersession chain for the suite — every figure this project has ever printed
>
> | Receipt | `-nullrhi` | RHI | Retired by |
> |---|---:|---:|---|
> | `testrun_full_100.log` | 100/100 | — | `RunTests` was a **prefix filter**; it could not select the `GrandpaNight.*` root (`AGENTS.md` §3 trap 5) |
> | `testrun_wave_full.log` | 161/156/**5** | — | 10-01 |
> | `testrun_peek_nullrhi.log` / `_rhi.log` | **178/178** | **184/184** | 10-03 — `a3f2e7b` added 6 cloth tests |
> | `testrun_yawcorrect_nullrhi.log` | 184/179/**5** | — | 10-04 (14:23 block) |
> | `testrun_unbreak_nullrhi.log` / `_rhi.log` | **206/197/9** | **212/203/9** | **this block** |
> | **`testrun_affilcrouch_nullrhi.log` / `testrun_clothrender2_rhi.log`** | **207/203/4** | **213/209/4** | **current** |
>
> ### 🛑 `RunTests` QUOTING — the standing rule, and it is still load-bearing tonight
>
> The engine received, byte for byte, at `testrun_affilcrouch_nullrhi.log:569`:
>
> ```
> -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
> ```
>
> Both halves are load-bearing and both have cost this project a session:
>
> | Break | What the engine actually received | Symptom |
> |---|---|---|
> | **Unquoted** — PowerShell splits the value on spaces | `GrandpaNight+N` | Matches **no** test. `Found` prints nothing, the run **hangs for 60 minutes**, and a timeout kills it. **No error, no warning, no count** — it looks exactly like a slow machine |
> | **Prefix only** — `Automation RunTests NightWithGrandpa` | `NightWithGrandpa` | Selects **neither** the 16 `GrandpaNight.*` tests nor the render tests' siblings. The suite reports **green**, and the green is a statement about the tests that were *found* |
> | ⛔ **`-ExecCmds` splits on COMMAS, not semicolons** | `Automation` + `RunTests GrandpaNight+NightWithGrandpa` + `Quit` are **three separate commands** separated by **commas**; a semicolon-separated value can therefore silently arm **nothing** and return success | A run that reports 0 work done and exits 0 |
>
> **Use `_staging\run_suite.ps1 -Tag <name>` and never hand-roll the invocation.** Measured: the
> script is **151 lines** and carries all three guards — it builds `$exec` as one argv element with
> its own quotes, prints `filter: Automation RunTests GrandpaNight+NightWithGrandpa` **as the engine
> will receive it** so the next truncation is visible in one glance, counts `render tests`
> separately with the note *"0 under -nullrhi means ABSENT, not skipped"*, copies the log with a
> bounded retry before reading it, and **fails loudly on a found count of 0** instead of waiting.
>
> ### 🛑 KILL → BUILD → RELAUNCH. The Live Coding mutex, re-confirmed as permanent
>
> §0.4 trap 1 already carries this and **nothing here replaces it**. Re-read this pass so the
> pointers are current rather than inherited: `_staging\rebuild_and_launch.ps1` is **51 lines** —
> `Get-Process UnrealEditor … | Stop-Process -Force`, `Start-Sleep -Seconds 6`, then the build, then
> `Saved\Autosaves\PackageRestoreData.json` is re-armed, then `Start-Process` on
> `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`, then it polls
> `http://127.0.0.1:8000/mcp` for a real **HTTP 200**.
>
> **Why it is permanent and not folklore:** a live `UnrealEditor.exe` holds the Live Coding mutex, and
> any UBT run after it fails **in under a second** with `Unable to build while Live Coding is active`,
> `Failed (OtherCompilationError)`, and **zero compile errors**. Nothing is wrong with the code, and
> the build log names no file. **Run the script. Do not hand-roll a UBT invocation after it.**
>
> ### ⛔ `full LTO` — REFUTED, and re-measured. FOUR MORE census figures moved since 15:23
>
> The verdict is unchanged and remains the honest one: **the project module is whole-program
> optimised, and LTO does not span the engine.** `/O2` is **0** in every `.rsp` on the box. But the
> supporting census has moved twice in six hours, and a receipt that keeps citing a stale census is
> the failure this file exists to prevent.
>
> | Instrument | Measured 21:34 | 15:23 block | 14:23 block |
> |---|---:|---:|---:|
> | `.rsp` under `Intermediate\` | **114** | 113 | 101 |
> | files containing `/GL` | **26** | 26 | 25 |
> | files containing `/Ox` / `/Ot` | **25** / **25** | 25 / 25 | 25 / 25 |
> | files containing `/LTCG` | **3** | 3 | 3 |
> | **`/O2`** | **0** | 0 | 0 |
> | Shipping link `.rsp` lines | **1 381** (mtime **04.10.2026 16:03:48**) | 1 378 | 1 377 |
> | `/LTCG` in the Shipping link | **`:15`** | `:15` | 1 line |
> | **`.obj` entering the Shipping link** | **1 165** | 1 162 | 1 161 |
> | `.lib` entering the Shipping link | **123** | 123 | 123 |
> | **engine modules among those 123** | **ZERO** | ZERO | ZERO |
> | **project objects among the 1 165** | **15** | 12 | 11 |
> | `.obj` entering the **Editor** link | **13** (rsp 117 lines, mtime **04.10.2026 20:29:50**) | 11 | 6 |
> | **`.lib` entering the Editor link** | **56** | — | — |
> | **`UnrealEditor-*.lib` in the Editor link** | **31** | — | — |
> | `/LTCG` in the Editor link | **`:14`** | `:14` | `:14` |
>
> ⛔ **The "22 prebuilt engine import libraries" figure was on the WRONG LINK, and on the right link
> the number is now 31.** The measurement that settles it: an exact-name test for `UnrealEditor-` and
> `UnrealEngine-` across the whole Shipping `.rsp` returns **0 hits**, while the **Editor** link's
> `.rsp` carries **31** `UnrealEditor-*.lib`. A fuzzy path match for `Engine|Runtime` inside the
> Shipping `.rsp` does return lines, and **every one is a third-party SDK or a Windows SDK**
> (`oo2core_win64.lib`, `OpenEXRCore-3_4.lib`, `uejpeg_w64.lib`, `draco.lib`,
> `opencv_world455.lib`, `uiautomationcore.lib`, `shcore.lib`, …) whose *directory* contains the
> word. **None is an engine module, and the distinction is the whole claim.** Engine code reaches
> Shipping as those **1 165** `.obj`, which is why LTO cannot span it — that is the **measured**
> reason, and it is not a guess.
>
> The **15** project objects are: **8** `Module.GrandpaNight.N.cpp.obj` unity blobs (`.1` through
> `.8`), plus **4** individually-compiled project files — `GNClothCollectionAuthor.cpp.obj`,
> `GNMenuWidget.cpp.obj`, `GNClothAssetTests.cpp.obj`, `GNMenuWidgetTests.cpp.obj` — plus **3**
> SharedPCH (`SharedPCH.Core.Project…`, `SharedPCH.CoreUObject.Project…`,
> `SharedPCH.Engine.Project…`). The growth 12 → 15 is exactly `a3f2e7b` (the cloth author and its
> test) landing in the Shipping link.
>
> ⛔ **`UNVERIFIED`, AND IT IS THE SAME HOLE AS THE LAST TWO PASSES: the per-object LTCG split.**
> Whether an object is LTCG is a property of its own compile step and is **not recorded in the link
> `.rsp`** — the file carries `/LTCG` once, at `:15`, as the link flag, and no per-object marker. So
> the **"35 LTCG / 1 126 not"** figures are **inherited**, sourced to
> `docs\topic\build-and-toolchain.md:79-81`, and are **marked rather than restated as measured.**
> ⚠ **And the arithmetic has now drifted twice:** that split sums to **1 161**, which was the object
> count as of the 14:23 block. Today's is **1 165**. **Do not repair that by arithmetic — re-derive
> it from the compile logs or leave it marked.** **What is proven is the thirteen numbers in the
> table above and nothing more.**
>
> ### 🔨 BUILD RECEIPTS — the newest Shipping link on disk, and the binaries as they stand
>
> | | Value | Where |
> |---|---|---|
> | **Newest Shipping link** | **`Result: Succeeded`**, `Total execution time: 41.77 seconds` | **`_staging\build_shipping_engfix.log:36`**, `:37` (log `:28` `[8/9] Link [x64] GrandpaNight-Win64-Shipping.exe`) |
> | Prior Shipping link | `Result: Succeeded`, 42.13 s | `unbreak_shipping_build2.log:34`, `:35` |
> | **`.exe` on disk NOW** | **180 784 640 B**, mtime **04.10.2026 21:10:17** | `Get-Item` |
> | **`UnrealEditor-GrandpaNight.dll` NOW** | **3 982 336 B**, mtime **04.10.2026 20:35:28** | `Get-Item` |
> | Prior `.exe` / DLL figures | 180 765 184 B @ 14:30:28 · 3 944 960 B @ 15:23:08 | the 14:23 block — **both now stale on their face** |
> | `Content\*.uasset` | **643** | `Get-ChildItem -Recurse -Filter *.uasset` |
>
> ⛔ **The `.exe` at 21:10:17 post-dates every Shipping build log on disk** (newest `:36` verdict at
> 16:04:28). So the newest *binary* has **no matching build receipt**, and the newest *receipt* has
> no matching binary. **Neither can be quoted as "the" Shipping state.** Both are given above as two
> separate facts, which is the only honest pairing available. This is the `known-false-claims.md`
> §2.4 hazard — *pairing a byte count with the wrong build log* — and it is why the two rows are not
> merged. ⛔ **`Result: Succeeded` is still the only verdict any artefact carries; no numeric exit
> code exists in any build log** (`rebuild_and_launch.ps1` filters it away by design), so
> §0.1.10 item 2 **STANDS and is not closed by this pass**.
>
> ### 🔒 `BP_Threat` PROTECTED STATE — INTACT, re-hashed, and never written
>
> | Property | Measured 21:34 |
> |---|---|
> | SHA256 | **`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`** |
> | Bytes | **77 735** |
> | mtime | **30.09.2026 11:39:56** |
> | `git status --short -- Content/GN_Character/BP_Threat.uasset` | **empty** (clean vs HEAD) |
>
> `Get-FileHash -Algorithm SHA256`. The mtime is five days older than every commit in this block, so
> the asset was not opened, re-imported or re-saved by any of the 73. **The painted Chaos Cloth
> weights are the reason this file is quarantined** — a `GN_Grandpa` re-import would invalidate
> them (`Research\aaa_detail_execution_plan.md:323-325`, cited there; `UNVERIFIED (inherited)` here).
>
> ### ⛔ `Config\DefaultEngine.ini` — 898 lines, and **the pointers moved a second time**
>
> `known-false-claims.md` §51 killed every `AGENTS.md` §2.4 pointer on 10-04. Re-read tonight with
> `[System.IO.File]::ReadAllLines`. `git status --porcelain -- Config/` is **empty** and the last
> commit to touch the file is **`2249ad2`** (2026-10-03 03:20:33), so the 898 lines are committed
> and these are not a dirty-tree artefact.
>
> | What | `AGENTS.md` §2.4 says | 15:23 block | **Actual, 21:34** |
> |---|---:|---:|---:|
> | `[/Script/NavigationSystem.NavigationSystemV1]` header | `:816` | `:850` | **`:850`** ✅ |
> | `bForceRebuildOnLoad=True` | `:814` | `:848` | **`:848`** ✅ |
> | `!SupportedAgents=ClearArray` | `:861` | `:895` | **`:895`** ✅ |
> | agent values (`AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000`) | `:862` | `:896` | **`:896`** ✅ |
> | `[/Script/NavigationSystem.RecastNavMesh]` header | `:766` | `:800` | **`:800`** |
> | ⛔ its `AgentRadius` / `AgentHeight` — the **wrong** pair | `:767-768` | `:801-802` | **`:801-802`** |
> | `GameDefaultMap` | — | — | **`:2`** |
> | `EditorStartupMap` | `:3` | `:3` | **`:3`** ✅ |
> | `bTickWhilePaused=False` false lead | `:857` | `:857` | **`:857`** ✅ still a **navigation** field |
>
> **The values are unchanged — 44 / 192 / step 45 — and the authoring is NOT to be redone.** Only the
> pointers move, and they have now moved twice.
>
> 🚨 **A NEW STALE POINTER, FOUND INSIDE THE RETRACTION REGISTER ITSELF.**
> `known-false-claims.md` §51's closing sentence still reads *"`Config\DefaultEngine.ini:814`'s
> `bForceRebuildOnLoad=True` still forces the re-bake."* **`:814` is a comment** — measured, it reads
> `; Tower's non-zero bounds came from some OTHER trigger mid-session, not from the`. The value is
> at **`:848`**. **This is the tenth instance of §0.4 trap 16, and it is the first one living inside
> the document that exists to record the previous nine.** `known-false-claims.md` is not this lane's
> file: **reported, not edited.**
>
> 🚨 **`bCanJump=False` is INERT, and the line that actually stops him has MOVED.**
> `DefaultEngine.ini:896` carries `bCanJump=False` and it does nothing. `GNThreat.cpp` is **2 206
> lines** tonight and the operative statement is **`:924`
> `GetCharacterMovement()->JumpZVelocity = 0.0f;`**, beside `:922` `MaxWalkSpeed = WanderSpeed;` and
> `:923` `bCanWalkOffLedges = false;`. ⛔ **`known-false-claims.md` §53 cites `:694`** and the 14:23
> block cites **`:878`** — **both are wrong, and §53 is the register's own citation.** Re-derived
> this pass, not inherited.
>
> ### 🔊 `MaxChannels=8` WAS **NOT** INERT — and it is now **32**, at line numbers that moved
>
> ⛔ **The correction is right; the two numbers in the brief that framed it are stale, and this file
> will not transcribe them.** `2249ad2` fixed **both** caps, so `MaxChannels` is **not 8** and
> `AudioMaxChannels` is **not 8** — both are **32**. Measured:
>
> | Line | Verbatim |
> |---|---|
> | **`:26`** | `AudioMaxChannels=32` |
> | **`:654`** | `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` |
> | **`:618-619`** | `; MaxChannels here is a SIMULTANEOUS-VOICE cap, NOT a speaker count. 32, and the` / `; previous 8 was a speaker count pasted into a voice field.` |
> | **`:621-627`** | `; THE TWO 8s ARE UNRELATED, AND SAYING THEY "AGREE" WAS THE BUG.` … `; comment that used to sit here ("8 is the real ceiling and is also what` … `; SPEAKER_Count gives us, so the two now agree instead of lying") was reasoning` / `; from a coincidence. The 7.1 output width is untouched and still 8.` |
> | **`:629-646`** | why 8 was a **silent** defect, not an error: it **overrides** the platform cap (`WindowsTargetSettings.h:97`), it is re-applied live on every quality change (`GameUserSettings.cpp:552-553`) and right after init (`AudioDeviceManager.cpp:1634-1638`), **nothing warns** — and past the cap `AudioDevice.cpp:4286-4287` drops the **OLDEST** voices (`FirstActiveIndex = WaveInstances.Num() - GetMaxChannels()`) |
> | **`:640-646`** | `GNAudioDirector` plans **20** concurrent sources (3 beds × 2 for the crossfade + 1 music bus × 2 + a 12-slot one-shot ring). **At 20 planned against an effective 8 that was the normal case, not an edge case** |
> | **`:648-653`** | `32` makes effective `= min(32, 32) = 32`, the value `GNAudioDirector.h:62-69` always assumed. `; Do NOT "fix" this by editing AudioMaxChannels at :26 instead: that value is` / `; correct and stays 32.` |
>
> ⛔ **The old comment claimed the two 8s "agree", and that claim was the bug** — they agreed
> **numerically** and meant **different things**. `MaxChannels` is a **concurrent-voice limit**;
> `AudioMaxChannels` is the platform's **voice** ceiling; and the real **8** is
> `EAudioSpeakers::SPEAKER_Count` (`AudioSpeakers.h:5-16`, `LeftBack`/`RightBack`), i.e. **how many
> channels a 7.1 OUTPUT carries**. ⚠ **7.1.4 remains IMPOSSIBLE, not merely unconfigured** — the
> header comment at `:611-615` says so and is unchanged. **The 44 real 12-channel WAVs are
> ARCHIVE-ONLY.**
>
> ### 🧭 NAVMESH — park healthy, Home 418/441, and **Tower "UNVERIFIED" is itself RETRACTED**
>
> | Level | Measured | Where |
> |---|---|---|
> | **`L_ParkNight`** | **441/441 on-mesh (100 %)**, **840 tried / 840 linked** adjacency, **`ISLANDS=1 sizes=[441]`**, threat's island holds all 441 samples, in **both** the EDITOR and the PIE world, `pathfinding_context` = `BP_Threat_C_0` **and** `None` | **`_staging\nav_island_report.txt`** — `CharMoveComp.nav_agent_props agent_radius=44.0; agent_height=192.0` |
> | **`L_HomeDawn`** | **418/441 on-mesh**, `z=[0.0..260.0]`, **with a 441/441 park control in the same run** | `_staging\homecol_final4.json` — `HOME 21x21@400 tested=441 on_mesh=418` |
> | **`L_TowerNight`** | ⛔ **bakes.** `RebuildAll building NavData: … agent radius 44.0.` at `:2907` and again at `:3218`; `RebuildAll load time: 0.07s`/`0.10s`; `ProcessTileTasksAndGetUpdatedTiles build time: 7.67s` | `known-false-claims.md` §52 citing `_staging\pie_L_TowerNight.log` — `UNVERIFIED (inherited)`, I did not re-read the PIE log |
>
> 🚨 **CORRECTION TO THE BRIEF I WAS HANDED, AND IT IS THE THIRD TIME THIS PROJECT HAS REPEATED
> ITS OWN NAVMESH RETRACTION.** The brief says *"Tower is `UNVERIFIED` in both directions."* ⛔ **That
> claim was itself retracted on 10-04** — `known-false-claims.md` §52, and the receipt is quoted
> above. The old "disagreement" compared the **navmesh's** bounds (`z 280..2210`) to the **level's
> floor** (`z 0`): **two different objects' extents.** A Recast navmesh is generated *above* the
> walkable surface. **And the control is what makes it a measurement:** the bake reports
> `agent radius 44.0`, which is this project's own authored value — **a bake of this project's
> navmesh, not a leftover.**
> ⚠ **Scope, so this does not over-claim:** this closes *"the tower does not bake"*. It does **not**
> measure the tower's on-mesh coverage fraction, its island count, or whether its floor plan is
> complete. **Those remain `UNVERIFIED`, and this block does not repair them.**
>
> ⛔ **AND `ISLANDS=418` FOR HOME IS AN ARTEFACT, not a measurement — visible inside the file that
> prints it.** `homecol_final4.json` records the **park** in the same run as
> `adjacency=0/840 ISLANDS=441 sizes=[1, 1, 1, 1, 1, 1]` — **441 islands of one sample each**, which
> is what a **broken pathfinder** produces, not what a navmesh produces. The same run licenses the
> instrument only for the **on-mesh** count, which is why the **418/441 is sound and the island
> count is not.** `find_path_to_location_synchronously` links **0/840** in a park whose adjacency is
> independently **840/840** (`nav_island_report.txt`). **Any island count derived from it is
> arithmetic on a null.** Home's true island count is `UNVERIFIED` and this block says so.
>
> ### 🔬 `EditorStartupMap` — the trap that cost a week, re-confirmed at the same line
>
> `Config\DefaultEngine.ini:2` and **`:3`** both name `L_ParkNight`:
> `GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` and
> `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`.
> Under `-ExecutePythonScript` the editor therefore **boots the park regardless of what the script
> believes.** Five rounds of "floor" work were aimed at the wrong map
> (`known-false-claims.md` §45).
>
> **Rule, unchanged: any script that measures a level must `load_level` explicitly and then assert
> the map name THREE independent ways** — `get_current_level()`, the engine's own
> `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>` copy line, and a literal `World->GetMapName()` print.
> **And load ONCE** — swapping worlds back and forth inside a slate post-tick callback logged
> `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"`
> (`_staging\homecol_pie.py:9-14`, `UNVERIFIED (inherited)`).
>
> ### 📏 `query_extent` — one default, 1 681 false readings, three lanes
>
> `project_point_to_navigation`'s `query_extent` **defaults to `(0,0,0)`, and a zero extent matches
> nothing.** Every "no floor" probe in this project passed the default, so the function returned
> `None` **1 681** times and three separate lanes read that as *"Home's meshes carry no collision
> data."* The instrument's own docstring spells the default out at
> `_staging\homecol_final2.json:5` (`known-false-claims.md` §60, which **CONFIRMS** rather than adds
> this one).
>
> **Generalised rule, and it is the highest-yield sentence in this section:** *a default that is a
> zero, an empty string, or `None` is a value you must pass explicitly, every time — because
> "matches nothing" and "nothing is there" are the same sentence.*
>
> ### 🧨 FIVE INSTRUMENTS ON THIS BOX THAT ARE NOT EVIDENCE OF ANYTHING
>
> Each was measured on this project and each **fails toward manufacturing work.** ⛔ **A null from
> one of these is a statement about the instrument, never about the world.**
>
> | Instrument | What it does here | Why the output is not evidence |
> |---|---|---|
> | **`line_trace_single`** | returns **`null` at 0 of 5** points in the **park**, whose navmesh measures **441/441** and whose floor is at `z=20` | It is broken. **`impact_normal.z` is unverifiable**, so §2.2's scale acceptance step cannot be run at all. `homecol_final4.json` shows it as `ray={"hit": false}` on **every** Home mesh, including ones that demonstrably carry collision |
> | **`find_path_to_location_synchronously`** | links **0/840** grid-adjacent pairs in the park, where adjacency is independently **840/840** | Every island count derived from it is an artefact — that is what `ISLANDS=418` was |
> | **`get_simple_collision_count` / `get_convex_collision_count`** | they **contradict each other**, and the **negative control came back non-empty**: a mesh built deliberately collision-free reports `convex=1` | **Neither is evidence.** Use Recast's own bake: if it generated a navmesh, the geometry has collision |
> | **`get_can_ever_affect_navigation`** | **does not exist in 5.8 Python.** All 19 Home meshes return `'StaticMeshComponent' object has no attribute 'get_can_ever_affect_navigation'` | A missing API reported as a missing capability |
> | **`find_actors(name=…)`** | filters on **LABEL, not actor name.** It reported *"PlayerStart count 0"* for `L_TowerNight`, a level with two | **The most dangerous one on the list, because it fails toward manufacturing work** — its output is a `.umap` edit, not a null. Any actor count that will justify a level edit must come from a **full census** with the actor's own name enumerated, and the two compared on purpose |
>
> Plus two that are contract-shaped and not instruments: **`set_actor_transform` treats OMITTED
> fields as IDENTITY** (a scale-only call silently zeroed **27** factory actors — always send the
> complete transform), and **`unreal.StaticMesh` has no `bounds` via `get_editor_property`** while
> `get_bounds()` returns one `BoxSphereBounds`, not a 2-tuple — **and a bare `except: return None`
> around it turns a crash into a silent "bounds unreadable" 80 lines later. Never swallow an
> exception silently.**
>
> ### 👁 THE RENDER GATE — RUN TONIGHT, FIRST-HAND, FOUR SCREENS
>
> **It is the highest-yield check in this project and it had no written procedure anywhere until
> 2026-09-30** (`known-false-claims.md` §38 recorded that absence).
>
> **Why it exists.** The suite is a set of assertions about **fields**: a row exists, a tree is
> built, a label comes from the right enum, a button greys until active. **All of them were green
> while the settings page shipped as one row with no way back out.** Those are different claims, and
> conflating them is how the soft-lock shipped.
>
> **The procedure.** 1. Build the widget in C++ — a real tree, not a stub. 2. Capture to PNG:
> `Research\evidence\` for anything that should survive, `Saved\shots\` for scratch. ⚠ **`Saved\` is
> gitignored — a render nobody committed is a render that did not happen.** 3. **Open it with the
> `read` tool and LOOK.** Native vision is the gate; `ask-eyes.ps1` / Qwen3-VL is a fallback.
> 4. Judge on **three** questions, because the first two pass on a broken screen:
> *does it render at all?* · *can the player **LEAVE** it?* · *can the player **READ** it?*
> 5. Record the verdict with the image path, and **commit the image alongside the claim.**
>
> **Rule: *a passing assertion is a claim about a field; a render is the only claim about the
> screen. A feature is not done until both exist.***
>
> #### The four screens captured 04.10.2026 20:39 and judged with the `read` tool this pass
>
> | Screen | Renders? | Can the player LEAVE it? | Can the player READ it? | Verdict |
> |---|---|---|---|---|
> | **`Saved\shots\gn_menu_main.png`** (28 672 B, 20:39:26) | ✅ three rows — `Play` / `Open Settings` / `Quit`, accent hairline under the title | ✅ `Quit` | ✅ high contrast | 🚩 **rows are ENGLISH-ONLY** while `EveryStringHasARussianTranslation` is **green** at `:6195`. The RU subtitle `Ночь с Дедом` *is* present. No selection highlight is visible on `Play` although `SelectionStartsOnAPrimaryRow` is green |
> | **`Saved\shots\gn_settings.png`** (49 897 B, 20:39:26) | ✅ **10 rows**, all labelled with values | 🚩 **NO `Back` ROW IS ON SCREEN.** `Reflections` is clipped by the bottom edge. **`SettingsLastRowIsBackAndSaysSo` and `SettingsBackRowNavigatesInsteadOfCycling` are both GREEN** (`:6403`, `:6395`) — so the row **exists in the model and is below the fold.** No scrollbar visible | ✅ contrast is good | 🚩 **THE SOFT-LOCK IS FIXED IN THE TREE AND STILL OPEN ON SCREEN.** This is trap 17, caught by looking |
> | **`Saved\shots\gn_calib_screen.png`** (51 387 B, 20:39:22) | ✅ SDR patch swatch, `SDR 1/4 — Scene Level (black point)`, the HDR banner, `Measure` / `Next` / `Apply` / `Cancel` | ✅ `Cancel` and `Measure` | ✅ **and the left-edge clipping is GONE** — text starts at x≈57 with margin, where the 30.09 capture started at x≈0 | ✅ **RESOLVED.** Also ✅ **NO TICK LABELS**, which **confirms** the misattribution retraction: the `0% 20% … 100%` strip is the **LOADING** screen's. The string *"HDR is switched off in this build's configuration…"* is now **in a render** — a string no player had ever seen |
> | **`Saved\shots\gn_loading_screen.png`** (33 548 B, 20:39:25) | ✅ `Night with Grandpa · 1979` / **`Black Pond`** / `No load in flight - progress unavailable` / progress rule | n/a — it is not a navigable page | ✅ title is high contrast. ⚠ the right-hand **light pool** renders as a flat dark-grey rectangle with no visible content, and there is a **thin light artefact clipped at the left viewport edge** (x≈0, y≈0-70) — the same species as the calibration screen's old clipping | 🚧 the tick strip is **absent at this state**, so the strip's contrast is **still not visually verified** in any committed capture |
>
> #### Rulings this pass adds to the register
>
> 1. 🚩 **NEW, and it is the whole argument for this section in one image.** The settings page's
>    `Back` row is **off-screen at 1280×720** while two tests that name it are **green**. The
>    30.09→10-01 fix (`UScrollBox` + `SetScrollBarVisibility(Visible)`) is **real in the widget tree
>    and invisible in the frame** — and the 14:23 block recorded it as *"the scrollbar itself is
>    still visually unverified"*, which was the correct hedge and is now **answered: not verified,
>    and the row is not on screen.** ⚠ **`FWidgetRenderer` returns a byte-identical capture either
>    way**, so no test in this suite can settle it. **Only a human looking at the PNG can.**
> 2. ✅ **The calibration screen's only render-only defect is FIXED** (left-edge clipping gone), and
>    its tick-label non-existence is **confirmed by eye**, closing the misattribution retraction with
>    a receipt instead of an argument.
> 3. 🚩 **A green `EveryStringHasARussianTranslation` and an English-only main page coexist.** ⚠
>    **Not diagnosed here.** The RU strings may exist in the model and simply not be applied in this
>    capture's locale — **and that is exactly why it is filed as an observation and not a verdict.**
>    §3 trap 8 again: read the comment above an assertion before changing code to satisfy it.
>
> ### 🚫 STANDING RETRACTIONS — preserved as retractions, not as silence
>
> Every row was true once, is false now, and names what replaced it. **Nothing here was deleted.**
>
> | Retracted claim | Replaced by | Killed by |
> |---|---|---|
> | **"Full LTO"** (implied by the objective), and *"no build log shows LTCG running"* read as evidence **against** LTCG | ⛔ **REFUTED, not unproven.** The project module **is** whole-program optimised; **LTO does not span the engine.** `/GL` on 26 `.rsp`, `/Ox`+`/Ot` on 25, `/LTCG` on 3 and on **both** link steps, **`/O2` on 0** — and engine code arrives as **1 165** `.obj`, not as import libraries | §0.1.3; `docs/topic\build-and-toolchain.md`; trap 11 |
> | **"The Shipping link consumes 22 prebuilt engine import libraries"** | ⛔ **Wrong link, and the right link now reads 31.** Shipping: **123** `.lib`, **zero** engine modules. Editor: **56** `.lib` of which **31** are `UnrealEditor-*.lib` | §0.1.3, corrected twice on 10-04 |
> | **"100 tests, 100 pass, 0 fail"** | ⛔ **The wrong population.** `RunTests NightWithGrandpa` is a **prefix filter** and could not select the `GrandpaNight.*` root; the run was green about the tests it *found*. Now **207/203/4** and **213/209/4**, with the 6 render tests **absent** under `-nullrhi` | `AGENTS.md` §3 trap 5; table above |
> | **"178/178 and 184/184, both green"** | ⛔ **Retired by `a3f2e7b`,** which added 6 cloth tests. Not a regression — a population change | `a3f2e7b`; `testrun_yawcorrect_nullrhi.log` |
> | **"L_HomeDawn has no floor" / "its meshes carry no collision data"** | ⛔ **REFUTED.** **418/441 on-mesh at z=0.0**, with a **441/441 park control in the same run**. The old `no-floor: 1681` was `query_extent=(0,0,0)` — **a zero extent matches nothing** | `known-false-claims.md` §40, §60; `_staging\homecol_final4.json` |
> | **"Tower and Home bake no navmesh"** | ⛔ **Both refuted.** Tower: `RebuildAll building NavData … agent radius 44.0` at `:2907`/`:3218`, `ProcessTileTasksAndGetUpdatedTiles build time: 7.67s`. Home: 418/441. ⛔ **And the *tower* half of this retraction had to be retracted a second time** — see the navmesh section above | `known-false-claims.md` §40, §52 |
> | **"L_TowerNight is UNVERIFIED in both directions"** | ⛔ **THIS BLOCK'S OWN BRIEF REPEATED IT.** It was retracted on 10-04: the "disagreement" compared the **navmesh's** bounds to the **level's floor** — two different objects' extents | `known-false-claims.md` §52 |
> | **"He does not move, and it is not navigation"** | ⛔ **Refuted as a diagnosis.** It rested on a **single 90-second PIE sample** (`max distance from start = 0 cm`), which **cannot distinguish "he is stuck" from "he had not started yet" or "he was in a state that does not path"** — the report never recorded which. Later runs walk, and a full 360 s night on the park logs 122 threat move requests against on-mesh geometry | `AGENTS.md` §2.4 |
> | **`both-on-navmesh-but-no-path`** | ⛔ **A phantom string. It occurs ZERO times in all 14 logs on disk.** The real line says **`cause=ok`** | `AGENTS.md` §2.4 |
> | **"The tick strip was the calibration screen's"** | ⛔ **RETRACTED — it is the LOADING screen's.** Confirmed by eye tonight: `gn_calib_screen.png` carries **no** tick labels at all | `AGENTS.md` §4.1; the 2026-09-30 note; `Saved\shots\gn_calib_screen.png` 20:39:22 |
> | **"Nobody tells the player HDR is off"** | ✅ **RESOLVED, and this one is closed rather than refuted.** `CalibrationWidgetClass` was `UPROPERTY(Transient)` with **zero** callers, so `OpenNitsCalibration` always refused with `no-widget-class`. `PresentMainMenu` now sets it — `GrandpaNightGameMode.cpp:380` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` — and the row is on the Settings page at `GNMenuWidget.cpp:2258`. **The banner string is now visible in a committed render** | `ba7981c`; `GNMenuSystem.cpp:921-925`; `Saved\shots\gn_calib_screen.png` |
> | **"The 44 voice lines are XTTS-v2 and therefore CPML"** | ⛔ **They are VoxCPM2 under Apache-2.0**, verified by SHA256 against 7 candidate packs — **43 VoxCPM2 + 1 procedural**. There is no Coqui model and no CPML on the playback path. **The archived pack is `SUPERSEDED, does not ship`** (`Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928`) | `AUDIO_SOURCES.md:17-24`, `:114`, `:127-128`; `9c61cb8` moved the CC BY-NC-SA silero pack **out** of the staged voice folder |
> | **"MaxChannels=8 is inert"** | ⛔ **It was NOT inert, and it was a concurrent-VOICE cap, not a speaker count.** It overrode the platform cap, is re-applied on every quality change and right after init, **warns about nothing**, and dropped the **oldest** voices past the cap — against a director planning **20**. Fixed to **32** in both places | `2249ad2`; `DefaultEngine.ini:26`, `:629-654` |
> | **"A green Editor build would have caught the Shipping break"** | ⛔ **REFUTED, and it is the most expensive structural fact in this file.** `UnrealEd` **does not fail to compile** in an Editor target — `UnrealEd.Build.cs:12-15` throws only for `!Target.bCompileAgainstEditor`. **Both** breaks were invisible to every Editor build this project has ever run, and Shipping was broken for **3 days 17 hours** with nothing saying so. The fix was **deletion**, not a guard | `2637598`; the gate is `3e76cf5`; trap 13 |
>
> ### 📋 `UNVERIFIED` REGISTER — this pass
>
> Per §0.4 trap 2, a citation inherited from another document is a claim with a file attached. Each
> item is **marked, not restated.**
>
> | # | Item | Why it is open | Closing action |
> |---:|---|---|---|
> | **A** | **The per-object LTCG split (35 / 1 126).** Not in the link `.rsp`; LTCG-ness is a per-compile property. And the split sums to **1 161**, retired twice over — today is **1 165** | inherited from `docs\topic\build-and-toolchain.md:79-81` | Re-derive from the compile logs, or leave marked. ⛔ **Do not repair by arithmetic** |
> | **B** | **The newest Shipping binary has no build receipt, and the newest build receipt has no binary.** `.exe` **21:10:17** vs newest `Result: Succeeded` **16:04:28** | measured; the pairing does not exist on disk | One `fa322e3`-style repeatable Shipping build, or accept two separate facts forever |
> | **C** | **`L_TowerNight`'s on-mesh coverage fraction, island count and floor-plan completeness.** §52 closed only *"the tower does not bake"* | not measured; `pie_L_TowerNight.log` not re-read this pass | A `project_point_to_navigation` grid on the tower **with an explicit `query_extent`** |
> | **D** | **`L_HomeDawn`'s true island count.** `homecol_final4.json` reports `ISLANDS=418` **and `adjacency=0/840` on the park control in the same run** — the broken-pathfinder artefact | the file that prints it also disproves its own island count | Re-run adjacency with a working pathfinder, or cite `nav_island_report.txt`'s method |
> | **E** | **Whether `CA_GN_Cloak` regenerates after `54f1187`.** The commit states *"Runtime: NOT VERIFIED… The fix is not claimed to work"*, and nothing since has run the author to a fresh-process census | `UNVERIFIED (inherited)` from the 14:23 block | One author run + one census from a fresh process. **`CA_GN_Cloak.uasset` was not re-measured this pass** |
> | **F** | **Whether RT actually runs now that `BuildMode` is written** (`GNGameUserSettings.cpp:1503`). No RT run has been measured since | `UNVERIFIED (inherited)` | One PIE at the RT tier with a log line proving an RT pass |
> | **G** | **Whether a player pressing the new Nits Calibration row gets the screen.** The row and the wiring are proven; **the press is not** | `ba7981c` closed reachability in code, not in a play session | One PIE run that opens the Settings page and activates the row |
> | **H** | **The settings `Back` row's on-screen position and the scrollbar's visibility.** Both tests are green; the frame shows neither | `FWidgetRenderer` returns a byte-identical capture either way | A viewport capture at the shipping resolution, looked at |
> | **I** | **Whether the main page's rows are Russian in a RU session.** The RU subtitle renders; the rows are English; the translation test is green | not diagnosed here, deliberately | One capture with the locale set to RU |
> | **J** | **`Research\` file count.** `Get-ChildItem Research -Filter *.md` returns **301** at the root plus **4** under `Research\evidence\`. `ee3cd5c`'s own stat line names **51** Research paths. **Three different numbers, three different questions** — and the commit subject says "201 receipts", which matches none of them | measured; the discrepancy is unexplained | Ask the orchestrator what "201" counted, or drop the figure from the subject's authority |
> | **K** | **The 652→? changed-path count in the working tree.** `git status --porcelain` at 21:34 lists `M AUDIO_SOURCES.md`, `M BUILD_REPORT.md`, `M GDD.md`, `M Content/GN_Character/antag_eye_mask_4k.uasset`, `M Source/GrandpaNight/GNClothCollectionAuthor.cpp`, `M …\Tests\GNClothAssetTests.cpp`, `M _staging/build/render_gate_capture.py`, `M _staging/capture_subtitles.py`, `M _staging/readlog.ps1`, plus a large untracked tail | measured; the exact total was not recounted this pass | An orchestrator decision, not a documentation one. ⚠ **This very file is one `git checkout` from losing this block** |
> | **L** | **`GNMenuButtonAnimTests.cpp` is still unguarded.** **1 585 lines, zero `#if`/`#endif`, the only one of 23** test `.cpp` files; the boundary gate covers `Build.cs` and **not** the test files' own guards | re-measured this pass — still true | One `#if WITH_DEV_AUTOMATION_TESTS` guard. **Not this lane's file** |
>
> ### 📌 THE 73 COMMITS SINCE `8c00cdf`, grouped — every group names its receipt
>
> | Theme | Commits | What changed, and where the receipt is |
> |---|---|---|
> | **Shipping made unbreakable** | `3eed3ae` `b355ad6` `2637598` `3e76cf5` `a83a2f4` `9ad3174` `fa322e3` | `UnrealEd` **deleted** from `GrandpaNight.Build.cs` (tombstone at `:128`), the unguarded test file guarded, a **discriminating** module-boundary gate (`Tests\GNModuleBoundaryTests.cpp`, **588 lines**), Reflex/Nanite/RT-BuildMode declared, and a **repeatable** Shipping script. Gate green at `testrun_clothrender2_rhi.log:4201`, `:4208` |
> | **v43 shipped** | `3f08860` `ef9cb23` `8d1e477` | Mesh swap in `BeginPlay` — `GNThreat.cpp:1131` desired path, **`:1150`** `SetSkeletalMesh(V43)`, **`:1158`** the readback log — plus the PhysicsAsset that made the collision half safe, and the jumpscare framing that shows both face defects gone |
> | **Camera cuts** | `c6913dd` `0db585f` | Cuts on **all three** cutscenes, the counter that could not see them, and the frame-zero key. `NightWithGrandpa.Cutscene.CameraCutsAreBound` green at `:4398` |
> | **Cloth, honestly** | `00fa091` `c289d07` `54f1187` `7ee99d2` `20d1cfb` `a3f2e7b` | Two author defects found by running the decode, the `Build()`-empties-the-asset defect, the collision-**enablement** gate, position-based skin-weight transfer, and the author that finally **compiles**. **Rows 1-3 of today's four reds live here** |
> | **Menu / settings** | `aa2158c` `be81321` `4146b0c` `6048688` `788c3ac` `44f3487` `a1c9bd2` `a500449` `3ade5dd` `94025a0` `0a227bf` | Setting kinds, blockers, the autoplay row, Nanite and PathTracing rows, and **two switch terminators that had orphaned the new cases**. ⚠ **And the render-only `Back`-below-the-fold finding, which none of them fixed** |
> | **Audio** | `bc9edd9` `ce234ce` `0cdc1c2` `f127066` `9c61cb8` `79800e6` | Distance-shaped reverb send ramp, further send coverage, and the CC BY-NC-SA silero pack **moved out** of the staged voice folder |
> | **Gates that resolve against real levels** | `4133ed6` `609860c` `9593010` `f1f91cf` `53bd1bd` `7ee99d2` | Zone-export census, tower geometry gates, chase escape/lose gates (**today's row 4**), two nav-probe bounds fixes, and the physics-enablement gate |
> | **Eyes, face, cloth, ladder, crouch — the 10-03/10-04 art+AI wave** | `ba7981c` `ffc5f5c` `66236f2` `e1b2a49` `b15fbe9` `04ce2dd` `cc9b89c` `a8b9494` `49dede3` `9e34173` `66fcba6` `35c3bda` `993471b` `957ae99` `8172b8b` | HDR calibration reachable · `EyeEmissive` **64.0 → 8.0 → 4.0** · face yaw **+90.000° → −90.000°** as an absolute `BeginPlay` assignment · the eye breath's **Clamp** window wired · **six unfailable assertions made to read live state** · the emissive gate's impossible run found · the **verb driver** run for a whole night · `SuspensionFlagRoundTrips` corrected against its own precondition · the ladder's dead **struct member default** · **crouch off on the pawn** · the Z5→Z6 ladder onto the hatch axis |
> | **Docs, provenance, and the checkout incident** | `59c8aae` `f743853` `10bbc87` `45dfd99` `ee3cd5c` | The 10-04 truth pass **kept as retractions**, marketplace URLs for the DLSS/Streamline plugin entries, the 44 RU/EN voice lines staged **AsNonUFS**, `.gitignore` stopped from swallowing authored art source, and **201 receipts landing before the next write to this file** |
>
> ### 🔁 Corrections this block makes to the brief it was handed — recorded because the register is the point
>
> A truth pass that only corrects other documents is half a pass. **Four figures in my own brief were
> stale, and three of them are the exact species of error this file exists to catch.**
>
> | The brief said | Measured 21:34 |
> |---|---|
> | `MaxChannels=8` at `DefaultEngine.ini:620`, and `AudioMaxChannels=8` at `:26` | **Both are 32.** `2249ad2` fixed both. The pointers are **`:654`** and **`:26`**; `:620` is now a blank line inside the comment block, and the *"the two agree"* claim the brief repeated was the bug `:621-627` retracts |
> | `NavigationSystemV1` header at `:816`, entries `:861-862`, and "⛔ the `:767-768` pair is the WRONG lines" | The header/entries are **`:850` / `:895` / `:896`**. ✅ **`:767-768` is genuinely not the pair — but the pair is now `:801-802`**, under `[…RecastNavMesh]`, where it is a documented no-op |
> | **`L_TowerNight` is `UNVERIFIED` in both directions** | ⛔ **Retracted on 10-04** before this pass began (`known-false-claims.md` §52). The tower bakes. **Repeating a retired retraction is how it came back** |
> | `GNThreat.cpp` line pointers carried forward from the 15:23 block | `GNThreat.cpp` is **2 206 lines** and has moved under every one of them. `JumpZVelocity` is `:924`, not `:878` and not §53's `:694`; `InitCapsuleSize(44, 96)` is `:850`, not `AGENTS.md`'s `:582`; the v43 swap is `:1131`/`:1150`, not `:1085`/`:1104` |
>
> ### 🔁 A last note on the shape of this file
>
> **Three truth passes in twelve hours, each superseding the one above it, each finding that its
> predecessor's *values* were right and its *pointers* had moved.** That is not churn; it is the
> cost of a 73-commit day measured honestly. The alternative — one receipt, written once, trusted
> forever — is the failure this file has already documented nine times.
> **The rule that survives all of it: a stale number is worse than a missing number, because it reads
> as permission not to look.**
>
> ---
>
> ## RECEIPT OF 2026-10-04 (LATE — 14:23→15:23) — ⛔ **RETIRED BY THE BLOCK ABOVE, KEPT IN FULL**
>
> **Nature of this pass.** Documentation lane, **strictly read-only**: no compiler ran, no
> editor was launched, no UBT invocation was made, no test was run, `Config\` was not modified,
> no `.umap`/`.uasset` was opened or saved. Every number below was counted by a command run
> while writing this block, with `[System.IO.File]::ReadAllLines` — **lines**, never
> `.Matches.Count`, never `Measure-Object -Line`. `rg` is not installed on this box.
>
> ### 0. THE GAP THIS BLOCK CLOSES
>
> `git log -1 --format=%H%n%ci -- BUILD_REPORT.md` →
> **`8c00cdf82bab8906992f271c5141ded94025f8e6`**, **`2026-10-02 20:27:13 +0500`**.
> `git rev-list --count 8c00cdf..HEAD` → **64**. So the file's own last commit is 64 commits
> stale, and the block immediately below (the 10-04 receipt) describes only the first **10** of
> those 64. **Everything in this block is measured; everything below it is history and is kept.**
>
> ⛔ **Two numbers in the block below did not survive re-derivation, and both moved in the
> direction of "the census grows":** the Shipping object count is **1 162**, not 1 161, and the
> project-object subset is **12**, not 11. Both are corrected in place in §0.1.3.
>
> ### ⭐ THE CURRENT TEST BASELINE — re-derived, both populations, 9 failures named
>
> Re-derived from the logs on disk, **not inherited**. Each log was copied with a bounded retry
> before reading, because the engine holds `-abslog` open until it is fully dead and reading it
> immediately after `Kill()` throws *"being used by another process"* — **and a swallowed throw
> makes every count 0 from a null array, which looks exactly like a clean run.** Counts come
> from **each population's own** `Test Completed` lines. **Never pair a count from one population
> with a delta from the other.**
>
> | Measure | `-nullrhi` | RHI up |
> |---|---|---|
> | Receipt | **`_staging\testrun_unbreak_nullrhi.log`** | **`_staging\testrun_unbreak_rhi.log`** |
> | Bytes / lines | **860 172** / **5 933** | **964 103** / **6 555** |
> | `:1` opens | `Log file open, 10/04/26 14:30:57` | `Log file open, 10/04/26 14:32:39` |
> | `Found N automation tests` | **206** at **`:2672`** | **212** at **`:3192`** |
> | `Test Completed.` lines | **206** | **212** |
> | `Result={Success}` | **197** | **203** |
> | `Result={Fail}` | **9** | **9** |
> | Completed without a verdict | **0** | **0** |
> | Exit code | **`-1`** at **`:5931`** | **`-1`** at **`:6553`** |
>
> `:2672` verbatim: `Found 206 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
> `:3192` verbatim: `Found 212 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
> `:5929` and `:6551` verbatim, and this is *why* `-1`:
> `Setting GIsCriticalError due to test failures (will cause non-zero exit code).`
> **A non-zero automation exit here is UE working correctly, not an abort.**
>
> **The 6-test delta is measured WITHIN this pair, not across two runs.** `212 − 206 = 6`, and
> all six appear in the RHI log and in **neither** `-nullrhi` line set — they are **ABSENT under
> `-nullrhi`, not skipped**, so they cannot appear in any `-nullrhi` count:
>
> | Absent under `-nullrhi` | Its line in `testrun_unbreak_rhi.log` |
> |---|---|
> | `RendersThePatch` | `:4345` |
> | `RendersWithMeasuredContrast` | `:6143` |
> | `MainHoverRendersTheAnimatedState` | `:6229` |
> | `PausePageRenders` | `:6281` |
> | `RendersPixels` | `:6301` |
> | `SettingsRenders` | `:6435` |
>
> #### The NINE failures — identical set in BOTH populations, so they are product, not harness
>
> | # | Test path | `-nullrhi` line | RHI line |
> |---:|---|---:|---:|
> | 1 | `GrandpaNight.Cloth.AssetHasSimulationData` | `:3440` | `:3966` |
> | 2 | `GrandpaNight.Cloth.AssetIsAClothAssetNotAMaterial` | `:3452` | `:3978` |
> | 3 | `GrandpaNight.Cloth.CensusFailsLoudlyOnAMaterial` | `:3465` | `:3991` |
> | 4 | `GrandpaNight.Cloth.PinMaskRoundTrips` | `:3478` | `:4004` |
> | 5 | **`GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones`** | `:3489` | `:4015` |
> | 6 | `GrandpaNight.Cloth.SuspensionFlagRoundTrips` | `:3511` | `:4037` |
> | 7 | **`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`** | `:4139` | `:4672` |
> | 8 | **`NightWithGrandpa.Menu.Widget.EveryStringHasARussianTranslation`** | `:5647` | `:6197` |
> | 9 | **`NightWithGrandpa.Menu.Widget.RowValueColumnCannotOverdrawItsLabel`** | `:5749` | `:6356` |
>
> **Rows 1-6 are one cause: the cloth asset.** `Content\GN_Character\CA_GN_Cloak.uasset` exists
> and is **5 279 B** (mtime **04.10.2026 12:59:00**) — measured with `Get-Item`. It is a **stub**,
> and `54f1187`'s own message names the byte count as the number that first exposed the defect:
> *"CA_GN_Cloak authored correctly and then saved as 5,279 bytes of nothing."* Six cloth tests,
> five red; **`SimSheetProvenance` is the survivor** (`testrun_unbreak_rhi.log:4025`).
> **Rows 7-9 are new reds, not cloth, and they are the ones to look at.**
>
> ### ✅ SHIPPING IS GREEN NOW — and the receipt is TWO logs, not one
>
> | | Value | Where |
> |---|---|---|
> | Shipping link | `[6/7] Link [x64] GrandpaNight-Win64-Shipping.exe` | **`unbreak_shipping_build2.log:26`** |
> | Shipping verdict | **`Result: Succeeded`** | **`unbreak_shipping_build2.log:34`** |
> | Shipping time | `Total execution time: 42.13 seconds` | `unbreak_shipping_build2.log:35` |
> | **`.exe` on disk** | **180 765 184 B**, mtime **04.10.2026 14:30:28** | `Get-Item` |
> | `C4996` hits in that log | **0** | line-hit scan |
> | Editor verdict | **`Result: Succeeded`**, `Total execution time: 31.98 seconds` | **`unbreak_editor_build2.log:45`**, `:46` |
> | Editor DLL | **3 944 960 B**, mtime **04.10.2026 15:23:08** | `Get-Item` |
> | Earlier Shipping build | `Result: Succeeded`, 33 actions, `52.64 seconds` | `build_shipping_final.log:61`, `:62` |
>
> ⛔ **TWO CORRECTIONS TO THE FIGURE AS IT WAS HANDED TO THIS LANE, both measured:**
>
> 1. ⛔ **The 180 765 184 B does NOT belong to `build_shipping_final.log`.** That log is
>    **11:46:02**; the `.exe` is **14:30:28**, which is `unbreak_shipping_build2.log`'s build
>    (**14:30:30**). The 33-action `build_shipping_final.log` is a *different, earlier* link.
>    **Pairing a byte count with the wrong build log is the `known-false-claims.md` §2.4 hazard
>    wearing a lab coat** — the same rule that governs not fusing test populations.
> 2. ⛔ **"exit 0" is in NO artefact.** Neither log records a numeric exit code; both stop at
>    `Result: Succeeded`. **§0.1.10 item 2 therefore STANDS and is not closed by this pass** —
>    `rebuild_and_launch.ps1:16` still filters the code away by design.
>
> ### 🛑 TWO SHIPPING BREAKS EXISTED, BOTH ARE FIXED, AND NEITHER WAS VISIBLE TO AN EDITOR BUILD
>
> This is the single most important structural fact of the 64 commits, because **both breaks were
> invisible to every Editor build this project has ever run** — the target that builds 95 % of the
> time was blind to both.
>
> | # | The break | Why it was invisible | The fix — **deletion, not guards** |
> |---:|---|---|---|
> | 1 | **`UnrealEd` in `GrandpaNight.Build.cs`** | It does not fail to **compile**. `UnrealEd.Build.cs:12-15` is `if(!Target.bCompileAgainstEditor)` / `{` / `throw new BuildException("Unable to instantiate UnrealEd module for non-editor targets.");` / `}` — measured this pass at `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Editor\UnrealEd\UnrealEd.Build.cs`. The throw is at **`:14`**, so the block is **`:12-15`**, not `:12-14` | **The dependency line was deleted**, not `#if`-ed. `GrandpaNight.Build.cs:128` now carries the tombstone *"UnrealEd WAS HERE AND IT BROKE THE SHIPPING TARGET. REMOVED 2026-10-04"* |
> | 2 | **`GameplayHomeTests.cpp` had no `#if WITH_DEV_AUTOMATION_TESTS`** | It was **1 of only 2 files among 23** with no guard. The automation macros do not exist in Shipping, so the Editor target compiled it and the Shipping target did not | A guard was added — `2637598` touched exactly two files, `GrandpaNight.Build.cs` and `GameplayHomeTests.cpp` |
>
> **Why deletion, and not a guard, is the honest description of break 1:** `UPackage::SavePackage` is
> **CoreUObject**, not UnrealEd — the include is `UObject/SavePackage.h` at
> `GNClothCollectionAuthor.cpp:43` and the call is at `:1440` — and **`FAssetToolsModule` is not
> referenced anywhere in the module.** Measured: a scan of every `.cpp`/`.h` under
> `Source\GrandpaNight\` for `FAssetToolsModule|AssetTools` returns hits **only inside comments
> explaining that it was never referenced**. The dependency was never needed, so guarding it would
> have preserved a lie.
>
> ✅ **And the class of break now has a gate.** `3e76cf5` added
> `Tests\GNModuleBoundaryTests.cpp` (588 lines), which scans `GrandpaNight.Build.cs` for
> Editor-only modules and is **proven to discriminate**: `GrandpaNight.Module.GateDetectsUnrealEd`
> and `GrandpaNight.Module.NoEditorOnlyDependency` both pass in this run
> (`testrun_unbreak_rhi.log:4202`, `:4209`). The gate runs a **positive control** over a synthetic
> list containing `UnrealEd` (`:560`-`:571`), because a gate that has never failed is not a gate.
>
> 🚨 **ONE LIVE GAP IN THAT GUARD, measured this pass and not previously recorded.** Of the **23**
> test `.cpp` files under `Source\GrandpaNight\Tests\`, **22** carry
> `#if WITH_DEV_AUTOMATION_TESTS`. **The one that does not is `GNMenuButtonAnimTests.cpp` — 1 585
> lines and not a single `#if` or `#endif` anywhere in it.** Shipping is green today, so nothing is
> broken; but this is the exact shape of the defect that broke Shipping twice, and it is the only
> test file in the module that would compile its test bodies into a Shipping build. Recorded as
> OPEN, not fixed — it is not this lane's file.
>
> ### 🛑 `full LTO` — REFUTED, and re-measured. Three figures in §0.1.3 have moved.
>
> The verdict below is unchanged and remains the honest one: **the project module is whole-program
> optimised, and LTO does not span the engine.** `/O2` is **0** in every `.rsp`. But the supporting
> census has grown, and a receipt that keeps citing a stale census is the failure this file exists
> to prevent.
>
> | Instrument | Measured this pass | Was (10-04 block) |
> |---|---:|---:|
> | `.rsp` under `Intermediate\` | **113** | 101 |
> | files containing `/GL` | **26** | 25 |
> | files containing `/Ox` / `/Ot` | **25** / **25** | 25 / 25 |
> | files containing `/LTCG` | **3** | 3 |
> | **`/O2`** | **0** | 0 |
> | Shipping link `.rsp` lines | **1 378** (mtime **04.10.2026 14:29:49**) | 1 377 |
> | `/LTCG` in the Shipping link | **`:15`** | 1 line |
> | **`.obj` entering the Shipping link** | **1 162** | ⛔ 1 161 |
> | `.lib` entering the Shipping link | **123** | 123 |
> | **engine modules among those 123** | **ZERO** | ZERO |
> | **project objects among the 1 162** | **12** | ⛔ 11 |
> | `.obj` entering the **Editor** link | **11** (rsp 115 lines, mtime **04.10.2026 15:22:40**) | ⛔ 6, and stale-flagged |
> | `/LTCG` in the Editor link | **`:14`** | `:14` |
>
> **How "zero engine modules" was proven this time, which is stronger than the previous pass:**
> an exact-name test for `UnrealEditor-` and `UnrealEngine-` across the whole Shipping `.rsp`
> returns **0 hits**. A fuzzy path match for `Engine|Runtime` does return 10 lines, and **every one
> is a third-party SDK** (`oo2core_win64.lib`, `OpenEXRCore-3_4.lib`, `uejpeg_w64.lib`,
> `binka_ue_decode_win64_static.lib`, `draco.lib`, `opencv_world455.lib`, …) whose *directory*
> contains the word. **Two of them are Windows SDK** — `uiautomationcore.lib`, `shcore.lib`. None is
> an engine module, and the distinction is the whole claim.
>
> The **12** project objects are: **8** `Module.GrandpaNight.N.cpp.obj` unity blobs, plus
> **`GNMenuWidgetTests.cpp.obj`** - which reaches Shipping only because adaptive non-unity excludes
> it from the unity file (`unbreak_shipping_build2.log:15`) - plus **3** SharedPCH
> (`SharedPCH.Core.Project...`, `SharedPCH.CoreUObject.Project...`, `SharedPCH.Engine.Project...`).
> NOTE: **`GNMenuWidget.cpp.obj` is in the EDITOR link and NOT in the Shipping one**, which is why
> the Editor link carries 11 objects against Shipping's 12 without either being a subset of the other.
>
> ⛔ **`UNVERIFIED` IN THIS LANE, AND IT IS THE SAME HOLE AS LAST TIME: the per-object LTCG split.**
> Whether an object is LTCG is a property of its own compile step and is **not recorded in the link
> `.rsp`** — the file carries `/LTCG` once, as the link flag, and no per-object marker. So the
> "**35** LTCG / **1 126** not" figures are **inherited**, sourced to
> `docs\topic\build-and-toolchain.md:79-81`, and are **marked rather than restated as measured**.
> ⚠ **Note the arithmetic drift this creates:** the inherited split sums to 1 161, which is the
> *retired* object count. Against today's **1 162** the split is either stale or one object is
> uncounted. **Do not repair that by arithmetic — re-derive it or leave it marked.**
> **What is proven is the four numbers measured above and nothing more:** `/GL` is on the project's
> objects, `/LTCG` is on both link steps, `/O2` is nowhere, and engine code arrives as objects
> rather than as libraries — which is the measured boundary.
>
> ### ⛔ A `git checkout` DESTROYED A LANE'S WORK AT 13:32:58 — second time in this project
>
> The incident is recorded by the lane it happened to, at
> `Research\subtitle_audible_capture_2026-10-04.md:12-13`, verbatim:
> *"A prior lane in this project had its work destroyed mid-run by a `git checkout` at 13:32:58
> and had to rewrite itself from context."*
>
> ⛔ **Git cannot corroborate it, and this lane says so rather than dressing it up.**
> `git reflog --date=iso -20` returns **20 `commit:` entries and not one `checkout:` or
> `reset:`** — all 64 commits since `8c00cdf` are linear commits with no branch movement in the
> reflog. So the destruction left **no trace in the repository's own history**, and the only
> evidence is a lane's own account. That is worth stating plainly: **a `git checkout` is invisible
> in the reflog precisely when it destroys uncommitted work**, which is the only case anyone
> reports.
>
> 🚨 **And the corrective action the victim recommended has NOT been taken.** That same file, at
> `:23-28`, asks the orchestrator to *"Stage it explicitly, by name, and commit it as its own
> commit so it has a revert point of its own."* `git status --short` shows
> `?? Research/subtitle_audible_capture_2026-10-04.md` — **still untracked.** So the file that
> documents the incident is itself one `git add -A` away from the same fate.
>
> **Standing rule, now twice paid for:** `AGENTS.md` §2.1 rule 4 already requires strict
> single-owner file paths per agent, and it has now failed **twice** — once on 29.09 (two agents on
> `GNCharacter.*` / `GrandpaNightGameMode.*`) and once here. **A shared path is not a coordination
> problem, it is a data race with a human scheduler.**
>
> ### 👁 THE EYE GATE: three instrument errors, and ONE OF THE THREE DESCRIPTIONS IS WRONG
>
> The band and the statistic are settled and were re-read this pass. The measurement history is
> the lesson, and it is three separate instrument faults — not one.
>
> | # | Instrument fault | What it produced |
> |---:|---|---|
> | 1 | **The game was PAUSED.** `is_game_paused(world)` → `True`; `GetTimeSeconds()` is exactly **0.0 on 30/30 samples** while real time advances **33.1599 s** over a **32.431 s** wall span. Both `MaterialExpressionTime` nodes carry `bIgnorePause=False` — the default — so they freeze by design | **20+ runs** concluded the eye material was inert. Already standing trap 8; nothing below replaces it |
> | 2 | **The band `min ≥ 0.55·max` is satisfiable only by a SPATIALLY FLAT patch.** A rect containing two eyes *and the dark hood between them* never is | The 60×60 two-eye patch **passed at 0.378** while the on-eye core **nested inside it read 0.003** — `Research\emissive_headroom_result_2026-10-04.md:169-171` and `:422-425`, and `emissive_headroom_plan_2026-10-04.md:549`/`:556`/`:637`. A pass at 0.378 on a core reading 0.003 is **a level-mask-lighting statistic**; it cannot certify that *the eye* breathes |
> | 3 | ⛔ **The aim was off** — **but see the correction below** | Two earlier framings were wrong before `az=270` was found |
>
> **Criterion 1 with the clock running was 0.285, IN BAND** (band **0.15–0.45**, never widened) —
> already receipted in the block below from
> `Research\eyes_flicker_time_verdict_2026-10-04.md:79-90`. The same statistic stopped reads
> **0.02 / 0.04 / 0.05 / 0.05** against running reads **0.31 / 0.285 / 0.261**.
>
> ⛔ **CORRECTION — "aimed at the vertebral stack at the BACK of the hood" is NOT what the record
> says, and this lane will not transcribe it.** The four-azimuth sweep is tabulated at
> `Research\eyes_flicker_gate_e4_2026-10-03.md:44-47`, and it reads:
>
> | yaw offset | what is there | eyes? |
> |---|---|---|
> | +0 | smooth white cone, dark speckled patch | no |
> | +90 | pale ovoid mask, **bronze rod across the brow**, grey chevron plate | **no** |
> | +180 | cone from behind, the rod from the far side | no |
> | **+270** | **dark hooded head, studded face plate, two glowing eyes** | **yes** |
>
> So the two wrong framings were **`+0`** and **`+180`**, the rod at `+90` is across the **BROW**
> (a front feature), and the correct aim is **`az=270`**. The document's own summary at `:8` is the
> accurate one: *"the instrument that was supposed to measure it had never been pointed at a
> face."* **The "vertebral stack" framing appears nowhere in the artefact and is marked
> `UNVERIFIED` below.** The failure-mode table entry that does exist is
> `emissive_headroom_plan_2026-10-04.md:698` — `face azimuth delta > 1°` → **`HARNESS BUG`**,
> *"aimed at the back of a head."*
>
> ### ✅ A BLUEPRINT RE-INITIALISES FROM THE ARCHETYPE AFTER THE NATIVE CONSTRUCTOR
>
> Unchanged and already trap 12; re-derived from source this pass rather than inherited.
> `GNThreat.cpp:1064-1065` states the seam in the file that depends on it: *"A BeginPlay write runs
> AFTER the Blueprint's construction script, so it is the only seam that reaches BP_Threat_C."*
> `AddLocalRotation` in a constructor never reached `BP_Threat_C`, with no error anywhere.
>
> **The face is at +90.000° off-nose by two routes agreeing to 0.000°** — `GNThreat.cpp:1072-1073`
> verbatim: *"measured on v43 itself, Route A +90.000 deg and Route B +90.000 deg from bone
> orientation, agreement 0.000, spread 0.000, decisive"*, receipt
> `_staging\build\face_azimuth_measure_GN_Grandpa_v43.json` (`"verdict": "PASS"`).
> **The fix is an absolute assignment in `BeginPlay`,** and it costs something the file says out
> loud at `:1067-1069`: it is **invisible to an editor-world capture, because `BeginPlay` does not
> run there** — so every acceptance capture for this class of change is PIE, without exception.
>
> ### ✅ `GN_Grandpa_v43` IS NOW SHIPPED — and both face defects are gone by eye
>
> This closes a defect `AGENTS.md` §4 still carries as OPEN. The swap is a **C++ override in
> `BeginPlay`**, not a re-import: `GNThreat.cpp:1085` holds the desired path
> `/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43`, `:1104` calls `MeshComp->SetSkeletalMesh(V43)`,
> and `:1079-1080` documents the guard — a soft pointer already set to v43 is **left alone**, so the
> swap cannot double-apply.
>
> 🚩 **The order is load-bearing and the collision half was nearly lost.** `:1048-1057` and
> `:1126-1133`: v43 shipped with **no PhysicsAsset of its own** — measured pre-swap,
> `GN_Grandpa.mesh_physics_asset = GN_Grandpa_PhysicsAsset` (2 bodies) against
> `GN_Grandpa_v43.mesh_physics_asset = None` (0 bodies) — so `SetSkeletalMesh()` rebuilding the
> component's bodies would have taken the antagonist **from 2 bodies to 0 with no log line**.
> `GN_Grandpa_PhysicsAsset` was therefore assigned to v43 **in the editor first** (`ef9cb23`), and
> `GNThreat.cpp:1132-1133` now logs loudly if the post-swap body count is zero.
>
> **The eye verdict, which is the reason for the swap.** The **shipped** mesh showed *"a long thin
> vertical rod down the centre of the face"* and *"an unmistakable orange halftone dot grid"*;
> v43 shows a modelled face with *"two clean solid white eye slits. No rod, no dot grid, no
> scanline."* ⚠ **One caveat the record itself raises, kept rather than dropped:**
> `emissive_headroom_plan_2026-10-04.md:745` notes the committed crops in `eyes_flicker_e4_pie/`
> show **two lobes per eye, not slits**, and calls reconciling the two *"worth reconciling."* So
> **"slits" and "lobes" are both in the record and they are not the same observation.**
>
> ### ⛔ `UMovieScene` KEEPS THE CAMERA-CUT TRACK IN A DEDICATED FIELD — but not in the file cited
>
> The **substance** is confirmed and it is the reason the old counter could not have gone green on a
> correct asset: the camera-cut track is **not in the root track list**. It is a dedicated member
> with its own accessors —
> `Engine\Source\Runtime\MovieScene\Private\MovieScene.cpp:1379`
> `UMovieSceneTrack* UMovieScene::GetCameraCutTrack() const`, `:1381` `return CameraCutTrack;`,
> `:1397` `void UMovieScene::SetCameraCutTrack(UMovieSceneTrack* InTrack)`, `:1407`
> `CameraCutTrack = InTrack;`. Corroborated by consumers that must ask for it separately:
> `MovieSceneTimeHelpers.cpp:133` adds `+ (MovieScene->GetCameraCutTrack() ? 1 : 0)` to the track
> count, and `:178` iterates it outside the root list.
> **A counter that walks the root list therefore cannot see a camera cut, and would report zero
> cuts on an asset that has them.**
>
> ⛔ **`UNVERIFIED`: the file this was handed as evidence does not exist on this machine.**
> `MovieSceneSequenceExtensions.cpp` returns **zero** hits from a recursive search of
> `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\`. **The engine comment at that path and line cannot be
> quoted**, because there is no such file here. The claim is carried on `MovieScene.cpp`, which was
> measured. **Do not cite `:87` of a non-existent file in a later pass — cite `MovieScene.cpp:1379`.**
>
> ### ⛔ `AGENTS.md` §2.4's `DefaultEngine.ini` LINE NUMBERS ARE ALL STALE
>
> `Config\DefaultEngine.ini` is **898 lines**. Measured this pass, line by line:
>
> | What | `AGENTS.md` §2.4 says | **Actual** |
> |---|---:|---:|
> | `[/Script/NavigationSystem.NavigationSystemV1]` header | `:816` | **`:850`** |
> | `bForceRebuildOnLoad=True` | `:814` | **`:848`** |
> | `!SupportedAgents=ClearArray` | `:861` | **`:895`** |
> | agent values (`AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000`) | `:862` | **`:896`** |
> | the `bTickWhilePaused=False` false lead | `:857` | `:857` ✅ still correct, still a **navigation** field under the `:850` header |
>
> **The values are unchanged — 44 / 192 / step 45 — and the authoring is NOT to be redone.** Only
> the pointers moved, by 34 lines, because the file grew. `AGENTS.md` is **not this lane's file**:
> reported, not edited. **This is the ninth instance of the project's standing rule: a stale line
> number is worse than no number, because it reads as permission not to look.**
>
> ### ⛔ `bCanJump=False` IS INERT — it never reaches the movement component
>
> `DefaultEngine.ini:896`'s `SupportedAgents` entry carries **`bCanJump=False`**, and it does
> nothing. `GNThreat.cpp:878` sets **`GetCharacterMovement()->JumpZVelocity = 0.0f;`**, three lines
> after `:877` `bCanWalkOffLedges = false`. **The actor's own movement component is what decides, and
> it decides by velocity, not by the nav agent's capability flags.** The ini flag is not a defect and
> not a fix; it is a field that reads like a control and is not one. It is recorded because
> `AgentStepHeight=45.000000` on the same line **is** load-bearing — it is the number the tower
> climb is measured against (see OPEN 3).
>
> ### 🔴 OPEN — stated as open, with the measurement that says so
>
> | # | OPEN item | The measurement |
> |---:|---|---|
> | 1 | **`CA_GN_Cloak` is a 5 279 B stub pending regeneration.** | `Get-Item` → **5 279 B**, mtime **04.10.2026 12:59:00`. Six cloth tests, **five red by design**. `54f1187` root-caused why a *correct* author still saved nothing: `UChaosClothAsset::Build` aliases `GetClothCollectionsInternal()`, `Reset()`s the array at `ClothAsset.cpp:438`, and the copy loop at `:446` then runs **zero** times — so Build **succeeded on nothing** and the save wrote that. Its own closing line: *"Runtime: NOT VERIFIED… The fix is not claimed to work."* **Regenerate and re-census from a fresh process before recording outcome #9** |
> | 2 | **The factory has no second floor.** | `Research\factory_audit_2026-10-04.md:493` — *"The second floor of the drying shop does not exist."* `:478` — the win location *"has no geometry at all. Ladders exist with nothing above them."* `factory_second_floor_2026-10-04.md:209` has costed the deck top at **`-520.0`**. **Phase 2 cannot be completed as written** |
> | 3 | **`L_TowerNight` cannot be climbed, and `CHASE_2`'s win condition *is* that climb.** | `Research\tower_audit_2026-10-04.md:689`/`:761` — **max rise across 105 measured links: 40 cm.** `:313`/`:686` — nav agent step height **45 cm**, citing `DefaultEngine.ini:896` `AgentStepHeight=45.000000` (✅ re-confirmed this pass). `:310`/`:762` — **six** of fifteen island gaps exceed the jump, **worst shortfall 274.4 cm**. `:726` — *"a 22 m building with four floors has no route between any two of them"* and *"**The single blocking item.**"* ⚠ Note the tension honestly: the 40 cm pitch *fits* a 45 cm step, so the blocker is **the gaps, not the pitch** — and `bCanJump=False` cannot help because `JumpZVelocity = 0.0f` |
> | 4 | **Path Tracing is a VIEW MODE only in 5.8 — no runtime cvar exists.** | `r.PathTracing` is `ECVF_ReadOnly` (`GNGameUserSettings.cpp:485-487`), and in 5.8 it is **`VMI_PathTracing`, not a render switch** — `GNMenuSystem.h:261-267` and `GNMenuSystem.cpp:1786`: *"VMI_PathTracing is bound only by EDITOR surfaces"*. The menu therefore **probes** it and can never turn it on (`GNMenuSystem.cpp:1594-1602`). The row exists and is honest; it is not a switch |
> | 5 | **The RT soak is NOT ray-tracing proof.** | The 10-02 soak ran at the project's own quality tier, where **`r.RayTracing.Scene.BuildMode=0`** — `Config\DefaultScalability.ini:256`, inside `[GlobalIlluminationQuality@2]` (header `:211`), and `ApplyQualityTier` maps Reference → 2; `GNMenuSystem.cpp:1572-1574` says it outright: *"No RT scene, no RT passes, whatever these three writable cvars say."* ⚠ **The gap was closed in code after the soak** — `GNGameUserSettings.cpp:1503` now sets `BuildMode = bNeedsHW ? 1 : 0` (`c12b622`/`9ad3174`, 14:28 on 04.10). **No RT run has been measured since.** So: the soak proves *stability*, not *ray tracing* |
> | 6 | **`GNMenuButtonAnimTests.cpp` has no `WITH_DEV_AUTOMATION_TESTS` guard.** | 1 585 lines, **zero** `#if`/`#endif`. The only unguarded test file among 23, and the same shape as the defect that broke Shipping twice. Not this lane's file |
> | 7 | **Three new reds that are not cloth** — `EscapeAndLoseGatesResolveAgainstRealLevels`, `EveryStringHasARussianTranslation`, `RowValueColumnCannotOverdrawItsLabel`. | Identical in both populations (`:4139`/`:4672`, `:5647`/`:6197`, `:5749`/`:6356`), so **product, not harness**. Each landed with the commits that added its feature (`9593010`, `be81321`/`788c3ac`, `a1c9bd2`/`a500449`). **Not diagnosed in this lane** — a documentation lane does not decide whether a test or a product is wrong, and §3 trap 8 of `AGENTS.md` is the standing warning that four of this project's tests asserted the opposite of their own stated design |
>
> ### `UNVERIFIED` register — added by this pass
>
> Per §0.4 trap 2, a citation inherited from another document is a claim with a file attached.
> Each item below is marked rather than restated.
>
> | # | Item | Closing action |
> |---:|---|---|
> | A | **The per-object LTCG split (35 / 1 126).** Not in the link `.rsp`; LTCG-ness is a per-compile property. And the split now sums to the **retired** 1 161, not today's 1 162 | Re-derive from the compile logs, or leave marked. **Do not repair by arithmetic** |
> | B | **"The eye gate was aimed at the vertebral stack at the back of the hood."** No such phrasing in the artefact; the sweep at `eyes_flicker_gate_e4_2026-10-03.md:44-47` shows the wrong aims were `+0` and `+180`, and the rod at `+90` is across the **brow** | Locate the lane note that used this phrase, or drop the phrasing |
> | C | **"The engine's own comment at `MovieSceneSequenceExtensions.cpp:87`."** No such file on this machine — zero hits across `Engine\Source` | Cite `MovieScene.cpp:1379` instead. Already done above |
> | D | **The `git checkout` at 13:32:58.** `git reflog` shows 20 `commit:` entries and **no** `checkout:`/`reset:` — the repository's own history cannot corroborate it. Only `Research\subtitle_audible_capture_2026-10-04.md:12-13` records it | Accept the lane's account as a lane's account; do not cite it as a git fact |
> | E | **Whether `CA_GN_Cloak` regenerates correctly after `54f1187`.** The commit states *"Runtime: NOT VERIFIED… The fix is not claimed to work"*, and nothing since has run the author to a fresh-process census | One author run + one census from a fresh process |
> | F | **Whether RT actually runs now that `BuildMode` is written.** No RT run has been measured since `GNGameUserSettings.cpp:1503` landed at 14:28 on 04.10 | One PIE at the RT tier with a log line proving an RT pass |
> | G | **The 652 changed paths in the working tree.** `git status --short` → **652**, overwhelmingly `??` untracked `_staging\*` scratch and `Art/WIP\*` PNGs, plus `M BUILD_REPORT.md` (this block, uncommitted), `M Source/GrandpaNight/GNMenuWidget.cpp` and `M …\Tests\GNMenuWidgetTests.cpp`, and **28** deleted `__pycache__/*.pyc` | An orchestrator decision, not a documentation one. **Note the live hazard: this very file is one `git checkout` from losing this block** |
> | H | **The `UnrealEditor-GrandpaNight.dll` size rotated *during this pass*** — **3 941 376 B at 14:29:35**, then **3 944 960 B at 15:23:08**. Two different values, twenty minutes apart, same file | A perfect live demonstration of §0.1.9's rule. The **15:23:08** figure is the current one; treat any other as stale on its face |
>
> ### The 64 commits, grouped
>
> | Theme | Commits | What changed |
> |---|---|---|
> | **Shipping made unbreakable** | `3eed3ae` `b355ad6` `2637598` `3e76cf5` `a83a2f4` `9ad3174` `fa322e3` | UnrealEd removed, the unguarded test file guarded, a discriminating module-boundary gate, Reflex/Nanite/RT-BuildMode declared, and `fa322e3` made the Shipping build **repeatable** by mirroring `build-msvc.ps1` |
> | **v43 shipped** | `3f08860` `ef9cb23` `8d1e477` | Mesh swap in `BeginPlay`, the PhysicsAsset that made it safe, and the jumpscare framing that shows both face defects gone |
> | **Camera cuts** | `c6913dd` `0db585f` | Cuts on all three cutscenes, plus the counter that could not see them, plus the frame-zero key |
> | **Cloth, honestly** | `00fa091` `c289d07` `54f1187` `7ee99d2` `20d1cfb` | Two author defects found by running the decode, the `Build()`-empties-the-asset defect, and the collision-**enablement** gate |
> | **Menu / settings** | `aa2158c` `be81321` `4146b0c` `6048688` `788c3ac` `44f3487` `a1c9bd2` `a500449` `3ade5dd` `94025a0` `0a227bf` | Setting kinds, blockers, the autoplay row, Nanite and PathTracing rows, and two switch terminators that had orphaned the new cases |
> | **Gates that resolve against real levels** | `4133ed6` `609860c` `9593010` `f1f91cf` `53bd1bd` | Zone-export census, tower geometry gates, chase escape/lose gates, and two nav-probe bounds fixes |
> | **Audio** | `bc9edd9` `ce234ce` `0cdc1c2` `f127066` `9c61cb8` `79800e6` | Distance-shaped reverb send ramp, further send coverage, and the CC BY-NC-SA silero pack moved out of the staged voice folder |
> | **Docs and provenance** | `59c8aae` `f743853` `10bbc87` `45dfd99` | The 10-04 truth pass kept as retractions, marketplace URLs, the 44 RU/EN voice lines staged AsNonUFS, and `.gitignore` stopped from swallowing authored art source |
>
> ### The three new tests that guard the two Shipping breaks
>
> `GrandpaNight.Module.GateDetectsUnrealEd` · `GrandpaNight.Module.NoEditorOnlyDependency` ·
> `NightWithGrandpa.Cutscene.CameraCutsAreBound` — all three `Result={Success}` at
> `testrun_unbreak_rhi.log:4202`, `:4209`, `:4399`. **The second one is the load-bearing test in
> this whole receipt**: it is what turns "we removed UnrealEd once" into "the next person cannot
> add it back without a red suite."
>
> ---
>
> ## RECEIPT OF 2026-10-04 (eye breath + face yaw + HDR reachability + cloth author) — ⛔ **RETIRED BY THE BLOCK ABOVE, KEPT IN FULL**
>
> **Nature of this pass.** Documentation lane, **strictly read-only**: no compiler ran, no
> editor was launched, no UBT invocation was made, no test was run, `Config\` was not modified,
> no `.umap`/`.uasset` was opened or saved. Every number below was counted by a command run
> while writing this block, with `[System.IO.File]::ReadAllLines` — **lines**, never
> `.Matches.Count`, never `Measure-Object -Line`. `rg` is not installed on this box.
>
> The report's previous edit was `8c00cdf` (2026-10-02 20:27:13). **Ten commits landed after
> it**, and this block supersedes every figure they moved. `git log --oneline -14`, newest
> first: `a8b9494` `cc9b89c` `04ce2dd` `b15fbe9` `e1b2a49` `49dede3` `a3f2e7b` `66236f2`
> `3f34da2` `95aaf84` `ffc5f5c` `ba7981c`.
>
> ### ⭐ The suite is **179 / 184** with **5 known-red cloth tests**. The 178/178 + 184/184 green pair is RETIRED.
>
> Newest full-suite receipt on disk: **`_staging\testrun_yawcorrect_nullrhi.log`** — 795 600 B,
> **5 523** lines, `:1` `Log file open, 10/03/26 21:50:56`, mtime 03.10.2026 21:51:15.
>
> | Measure | Value | Where |
> |---|---|---|
> | `Found N automation tests` | **184**, on `'GrandpaNight+NightWithGrandpa'` | **`:2673`** |
> | `Test Completed.` lines | **184** | — |
> | `Result={Success}` lines | **179** | — |
> | `Result={Fail}` lines | **5** | — |
> | Completed without a verdict | **0** | — |
> | Automation exit code | **`-1`** | **`:5521`** `**** TEST COMPLETE. EXIT CODE: -1 ****` |
> | Why non-zero | **`:5519`** `Setting GIsCriticalError due to test failures (will cause non-zero exit code).` | — |
> | Invocation | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -log -NoLiveCoding -nullrhi` | **`:33`** |
>
> **The delta from the 10-02 receipt is entirely `a3f2e7b` and it is not a regression.**
> That commit added `Tests\GNClothAssetTests.cpp` with **6** tests, so `-nullrhi` found
> **178 + 6 = 184**. Five of the six fail **by design**, because the asset they test does not
> exist; the sixth passes. `SimSheetProvenance` is the survivor.
>
> | Line in `testrun_yawcorrect_nullrhi.log` | Failing test | Why it is red |
> |---:|---|---|
> | **`:3384`** | `GrandpaNight.Cloth.AssetHasSimulationData` | loads the missing cloth asset |
> | **`:3395`** | `GrandpaNight.Cloth.AssetIsAClothAssetNotAMaterial` | loads the missing cloth asset |
> | **`:3409`** | `GrandpaNight.Cloth.CensusFailsLoudlyOnAMaterial` | asserts the census rejects a `UMaterial`; needs the real asset |
> | **`:3424`** | `GrandpaNight.Cloth.PinMaskRoundTrips` | loads the missing cloth asset |
> | **`:3445`** | `GrandpaNight.Cloth.SuspensionFlagRoundTrips` | needs authored simulation data |
>
> **The missing asset, named.** `Tests\GNClothAssetTests.cpp:72` reads
> `static const TCHAR* kClothAssetPath = TEXT("/Game/GN_Character/CA_GN_Cloak");`, consumed at
> `:112`, `:192` and `:287` — which are exactly the three rows above marked "loads the missing
> cloth asset". `Test-Path E:\GNight\Content\GN_Character\CA_GN_Cloak.uasset` returns **`False`**.
> The test names at `:105`, `:185`, `:280`, `:401`, `:483` (and the passing `:557`) were read
> this pass to confirm the log's names are the source's names.
>
> ⚠ **There is no RHI-up run of this 184-test build on disk.** The newest RHI receipt is
> `testrun_yawfix_rhi.log` (03.10.2026 18:35:07), three hours and one source change earlier.
> **Never pair a count from one population with a delta from the other.**
>
> ### `BP_Threat` protected state — INTACT, and it was never written this session
>
> | Property | Measured 2026-10-04 |
> |---|---|
> | SHA256 | **`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`** |
> | Bytes | **77 735** |
> | mtime | **30.09.2026 11:39:56** |
> | `git status --short -- Content/GN_Character/BP_Threat.uasset` | **empty** (clean vs HEAD) |
>
> `Content\GN_Character\BP_Threat.uasset` is the **only** actor-side asset in the ten commits'
> blast radius, and none of the ten touched it. `a3f2e7b`'s own message states why that matters:
> re-importing `GN_Grandpa` would invalidate the painted Chaos Cloth weights
> (`Research\aaa_detail_execution_plan.md:323-325`, cited there, `UNVERIFIED` in this lane).
>
> ### ⛔ `full LTO` is **REFUTED**, not merely unproven — and the 22-library figure was on the WRONG link
>
> §0.1.3 and warning 1 still carried the older wording ("**NOT PROVEN, NOT CLAIMED**", and
> "structurally unavailable against 22 prebuilt engine import libraries"). Both are corrected
> below. What I measured this pass, from the response files on disk:
>
> | Instrument | Measured | Where |
> |---|---|---|
> | `.rsp` under `Intermediate\` | **101** files, all under `Intermediate\Build\Win64\x64\` | `Get-ChildItem -Recurse -Filter *.rsp` |
> | `/GL` | **25** files | line-hit scan |
> | `/Ox` / `/Ot` | **25** / **25** files | line-hit scan |
> | `/LTCG` | **3** lines | line-hit scan |
> | **`/O2`** | **0** — in every one of the 101 | line-hit scan |
> | Shipping link response file | **1 377** lines | `Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp` |
> | **`.obj` entering the Shipping link** | **1 161** | same file, `.obj` line hits |
> | **`.lib` entering the Shipping link** | **123** | same file, `.lib` line hits |
> | **engine modules among those 123** | **ZERO** — the only engine-named hits are `uiautomationcore.lib` and `shcore.lib`, both Windows SDK | same file |
> | `/LTCG` in the Shipping link | **1** line | same file |
> | project objects in the Shipping link | **11** (4 `Module.GrandpaNight.*.cpp.obj` + `GNCharacter` + `GrandpaNightGameMode` + `GNMenuPlayerController` + `GNMainMenuGateTests` + 3 SharedPCH) | same file |
>
> **Write it as:** *"the project module is whole-program optimised; LTO does not span the
> engine."* Engine code arrives as those **1 161** `.obj`, not as import libraries, so it sits
> outside the whole-program unit — which is the measured reason, and it is **not** the reason
> §0.1.3 gave. **`/O2` appears nowhere**, so "whole-program optimised" must never be quoted as
> if it meant `/O2`. The flags are `/Ox /Ot` + `/GL` + `/LTCG`.
>
> ⛔ **The 22 figure belonged to the EDITOR link, not Shipping.** §0.1.3 attributed
> `UnrealEditor-*.lib` to the Shipping link; measured above, Shipping consumes **123** libraries
> of which **none** is an engine module. The 22 belongs to `UnrealEditor-GrandpaNight.dll.rsp`.
> Pointed at the wrong link it read as proof that prebuilt code blocks LTO — which is the
> inference the 1 161-object measurement replaces. Retraction recorded in
> `docs\topic\build-and-toolchain.md:90-94`; the standing wording here is corrected in place.
>
> ⚠ **`UNVERIFIED` in this lane: the "35 of 1 161 objects are LTCG" split.** Whether an object
> is LTCG is a property of its own compile step, and it is **not recorded in the link `.rsp`** —
> the file contains `/LTCG` once, as the link flag, and no per-object marker. The 35/1 126 split
> is therefore **inherited, not re-derived here**, and its source is
> `docs\topic\build-and-toolchain.md:79-81`. Per this file's own rule (trap 2 below) a citation
> inherited from another document is a claim with a file attached, so it is marked rather than
> restated as measured. **The 1 161, the 123, the zero engine modules and the zero `/O2` above
> were all measured this pass and stand on their own.**
>
> ### The ten commits, and what each one MEASURED
>
> #### 1. `ba7981c` — the HDR nits calibration is now reachable from a player
>
> The blocker was a property, not a missing call.
> `Source\GrandpaNight\GNMenuSystem.h:806-807` reads
> `UPROPERTY(Transient)` / `TSubclassOf<UGNNitCalibrationWidget> CalibrationWidgetClass;`, so no
> asset can name it and it is null in every shipping configuration — and
> `Source\GrandpaNight\GNMenuSystem.cpp:734-738` is the refusal it caused:
> `if (CalibrationWidgetClass == nullptr) { … TEXT("no-widget-class") … return false; }`.
> `SetCalibrationWidgetClass` had **zero** callers.
>
> **The fix is one line**, `Source\GrandpaNight\GrandpaNightGameMode.cpp:380`:
> `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` — inside
> `PresentMainMenu`, with the reasoning at `:369-379`. `StaticClass()` on the pure C++ class is
> the whole class list: no Widget Blueprint subclass of `UGNNitCalibrationWidget` exists under
> `Content\`.
>
> **The row goes on the Settings page, and that was measured rather than chosen for taste:**
> Settings needs **1** test site rebased (the count of non-settings rows, 1 → 2) and no
> `BandsForPage` product change, because that page takes its rows from the model. MainMenu
> would have needed **6** test sites moved, two of them characterisations of "three rows".
> And the code already expected this screen: `GNMenuSystem.cpp:771-773` says the calibration is
> a mouse-driven modal "and the world is already paused **under the settings screen**".
>
> ⚠ **`UNVERIFIED`, and it is the whole point of outcome #8: no test calls `PresentMainMenu`.**
> The class is now set on the code path that shows a front end, and the 1 184-test run above
> confirms nothing regressed — but **a player pressing the row is not proven**, because the
> only thing exercised is the assignment. Closing action: one PIE session, press the row, read
> `[GNLog] menu calibration class set valid=1` (`GNMenuSystem.cpp:728-729`) followed by a
> calibration screen on the viewport.
>
> #### 2. `ffc5f5c` — `GN_Face`'s `EyeEmissive` is back to the authored **8.0**, cold-verified
>
> It shipped at **64.0**, eight times the authored value, and the E4 gate's own 6.4–9.6 sanity
> range assumed 8.0. `Content\GN_Character\GN_Face.uasset` 19 824 → **19 897** B.
>
> **Why the node's `DefaultValue` was written directly.**
> `Engine\Source\Editor\MaterialEditor\Public\MaterialEditingLibrary.h:296` declares
> `static UE_API float GetMaterialDefaultScalarParameterValue(UMaterial*, FName)` — the
> **getter**, and nothing beside it. There is no setter to call.
>
> **Verified COLD, in a separate process that did not do the writing** —
> `_staging\build\eye_emissive_cold_verify.json`: `cold_read_via_gate_path: 8.0`,
> `exactly_one_node: true`, `is_material_instance: false`, and slot 0 of `BP_Threat_C_0` is
> `/Game/GN_Character/GN_Face.GN_Face` as a **`Material`**, not a Material Instance — so no
> per-instance override can silently win over the default. `verdict: PASS`.
>
> ⛔ **This did NOT close the eye gate, and `ffc5f5c` says so itself.** Re-run at 8.0 gives
> criterion 1 = **0.0283** against a 0.15–0.45 band — worse than the 0.0400 measured at 64.0.
> The reason is the sampler, not the value: the 60×60 rect does not contain eyes, and at
> x=739 y=426 it lands on the vertebral stack at the back of the hood. The gate's own detector
> returned `candidates: []` at both values
> (`_staging\build\e4_instrument_check.json`, `patch_rect_yxy: [426, 739, 60]`,
> `criterion1_measurable: false`). **No threshold was widened.**
>
> #### 3. `a3f2e7b` — the Chaos Cloth collection author **compiles**. The cloth asset is still NOT authored.
>
> Committed: `Source\GrandpaNight\GNClothCollectionAuthor.h` (13 366 B) and `.cpp` (34 965 B),
> `Tests\GNClothAssetTests.cpp` (the 6 tests), and four modules at
> `Source\GrandpaNight\GrandpaNight.Build.cs:107-109` — `Chaos`, `ChaosClothAsset`,
> `ChaosClothAssetEngine` (plus `UnrealEd`), each with its reason in the comment at `:90-105`.
> `Test-Path Content\GN_Character\CA_GN_Cloak.uasset` = **`False`**; the only thing named
> "cloth" under `Content\` is `GN_Cloth.uasset` (13 797 B), which is a **`UMaterial`**.
>
> **The files did not build as delivered. Six compile blockers, and I re-derived four of them
> against the engine source on this machine** (the engine tree *is* present here, at
> `C:\Users\Ignat\UE5.8\UE_5.8\`):
>
> | # | Blocker | Verified where |
> |---|---|---|
> | 1 | C2548 illegal default-argument order — a defaulted-less `FString&` out-param sat after defaulted params | recorded at the site in `GNClothCollectionAuthor.h` |
> | 2 | C1083 `GameFramework/SkeletalMeshActor.h` does not exist; `Engine\Classes` is an include root, so it is `Animation/SkeletalMeshActor.h` | recorded at the site |
> | 3 | C7595 `SNeedsPtrButGotChar` — `*kMaterialPath` on a `const TCHAR*` | recorded at the site |
> | 4 | **`EClothCollectionExtendedSchemas` lives in `namespace UE::Chaos::ClothAsset`** with no using-directive in the author | ✅ `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\ClothCollection.h:14` opens the namespace, `:706` closes it, `:34` and `:393` use the enum inside it |
> | 5 | **`GetLODRenderData(0)` does not exist in 5.8** — the method takes no argument | ✅ `Engine\Source\Runtime\Engine\Private\SkeletalRenderGPUSkin.h:290` `FSkeletalMeshLODRenderData* GetLODRenderData() const { return &SkelMeshRenderData->LODRenderData[LODIdx]; }` — note it is in **`Private\`**, not `Public\` |
> | 6 | **`FString::operator/` is gone from 5.8** | ✅ `Engine\Source\Runtime\Core\Public\Containers\UnrealString.h` — **zero** `operator/` line hits |
>
> **And one thing that looks like an error but is not.** The deprecation on the non-const
> `GetClothCollections()` is `UE_DEPRECATED(5.7, …)` at
> `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAsset.h:83`
> (the non-const overload at `:84`, the const one at `:90`, the replacement
> `GetClothCollectionsInternal()` at `:221`). On MSVC that is **warning C4996**, not an error,
> and this project has **no warnings-as-errors** — so it does not block the build and must not
> be "fixed" by loosening anything.
>
> #### 4. `49dede3` — six previously-unfailable assertions now read live state
>
> Repaired `Tests\GNAudioDirectorTests.cpp`, `Tests\GameplayFactoryTests.cpp`,
> `Tests\GameplayHomeTests.cpp`. Two of the repairs are load-bearing on their own: without them
> **the suite does not report at all**.
>
> **A test that crashed the editor on test one.** The first run of that work read
> `found 184, Test Completed 0` in 16.5 s — not a silent filter, not a hang: the process died
> on `GrandpaNight.Audio.ClipInventory` and a dead process records no verdicts. Cause, quoted by
> the commit: `Assertion failed: SubStrLen >= 0 [String.cpp.inl:466] Invalid SubStrLen: -1`,
> inside `GNAudioTestPrivate::LoadedClipBaseName()`. UE 5.8's surviving `FString::Find`
> overloads bind a **second positional `int32` as `InSubStrLen`**, so an `int32` initialised to
> `INDEX_NONE` was handed to the engine as a LENGTH — **and it compiled**. The guard was
> `if (!Line.Find(...))`, which is inverted, because `Find` returns an *index*.
> Two siblings of the same class, also silent until run: `FString` has **no** `LeftWhile`, and
> `ReadIntAfter` had the same `InSubStrLen` binding.
>
> **Two false-red traps caught while repairing, both worth keeping:**
>
> | Trap | The false red it would have produced |
> |---|---|
> | **UHT appends a `_MAX` sentinel to every `UENUM`** | `cutscene voice id table MISMATCH derived=23 expected=22` — quoted verbatim at `Source\GrandpaNight\GNCutsceneReceiver.cpp:150`, with the whole explanation at `:147-158`. The skip was by VALUE and caught only `None` (0), so ordinal 23 sailed through and `VoiceEnumNameToKey` turned it into the phantom key `egnvoicelineid_max` |
> | **the live `registry=` total is 61, not 49** | `Tests\GNAudioDirectorTests.cpp:129` `inline constexpr int32 GExpectedClipCount = 49;` mirrors the **49 generated** clips only. The live total is **both** lanes — 49 generated + 12 music = **61** — so comparing it to 49 is a false failure at the shipped values. Repaired at `:2352-2367`, which asserts `LiveRegistryClips == LiveGeneratedClips + LiveMusicClips` and deliberately does **not** compare the total to `GExpectedClipCount` |
>
> ⚠ One test was **green and wrong**: `GrandpaNight.Audio.SurfaceVariants` passed at HEAD and
> now fails — **the failure was the test's, not the product's**, per the commit.
>
> #### 5. `66236f2` → `e1b2a49` — the antagonist's face yaw, measured, corrected, and proven in PIE
>
> **The measurement that was never taken, and then was.** `66236f2` added a **+90°**
> mesh-component yaw. It is wrong by **180°** and it **never reached the shipping actor**.
> `_staging\build\eyes_face_truth_g2_result.json` holds bone **POSITIONS**, and a rotation about
> Z leaves a vertical spine vertical — so that file is consistent with all 360 yaws, which is
> what `66236f2`'s own message concedes. `e1b2a49` took it from bone **ORIENTATION** with the
> probe mesh at IDENTITY (asserted: relative rotation (0,0,0), scale (1,1,1)), so no frame
> assumption is needed, and the pointing axis is **discovered per bone** from the child
> direction rather than assumed.
>
> ```
> ROUTE B, orientation only: all 24 bones run along their own local -Y, minimum purity 0.9999
>   foot_L +90.000   foot_R +90.000   head +90.000   jaw +90.000     spread 0.000 deg
> ROUTE A (Blender->UE map from 20 bones): winner is a Y-MIRROR at psi=0, mean residual
>   0.00000 cm, 5.06e9x separation from the runner-up.
> ROUTE AGREEMENT 0.000 deg.
> CONTROLS: pelvis->head 63.00 cm and pelvis->jaw 78.50 cm both match Blender exactly, and both
>   are rotation invariant, so they test the instrument and not the hypothesis.
> => THE RIG'S FACE POINTS AT AZIMUTH +90.000 deg IN ITS OWN FRAME.
> ```
>
> **⛔ WHY THE FIRST ATTEMPT DID NOTHING — and this is the transferable half.** Two actors
> spawned side by side, mesh `relative_rotation.yaw` read back: a plain `AGNThreat` read
> **90.0**, `BP_Threat_C` read **180.0**. **A Blueprint instance re-initialises its components
> from the archetype AFTER the native constructor runs**, so an `AddLocalRotation` written in
> the constructor is discarded on `BP_Threat`. The committed +90 landed on a bare C++ actor and
> left the shipping one on its authored 180. The old comment reasoned correctly about the
> function and wrongly about the fix: the problem was never a second call, it was that **the
> first call did not survive**.
>
> **The fix.** `Source\GrandpaNight\GNThreat.cpp:629` `static constexpr float
> GNFaceYawCompensationDeg = -90.0f;` · `:652` `Corrected.Yaw = GNFaceYawCompensationDeg;` — an
> **absolute assignment**, authored pitch and roll preserved, which is what makes it idempotent
> · `:919` the call, moved **constructor → `BeginPlay`**, the first frame that runs after the
> Blueprint construction script · `:936-937` the readback that applies, then verifies and logs.
>
> | Receipt | Line | Exact text |
> |---|---|---|
> | **PIE (the fix)** | `Saved\Logs\NightWithGrandpa.log:3300` | `[2026.10.03-22.18.27:174][ 13]LogGNLog: [GNLog] threat face yaw applied=1 rel_yaw=-90.000` |
> | suite receipt (the fix) | `_staging\testrun_yawcorrect_nullrhi.log:3980` | `[2026.10.03-16.51.13:002][751]LogGNLog: [GNLog] threat face yaw applied=1 rel_yaw=-90.000` |
> | ⛔ **the wrong-sign predecessor** | `_staging\testrun_yawfix_nullrhi.log:3980` | `[2026.10.03-13.34.18:956][755]LogGNLog: [GNLog] threat face yaw applied=1 rel_yaw=90.000` |
>
> Both receipts read `applied=1`. Face azimuth: **+90 (rig) + (−90) (rel_yaw) = 0.000°**, on his
> nose. **The rig genuinely faces 90° off — that is measured twice — so the compensation was
> not reverted, only its sign and its mechanism corrected.** Full reasoning, controls, and the
> eight instrument traps: `Research\face_yaw_verdict_2026-10-03.md`.
>
> ⛔ **A protected-state entry in `Research\WAVE_BRIEF_2026-09-30.md` is REFUTED and must be
> corrected in any document that lists it.** `:41` reads
> `` - `BP_Threat anim graph + saved Walk pins + mesh yaw-180` ``. The **mesh yaw-180** half was
> a **doc claim with no measurement behind it**. A corrected float64 scan found `+180` once and
> **never** `-180`, and 125 commits contain no yaw line for `BP_Threat` or `GNThreat.cpp`. The
> correct statement is the measured one above: the shipped actor sat at its **authored 180**,
> which was a **defect** (270° face azimuth, 90° off his nose to his right), **not** protected
> state to preserve. `WAVE_BRIEF_2026-09-30.md` is **not this lane's file** — reported, not
> edited.
>
> #### 6. `b15fbe9` `04ce2dd` `cc9b89c` `a8b9494` — the eye breath is authored, and **20+ fruitless runs were a paused clock**
>
> **The graph was already time-driven** (two `Time` nodes, two `Sines`, all authored constants
> exact) and the eyes never flickered. Three measured findings, in the order they were found:
>
> | # | Finding | Fix |
> |---|---|---|
> | 1 | **The `Clamp`'s Min and Max were BOTH unconnected**, so `UMaterialExpressionClamp` used its untouched constructor defaults `min 0.0` / `max 1.0` instead of the intended window. Every crest was crushed to **1.0** — measured curve ceiling exactly **1.000**, never 1.2 — making the breath one-sided (1.00 down to 0.77, never up). The bounds were also unreadable: **ten** candidate property spellings all raise on this build. | Wired as **named scalar parameters**: `FlickerMin 0.55`, `FlickerMax 1.45`. Fixes the window *and* makes it verifiable. Cold read: `clamp_connected_count 3` |
> | 2 | **E2's 0.8–1.2 window cannot pass E4's own gate.** Measured in PIE at the window's three static values, base 8.0: displayed **77.647 / 83.163 / 87.968**, so `(max−min)/mean = 0.1241` — below E4's 0.15 floor. The cause is **tonemapper compression, not saturation**: the measured response is **3.41** luma per emissive unit at 8.0 against **26.62** at 0.5, so roughly a third of the authored swing never reaches the screen. **E4's band was written as though displayed luma tracked the multiplier linearly.** | — (a finding about the band, not the asset) |
> | 3 | So the base and amplitude were retuned **from six measured candidates rather than tuned**: base **8.0 → 4.0**, `BreathAmp` **0.2 → 0.42**, period **unchanged at 4.5464 s** (0.22 Hz). Displayed c1 = **0.2948** (middle of the 0.15–0.45 band, robust on both sides), displayed max/min **1.3567 ≤ 1.5** | authored, `eyes_flicker_author_e5_result.json`: `steps: [read_before, params_ready, clamp_wired, numbers_set, saved, verified, done]`, `warnings: []`, `failures: []` |
>
> **Objective #7 "flicker chain wired" is TRUE. Criterion 1 = 0.285, IN BAND.** One variable
> changed — whether the game is paused. Same statistic, same level, same instrument, same
> `EyeEmissive`. Band **0.15–0.45 unchanged**; **no band was widened**
> (`Research\eyes_flicker_time_verdict_2026-10-04.md:79-90`):
>
> | run | clock | `c1` | range /255 | span | in band | `c4` |
> |---|---|---|---|---|---|---|
> | `base` | stopped | **0.02** | 189.1 – 193.0 | 2.0 % | **FAIL** | 1.02 |
> | `lowE` | stopped | **0.04** | 156.3 – 162.0 | 3.6 % | **FAIL** | 1.04 |
> | `lowE2` | stopped | **0.05** | 154.4 – 162.7 | 5.2 % | **FAIL** | 1.04 |
> | `lowE3` | stopped | **0.05** | 154.4 – 162.7 | 5.2 % | **FAIL** | 1.04 |
> | `lowE5` | **running** | **0.31** | 91.3 – 126.8 | 30.9 % | **PASS** | — |
> | `lowE6` | **running** | **0.285** | 93.6 – 126.0 | 28.5 % | **PASS** | **1.346** |
> | `lowE7` | **running** | **0.261** | 99.7 – 131.0 | 26.1 % | **PASS** | **1.314** |
>
> **⛔ THE ROOT CAUSE OF 20+ FRUITLESS RUNS: the game was PAUSED.**
> `GameplayStatics.is_game_paused(world)` returns `True`, and while paused
> (`eyes_flicker_time_verdict_2026-10-04.md:38-40`):
>
> ```
> game_time_first_s : 0.0     game_time_last_s     : 0.0
> game_time_advanced_s : 0.0   real_time_advanced_s : 33.1599
> wall_clock_span_s  : 32.431  game_over_wall_ratio : 0.0
> ```
>
> Game time is pinned at **exactly 0.0 on 30/30 samples** while real time advances 33.16 s over
> a 32.43 s wall span and the renderer keeps producing frames. Both `MaterialExpressionTime`
> nodes carry `override_period=False, period=0.0, **bIgnorePause=False**`, so a pause freezes
> them **by design**: `sin(1.382 × 0) = 0`, the clamp input collapses to the constant `1.0`, and
> the emissive is a constant. **A constant times anything is constant — but the constant was
> the clock, not the graph.**
>
> **The graph IS wired**, proven by input closure via `get_inputs_for_material_expression`:
> `Clamp_0 → [Time_0, Time_1]` · `Add_0/Add_1 → [Time]` · `Sine_0/Sine_1 → [Time]` ·
> `Multiply_0 (const_b 1.382) → [Time]` · `Multiply_1 (const_b 45.87) → [Time]`.
> ⛔ **A first pass at that probe printed `*** ORPHAN ***` and the label was WRONG** — it
> tested reachability in the wrong direction, because `get_inputs_for_material_expression`
> returns a node's **inputs**. The retraction is preserved in the verdict rather than deleted,
> because the false label is the likelier thing for the next reader to copy.
>
> **Two things refuted along the way, kept as refutations:**
> - **`MaterialTime` appears in 0 of the 6 files in `Config\`** — verified this pass by
>   line-hit scan over `DefaultEngine.ini`, `DefaultEditor.ini`, `DefaultGame.ini`,
>   `DefaultDeviceProfiles.ini`, `DefaultInput.ini`, `DefaultScalability.ini`: **0 hits.**
> - ⛔ **`DefaultEngine.ini:857` `bTickWhilePaused=False` is a FALSE LEAD.** It sits inside
>   `[/Script/NavigationSystem.NavigationSystemV1]`, whose header is at **`DefaultEngine.ini:850`**
>   — it is a **navigation** field, not a global pause. Both lines re-read this pass. Quoted
>   alone it sends the next lane after a config freeze that does not exist.
>
> ### 🔴 OPEN — stated as open. Six items, none of them done.
>
> | # | OPEN item | The measurement that says it is open |
> |---:|---|---|
> | 1 | **Emissive headroom — the breath is INVISIBLE even with the clock running.** This is the sharpest one: the criterion passed and the player still would not see it. | At the authored `EyeEmissive = 4.0` (emissive range 2.20–5.80), **30/30** samples read **`coreMax = 251.0`** with **`clipped_px = 1`** (`eyes_flicker_time_verdict_2026-10-04.md:96-98`). Both extremes of the multiplier clip to the same white, so **no breath can be visible in the render at that value even with the clock running.** Probed at `EyeEmissive 0.80`: `box_max 198.3`, all 30 samples `clipped_px = 0`. `GN_Face` was **reverted byte-exact**; per `a8b9494` this is **an owner decision, not a change made here** |
> | 2 | **A clean single-eye E4 verdict is `UNVERIFIED`.** | The single-eye patch is **not stable once he animates**. Un-pausing walks the antagonist **324.63 cm** off spawn, and the locked camera then photographs empty park — caught by *looking at the frame*, which is entirely black. Re-aiming fixed it (drift then 0.93–1.14 cm), but the reproducible numbers are on the **two-eye** statistic the brief had ruled out as the verdict. At **0.23–0.34 samples/cycle** any frequency estimate is `UNRELIABLE` and **none is reported** |
> | 3 | **Cloth is NOT authored.** `a3f2e7b` commits the *author*, not an asset. | `CA_GN_Cloak.uasset` absent; the 5 red tests above. `GN_Cloth.uasset` is a **`UMaterial`** |
> | 4 | **Sequencer camera cuts are still missing.** Carried from the 10-01 measurement and **not re-measured this pass** (`UNVERIFIED` in this lane). | The three cutscenes carry no `MovieSceneCameraCutTrack`, and `animation_toolset.toolsets.sequencer.SequencerTools` returns **"not found"** — a missing toolset, not a broken bridge. Adding the sections requires the Sequencer editor UI or a content-writer pass |
> | 5 | **RT / Path-Tracing / Lumen are not proven user-selectable.** | `Config\DefaultEngine.ini:232` `r.RayTracing=True` is `ECVF_ReadOnly` (its own comment at `:392-397` records the `Error: r.RayTracing is read only!`), and `:240` / `:407` `r.PathTracing=False`. Whether the **settings menu** can move any of them is `UNVERIFIED` — `GNGameUserSettings.cpp` writes Lumen HW RT (`:1068`, `:1075`) but no run in this pass exercised the rows |
> | 6 | **Reflex is live, but whether its preset and mode reach a player is `UNVERIFIED`.** | `Test-Path E:\GNight\Plugins\EpicReflex` → **`False`**, and that is **not a defect**: Reflex reaches this project through **Streamline's `t.Streamline.Reflex.*`** (`DefaultEngine.ini:577-578`), while `r.Streamline.Reflex.*` was the removed Epic plugin's namespace. `Plugins\` holds `StreamlineReflex` + 8 others, re-listed 2026-10-04. What is open is the **user-selectable** half: no run in this pass exercised a settings row, so "Reflex is on for players" is a config claim, not a receipt |
>
> ### ⚠ One uncommitted source change is in the tree, and it is inside the receipt above
>
> `git status --short` shows **` M Source/GrandpaNight\GNMenuSystem.cpp`** (+171 lines) — a
> `gn.night.autoplay` console command that calls `UGNMenuSystem::CloseMenu()` from the **core**
> ticker to dismiss the front end unattended. It is **not** in any of the ten commits, and it
> **was compiled by the 184-test receipt above**: the file's mtime is **2026-10-01 06:49:40**,
> which precedes the suite run at 2026-10-03 21:51:15. So the 179/5 counts above describe the
> tree as it stands, including this change. **It is uncommitted, and it is not this lane's
> file** — recorded here so a reader is not surprised, not edited here. The other four modified
> tracked files (`AUDIO_SOURCES.md`, `GDD.md`, `docs/topic/known-false-claims.md`,
> `Content\GN_Character\antag_eye_mask_4k.uasset`) all carry **2026-10-01** mtimes and predate
> this pass as well.
>
> ### Commits for this pass
>
> `ba7981c` · `ffc5f5c` · `a3f2e7b` · `49dede3` · `66236f2` → `e1b2a49` · `b15fbe9` · `04ce2dd` ·
> `cc9b89c` · `a8b9494`

---

> ## RECEIPT OF 2026-10-02 (art + texture pass) — ⛔ RETIRED BY THE BLOCK ABOVE, KEPT IN FULL
>
> ⛔ **THE ONLY THING THE BLOCK ABOVE RETIRES FROM HERE IS THE TEST COUNTS.** The 178/178 and
> 184/184 pairs below were true of the tree they measured and are **not a regression** — they
> were superseded because `a3f2e7b` added 6 cloth tests on 10-03, three days after this block was
> written. **Current: 184 found / 179 Success / 5 Fail**, and the 5 are all
> `GrandpaNight.Cloth.*`. Everything else in this block — the `Wetness` fix, the six restored
> textures, the resolution measurement, the three traps — **stands unchanged.**
>
> ### Suite re-verified green, and the build is clean *(as of 2026-10-02; the counts are retired, the build rows are not)*
>
> | | | receipt |
> |---|---|---|
> | build, Editor target | `Result: Succeeded`, **0 errors** | `_staging\postart_build.log` |
> | `-nullrhi` population | **178 / 178**, 0 Fail, 0 without verdict | `_staging\testrun_postart_nullrhi.log` |
> | RHI population | **184 / 184**, 0 Fail, 0 without verdict, **6 render tests** | `_staging\testrun_postart_rhi.log` |
> | `-nullrhi` after the texture restore | **178 / 178** | `_staging\testrun_texrestore_nullrhi.log` |
> | RHI after the texture restore | **184 / 184** | `_staging\testrun_texrestore_rhi.log` |
> | art materials force-loaded | **38 / 38**, **0** `Default Material will be used` | `_staging\matverify_after_restore.log` |
>
> The 38/38 is the denominator that makes the 0 mean something; 441 non-material assets were walked
> to reach it. Full LTO remains **UNPROVEN** - unchanged, and the warning below still stands
> verbatim.
>
> ### A wall defect was misdiagnosed for several commits, then found by looking at the frame
>
> `M_Home_Walls` carried `Wetness = 0.70` against `M_Home_Ceiling`'s `0.00`. That difference is
> the control: the ceiling never showed the artifact, and it is the only material-level difference
> between two otherwise identical expression sets. The defect was a **low-frequency blotchy
> specular sheen** - the walls reading as damp, and under the night lighting as crumpled foil.
>
> **One variable changed: `Wetness` 0.70 -> 0.00. Sheen gone, verified by eye** at an identical
> camera pose (`x=330.0 y=-100.0 z=150.0`, `frame_verdict: OK`, `temporal_neutralised: True`,
> mean luminance 48.24). Evidence: `Research/evidence/homedawn_walls_wetness_fixed.png`.
> Full reasoning, including two refuted hypotheses and one instrument that measured the wrong
> thing: `Research/home_walls_wetness_fixed_2026-10-02.md`.
>
> ### The failed re-ingest had silently DOWNSCALED six textures. Now measured, and reverted
>
> Comparing file size against `HEAD`:
>
> | asset | HEAD | after the failed re-ingest | kept |
> |---|---:|---:|---:|
> | `T_Wallpaper002C_NormalDX` | 6 302 433 | 1 760 031 | 28 % |
> | `T_Wallpaper002C_Color` | 3 616 993 | 1 024 575 | 28 % |
> | `T_Fabric031_Roughness` | 2 130 894 | 481 626 | 23 % |
> | `T_Wallpaper002C_Roughness` | 1 584 201 | 495 188 | 31 % |
> | `T_Fabric031_Color` | 6 032 482 | 1 254 775 | 21 % |
> | `T_Fabric031_NormalDX` | 9 660 746 | 2 041 892 | 21 % |
>
> Keeping 21-31 % of the bytes is the area ratio of a **4096 -> 1024** rescale. The re-ingest did
> not fail to resize these - it resized them **in the wrong direction**, on textures that were
> already 3072 and 4096. It printed `OK` thirty-one times because the re-import genuinely
> succeeded: resampling is the importer doing its job, not an error. **All six restored from
> `HEAD`, two orphaned duplicates deleted, `Content/Art` now clean.**
> `Research/reingest_downscaled_six_textures_2026-10-02.md`.
>
> ### "31 of 53 art textures are 32x32" is FALSE, and is now closed by measurement
>
> File size plus BC block format resolves to within one power of two, with no engine internals:
>
> ```
> resolution ~= sqrt( bytes / (bytes_per_texel * (4/3 if mips else 1)) )
> ```
>
> Across **53 art textures** every resolution that fits is 256, 512, 1024, 2048, 3072, 4096.
> **32 fits none.** `T_PaintedPlaster017_NormalDX` is **1024x1024**; `T_Fabric031_NormalDX` is
> **3072x3072**; `T_Fabric031_Color` is **4096x4096**. `README.md:1739-1747` independently
> recorded these sets as 1024x1024 / 1024x512 from the ambientCG 1K-JPG archives and never said
> 32x32 - so the false claim lived only in an accessor and in these notes.
>
> **Consequence: the residual softness in the wall is the normal map's own low-frequency content,
> not its resolution. Re-importing it larger cannot help.** That is the opposite of the
> conclusion that started three commits of work.
> `Research/texture_resolution_CLOSED_2026-10-02.md`.
>
> ### A trap this session paid for twice, now written down
>
> **`git diff --quiet` exits with a status, it prints nothing.** `if ((git diff --quiet -- f)) {}`
> tests the *output*, so it reports a clean file as dirty. Use `$LASTEXITCODE`.
>
> **A gate that greps a log must exclude its own output.** A compile-failure regex matched the
> literal instruction text the script itself printed, and a run with **zero** failures reported
> **1**. Every count is now taken over lines filtered with `-notmatch 'LogPython|GNLog'` before
> anything is counted.
>
> **Build, recompile and save in ONE editor process.** Doing it in two, with a kill in between, as
> a "safety" measure, silently discarded the entire graph edit: the second process faithfully
> saved an unchanged package, returned `True`, and rewrote the `.uasset` with a fresh thumbnail,
> so the byte count and the blob hash both changed while the graph did not. This was the fourth
> instance of one family - **an in-process success reported as a durable result**, alongside
> `e2dde89` (resize claimed, bytes unchanged), the re-ingest (`OK` x31), and a `Wetness` write that
> was never saved. Verify in a fresh process, never in the one that did the work.
>
> ### Commits for this pass
>
> `385cbb8` wall sheen fixed - `ee827a4` six downscaled textures restored - `d05cb73` texture
> resolution closed by measurement - `4681fde` README cross-check and a units-error retraction.
> ## ⚡ RECEIPT OF 2026-10-01 EVENING — ⛔ §0.1 IS **NOT** THE LIVE RECEIPT. RETIRED TWICE.
> >
> > ⛔ **"§0.1 IS THE LIVE RECEIPT AND IT WINS ON EVERY BUILD FACT" is FALSE as of 2026-10-04.**
> > §0.1's LTO reasoning was **REFUTED** and corrected (the 22 libraries were the Editor link's),
> > its DLL figure is retired, and its `.umap` and `Content\` figures are retired. **The live
> > receipt is the 21:34 block at the very top of this file.** What survives from §0.1: the
> > citation rules, the exit-code gap, the MCP contracts, and the `Query`/trap list — the
> > *method*, not the *numbers*.
> >
> > ### The suite was GREEN in both populations on 2026-10-01. That pair is now retired TWICE.
> >
> > It said `Found 161 / 156 Success / 5 Fail`. That was true of the tree it measured and is
> > **retired, not wrong**. Superseded first by the 178/178 + 184/184 pair, and then by
> > **184 found / 179 Success / 5 Fail** on 2026-10-04. Counted from each run's own
> > `Test Completed` lines, same command:
> >
> > | Population | Found | Success | Fail | Receipt |
> > |---|---|---|---|---|
> > | `-nullrhi` | **178** | **178** | **0** | `_staging\testrun_peek_nullrhi.log` |
> > | RHI up | **184** | **184** | **0** | `_staging\testrun_peek_rhi.log` |
> >
> > Reaching green meant fixing **four real product defects** and correcting **six tests that
> > asserted the opposite of their own stated design**. Nothing was silenced or skipped. The
> > command is unchanged and the `+` is load-bearing: `Automation RunTests
> > GrandpaNight+NightWithGrandpa; Quit`. ⛔ **Never pair a count from one population with a
> > delta from the other** — the 6-test gap is the render tests, which under `-nullrhi` are not
> > skipped, they are **never listed**, so they cannot appear in any count.
> >
> > ### Build receipt, 2026-10-01 evening
> >
> > `_staging\b59.log`, `Result: Succeeded`, **0 errors**. Both Editor and Shipping targets last
> > recorded green. ⚠ **Full LTO remains UNPROVEN and warning 1 below stands verbatim** — `/GL`
> > and `/LTCG` are in the flags, but no log line shows LTCG running, and a successful build is
> > not evidence that the link mode did anything.
> >
> > ### The one-token animation fix, now proven in live gameplay
> >
> > `GNThreat.cpp` `UpdateWanderAnimHysteresis` read `WanderMovingSeconds` in the off-delay arm,
> > so the idle accumulator was written and read nowhere and the gate ran at frame rate
> > (**68.97** Idle↔Walk switches/s). Commit `2018c69`. A **full 360 s PIE night on
> > `L_ParkNight` then logged ONE `threat anim play`** where it previously logged 24 829.
> >
> > ### PIE receipts, all four levels — the loop is verified, not asserted
> >
> > Full night each, `Warning: [GNLog]` count **zero on all four**:
> >
> > | Level | Outcome | Cutscene |
> > |---|---|---|
> > | `L_ParkNight` | **Win** `elapsed_s=360.162` | `CS_01_Gate mirrored_events=6` |
> > | `L_FactoryNight` | **Win** `elapsed_s=360.113` | `CS_02_Factory` |
> > | `L_TowerNight` | **Lose** `outcome=Caught elapsed_s=147.125` | none — `cue=<none>` |
> > | `L_HomeDawn` | **Lose** `outcome=Caught elapsed_s=9.843` | `CS_03_Dawn` |
> >
> > Both terminal states are now **observed**, and the loss is a real trigger
> > (`dist_to_threat=198.0cm` against `attack_distance=220.0cm`) with the `GN_Grab` cycle
> > playing, not a scripted ending. **All three Sequencers are proven in PIE.** Tower's outcome
> > is **not deterministic** — a player who never moves can be caught or survive depending on
> > where wander takes the threat — so it must not be reported as a win.
> > Receipt: `Research\evidence\pi_all_levels_2026-10-01.md`.
> >
> > ### ⛔ Sequencer camera cuts are NOT authorable through the MCP bridge — measured
> >
> > The three cutscenes still carry no `MovieSceneCameraCutTrack`. I tried to author one and
> > the toolset is simply not there: `animation_toolset.toolsets.sequencer.SequencerTools`
> > returns **"not found"**, as do `animation_toolset.toolsets.SequencerTools`, `SequencerTools`
> > and `animation_toolset.SequencerTools`. `SequencerCustomBindingTools` **does** load (9
> > tools, including `convert_to_spawnable`), and `load_level` /
> > `get_current_level` / `StartPIE` all work — so this is a missing toolset, not a broken
> > bridge. **Adding the sections still requires the Sequencer editor UI or a content-writer
> > pass.** This is a measured blocker, not an inference.
> >
> > ### ⛔ `EditorStartupMap` silently swallows the map argument
> >
> > `DefaultEngine.ini:2` (`GameDefaultMap`) and `:3` (`EditorStartupMap`) are both
> > `L_ParkNight`. Passing a map on the editor command line is **silently ignored** — measured:
> > the path appeared only in the commandline echo and unrelated `*Factory` class names, and
> > `get_current_level` returned `L_ParkNight` with no error logged. The route that works is
> > `load_level(level_path=…)` followed by a `get_current_level` confirmation.
> > `_staging\run_level_pie.ps1` refuses to start PIE unless they agree.
> >
> > ### ⛔ A log line count is not a measurement of behaviour
> >
> > Recorded so the next agent does not repeat it. I claimed "Tower's Walk animation never
> > plays" from `threat anim play` being logged **once** while Factory logged 25. An
> > instrument refuted it in one run: **73 samples, `live='…_GN_Walk'` 73/73**, `move_idle=0`
> > 69/73, `moving_s` up to 13.000 s against a 0.600 s delay. He walks all night — `PlayAnim`
> > only runs when the gate *flips*, so one line is consistent with continuous walking.
> > Same shape as the `MISMATCH derived=23` count that had to be rewritten to name its keys,
> > and the accent-bar test probing hardcoded column 58. **Record the measurement method next
> > to the claim.**
> >
> > ---
> >
> > ## 🔴 SUPERSEDED TRUTH PASS OF 2026-10-01 (EARLIER, SAME DAY) — §0.1.6 WAS SUPERSEDED AND THE PROJECT WAS NOT GREEN
> >
> > **Nature of that pass.** Documentation lane, **strictly read-only**: no compiler ran, no
> > editor was launched, no UBT invocation was made, no test was run, `Config\` was not modified,
> > no `.umap` was opened or saved. Every number it changed was counted from a log by a command
> > run while writing it. Derivation: `Research\truth_pass_2026-10-01.md`.
> >
> > **What it changed in this file: the test receipt, and nothing else.** §0.1.6 now reads
> > **`Found 161` / 156 Success / 5 Fail**, and the 5 are **real defects, red on purpose**.
> > ⛔ **Do not write "100 tests, 100 pass, 0 fail" anywhere.** It was true of the tree it
> > measured and is retired, not wrong — the same status as every other retired figure in
> > warning 4.
> >
> > **Three more things a later agent must not "fix", found 10-01:**
> > 8. **Do not restore "the night completed to `OnNightSurvived`" as gameplay evidence.**
> >    `L_ParkNight` shipped with no usable `PlayerStart`; the player stood at `(0,0,0)` and both
> >    chases resolved `Captured` in **0.33 s**. **The win resolves on the clock**
> >    (`GrandpaNightGameMode.cpp:950-961`) and a world with no pawn satisfies it. Fixed —
> >    `PlayerStart_1` at (−2500, 4400, 124), receipt `_staging\H_runH_allgn.log`.
> >    `known-false-claims.md` §39.
> >
> >    ⚠ **AMENDED 2026-10-01 EVENING.** The *warning* stands — the clock does resolve a win
> >    with no pawn, and that is why an `OnNightSurvived` line is not on its own gameplay
> >    evidence. But the *current* state is no longer "the park has no pawn": a full PIE night
> >    logs `player=(-2500,4400,100)` in both `chase end` lines, so the pawn is at the authored
> >    start and not a fallback. Cite **both** halves; the pawn is fixed and the caution is not
> >    retired. ⚠ **Factory's pawn is a separate open item** — it logs `(5600,-5600,89)` while
> >    this file records that level's `PlayerStart` at `(2100,-2100,200)`. It spawns (no
> >    `Couldn't spawn Pawn`, no `FindPlayerStart` warning), so it is a position question and
> >    `UNVERIFIED`: re-measure the authored position from the level rather than trust the table.
> > 9. **Do not "fix `AudioMaxChannels=8`."** It is a **concurrent voice limit**, not a speaker
> >    count. The layout ceiling is `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`). The two are
> >    unrelated quantities that share a number, and `DefaultEngine.ini:618-620` calls them
> >    "in agreement". `Research\web_verify_wave_2026-09-30.md:38`, `:40`.
> > 10. **Do not claim `L_HomeDawn` "has no floor".** It measures **418/441 on-mesh at z=0.0**.
> >    The old `no-floor: 1681` came from `project_point_to_navigation`'s `query_extent` defaulting
> >    to `(0,0,0)` — **a zero extent matches nothing**, and the engine's own docstring says so at
> >    `_staging\homecol_final2.json:5`. `known-false-claims.md` §40.
> >
> > **The LTO verdict below is RE-VERIFIED 10-01 and unchanged.** `_staging\b20.log`,
> > `Result: Succeeded`, 0 errors, 01-10 06:14:59 — and a successful build is **not** evidence
> > that the link mode did anything. Warning 1 stands verbatim.
>
> **Nature of the pass that produced §0.1.** Read-only. **No compiler ran, no editor was
> launched, no UBT invocation was made, no test was run, `Config\` was not modified.** Every
> number in §0.1 was read off disk by the command named beside it. What could not be read is in
> **§0.1.10**, not asserted here.
>
> **The previous 4 201-line / 365 752-byte text is not deleted.** It is committed and recoverable
> verbatim — `git show 82b6a00:BUILD_REPORT.md` (commit `82b6a00`, 2026-09-29 18:01:51,
> blob `e8ef899`, 361 555 B). This file is now the receipt; that blob is the archive. Every
> retraction is carried forward visibly, per the project's rule of marking rather than deleting.
>
> **Full verification log for this pass:** `Research/build_report_rewrite_2026-09-30.md`.
> **Full verification log for the 10-01 truth pass:** `Research/truth_pass_2026-10-01.md`.
>
> ### ⚠ FIVE THINGS A LATER AGENT MUST NOT "FIX"
> 1. ~~**Do not claim full LTO.** `/GL` + `/LTCG` are confirmed on the current link; full LTO is
>    **not proven and is not claimed**. It is structurally unavailable against 22 prebuilt engine
>    import libraries. See §0.1.3 — this is the objective's requirement and the report does not
>    pretend to meet it.~~
>
>    **⛔ SUPERSEDED 2026-10-04 — two errors in that paragraph, both now corrected in §0.1.3.**
>    (a) "**not proven**" is too weak: **full LTO is REFUTED**, not merely unproven — the
>    project module *is* whole-program optimised and LTO demonstrably does not span the engine.
>    (b) **The 22 prebuilt engine import libraries belong to the EDITOR link, not Shipping.**
>    Shipping consumes **123** libraries of which **ZERO** are engine modules; engine code
>    arrives as **1 162** `.obj`. Measured 2026-10-04, table in the **top block** (this figure was
>    **1 161** when first measured and grew by one; see §0.1.3).
>    The wording that stands: **"the project module is whole-program optimised; LTO does not span
>    the engine."**
> 2. **Do not write "build exit 0."** No artefact on this machine records a numeric build exit
>    code. `Result: Succeeded` is verified; `$LASTEXITCODE` is not. See §0.1.4.
> 3. **Do not re-assert "the `r.NGX.*` / `r.Streamline.*` cvars are inert dummies."** That claim
>    is itself a **double retraction** (`docs/topic/known-false-claims.md` §6 and §7) and DLSS
>    SR, DLSS RR and Reflex are all confirmed live at `NightWithGrandpa.log:2931` and `:2959`.
>    The Reflex prefix is **`t.`**, not `r.`. See §0.1.8.
> 4. **Do not "restore" 700 416, 701 440, 1 007 616, 1 946 624, 2 075 648 or 2 224 640.** All
>    six are retired, with the verdict for each preserved in §0.1.9. The live figure is
>    **2 452 480 B**. A retired figure is not wrong — it is old.
> 5. **Do not change 5.8.3 to 5.8.2.** This file has said 5.8.3 throughout; every `5.8.2`
>    occurrence in the archived text is a *retraction about* 5.8.2.
>
> ### ⚠ AND TWO THAT ARE NEW SINCE THE ARCHIVED TEXT
> 6. **Do not cite `_staging\testrun_settings_render.log` as a test result.** It is the newest
>    test log on disk and contains **1** `Result={Success}` in 3 096 lines. It is a partial run.
>    The suite receipt is `_staging\testrun_pc.log`. See §0.1.6.
> 7. **Do not describe the audio director or the 44 voice lines as "test-covered."** 16 tests
>    that cover exactly those two areas are **silently skipped** by the project's own test
>    command, because they are rooted at `GrandpaNight.` and the filter says
>    `RunTests NightWithGrandpa`. See §0.1.6 — this is the most consequential finding in this
>    pass.

---

## 0.1 ⭐ THE RECEIPT — 2026-09-30 02:19

### 0.1.1 What is on disk right now

> **⛔ THE EDITOR ROWS BELOW ARE RETIRED — re-measured 2026-10-04.**
> `UnrealEditor-GrandpaNight.dll` is **3 428 864 B**, `mtime 2026-10-04 03:19` → **03.10.2026
> 20:01:05**, alongside `.pdb` **96 292 864**, `GrandpaNightEditor.target` **995 725**, and
> `UnrealEditor.modules` **102**, all at that timestamp. `GrandpaNight-Win64-Shipping.exe` is
> **unchanged** at **180 350 976 B, 30.09.2026 02:09:47** — the Shipping target has not been
> rebuilt since, so the 30.09 receipt below still describes it. The retired-figure chain is
> extended in §0.1.9.

`Get-ChildItem E:\GNight\Binaries\Win64\` — **measured 2026-09-30 02:19**:

| File | Bytes | LastWriteTime |
|---|---|---|
| **`GrandpaNight-Win64-Shipping.exe`** | **180 350 976** | **2026-09-30 02:09:47** |
| `GrandpaNight-Win64-Shipping.pdb` | 268 414 976 | 2026-09-30 02:09:47 |
| `GrandpaNight-Win64-Shipping.target` | 123 602 | 2026-09-30 02:09:48 |
| ~~**`UnrealEditor-GrandpaNight.dll`**~~ | ~~**2 452 480**~~ → **3 428 864** | ~~2026-09-30 02:14:46~~ → **2026-10-03 20:01:05** |
| ~~`UnrealEditor-GrandpaNight.pdb`~~ | ~~85 446 656~~ → **96 292 864** | ~~2026-09-30 02:14:46~~ → **2026-10-03 20:01:05** |
| `UnrealEditor.modules` | 102 | 2026-09-30 02:14:47 → 2026-10-03 20:01:05 |

`UnrealEditor.modules` names exactly one module: `"GrandpaNight": "UnrealEditor-GrandpaNight.dll"`,
`BuildId 55116800`.

**The two builds that produced these, and the log line read for each:**

| | Shipping | Editor |
|---|---|---|
| Command | `UnrealBuildTool.dll GrandpaNight Win64 Shipping -Project=… -WaitMutex -2022` | `UnrealBuildTool.dll GrandpaNightEditor Win64 Development -Project=… -WaitMutex -2022` |
| Receipt | `_staging\build_shipping9.log` | `_staging\build_setrender.log` |
| Link step | `[7/8] Link [x64] GrandpaNight-Win64-Shipping.exe` | `[6/7] Link [x64] UnrealEditor-GrandpaNight.dll` |
| Actions | 8 | 7 |
| Executor time | 43.56 s | 30.99 s |
| Wall time | 46.23 s | 33.11 s |
| **Result** | **`Result: Succeeded`** | **`Result: Succeeded`** |
| Log mtime | 02:09:48 — matches the `.exe` | 02:14:47 — matches the `.dll` |

⚠ `GrandpaNight-Win64-Shipping.lib` (145 682 B) is dated **29.09 22:13:39**, 4 h 56 min
**older** than the `.exe`. The shipping link emitted the executable and the `.target`, not the
import library. Recorded as an artefact-freshness observation; a Shipping game does not consume
an import library at runtime, so this is not asserted as a defect.

⚠ **The two log mtimes matching the binary mtimes is the load-bearing check in this table.**
It is what ties each `Result: Succeeded` to the exact file now on disk rather than to an
earlier build of the same target.

### 0.1.2 Engine and toolchain

**Engine** — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version`, read in full:

```json
{ "MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3,
  "Changelist": 58210709, "CompatibleChangelist": 55116800,
  "IsPromotedBuild": 1, "BranchName": "++UE5+Release-5.8" }
```

✅ **UE 5.8.3, CL 58210709** — confirmed, not assumed.

🚩 **The engine is not in the project directory.** `E:\GNight\Engine\` does not exist. The engine
lives at **`C:\Users\Ignat\UE5.8\UE_5.8\`**. The `Build.version` citation in `AGENTS.md` §1 reads
as project-relative and is not. (Not corrected at source — `AGENTS.md` is not this lane's file.)

**Toolchain** — the `===== Toolchain Information =====` block, identical in both newest build logs:

| Component | Value |
|---|---|
| Compiler | `Using Visual Studio 2022 14.44.35228 toolchain (…\VC\Tools\MSVC\14.44.35207)` |
| SDK | `Windows 10.0.22621.0 SDK (C:\Program Files (x86)\Windows Kits\10)` |
| ISPC | `Intel(r) Implicit SPMD Program Compiler, 1.24.0 (build commit @ 20250404, LLVM 18.1.2)` |
| .NET | `Using bundled DotNet SDK version: 10.0 win-x64` |
| Host | `12 physical cores, 20 logical cores`, `31.74 GB physical`, `UBA Storage capacity 40 GB` |

**clang is not an alternative here and never was.** `.buildfix\build-msvc.ps1:3` carries the
reason: `-2022` selects the VS2022 (MSVC) compiler per `UEBuildWindows.cs CommandLine("-2022")`,
and `:4` is the `Build.bat` invocation it selects. The archived §3.2 established that the
requested clang 23.1.1 **cannot be honoured**; that verdict stands and is not re-litigated here.

### 0.1.3 Optimisation flags — and the honest LTO verdict

Every row re-read this pass, not inherited. The archived citations happened to survive the
rotation intact.

| Flag | Where | Value |
|---|---|---|
| Compile | `Intermediate\…\GrandpaNight.Shared.rsp:21-24` | **`/Ox` `/Ot` `/GF` `/GL`** |
| Compile, also | same `:3`, `:19` | `/Oi`, `/Ob2` |
| Link | `Intermediate\…\UnrealEditor-GrandpaNight.dll.rsp:14` | **`/LTCG`** |
| Link, also | same `:15-16` | `/OPT:NOREF` `/OPT:NOICF` |
| Import lib | `Intermediate\…\UnrealEditor-GrandpaNight.lib.rsp:5` | **`/LTCG`** |
| Permitted | `Source\GrandpaNightEditor.Target.cs:13` | `bAllowLTCG = true;` |
| Permitted | `Source\GrandpaNight.Target.cs:13` | `bAllowLTCG = true;` |

`GrandpaNight.Shared.rsp` LastWrite **27.09 13:18:32**; both link `.rsp` **30.09 02:14:16**.

⚠ **Cite `/Ox`, not `/O2`.** The literal string `/O2` is not on the command line. `/Ox` enables
`/O2`'s whole optimisation set **plus more**, so it is a superset — the archived §1.3a
established this and the earlier inverted claim was already fixed. Writing `/O2` as if it were
on the line would be a second, smaller version of the same class of error this file keeps
retracting.

Also present and unchanged: `bOverrideBuildEnvironment = true` — at
`Source\GrandpaNightEditor.Target.cs:14` **and** `Source\GrandpaNight.Target.cs:25` (the two
files differ in line number; do not assume they match). The Game target was originally missing
it, and UBT refused to build with **zero** compile errors in 0.74 s — the refusal is quoted
verbatim in the comment at `Source\GrandpaNight.Target.cs:14-24`.

#### 🛑 FULL LTO — **REFUTED** (was: "NOT PROVEN, NOT CLAIMED"). Corrected 2026-10-04.

> The objective asks for *"full LTO"*. **This project cannot evidence it, and this report does not
> claim it.** Three measured reasons, not three opinions:
>
> 1. **`bAllowLTCG = true` is permission, not proof.** It lets the link perform LTCG. It says
>    nothing about whether whole-program optimisation happened.
> 2. **No build log contains an `LTCG` or `/GL` line.** All **24** build logs from 30.09 were
>    scanned: **zero hits.** The flag's presence is established from the `.rsp` files, never from
>    a log.
> 3. **The structure forbids it.** The current link consumes **6** project objects against **22
>    prebuilt engine/plugin import libraries** (`UnrealEditor-{Core, CoreUObject, Engine,
>    RenderCore, RHI, Slate, SlateCore, UMG, NavigationSystem, AIModule, GameplayTasks, Json,
>    LevelSequence, MovieScene, MovieSceneTracks, AudioMixer, AudioExtensions, ImageCore,
>    InputCore, EnhancedInput, Niagara, StreamlineDLSSGBlueprint}.lib`). LTCG cannot optimise
>    across an import library's opaque boundary, so "full LTO in the sense an outcome list means
>    it" is not what happens here — and could not be observed if it were.

**⛑ THE THREE REASONS ABOVE ARE RETAINED AS HISTORY AND TWO OF THEM ARE NOW MEASURED WRONG.
The corrected verdict is below; read it instead.**

| Original reason | Status after the 2026-10-04 measurement |
|---|---|
| 1 — "`bAllowLTCG` is permission, not proof" | ✅ **still true** and still the right reason to distrust the flag alone. It is no longer the whole answer, because the `.rsp` files carry more than the flag |
| 2 — "no build log contains an `LTCG` or `/GL` line" | ✅ **still true of the 30.09 logs**, and it remains true that the flag's presence is established from `.rsp`, never from a log. But it was read as evidence *against* LTCG, and that inference is withdrawn — the answer is in the object counts, not in log greps |
| 3 — "**22** prebuilt engine import libraries block it" | ⛔ **WRONG LINK.** Those 22 are the **Editor** link's `UnrealEditor-*.lib`. Measured this pass, the **Shipping** link consumes **123** libraries of which **ZERO** are engine modules, and **1 161** `.obj` — engine code arriving as objects, which is a completely different structure and the actual reason |

**The corrected verdict, with the measurement:**

> **The project module IS whole-program optimised, and LTO does not span the engine.**
>
> 🚨 **RE-MEASURED 2026-10-04 (late). The verdict is unchanged; four of the supporting figures
> MOVED, because the response files were regenerated by 54 commits of rebuilds.** The corrected
> census is in the **top block** of this file and is the one to quote. The figures below are kept
> as the 10-04 measurement, because a superseded count is history, not an error:
>
> | Instrument | 10-04 (below) | **Re-measured (top block)** |
> |---|---:|---:|
> | `.rsp` under `Intermediate\` | 101 | **113** |
> | files containing `/GL` | 25 | **26** |
> | `/Ox` / `/Ot` / `/LTCG` | 25 / 25 / 3 | **25 / 25 / 3** |
> | **`/O2`** | **0** | **0** ✅ unchanged, and it never changes |
> | Shipping link `.rsp` lines | 1 377 | **1 378** |
> | **`.obj` into the Shipping link** | ⛔ 1 161 | **1 162** |
> | `.lib` into the Shipping link | 123 | **123** |
> | engine modules among them | ZERO | **ZERO** ✅ |
> | project objects among the `.obj` | ⛔ 11 | **12** |
> | `.obj` into the **Editor** link | 6 | **11** |
>
> - `/GL` in **25** of the **101** `.rsp` files under `Intermediate\`, all of them under
>   `Intermediate\Build\Win64\x64\`. `/Ox` **25**, `/Ot` **25**, `/LTCG` **3**.
> - **⛔ `/O2` appears in ZERO of the 101.** The optimisation flags are `/Ox /Ot`. **"Whole-program
>   optimised" therefore does not mean `/O2` and must never be quoted as if it did.**
> - The Shipping link response file
>   (`Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`,
>   1 377 lines) carries **1 161** `.obj` and **123** `.lib`, and `/LTCG` once as the link flag.
>   Only **11** of the 1 161 are project objects.
> - **Engine code arrives as those 1 161 `.obj`, not as libraries.** An object is inside the
>   whole-program unit's reach; a prebuilt import library is not. That is the measured boundary.
>
> ⚠ **`UNVERIFIED` in the 10-04 lane: the "35 of 1 161 objects are LTCG" split.** LTCG-ness is
> a per-object compile property and is **not recorded in the link `.rsp`** — the file carries
> `/LTCG` once, as the link flag, and no per-object marker. The 35 / 1 126 figures are
> **inherited**, sourced to `docs\topic\build-and-toolchain.md:79-81`, and are marked rather than
> restated as measured. The 1 161, the 123, the zero engine modules and the zero `/O2` **were**
> measured and stand alone.
>
> ⛔ **The 10-04 `UNVERIFIED` marking is CARRIED FORWARD UNCHANGED, and it now carries a second
> defect.** The split is not re-derivable from the link `.rsp`, **and it sums to 1 161 — the
> retired object count.** Against today's 1 162 it is therefore either stale or one object is
> uncounted. **Do not repair that by arithmetic.** What is proven, and is the whole of the claim,
> is unchanged: `/GL` is on the project's objects, `/LTCG` is on the link steps (Shipping `:15`,
> Editor `:14`), `/O2` is nowhere, and engine code arrives as objects rather than libraries.
> **The bare phrase "full LTO" still must not travel into a summary.**

**What remains genuinely proven, and is the whole of the claim:**
> `/GL` is on the project's objects. `/LTCG` is on the link steps. `Generating code` /
> `Finished generating code` appear **between** the link and `WriteMetadata` in both newest
> logs, which is the linker executing LTCG codegen.

Separately: **full LTO in UE is a runtime configuration concern** (plugin and console-variable
state), not a compile flag. Nothing in this pass observed a runtime configuration, because no
session was run against the current binaries.

> 🚫 **Do not spend a lane trying to achieve full LTO here.** It is not available, because LTO
> cannot reach engine code that arrives as prebuilt objects outside the project module. If the
> outcome requires it, the requirement is unsatisfiable on this architecture and should be
> renegotiated, not re-attempted. **Write it as "the project module is whole-program optimised;
> LTO does not span the engine" — the bare phrase "full LTO" must not travel into a summary.**

### 0.1.4 The build exit code — stated honestly

| Claim | Status |
|---|---|
| Both 30.09 builds produced a working binary | ✅ verified, `Result: Succeeded` |
| A numeric **build** exit code is recorded anywhere | ❌ **NO** |

- The 30.09 builds were **direct `dotnet … UnrealBuildTool.dll` invocations** (each log's second
  line), **not** routed through `Build.bat`.
- `.buildfix\build-msvc.ps1:5` does end `exit $LASTEXITCODE`, so that wrapper *would* propagate
  a numeric code — but **all 24 logs from 30.09 were scanned for `exit code` / `LASTEXITCODE`
  and returned zero hits.**
- 🚩 **And the canonical path discards it anyway.** `_staging\rebuild_and_launch.ps1:16` is
  `$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8` — it
  filters the captured output down to three text patterns and never looks at the code. So the
  project's own rebuild script is the reason no exit code has ever been recorded, not an
  oversight in any one log.
- UBT's own log format does not emit an exit code. The archived §0.12.4 records the same gap for
  the Live Coding mutex failure, where a nonzero result produced **no** numeric code either.

⇒ **This report does not state "exit 0" for any 30.09 build.** The correct statement is
*"the build outcome is green, per the `Result: Succeeded` line quoted in §0.1.1."*

**The one exit-0 receipt on this machine belongs to a different program:**
`_staging\testrun_pc.log:3770` — `**** TEST COMPLETE. EXIT CODE: 0 ****`. That is the automation
controller's code, not UBT's. Do not let the two blur.

### 0.1.5 The 30.09 session — 24 builds, 8 real compile errors, all closed

The archived receipt stopped at 29.09 17:40 and therefore **omitted this session entirely**.
Every `build_*.log` dated 30.09 was read for its `Result:` line: **17 Succeeded, 7 Failed**, and
**every failure is followed by a success**. The 8 distinct errors, all in project source:

| # | Log | Error | Closed by |
|---|---|---|---|
| 1 | `build_renderfix.log` | C2039 `'SetWidgetStyle': is not a member of 'UButton'` — `GNNitCalibrationWidget.inl:149` | `build_renderfix2.log` Succeeded |
| 2 | `build_renderfix3.log` | C2065 `'Title': undeclared identifier` — `GNMenuWidget.cpp:615` | `build_renderfix4.log` Succeeded |
| 3 | `build_menupresent.log` | C2039 `'AddToScreen': is not a member of 'UGNMenuWidget'` — `GrandpaNightGameMode.cpp:376` | `build_menupresent2.log` Succeeded |
| 4 | `build_gate.log` | C2248 `'AGrandpaNightGameMode::ShouldPresentMainMenu': cannot access private member` — `GNMainMenuGateTests.cpp:51` | `build_gate2.log` Succeeded |
| 5 | `build_pause.log` | C2065 `'bShouldPerformFullTickWhenPaused': undeclared identifier` — `GNCharacter.cpp:138` | ↓ same work |
| 6 | `build_pause2.log` | C2248 `'APlayerController::bShouldPerformFullTickWhenPaused': cannot access protected member` — `GNCharacter.cpp:248` | `build_pc.log` Succeeded |
| 7 | `build_pctest.log` | C2039 `'TicksWhilePaused': is not a member of 'APlayerController'` — `GNMainMenuGateTests.cpp:228` | ↓ |
| 8 | `build_pctest2.log` | C2665 `'TestEqual': no overloaded function could convert all the argument types` — `GNMainMenuGateTests.cpp:243` | `build_pctest3.log` Succeeded |

**Errors 5 and 6 are the same defect hit twice** — first as *undeclared*, then as *protected* —
and they are the closest thing this session has to an ABI problem, so they are verified closed
**in source**, not merely in a log:

- `Source\GrandpaNight\Character\GNCharacter.cpp:234-238` — a comment stating the flag is
  deliberately **not** set there, because it is protected on `APlayerController` with no public
  setter, and a derived class may write it.
- `Source\GrandpaNight\GNMenuPlayerController.cpp:15` — `bShouldPerformFullTickWhenPaused = true;`
- `Source\GrandpaNight\GNMenuPlayerController.cpp:19` — `bTicksWhilePaused = bShouldPerformFullTickWhenPaused;`

**One warning survives deliberately.** `build_setrender.log`:
`warning C4996: 'FImageUtils::CompressImageArray': Please use PNGCompressImageArray or
ThumbnailCompressImageArray … otherwise your project will no longer compile`, at
`Tests\GNMenuWidgetRenderTests.cpp:144`. A deprecation, not an error, with a stated future
deadline. Recorded, not patched.

> **The objective's "no compiler/ABI failures" is TRUE of the current state** — the 7 failed
> builds are all in the past and each was fixed, and the newest build of each target is green.
> It is **not** true that the session was failure-free: 8 real compile errors occurred and are
> listed above rather than omitted. A receipt that hides them is the failure mode this project
> has been bitten by repeatedly.

### 0.1.6 Tests — ⛔ **161 found / 156 Success / 5 Fail** — **FIVE TIMES SUPERSEDED**: by the 2026-10-02 receipt, then the 2026-10-04 receipt, then the **late-2026-10-04 receipt**, the **21:34 receipt of 2026-10-04**, and now by the **2026-12-07 truth pass — 270 found / 269 Success / 1 Fail, `-nullrhi`** (E1 re-run)

> ⛔ **SUPERSEDED A THIRD TIME.** The current suite is **206 found / 206 completed / 197 Success /
> 9 Fail** under `-nullrhi` and **212 / 212 / 203 / 9** with RHI up. Both receipts are
> `_staging\testrun_unbreak_nullrhi.log` (`Found 206` at **`:2672`**, exit `-1` at **`:5931`**) and
> `_staging\testrun_unbreak_rhi.log` (`Found 212` at **`:3192`**, exit `-1` at **`:6553`**). The
> counts were **re-derived from the logs on disk in this pass**, after a bounded-retry copy, and
> each population was counted from **its own** `Test Completed` lines. All nine failures are named
> with both populations' line numbers in the top block.
>
> ⛔ **The `212 − 206 = 6` delta is now measured WITHIN that one pair**, which retires the
> cross-run hazard that used to sit in this section: `testrun_b29_nullrhi.log` `Found 123` against
> `testrun_b28_rhi.log` `Found 129` (01-10 00:12) is **retired as the source of the delta**, because
> it paired two different trees thirty minutes apart. The six are **absent under `-nullrhi`, not
> skipped**, so they cannot appear in any `-nullrhi` count. **Never pair a count from one
> population with a delta from the other** — the rule stands; only this instance of its violation
> is closed.
>
> ⚠ **The nine are a different nine from the five the block above names, and three of them are new
> non-cloth reds.** Six are `GrandpaNight.Cloth.*` (one cause: `CA_GN_Cloak.uasset` is a **5 279 B**
> stub). The other three — `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`,
> `Menu.Widget.EveryStringHasARussianTranslation`, `Menu.Widget.RowValueColumnCannotOverdrawItsLabel`
> — are **identical in both populations**, so they are product and not harness, and they are
> **undiagnosed in this pass**.

> ⛔ **SUPERSEDED 2026-10-04.** The suite was then **184 found / 184 completed /
> 179 Success / 5 Fail / 0 without a verdict**, receipt
> `_staging\testrun_yawcorrect_nullrhi.log` — `Found 184` at **`:2673`**, exit `-1` at
> **`:5521`**. **The 5 failures are a different 5 from the ones listed below**, and the change is
> *not* a regression: `a3f2e7b` added 6 cloth tests, so `-nullrhi` found 178 + 6 = 184, and five
> of the new six are **red by design** because `CA_GN_Cloak.uasset` does not exist. Enumerated
> by name and by log line in the 10-04 block:
> `AssetHasSimulationData` `:3384` · `AssetIsAClothAssetNotAMaterial` `:3395` ·
> `CensusFailsLoudlyOnAMaterial` `:3409` · `PinMaskRoundTrips` `:3424` ·
> `SuspensionFlagRoundTrips` `:3445`. `Tests\GNClothAssetTests.cpp:72` names the absent asset.
> **The five gameplay-characterisation failures listed further down were all fixed by `99099cf`
> and are no longer red.**

> **This section was rewritten 2026-09-30 at 16:00.** The `68/68` below was never
> 68 of the whole suite: `Automation RunTests NightWithGrandpa` filters on the leading
> path segment, so the 16 tests rooted at `GrandpaNight.` were silently skipped and the
> number was presented as the total. The command now carries the `+` separator. **The `+` fix
> held — and the count it revealed is no longer green.**
>
> ⛔ **REWRITTEN AGAIN 2026-10-01, documentation lane, read-only. No compiler ran, no test ran,
> no editor was launched.** The numbers below are counted from log lines by a command run while
> writing this file, not inherited. Full derivation: `Research\truth_pass_2026-10-01.md` §8.

**The current run. The suite is NOT green, and that is correct.** `_staging\testrun_wave_full.log`
(721 127 B, 5 077 lines, mtime 2026-10-01 00:36:17). Counted with
`[System.IO.File]::ReadAllLines` — **lines**, never `.Matches.Count`, never
`Measure-Object -Line`:

| Measure | Value |
|---|---|
| `Found N automation tests` | **161**, on `'GrandpaNight+NightWithGrandpa'` — **L913** |
| `Result={Success}` lines | **156** |
| `Result={Fail}` lines | **5** |
| Tests completed without a verdict | **0** |
| The automation exit code | `-1` — **UE's expected non-zero exit *because* tests failed**, not an abort |
| Invocation | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` |

**The 5 failures are real defects, red on purpose.** They are the characterisation tests the
four gameplay lanes wrote on 30.09, authored as `TestFalse`/`TestEqual` against today's values
so that **fixing the level turns the test red and forces the finding to be rewritten rather than
silently invalidated** (`gameplay_park_2026-09-30.md` §5.1). Three of the four lanes shipped
tests that fail on arrival, by design:

| Line in `testrun_wave_full.log` | Test path |
|---:|---|
| 3501 | `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` |
| 3579 | `NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` |
| 4525 | `NightWithGrandpa.Home.Assets.StairwellSpineIsNotAuthored` |
| 4645 | `NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured` |
| 5042 | `NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` |

**The 6-test RHI delta is measured on a DIFFERENT pair, and must not be fused to this one.**
`_staging\testrun_b29_nullrhi.log:730` `Found 123` (123 Success, 0 Fail) against
`_staging\testrun_b28_rhi.log:838` `Found 129` (127 Success, 2 Fail) — difference of exactly 6,
the render tests, which under `-nullrhi` are **not skipped but never listed**, so they cannot
appear in any count. ⛔ **There is no RHI-up run of the 161-test build on disk.** Pairing a count
from one run with a delta from another is the `known-false-claims.md` §2.4 hazard wearing a lab
coat; `testrun_wave_full.log` is 01-10 00:36 and the 123/129 pair is 01-10 00:12 — different
trees, thirty minutes apart.

**The 30.09 history is retained below, unchanged.** `100/100 green` was true of the tree it
measured and is now false of the project. It is not a wrong number; it is a retired one — see
warning 4's rule, applied to tests.

<details><summary>The superseded 100/100 receipt, retained in full (30.09 16:00)</summary>

**The green run.** `_staging\testrun_full_100.log`. Counted with
`[System.IO.File]::ReadAllLines`:

| Measure | Value |
|---|---|
| `Found N automation tests` | **100**, on `'GrandpaNight+NightWithGrandpa'` |
| `Result={Success}` lines | **100** |
| `Result={Fail` lines | **0** |
| Tests completed without a verdict | **0** |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** |
| Invocation | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` |

</details>

**The command line is the finding, and it never changed.** `NightWithGrandpa` alone silently
skips a sixth of the suite and reports success. Both roots are required:

```powershell
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```

**The last two tests to go green were wrong, not the product.** `MixerStateDump`
carried `if (TestFalse(...)) { continue; }` — and `TestFalse` returns true when the
assertion *passes*, so the guard skipped every real assertion exactly when the line
was found. Behind it sat a genuine **data race**: `FOutputDeviceRedirector` delivers
on another thread while the test read an unsynchronised `TArray<FString>`. Fixed
with an `FCriticalSection` plus accessors — and then, because a lock makes each read
consistent without making two reads simultaneous, a **bounded wait** for the
asynchronous sink. `SpatialToggle` asserted arithmetic that cannot hold (240
alternating calls end on `Index 239`, odd, so the value written last is *false*) and
separately demanded that an explicit `SetSpatializationEnabled(true)` leave a cvar
holding `0` — a contract no settings toggle can honour, since the menu row calls it
with the value the player chose. The product was right in both cases; the tests were
corrected, and a discriminating check added that fails a cached implementation.

<details>
<summary>Superseded: the earlier 68/68 run and the 17 never executed</summary>

**The green run.** `_staging\testrun_pc.log` — 524 808 B, 3 772 lines, opens
`Log file open, 09/30/26 02:04:36`. Counted with `[System.IO.File]::ReadAllLines`:

| Measure | Value | Line |
|---|---|---|
| `Result={Success}` lines | **68** | — |
| `Result={Fail` lines | **0** | — |
| **The engine's own count** | **`Found 68 automation tests based on 'NightWithGrandpa'`** | `:2680` |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** | `:3770` |
| Invocation | `-ExecCmds="Automation RunTests NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` | `:33`, `:2645` |

All 68 names are unique, across **16 suites**: `GNNit.TransferFunctions` 10 · `GNFearTools.Battery` 8 ·
`Calibration.Widget` 7 · `Menu.Widget` 6 · `GNTerminal` 5 · `GNNit.Clamping` 4 · `GNNit.Robustness` 4 ·
`GNThreat.Collision` 4 · `GNChase.{Beats,Noise,Stamina}` 3 each · `GNFearTools.Abilities` 3 ·
`GNNit.Measurement` 3 · `Menu.Gate` 3 · `GNChase.Geometry` 1 · `GNFearTools.Noise` 1.

**Progression across the session** — same counting method:

| Log | Time | Success | Fail |
|---|---|---|---|
| `testrun_full_65.log` | 00:27:50 | 63 | **2** |
| `testrun_nullrhi_final.log` | 00:34:24 | 65 | 0 |
| `testrun_gate.log` | 01:07:02 | 66 | 0 |
| `testrun_playloop.log` | 01:25:48 | 67 | 0 |
| **`testrun_pc.log`** | **02:05:23** | **68** | **0** |
| `testrun_settings_render.log` | 02:19:40 | **1** | 0 |

⛔ **`testrun_settings_render.log` is NOT a suite result** — 1 success in 3 096 lines. A
partial run. Never cite it as a suite outcome.

#### 🛔 THE FINDING (as it stood): 17 of 85 declared tests had never executed

**The green run.** `_staging\testrun_pc.log` — 524 808 B, 3 772 lines, opens
`Log file open, 09/30/26 02:04:36`. Counted with `[System.IO.File]::ReadAllLines`:

| Measure | Value | Line |
|---|---|---|
| `Result={Success}` lines | **68** | — |
| `Result={Fail` lines | **0** | — |
| **The engine's own count** | **`Found 68 automation tests based on 'NightWithGrandpa'`** | `:2680` |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** | `:3770` |
| Invocation | `-ExecCmds="Automation RunTests NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` | `:33`, `:2645` |

All 68 names are unique, across **16 suites**: `GNNit.TransferFunctions` 10 · `GNFearTools.Battery` 8 ·
`Calibration.Widget` 7 · `Menu.Widget` 6 · `GNTerminal` 5 · `GNNit.Clamping` 4 · `GNNit.Robustness` 4 ·
`GNThreat.Collision` 4 · `GNChase.{Beats,Noise,Stamina}` 3 each · `GNFearTools.Abilities` 3 ·
`GNNit.Measurement` 3 · `Menu.Gate` 3 · `GNChase.Geometry` 1 · `GNFearTools.Noise` 1.

**Progression across the session** — same counting method:

| Log | Time | Success | Fail |
|---|---|---|---|
| `testrun_full_65.log` | 00:27:50 | 63 | **2** |
| `testrun_nullrhi_final.log` | 00:34:24 | 65 | 0 |
| `testrun_gate.log` | 01:07:02 | 66 | 0 |
| `testrun_playloop.log` | 01:25:58 | 67 | 0 |
| **`testrun_pc.log`** | **02:05:23** | **68** | **0** |
| `testrun_settings_render.log` | 02:19:40 | **1** | 0 |

⛔ **`testrun_settings_render.log` is the newest test log and is NOT a suite result** — 1 success
in 3 096 lines. A partial run. Never cite it as a suite outcome.
⚠ `testrun_full_65.log` records a **2-failure** run that was then fixed; the fix is evidenced by
the 65 → 66 → 67 → 68 runs that follow. The two failures are not itemised in this pass.

#### 🛔 THE FINDING: 17 of 85 declared tests have never executed

Every real `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declaration was extracted from
`Source\GrandpaNight\Tests\*.cpp` (the path string is on the line **after** the macro; comment
lines excluded — see the instrument note below):

- **85** declarations across **11** `.cpp` test files.
- **69** rooted at `NightWithGrandpa.`
- **16** rooted at **`GrandpaNight.`** — a different root.

`Automation RunTests NightWithGrandpa` filters on the leading path segment, so **those 16 are
silently skipped and have never run under the project's documented test command**:

| Suite | Count | Source file |
|---|---|---|
| `GrandpaNight.Audio.{EnumMirror, FootstepRateLimit, SurfaceVariants, VoiceIsolation, ClipInventory, MixerArc, MixerStateDump, SpatialToggle}` | 8 | `GNAudioDirectorTests.cpp` |
| `GrandpaNight.Voice.{ManifestIsWellFormed, AllFortyFourIdsResolve, RuEnMappingIsBijectiveAndTotal, AllFilesArePcm16Mono48k, SubtitleWindowWithinAudio, SetLanguageFlipsResolutionAndIsIdempotent, BadIdAndMissingFileAreRefused, MidPlaybackLanguageSwitchKeepsLineId}` | 8 | `GNSubtitleTests.cpp` |

This is not bookkeeping. Those 16 cover **exactly** the two areas the project reports on
confidently — the 61-clip audio director, and the 44 voice lines plus subtitles. **Any claim
that those areas are test-covered is unsupported by the run on disk.** Closing action is one
command: `Automation RunTests GrandpaNight; Quit`, or run both roots.

The 17th never-run test is different and benign:
**`NightWithGrandpa.Menu.Widget.SettingsRenders`** (`GNMenuWidgetRenderTests.cpp`, file mtime
**30.09 02:14:04**) was declared **after** the 02:05:23 run and compiled in at 02:14:46. It has
never been run at all. A re-run should report **69**.

⚠ **`-nullrhi` caveat:** the run used `-nullrhi`, so the two widget *pixel* tests
(`Menu.Widget.RendersPixels`, `Calibration.Widget.RendersThePatch`) executed without a real
RHI. They are inside the 68; they are not evidence about rendered output.

⚠ **`_staging\test_names.txt` reads 68 lines — that is a coincidence, not a roster.** The file
is dated **28.09 12:38:28**, which is **37.6 h older** than the newest test file
(`GNMenuWidgetRenderTests.cpp`, 30.09 02:14:04), against **85** real declarations. The number
matching the run count makes it look current. It is not, and the archived §0.0.4 already warned
about it.

> **Instrument warning, because it nearly produced a false number in this pass.** A naive
> count of `IMPLEMENT_SIMPLE_AUTOMATION_TEST` across the test files returns **100**, not 85 —
> the files document the macro in their own header comments and 15 hits were assumed to be
> comment lines. That assumption was **wrong**, and the engine has settled it: the
> authoritative count is whatever `Found N automation tests` reports, and at 16:00 on
> 30.09 it reported **100**.
>
> The 15 were never miscounts. Tests were **added** during this session — 8 for the new
> `GNLoadingScreen` (`NightWithGrandpa.Loading.Widget.*`) and 7 more across the menu
> contract and render suites (`SettingsBackRowNavigatesInsteadOfCycling`,
> `SettingsLastRowIsBackAndSaysSo`, `SettingsPageEnumeratesEveryRow`,
> `SettingsRowHasAValueColumn`, `SettingsRowsCarryValues`,
> `MainHoverRendersTheAnimatedState`, `RowCarriesItsOwnAction`,
> `RowAppearanceFollowsItsState`, `TextComesFromTheEnums`). 85 + 15 = 100.
>
> **The transferable rule: the engine's own `Found N` is the count. A regex over source is
> a claim about source.** The retired `test_names.txt` that "reads 68 lines" is the same
> failure — a number that matches the run count and is 37 h stale.

</details>

### 0.1.6a The command that must be used from now on

```powershell
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
Start-Process $exe -ArgumentList `
  'E:\GNight\NightWithGrandpa.uproject -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi -log -abslog=E:\GNight\_staging\testrun_full_100.log' `
  -WorkingDirectory 'E:\GNight' -PassThru -WindowStyle Hidden
```

⚠ **The `+` is load-bearing.** `Automation RunTests NightWithGrandpa` is a *prefix* filter
and returns exit code 0 while skipping a sixth of the suite. A green run on the wrong
root is indistinguishable from a green run on the whole thing, which is exactly how
`68/68` was carried for a session.

⚠ **`-nullrhi` caveat still applies.** The widget *pixel* tests
(`Menu.Widget.RendersPixels`, `Calibration.Widget.RendersThePatch`,
`Loading.Widget.RendersWithMeasuredContrast`, `Menu.Widget.RowPaletteMeetsWCAAG`) execute
without a real RHI. They are inside the 100; they are **not** evidence about rendered
output. Re-run with `-RenderOffscreen` for those.

### 0.1.7 Content on disk

> **⛔ THE `Content\` TOTALS BELOW ARE RETIRED — re-measured 2026-10-04.**
> `Get-ChildItem E:\GNight\Content -Recurse` now returns **642 `.uasset`** and **4 `.umap`**,
> against the **306** recorded on 30.09. Per directory, measured this pass:
> **`Art` 479** (was 143), **`Audio` 78** (unchanged), **`Audio_Lossy` 61** (unchanged),
> **`GN_Character` 21** (unchanged), **`GrandpaNight` 3** (unchanged). The growth is entirely in
> `Art\` — the ambientCG / Poly Haven ingest of 2026-10-01/02. **The 306 is not wrong; it is old.**
> ⚠ **Do not copy a `Content\` count out of a document without re-running the command** — this
> is the same rotation trap as the DLL and `.umap` chains, and it has now fired three times in
> three different tables.
>
> ⚠ **`GN_Character` is 21 and `CA_GN_Cloak.uasset` is NOT among them.** The directory holds
> `GN_Cloth.uasset` (13 797 B), which is a **`UMaterial`**, not a cloth asset. Verified by
> directory listing, 2026-10-04.

`Get-ChildItem E:\GNight\Content -Recurse` — **306 `.uasset`**, **4 `.umap`** *(measured 2026-09-30 02:19; see the retirement note above)*.

| Path | `.uasset` |
|---|---|
| `Art` | 143 *(→ 479)* — incl. `Factory` 11, `Park` 5, `Home` 20, `Tower` 18, `PH_Props` 10, `PH_Industrial` 10, `LevelMats` 26, `Foliage` 1, ambientCG 5+5+5 |
| `Audio` | **78** — SFX 49 + Music 12 + Reverb 9 + Attenuation 4 + MetaSound 4 |
| `Audio_Lossy` | 61 — SFX 49 + Music 12 (OPUS mirror) |
| `GN_Character` | 21 — Grandpa mesh, skeleton, PhysicsAsset, 4 AnimSequences, `BP_Threat` |
| `GrandpaNight` | 3 — `CS_01_Gate`, `CS_02_Factory`, `CS_03_Dawn` |

| Map | Bytes | Written |
|---|---|---|
| `L_ParkNight.umap` | 216 250 | 29.09 21:06:52 |
| `L_FactoryNight.umap` | 263 119 | 29.09 21:06:52 |
| `L_TowerNight.umap` | 156 333 | 29.09 21:06:52 |
| `L_HomeDawn.umap` | 145 245 | 29.09 21:06:52 |

All four levels exist and were re-saved together. ✅ This **confirms** the archived §0.0.3
finding that refuted "2 of 4 levels", and it **retires** that section's older per-map byte counts
(`L_ParkNight` 191 663 → 216 250, `L_FactoryNight` 342 988 → 263 119, `L_TowerNight` 109 063 →
156 333, `L_HomeDawn` 102 542 → 145 245).

### 0.1.8 DLSS / Reflex / Streamline — current truth

Re-verified this pass with **fresh line numbers** in the current
`Saved\Logs\NightWithGrandpa.log` (3 259 lines, opens `Log file open, 09/29/26 23:48:34`).

| Fact | Line | Text |
|---|---|---|
| RHI / feature level | `:549` `:550` | `Using Default RHI: D3D12` · `Using Highest Feature Level of D3D12: SM6` |
| Adapter | `:555` | `NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, …)` |
| Streamline plugin | `:573` | `Loaded Streamline plugin version 8.8.0-SL2.14.1` |
| Streamline SDK | `:1525` | `Streamline v2.14.1.98614dad6 … host SDK v2.14.1` |
| **DLSS SR + RR live** | **`:2931`** | `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` |
| DLSS editor module | `:2938` | `LogDLSSEditor: DLSS supported DLSS-SR=1, DLSS-RR=1` |
| **Reflex live** | **`:2959`** | `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| Features loaded | `:1709-1710` | `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` |
| **DLSS-G declined** | **`:1553`** | `Disabling DLSS-G since it is not supported on current hardware` |
| Why | `:1554` | `Loaded plugin 'sl.dlss_g' … adapter mask 0x0` (cf. `sl.reflex … adapter mask 0x1` at `:1560`) |
| Denial record | `:1644` | `Feature dlssg, denial value 0 for Cms ID 86aa7b4` |

**Preset letters, verified from plugin source rather than from the ini's own comment:**
`E:\GNight\Plugins\DLSS\Source\DLSS\Public\DLSSSettings.h:43` → `L=12`;
same file `:61` → `F=6`. Against `Config\DefaultEngine.ini:495` `r.NGX.DLSS.Preset=12` and
`:500` `r.NGX.DLSSRR.Preset=6`, that resolves to **SR Preset L** and **RR Preset F**. ✅

**Config** (read-only; `Config\` not modified): `:485` `r.NGX.DLSS.Enable=1` · `:495` Preset 12 ·
`:500` RR Preset 6 · `:502` `DenoiserMode=1` · `:503` `BuiltInDenoiserOverride=0` · `:536`
`r.Streamline.DLSSG.Enable=1` · `:543` `FramesToGenerate=2` · `:547` `DynamicResolutionMode=0` ·
`:556` `r.Streamline.UnregisterReflexPlugin=0` · **`:577-578` `t.Streamline.Reflex.Enable=1` /
`.Mode=1`** · `:585-586` `bEnableDLSSInEditorViewports=True`,
`bEnableDLSSInPlayInEditorViewports=True`.

**Plugins installed** (`E:\GNight\Plugins\`, re-listed 2026-10-04 — 9 directories, matching this
list exactly): `DLSS`, `Streamline`, `StreamlineCore`, `StreamlineDLSSG`, `StreamlineReflex`,
`StreamlineNGXCommon`, `StreamlineDeepDVC`, `NIS`, `DLSSMoviePipelineSupport`.

> ⚠ **`Plugins\EpicReflex` does NOT exist** — `Test-Path E:\GNight\Plugins\EpicReflex` returns
> **`False`** (2026-10-04). This is consistent with the retraction above rather than a second
> defect: Reflex reaches this project through **Streamline's `t.Streamline.Reflex.*`**, and the
> Epic plugin's `r.Streamline.Reflex.*` namespace is not part of this install. **Do not list the
> Epic Reflex plugin as a missing mount** — it was never the mechanism here. What *is* open is
> the reverse direction: whether the shipped Reflex **preset and mode** reach the player through
> a settings row, which is `UNVERIFIED` and appears in the 10-04 OPEN list.

#### ⛔ RETRACTED — twice, independently. Read before touching any DLSS claim.

> ~~**"The `r.NGX.*` / `r.Streamline.*` cvars are inert dummies."**~~
>
> **RETRACTED.** `docs/topic/known-false-claims.md` §6 and §7. The Streamline plugin family is
> installed and mounted; DLSS SR and RR are reported supported at `:2931`; Reflex reports
> `lowLatencyAvailable=1` at `:2959`. Two independent corrections:
> 1. **The Reflex prefix is `t.`, not `r.`** — `r.Streamline.Reflex.*` was the removed Epic
>    plugin's namespace and does not exist in this install (`DefaultEngine.ini:577-578`).
> 2. **`deferred - dummy variable created` means the write is DEFERRED, not dead.** The value
>    and its `SetBy` priority are held by a dummy variable and applied later. Reading it as
>    "inert" is what produced the original false claim.
>
> **Frame Generation is a separate, opposite verdict:** it is **hardware-gated and declined on
> this machine** (`:1553`, `adapter mask 0x0` at `:1554`). That is a *hardware* refusal. It is
> **not** inertness, and the two must never be conflated — conflating them is how the original
> error happened.

⚠ **The log above predates the current binaries.** Its session opened **29.09 23:48:34**; the
current DLL is **30.09 02:14:46**. It is the newest DLSS/Reflex evidence on disk and it is
**not** evidence about the current DLL.

`UNVERIFIED`: the precise reason DLSS-G is refused — hardware generation vs driver vs OS — is not
in the log. The RTX 3070 is Ada and `adapter mask 0x0` is what the log actually says. The
"Ada-only" framing is **not** confirmable from these artefacts and is not asserted here.

### 0.1.9 The retired-figure chain — every DLL size this project has ever printed

Extended, never reset. A retired figure is not wrong, it is old.

| Figure | Date | Verdict |
|---|---|---|
| 459 264 | 2026-09-25 21:25:39 | **RETIRED** — archived §1.1, pre-`BP_Threat` |
| 700 416 | 2026-09-26 13:41:18 | **RETIRED** — archived §0.1. Real once, via `_staging\rebuild_and_launch.ps1:21`. |
| 701 440 | — | **RETIRED — do not cite, ever.** Unsourced: 9 repo hits, every one a document *about* the number (archived §0.11.1). |
| 1 007 616 | 2026-09-27 14:33:13 | **RETIRED** — briefing-supplied, never measured (archived §0.12.2). |
| 1 946 624 | 2026-09-29 03:37:16 | **RETIRED** — real and measured, superseded 4 h later. |
| 2 075 648 | 2026-09-29 07:39:25 | **RETIRED** — real and measured, superseded the same day. |
| 2 224 640 | 2026-09-29 17:34:12 | **RETIRED 2026-09-30** — the archived §0.17.2 "live" figure. |
| 2 452 480 | 2026-09-30 02:14:46 | **RETIRED 2026-10-04** — real and measured, superseded by four days of rebuilds. |
| 3 428 864 | 2026-10-03 20:01:05 | **RETIRED 2026-10-04 (late)** — real and measured, superseded by ~19 h of rebuilds. |
| **3 944 960** | **2026-10-04 15:23:08** | **CURRENT — measured 2026-10-04 (late)**, `Get-Item` |

> 🚨 **These rows rotate on every rebuild.** Do not copy a number out of this table without
> running: `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select-Object
> Length, LastWriteTime`. **Nine figures are now retired.**
>
> ⚠ **The chain rotated three times in four days** (2 224 640 → 2 452 480 → 3 428 864) and the
> report recorded only the first step for a week. That is the argument for the standing rule
> below, not against it: **a live figure is only true on the day it was measured, and a document
> that calls one "CURRENT" without a date is lying by construction.**
>
> 🚨 **AND IT ROTATED TWICE INSIDE THIS PASS, WHICH IS THE STRONGEST ARGUMENT IN THE FILE.**
> Read at **14:29:35** the Editor DLL was **3 941 376 B**. Re-read at **15:23:08** it was
> **3 944 960 B** — a different number, 3 584 B apart, for the same path, twenty minutes later,
> with no build in between that this lane ran. **Both readings were real; neither was wrong; only
> one of them is current.** Any document — including this one — that quotes a live binary size
> without its timestamp is quoting a number that was true for a window and is now a historical
> fact. `GrandpaNightEditor.target` and `UnrealEditor.modules` carry the same **15:23:08** mtime,
> so the whole Editor module was relinked at that moment.

**The current link's object list — 6 objects** (was 5 in archived §0.17.5, 9 in §0.0.2),
from `UnrealEditor-GrandpaNight.dll.rsp:44-49`:

```
SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h.obj
Module.GrandpaNight.1.cpp.obj      Module.GrandpaNight.2.cpp.obj
Module.GrandpaNight.3.cpp.obj      Module.GrandpaNight.4.cpp.obj
GNMenuWidgetRenderTests.cpp.obj
```

`Module.GrandpaNight.4.cpp.obj` is new — a fourth unity blob from the 30.09 source growth.

> 🚨 **That list is now doubly stale, and the correction is in the top block.** Re-measured
> 2026-10-04 (late) from the regenerated
> `Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\UnrealEditor-GrandpaNight.dll.rsp`
> (**115 lines, mtime 04.10.2026 15:22:40**): the Editor link now carries **11** objects, not 6 —
> **eight** `Module.GrandpaNight.N.cpp.obj` unity blobs (`:46`-`:53`), plus
> `GNMenuWidget.cpp.obj` (`:54`) and `GNMenuWidgetTests.cpp.obj` (`:55`), over
> `SharedPCH.UnrealEd…` (`:45`). `/LTCG` is at **`:14`**; `/O2` and `/GL` appear **nowhere** in the
> link response file, which is expected — `/GL` is a compile flag, not a link flag.
> The **Shipping** link's counts were measured in the same pass and are in the top block
> (**1 162** `.obj`, **123** `.lib`, **zero** engine modules, **12** project objects).

### 0.1.10 `UNVERIFIED` register — this pass

Nothing below is asserted anywhere in §0.1. Each item names its closing action.

| # | Item | Closing action |
|---|---|---|
| 1 | ~~**Full LTO.** `/GL` + `/LTCG` confirmed; whole-program LTO neither proven nor available against 22 import libraries.~~ **⛔ CORRECTED 2026-10-04: not `UNVERIFIED` — REFUTED, and the 22 belongs to the EDITOR link.** The honest claim is *"the project module is whole-program optimised; LTO does not span the engine"*, from **1 161** Shipping `.obj` / **123** libs / **zero** engine modules, all measured. | **Unclosable on this architecture.** Renegotiate the requirement; do not re-attempt. ⚠ The **35-of-1 161** per-object LTCG split remains `UNVERIFIED` here — it is not recorded in the link `.rsp`. |
| 2 | **Numeric build exit code.** Not recorded in any of the 24 logs from 30.09, and `rebuild_and_launch.ps1:16` filters the code away by design. | Emit `$LASTEXITCODE` on its own line in `rebuild_and_launch.ps1`. **⛔ RE-CHECKED 2026-10-04 (late) and STILL OPEN — this is the item most likely to be closed by mistake.** The two newest Shipping logs were read in full: `unbreak_shipping_build2.log` (36 lines) and `build_shipping_final.log` (63 lines). **Neither records a numeric exit code.** Both end at `Result: Succeeded` / `Total execution time: …`. **"Shipping exits 0" is therefore not a claim this file can make**, and the top block states the receipt as `Result: Succeeded` for exactly that reason. |
| 3 | **16 `GrandpaNight.*` tests never executed** (8 audio, 8 voice/subtitle) — silently skipped by the documented run command. | `Automation Runtests GrandpaNight; Quit`, or run both roots. **One command.** |
| 4 | **`NightWithGrandpa.Menu.Widget.SettingsRenders` never executed** — declared after the last run. | Re-run the suite; expect 69. |
| 5 | **DLSS/Reflex runtime evidence predates the current DLL** by ~9 h. | One PIE or render session on the 30.09 binaries. |
| 6 | **Why DLSS-G is refused** (hardware vs driver vs OS). The "Ada-only" framing is unconfirmed. | Read the Streamline feature-support probe output with `LogStreamlineAPI=VeryVerbose` (`DefaultEngine.ini:594-596`). |
| 7 | **The 2 failures in `testrun_full_65.log`** are recorded as fixed but not itemised. | Read that log's `Result={Fail` lines. |
| 8 | **`GrandpaNight-Win64-Shipping.lib` older than its `.exe`** by 4 h 56 min. | Confirm whether Shipping should emit an import lib. Low value. |
| 9 | **Widget pixel tests ran under `-nullrhi`**, so they are not evidence about rendered output. | Re-run without `-nullrhi`. |
| 10 | **No PIE session has run against the 30.09 binaries.** The newest `Saved\Logs\NightWithGrandpa.log` is from 29.09 23:48. | One PIE on `L_ParkNight` — cheapest gap in this register. |
| 11 | **Source census drift.** 18 `.cpp` + 19 `.h` in the module (37 files, excluding `Tests\`) and 11 `.cpp` + 1 `.h` in `Tests\`. The archived §0.0.4 figures ("14 `.cpp` + 15 `.h`", "7 `.cpp` + 1 `.h`") are superseded. | — informational. |
| 12 | **`test_names.txt` is stale** (28.09 12:38:28, 68 lines, 37.6 h behind the newest test file, 85 real declarations) and its count coincidentally equals the run count. | Re-enumerate. Do not cite as a roster. |

### 0.1.10b `UNVERIFIED` register — added by the 2026-10-01 truth pass

Added to §0.1.10, not merged into it. Full context: `Research\truth_pass_2026-10-01.md` §11.

| # | Item | Closing action |
|---|---|---|
| 13 | Whether the GameMode now **accepts** `L_HomeDawn`'s `PlayerStart_0` at z=81. The run that would have said ended `verdict: "no PIE world"` (`_staging\homecol_pie.json`). The level is the only one of four still carrying a single `PlayerStart`, and its pawn currently spawns at the **engine's fallback** `(−94,−10,80)` rather than at its own authored coordinates. | **One PIE night on `L_HomeDawn`, reading `FindPlayerStart`.** Cheapest item in this register. |
| 14 | A true **island count** for `L_HomeDawn`. `find_path_to_location_synchronously` links **0/840** grid-adjacent pairs **in the park**, where adjacency is documented 840/840 — so `ISLANDS=418` is an artefact of every query failing, not a measurement. | A working pathfinder, or adjacency derived from the baked tiles. **Do not recompute with the broken tool.** |
| 15 | Any `impact_normal.z` / `floor_normal_z`. `line_trace_single` returns `null` at **0/5 points in the park**, whose navmesh is measured 441/441 and whose floor is at z=20. This makes `AGENTS.md` §2.2's scale-acceptance step **unrunnable** today. | A trace that passes its own park control. Until then the acceptance step is `UNVERIFIED`, not failed. |
| 16 | Any collision verdict sourced from `get_simple_collision_count` / `get_convex_collision_count`. They contradict each other on all 19 Home meshes **and** a mesh built deliberately collision-free reports `convex=1`. | Already closed by a third method: **Recast generated a navmesh from that geometry**, which is proof of collision. Cite that instead. |
| 17 | Whether `get_can_ever_affect_navigation` exists in the 5.8 **C++** API. Only the Python surface was probed; the engine source tree is not on this machine. | Read the engine header. |
| 18 | The **6-test RHI delta** has never been measured on the 161-test build. It is from the 123/129 pair (01-10 00:12), and `testrun_wave_full.log` is 01-10 00:36 — **different trees, 24 minutes apart.** | One RHI-up run of the same tree. |
| 19 | The `AGENTS.md` §2.4 bake receipt `NightWithGrandpa.log:3024`. The live log rotates on every launch; §2.4 itself says never cite it by line. | Re-derive on demand. |

### 0.1.10c Retired-figure chain, extended — **the level sizes**

The §0.1.9 chain above is DLL sizes. **The `.umap` sizes rotate on the same principle and every
document figure for them was stale.** Measured from disk 2026-10-01, **re-measured 2026-10-04**:

| Map | Retired figure (30.09) | 2026-10-01 | **2026-10-04 (current)** | mtime |
|---|---:|---:|---:|---|
| `L_ParkNight` | 216 250 | **666 675** | **666 675** | 01.10.2026 08:15:18 |
| `L_FactoryNight` | 263 119 | **445 803** | **445 803** | 01.10.2026 05:32:48 |
| `L_TowerNight` | 156 333 | 219 482 | **219 867** | 02.10.2026 17:19:22 |
| `L_HomeDawn` | 145 245 | 195 999 | **147 520** | 02.10.2026 17:19:21 |

> 🚨 **The park nearly tripled and no document noticed.** That is `known-false-claims.md`
> standing rule 20 in its purest form — except here the value moved too, and the document did
> not. **Do not copy any `.umap` size out of a document without `Get-Item`.**
>
> ⚠ **`L_HomeDawn` moved the OTHER way and by a lot: 195 999 → 147 520, −24.7 %.** That is the
> `d220efd` resave (adding `TP_Stairwell` then compacting — the resave compacted 25 % and the
> actor census is proven identical). **A file that shrinks after an edit is not evidence that
> content was lost**, and this is the second time in this project that a byte-count drop has been
> read as damage. `L_TowerNight` grew 385 B over the same window.
> ⚠ **Both figures were re-measured this pass with `Get-Item`, not inherited from `AGENTS.md`
> §4**, which still carries the 10-01 pair.
>
> ⚠ **A `PlayerStart` name inside a `.umap` is not a `PlayerStart` actor.** Stale FName entries
> outlive geometry in this project — `TP_Stairwell` and `Zone_Corridor` are live markers for a
> stairwell that was never built (`gameplay_home_2026-09-30.md` §1b). **Any actor count that
> matters must come from a full census, and `find_actors(name=…)` filters on LABEL and cannot be
> that census.**
>
> ✅ **RE-CONFIRMED UNCHANGED 2026-10-04 (late), `Get-Item`:** `L_ParkNight` **666 675** ·
> `L_FactoryNight` **445 803** · `L_TowerNight` **219 867** · `L_HomeDawn` **147 520**. **No level
> was rewritten in the 64 commits**, so this table needed no correction — only confirmation. The
> mtimes still read 01.10 for the park and factory and 02.10 17:19 for the tower and Home.
> **That is the exception that proves the rule: a table of rotating figures that did not rotate is
> still re-measured, because the alternative is a table nobody trusts.**

### 0.1.10d `UNVERIFIED` register — added by the late-2026-10-04 pass

Added to §0.1.10, not merged into it. The full statements are in the **top block**; this is the
index. Per §0.4 trap 2, each of these is a claim this lane could **not** re-derive and therefore
marked rather than restated.

| # | Item | Closing action |
|---:|---|---|
| A | **The per-object LTCG split (35 / 1 126).** Not recorded in the link `.rsp`, and it sums to the **retired** 1 161 rather than today's 1 162 | Re-derive from the compile logs. ⛔ **Do not repair by arithmetic** — that would manufacture a number |
| B | **"The eye gate was aimed at the vertebral stack at the back of the hood."** No such phrasing in the artefact. The sweep at `eyes_flicker_gate_e4_2026-10-03.md:44-47` shows the wrong aims were **`+0`** and **`+180`**, and the rod at `+90` is across the **brow** | Locate the lane note that used the phrase, or drop it. **The band and the statistic are unaffected** — `min ≥ 0.55·max` and criterion 1 = 0.285 were re-verified |
| C | **"The engine's own comment at `MovieSceneSequenceExtensions.cpp:87`."** **No such file on this machine** — zero hits across `Engine\Source`. The *substance* is carried on `MovieScene.cpp:1379` | Cite `MovieScene.cpp:1379`. ⛔ **Never cite `:87` of a file that is not on disk** |
| D | **The `git checkout` at 13:32:58.** `git reflog --date=iso -20` returns 20 `commit:` entries and **no `checkout:` or `reset:`** — the repository's history cannot corroborate it. Only `Research\subtitle_audible_capture_2026-10-04.md:12-13` records it | Accept it as a lane's account of its own lane. **Do not cite it as a git fact** |
| E | **Whether `CA_GN_Cloak` regenerates correctly.** `54f1187` closes with *"Runtime: NOT VERIFIED… The fix is not claimed to work"*, and nothing since has run the author to a fresh-process census. The asset on disk is a **5 279 B** stub. ⛔ **SUPERSEDED 2026-12-07: the asset is 1 401 344 B at HEAD** (1 406 888 B in the working tree, E1 uncommitted) — §0.13.9 row 6 | One author run + one census from a fresh process |
| F | **Whether ray tracing actually runs now.** `GNGameUserSettings.cpp:1503` began writing `r.RayTracing.Scene.BuildMode` at **14:28 on 04.10**; **no RT run has been measured since** | One PIE at the RT tier with a log line proving an RT pass |
| G | **The 652 changed paths in the working tree**, and which of them are another lane's in-flight work | An orchestrator decision, not a documentation one. **Live hazard: this file is uncommitted** |
| H | **`GNMenuButtonAnimTests.cpp` has no `WITH_DEV_AUTOMATION_TESTS` guard** — 1 585 lines, zero `#if`. 22 of 23 test files are guarded | One guard, or a gate in `GNModuleBoundaryTests.cpp` that asserts *every* file in `Tests\` is guarded. **Not this lane's file** |
| I | **The three new non-cloth reds** (`EscapeAndLoseGatesResolveAgainstRealLevels`, `EveryStringHasARussianTranslation`, `RowValueColumnCannotOverdrawItsLabel`) | Read the comment above each assertion **before** changing code to satisfy it — `AGENTS.md` §3 trap 8 records four tests in this project that asserted the opposite of their own stated design |

### 0.13.9 — The UNVERIFIED register (restored 2026-12-07)

> **Why this number, and why it is here.** At HEAD `b0cb55e` this file contained **zero** matches for
> `0.13.9` — a rewrite had removed the section — while **nine citations across four documents** still
> pointed at it: `AGENTS.md:809`; `README.md:445`, `:739`, `:891`, `:2122`, `:2125`;
> `docs\topic\known-false-claims.md:62`, `:2098`; `docs\topic\levels-and-art.md:111`. The file has
> **no §0.13 family at all** (`§0.1.10`–`§0.1.10d` carry the register function), so the section cannot
> sit "after §0.13.8". It is restored under **exactly the cited number**, and **no other section was
> renumbered**.
>
> **This is not a reconstruction of the lost text.** The old register was the nine-item list from the
> 2026-09-27 pass, recorded at `:1356-1369` by `Research\buildreport_gap_2026-09-29.md:49`; its text
> is not restored here and is not guessed at. Every row below was measured on **2026-12-07** and
> names its own receipt. `AGENTS.md:809` calls the historical section the "nine-item" register; the
> restored register carries **twelve**, because the horizon moved.

| # | Item | State at HEAD, 2026-12-07 | Receipt / closing action |
|---:|---|---|---|
| 1 | **UE 5.9 runtime** | ❌ **NONE.** No PIE, no level load, no navmesh bake, no cook, no pak, no render PNG on 5.9. Every runtime claim in this file is a 5.8-era receipt | `Research\handover_2026-11-26.md:531` ("No 5.9 level load, navmesh bake or night receipt exists"), `:533` (cook/package NOT RUN); `docs\ROADMAP.md` §2. ⚠ `:529` "Suite on 5.9: NOT RUN" is **superseded** — the `-nullrhi` suite has since run on the 5.9 build (`_staging\testrun_w99e1_nullrhi.log.copy:2850`, 270/269/1). Closing action: the W10 runtime pack |
| 2 | **RHI suite population** | ⛔ **Not re-run at HEAD.** Last measurement is **263 found / 262 Success / 1 Fail** on the **pre-5.9** tree — re-counted from that log's own lines this pass | `_staging\testrun_w91e_rhi.log` (`Found 263`; 262 Success, 1 Fail, 263 `Test Completed.`). **Never pair with the `-nullrhi` count (270/269/1)** — render tests are absent under `-nullrhi`, so the rosters differ. Closing action: one RHI run of the HEAD tree |
| 3 | **LTO object count** | ⛔ **Unresolved: 1 161 vs 1 162.** The two figures come from different measurement passes; no committed link log or response file states the count | `_staging\roadmap\v_conflicts.md` #17; `docs\ROADMAP.md` P2. Closing action: a fresh verbose Shipping link with the object list saved. **Do not repair by arithmetic** |
| 4 | **Tower navmesh coverage / islands** | 🚧 **Coverage and island count NEEDS-EDITOR.** "The tower bakes" is settled, but the recorded bake band (z 280..2210) vs the ground floor (z 0) is still a live disagreement, and the live 5.9 bake has not been measured | `_staging\roadmap\v_todos.md` R1; `_staging\pie_L_TowerNight.log:3218` (the tower's bake — ⛔ not `:2907`, which is the park's); `docs\ROADMAP.md` P2. Closing action: dump `RecastNavMesh` bounds + a grid/adjacency probe in the 5.9 editor |
| 5 | **Home pawn z vs marker z** | ⚠ **The fallback claim is REFUTED; the offset is not explained.** The pawn spawns at the authored XY `(700, 400)` — not the engine's `(−94, −10, 80)` — but its **z 334.2** against the marker's **z 81.0** is unexplained | `_staging\roadmap\v_todos.md` R2; `_staging\w21_sweep_L_HomeDawn_143020.log:3208`, `:3262`; `docs\ROADMAP.md` P2. Closing action: one PIE night reading the spawn transform |
| 6 | **Cloth repair: byte-idempotence + post-w98 write-backs** | ✅ **The E1 re-author LANDED and is suite-proven:** `SimConstraintsAreAuthored` **Success** (`:3864`; `:3866` `verts=5198 kinematic=1482 dynamic=3716 tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm`), asset **1 406 888 B**, sha256 `d4dfdbc7b6294e87a092af3f57b7d44ddde09dd7d8fa5233bf86ee0442332a54`. Residuals: ⚠ **byte-idempotence NOT achieved** — `IDEMPOTENT_BYTES=False` (two repairs, equal sizes, differing bytes; logical idempotence held); ⚠ **runtime write-back persistence after w98 is still UNVERIFIED** — no instrumented night since the re-author (`r0 = 6` remains the pre-fix baseline). The HEAD blob is the **pre-E1 red state** (**1 401 344 B**) until the asset is committed | `_staging\roadmap\e1_cloth_receipt.md:48` (`IDEMPOTENT_BYTES=False`); `_staging\testrun_w99e1_nullrhi.log.copy:2850`, `:3864`, `:3866`; `_staging\roadmap\v_todos.md` #10; `_staging\w32_CLOTH_REFLEX_VERDICT.md:5-6`. Closing actions: commit the asset; accept or chase byte-idempotence; then re-instrument one night |
| 7 | **Which music file the engine loops** | ⚠ **UNVERIFIED.** The 24-bit delivery masters are **not bit-exactly seamless** (first-vs-last diff 82 / 203 / 319 / 964 LSB24); their `PCM16` twins are exactly 0. Whether the engine loops the 24-bit master or an imported 16-bit wave is unmeasured | `_staging\roadmap\v_todos.md` conflicts; `AGENTS.md` §6 item 9; `docs\ROADMAP.md` P2. **Do not quote "4/4 seamless" for the 24-bit lane.** Closing action: read the loop source in a packaged run |
| 8 | **Beta1 vs Beta1Dev archive equivalence** | ⚠ **UNVERIFIED.** Both rebuilt 2026-11-22/23; same 155-WAV count, 1.68 GB vs 2.28 GB; Dev may hold pre-conform renders | `_staging\roadmap\oc_2_recent.md:116`, `:139`; `docs\ROADMAP.md` P1-11. Closing action: compare the two archives, or re-cook Development after the conform |
| 9 | **`antag.png` provenance** | ⛔ **Unresolved.** An unattributed photograph of an identifiable person is the sole source of the antagonist's face. This is an owner decision, not a documentation one | `docs\ROADMAP.md` P1-6 (`README.md:878`, `:1810-1839`). Closing action: the owner names origin and basis |
| 10 | **Park art verdict** | ⚠ **UNVERIFIED in both directions.** The 2026-10-01 census proves **existence/count** (153 vegetation actors, 67 trees, no birch) — never placement, lighting or visual quality; a census is not a render | `docs\ROADMAP.md` §6.4; `_staging\roadmap\v_conflicts.md` notes 1 and 4. Closing action: a fresh roster + a `Read` pass on a committed frame |
| 11 | **HDR panel EDID** | ⚠ **Neither display is confirmed HDR-capable at the EDID level**, and `r.AllowHDR` is `ECVF_ReadOnly` default 0, so the calibration screen's HDR branch has **zero runtime coverage** on this machine | `docs\topic\rendering-and-dlss.md` §4; `docs\ROADMAP.md` §6.4. Closing action: query the panel EDID; then one HDR run |
| 12 | **RU/EN switch in PIE** | ⚠ **UNVERIFIED.** The menu is bilingual in a packaged run; the in-PIE language switch has no receipt | `docs\ROADMAP.md` §6.4. Closing action: one PIE night with a language toggle |

> ✅ **The E1 re-run is the CURRENT receipt, orchestrator-verified 2026-12-07:**
> `_staging\testrun_w99e1_nullrhi.log.copy` (2026-12-07 11:55, untracked in git) counts **270 found /
> 269 Success / 1 Fail**, MISSING 0 — `GrandpaNight.Cloth.SimConstraintsAreAuthored` is **Success**
> (`:3864`), and the only red is the chase-geometry contract (`:4942`, by design). It measures the
> **working-tree** asset (1 406 888 B, uncommitted); the HEAD blob is still the pre-E1 red state.
> Row 6 keeps only the two residuals: byte-idempotence and post-w98 write-back persistence.

---

## 0.2 Retractions carried forward

This project keeps its retractions visible on purpose. Each below was true once, is false now,
and names what replaced it.

| Retracted claim | Replaced by | Where it was killed |
|---|---|---|
| The `r.NGX.*` / `r.Streamline.*` cvars are "inert dummies" | DLSS SR/RR live (`:2931`), Reflex live (`:2959`); prefix is `t.`; `deferred` ≠ dead | archived §4.1; `known-false-claims.md` §6, §7 |
| Five inert cvars in `DefaultEngine.ini` | None inert. The GC cvar "fix" was a **regression** | archived §4.3 |
| `gc.AssetClustreringEnabled` was a typo | Epic ships the typo; the previous "fix" was **backwards** | archived §4.3 |
| Navmesh is disconnected / the bake is empty | `441/441` on-mesh, `840/840` adjacency, `ISLANDS=1`; the cause is elsewhere | archived §0.17.13 |
| `NightWithGrandpa_2.log` is a stable gameplay anchor | It holds **0** `[GNLog]`. The evidence base moved to `_staging\testrun_*.log` | archived §0.17.1, §0.16.2 |
| `NightWithGrandpa_2.log:2941` is not on disk / the line reads `360.246` | The line reads **`360.214`** | archived §0.17 header row 5 |
| `audio director up` was fabricated | ⛔ **That retraction is itself wrong.** The line exists on disk, 13× | archived §0.17.8 |
| "2 of 4 levels" | All four `.umap` exist; re-saved 29.09 21:06:52 | archived §0.0.3 |
| Park sky / factory "86.7 % / 95 % pure black" | **Measurement artifact** of single-frame auto-exposure, not a defect | `Research/CAPTURE_EXPOSURE_ARTIFACT.md` |
| Emissive eyes are "pixel-verified in PIE" | The **material** is proven; the PIE claim is retracted | archived §0.7 |
| Both `RecastNavMesh` agents ran at an authored 35/190 | Live was the **engine default 144/35**; nothing was ever serialised. Correct value 44/192 in `NavigationSystemV1 > SupportedAgents` | archived §0.13.3; `AGENTS.md` §2.4 |
| clang 23.1.1 as the toolchain | MSVC 14.44.35207 is the only working path; `-2022` selects it | archived §3.2 |
| A stray duplicate map in the ini | **RETRACTED** — the duplicate does not exist | archived §4.4 |
| **Full LTO** (implied by the objective) | ~~`/GL` + `/LTCG` confirmed; full LTO not proven and not claimed~~ → **REFUTED, not unproven**: the project module *is* whole-program optimised and LTO does not span the engine (**1 162** Shipping `.obj`, 123 libs, **zero** engine modules) | **§0.1.3, corrected 2026-10-04 and re-measured in the top block**; `docs/topic/build-and-toolchain.md:72-94` |
| **"The Shipping link consumes 22 prebuilt engine import libraries"** | **Those 22 are the EDITOR link's `UnrealEditor-*.lib`.** Shipping consumes **123** libs, **none** of them an engine module | §0.1.3, corrected 2026-10-04 |
| **"Build exit 0"** | `Result: Succeeded` only; no numeric code in any artefact | **§0.1.4, this pass** |
| **"The audio director and the 44 voice lines are test-covered"** | **16 tests covering exactly those areas are never executed** | **§0.1.6, this pass** |
| **Live DLL 2 224 640 B** | **2 452 480 B**, 30.09 02:14:46 | **§0.1.9, this pass** |
| **Live DLL 2 452 480 B** | **3 428 864 B**, 03.10 20:01:05 | **§0.1.9, corrected 2026-10-04** |
| **Test suite 52/52** | **68/68** against 85 declared | **§0.1.6, this pass** |

**Added 2026-10-04 — claims killed by the ten commits.** Each was true once, is false now, and
names what replaced it. The left column is preserved verbatim so a reader who remembers the
claim can recognise it.

| Retracted claim | Replaced by | Where it was killed |
|---|---|---|
| "The HDR nits calibration screen is unreachable" | **REFUTED — it is reachable.** `CalibrationWidgetClass` is `UPROPERTY(Transient)` (`GNMenuSystem.h:806-807`) and had **zero** callers, so `OpenNitsCalibration` always refused at `GNMenuSystem.cpp:734-738` with `no-widget-class`. Fixed by one line at `GrandpaNightGameMode.cpp:380` | `ba7981c` · ⚠ **a player pressing it is still `UNVERIFIED`** |
| `EyeEmissive` is whatever the asset ships | It shipped at **64.0**, eight times the authored value, and the gate's own sanity range assumed 8.0. Restored to **8.0**, then retuned to **4.0** by `04ce2dd`. `MaterialEditingLibrary.h:296` declares only the **getter**, so the node's `DefaultValue` is the writable handle | `ffc5f5c` → `04ce2dd` |
| "The eye-flicker material is inert / the chain is not wired" | **REFUTED.** `Clamp ← Add ← Sine ← Multiply(1.382) ← Time` is confirmed by input closure. The Clamp's Min/Max were unconnected (default 0..1, ceiling read exactly **1.000**), now `FlickerMin 0.55` / `FlickerMax 1.45` | `04ce2dd` · `a8b9494` |
| **"The breath does not flicker because the material's Time node evaluates to a constant"** | **REFUTED, and the real cause is the PAUSE.** `is_game_paused` → `True`; `GetTimeSeconds()` is exactly **0.0 on 30/30** samples while real time advances **33.1599 s**; both Time nodes carry `bIgnorePause=False`. Criterion 1 = **0.31 / 0.285 / 0.261 IN BAND** with the clock running, against **0.02 / 0.04 / 0.05 / 0.05 FAIL** stopped | `cc9b89c` → `a8b9494` |
| **"The gate is measuring the wrong pixels and `63%` of the frame is what moves"** | The **patch** was the problem, not the aim: a 60×60 two-eye box is 98 % dark hood and can satisfy both criteria only via the **level's** lighting on the mask | `b15fbe9` |
| "The emissive sweep's symmetric blob pair at az 240–300 is the eyes" | **REFUTED — it is a two-row DENTAL ARCADE plus the bronze endoskeleton.** The antagonist does have two emissive eyes; they were absent from those frames because of exposure and because the face pointed at az 270 | `e1b2a49` (retracting `66236f2`'s own closing claim) |
| "Grandpa's mesh faces 90° off his nose, so he moon-walks" | ✅ **TRUE, and still true** — but the **fix** was wrong twice: `66236f2`'s **+90** is off by 180°, and it **never reached `BP_Threat_C`** (a Blueprint re-initialises components from the archetype **after** the native constructor). Correct value **−90.000**, absolute assignment, applied in `BeginPlay` | `66236f2` → `e1b2a49`; receipt `Saved\Logs\NightWithGrandpa.log:3300` |
| **`mesh yaw-180` is protected hard state** (`Research\WAVE_BRIEF_2026-09-30.md:41`) | ⛔ **REFUTED — a doc claim with no measurement.** A corrected float64 scan found `+180` once and **never** `-180`; 125 commits contain no yaw line for `BP_Threat` or `GNThreat.cpp`. The shipped 180 was a **defect** (270° face azimuth), not state to preserve | `e1b2a49` · ⚠ **that file is not this lane's — reported, not edited** |
| **"The bone yaw is `-90.00` on `spine_02`/`spine_03`/`neck`/`head`/`jaw`"** | **UNVERIFIED as cited** — no artefact on disk carried it. Re-derived from bone **ORIENTATION** instead: the rig's face points at **+90.000°**, two routes **0.000°** apart. A yaw cannot be recovered from bone **positions** at all: a rotation about Z leaves a vertical spine vertical | `66236f2`'s own message concedes it; `e1b2a49` replaced it |
| "The audio registry total should equal `GExpectedClipCount`" | **REFUTED — a false red.** The live `registry=` total is **61** (49 generated + 12 music) and `GExpectedClipCount` is **49** (`GNAudioDirectorTests.cpp:129`), mirroring the generated lane only. Now asserted as `LiveRegistryClips == LiveGeneratedClips + LiveMusicClips` | `49dede3`; the reasoning at `:2352-2367` |
| "The cutscene voice table has 22 entries" | **REFUTED by one phantom row.** UHT appends a **`_MAX` sentinel** to every `UENUM`; the skip was by VALUE and caught only `None` (0), so ordinal **23** became the key `egnvoicelineid_max` — `MISMATCH derived=23 expected=22`, quoted at `GNCutsceneReceiver.cpp:150` | `49dede3` |
| "`Config\` freezes material time" | **REFUTED by grep.** `MaterialTime` appears in **0 of 6** `Config\*.ini`. The one suggestive line, `DefaultEngine.ini:857 bTickWhilePaused=False`, is inside `[/Script/NavigationSystem.NavigationSystemV1]` (header **`:850`**) — a **navigation** field, a false lead quoted alone | `a8b9494` |
| "The pre/post face-hunt comparison was controlled" | **REFUTED.** `e4` and `e5` record the same orbit, aim, distance and FOV in both — but **both spawn in the EDITOR world, where `BeginPlay` never runs**, which is why they are geometrically identical and differ only in exposure | `e1b2a49` |
| "The brief's 5×-slower-breath probe isolates the Time node" | **REFUTED as confounded.** At `EyeEmissive 4.0` both breath extremes clip to the same **251**, so the mean cannot move whether or not Time ticks. Substituted two stronger tests — remove the saturation, start the clock | `a8b9494` |
| `lowE4`'s `c1 = 0.431 "PASS"` | **VOID.** Un-pausing walks the antagonist **324.63 cm** off spawn and the locked camera photographs empty park — caught by *looking at the frame*, which is entirely black. Re-aiming fixed it (drift then 0.93–1.14 cm) | `a8b9494` |

**Added 2026-10-04 (late) — claims killed or corrected by the 64 commits.** Each was true once, is
false now, and names what replaced it. The left column is preserved so a reader who remembers the
claim can recognise it.

| Retracted claim | Replaced by | Where it was killed |
|---|---|---|
| **"The Shipping build is red / `UnrealEd` is in the runtime module."** | ✅ **REFUTED — Shipping is green.** `Result: Succeeded` at `unbreak_shipping_build2.log:34`, `.exe` **180 765 184 B**. The dependency was **deleted**, not guarded: `UPackage::SavePackage` is **CoreUObject** (`UObject/SavePackage.h`, `GNClothCollectionAuthor.cpp:43`) and `FAssetToolsModule` is referenced nowhere in the module | `2637598`; the gate is `3e76cf5` |
| **"An Editor-target build would have caught the Shipping break."** | ⛔ **REFUTED, and it is the most important structural fact of the 64 commits.** `UnrealEd` **does not fail to compile** — `UnrealEd.Build.cs:12-15` throws `BuildException` for `!Target.bCompileAgainstEditor`, which only fires on a non-editor target. **Both breaks were invisible to every Editor build this project has ever run**, and the target that builds 95 % of the time was blind to both | `UnrealEd.Build.cs:12-15`, measured this pass |
| **"The camera-cut counter reported zero cuts, so the cutscenes have none."** | ⛔ **The counter was wrong, not the asset.** `UMovieScene` keeps the camera-cut track in a **dedicated field**, outside the root track list — `MovieScene.cpp:1379` `GetCameraCutTrack()`, `:1381` returns that member, `:1397` `SetCameraCutTrack`. A counter walking the root list **cannot** see a cut. ⛔ And the file this was handed as proof, `MovieSceneSequenceExtensions.cpp`, **does not exist on this machine** | `c6913dd`; `MovieScene.cpp:1379` |
| **"`CA_GN_Cloak` was authored correctly and `save` passed."** | ⛔ **REFUTED — it was authored into nothing.** `Build()` aliases `GetClothCollectionsInternal()`, `Reset()`s it at `ClothAsset.cpp:438`, and the copy loop at `:446` runs **zero** times; Build then **succeeds on nothing** and the save writes that. Two gates were green and both were right to be: the per-LOD copy was skipped, and `IsClean` was satisfied by **zero** vertices because every clause was guarded by `> 0` | `54f1187`; the asset on disk is **5 279 B** |
| **"The physics gates prove the antagonist has collision bodies."** | ⛔ **They proved `BodyCount >= 1` and a resolving bone name — both satisfiable by a body that blocks nothing.** `BodyInstance.cpp:4789-4804` demotes a `BodyCollision_Disabled` body to `ECR_Ignore` on every channel and to `PhysicsOnly`, while it stays a present entry in `SkeletalBodySetups`. The gates now read **runtime enablement** (`MeshKeepsCollisionBodies`) and **authored state** (`GrandpaMeshesCarryPhysics`) | `7ee99d2` |
| **"The `AGENTS.md` §2.4 `DefaultEngine.ini` line numbers are current."** | ⛔ **ALL FOUR ARE STALE.** The file is **898 lines**: header **`:850`** (doc says `:816`), `bForceRebuildOnLoad=True` **`:848`** (`:814`), `!SupportedAgents=ClearArray` **`:895`** (`:861`), agent values **`:896`** (`:862`). **The values are unchanged and the authoring is NOT to be redone** — only the pointers moved | measured this pass · ⚠ **`AGENTS.md` is not this lane's file** |
| **"`bCanJump=False` in `SupportedAgents` is what stops him jumping the tower gap."** | ⛔ **INERT — it never reaches the movement component.** `GNThreat.cpp:878` sets `GetCharacterMovement()->JumpZVelocity = 0.0f`. The actor's movement component decides, and it decides by velocity. The flag reads like a control and is not one — while `AgentStepHeight=45.000000` on the same line **is** load-bearing, because the tower climb is measured against it | measured this pass |
| **"The RT soak is ray-tracing proof."** | ⛔ **IT IS NOT.** The soak ran at the project's own tier, where `r.RayTracing.Scene.BuildMode=0` — `DefaultScalability.ini:256` inside `[GlobalIlluminationQuality@2]`, and `ApplyQualityTier` maps Reference → 2. *"No RT scene, no RT passes, whatever these three writable cvars say"* (`GNMenuSystem.cpp:1572-1574`). ⚠ The gap was closed in code **after** the soak (`GNGameUserSettings.cpp:1503`), and **no RT run has been measured since** — so the soak proves **stability**, not ray tracing | `c12b622` / `9ad3174` |
| **"Path Tracing is a menu row that switches ray tracing on."** | ⛔ **REFUTED — in 5.8 it is a VIEW MODE, not a render switch.** `r.PathTracing` is `ECVF_ReadOnly`, and `VMI_PathTracing` is bound only by **editor** surfaces (`GNMenuSystem.cpp:1786`, `GNMenuSystem.h:261-267`). The menu **probes** it and can never turn it on. The row is honest about this, which is why it survives as a row | `be81321`; `GNMenuSystem.cpp:1594-1602` |
| **"`GN_Grandpa_v43` is unused and the shipped mesh is `GN_Grandpa`."** | ⛔ **REFUTED — v43 IS shipped**, via a C++ override in `BeginPlay` (`GNThreat.cpp:1085` desired path, `:1104` `SetSkeletalMesh`), with a guard at `:1079-1080` so it cannot double-apply. Both face defects are gone by eye: the shipped mesh showed *"a long thin vertical rod down the centre of the face"* and *"an unmistakable orange halftone dot grid"*; v43 shows a modelled face. ⚠ The swap was one line away from taking the antagonist from **2 collision bodies to 0** with no log line | `3f08860` · `ef9cb23` · `8d1e477` |
| **"A shared file path between two lanes is a coordination problem."** | ⛔ **It is a data race with a human scheduler, and it has now cost work twice.** A `git checkout` destroyed one lane's output at **13:32:58** on 04.10 (`Research\subtitle_audible_capture_2026-10-04.md:12-13`), after the 29.09 `GNCharacter.*` / `GrandpaNightGameMode.*` collision. ⛔ `git reflog` shows **no** `checkout:`/`reset:` entry — **the destruction is invisible in the repository's history precisely because it destroyed uncommitted work** | `AGENTS.md` §2.1 rule 4 |
| **"Two test files were left unguarded, so the module boundary is enforced."** | ⛔ **The gate now exists and passes** — `GrandpaNight.Module.GateDetectsUnrealEd` and `…NoEditorOnlyDependency` (`testrun_unbreak_rhi.log:4202`, `:4209`), the second with a **positive control** over a synthetic `UnrealEd` list. 🚨 **But one file is still unguarded**: `GNMenuButtonAnimTests.cpp`, 1 585 lines, zero `#if`, the only one of 23. **The gate covers `Build.cs`; it does not cover the test files' own guards** | `3e76cf5`; the gap measured this pass |
| **"The eye gate was aimed at the vertebral stack at the back of the hood."** | ⛔ **NOT WHAT THE RECORD SAYS.** The sweep at `eyes_flicker_gate_e4_2026-10-03.md:44-47` reads: `+0` "smooth white cone, dark speckled patch" · `+90` "bronze rod **across the brow**" · `+180` "cone from behind" · **`+270` the face, two glowing eyes**. The wrong aims were `+0` and `+180`; the rod is a **brow** feature, not a back-of-hood one | the sweep table · ⚠ **no "vertebral stack" phrasing exists in the artefact** |

---

## 0.3 Session ledger

Condensed. The full text of every session is in the archived blob (§ header) under the section
numbers given.

| When | Section | What it established | Still true? |
|---|---|---|---|
| 2026-09-13 | §8 | First full UBT build, exit 0. | ⛔ stale, retired |
| 2026-09-25 | §1 | Green build; `/GL` + `/LTCG` proof; `GNThreat` guard. | ✅ the flag analysis survives; figures retired |
| 2026-09-26 | §0, §0.1 | DLL 700 416 B; the Live Coding mutex trap. | ⛔ figure retired · ✅ **mutex trap is permanent** |
| 2026-09-26 | §0.4-§0.6 | Night lighting root cause; MCP bridge root cause. | ✅ |
| 2026-09-26 | §0.7 | Emissive eyes — material proven, PIE claim retracted. | ✅ with the retraction |
| 2026-09-26 | §0.9, §0.10 | Five silent root causes behind voice/subtitles; MCP fix is **not durable**, now scripted. | ✅ |
| 2026-09-27 | §4, §4.1-§4.4 | The four `.ini` fixes; the GC-cvar regression; the DLSS cvar verdict. | ✅ **highest-value section in the file** |
| 2026-09-27 | §5 | `AudioMaxChannels=32` is a simultaneous-voice cap. 32 is correct. | ✅ resolved |
| 2026-09-27 | §0.11-§0.13 | MikkTSpace warnings A/B-proven; mesh-scale defect; navmesh agent 144; five MCP tool contracts. | ✅ **all permanent** |
| 2026-09-28 | §0.14 | PIE ran; a six-hour night completed to `OnNightSurvived`; 39-slot material ingest; crash inventory. | ✅ |
| 2026-09-29 | §0.15-§0.16 | 52/52; the citation break; the navmesh contradiction. | ⛔ counts retired · ✅ the citation rules survive |
| 2026-09-29 17:40 | §0.17 | DLL 2 224 640 B; evidence base moved to `_staging`; 9 corrections to its own predecessors. | ⛔ DLL figure retired · ✅ the citation rules survive |
| **2026-09-30** | **§0.1** | **This receipt.** Shipping `.exe` receipted; 68/68; the 17 never-run tests; full LTO bounded; exit code bounded. | ⛔ **§0.1's LTO reasoning corrected 2026-10-04 — the 22 libs were the wrong link** |
| 2026-10-01 | §0.1.6, §0.1.10b | Green in both populations: **178/178** `-nullrhi`, **184/184** RHI. Four product defects fixed, six backwards tests corrected. PIE on all four levels. | ✅ the counts were right **until 10-03** |
| 2026-10-02 | top block | Art + texture pass; the six downscaled textures; the wall `Wetness`; texture resolution closed by measurement | ✅ |
| **2026-10-03 → 10-04** | **top block (10-04)** | **Ten commits.** HDR calibration made reachable; `EyeEmissive` restored and the breath authored; the Chaos Cloth author made to compile; six unfailable assertions made real; the face yaw measured and corrected; and **the paused clock found after 20+ fruitless runs.** Suite is now **179/184 with 5 known-red cloth tests** | ⛔ **the 178/178 green pair is RETIRED — not a regression, `a3f2e7b` added 6 tests** |
| **2026-10-04 (late, 14:23→15:23)** | top block | **Sixty-four commits.** ⛔ **Two Shipping breaks found, both invisible to every Editor build, both fixed** — `UnrealEd` deleted (it never needed to be there) and the one unguarded test file guarded, with a **discriminating** module-boundary gate. ⛔ **The eye gate's three instrument faults separated**: a paused clock (20+ runs), a band only a **spatially flat** patch can satisfy (0.378 on a 60×60 two-eye patch whose nested eye core read **0.003**), and a wrong aim. **v43 shipped** and both face defects are gone by eye. **Camera cuts on all three cutscenes**, and the counter that could not see them. **Cloth authored into nothing** — `Build()` succeeded on an empty collection. Suite is **206/197-9** `-nullrhi` and **212/203-9** RHI | ⛔ **the 179/184 pair is RETIRED**; ⛔ **four LTO census figures moved** (1 161→**1 162** `.obj`, 11→**12** project objects, 101→**113** `.rsp`, 6→**11** Editor-link objects); ⛔ **the Editor DLL rotated twice inside this pass**; ⛔ **and four of its figures moved AGAIN within six hours** — see the block above |
| **2026-10-04 (21:34, evening)** | **top block (this pass)** | **Seventy-three commits.** ⛔ **Suite re-derived in both populations and the reds are now NAMED: 207/203/4 `-nullrhi`, 213/209/4 RHI**, four identical failures, and the 6 render tests proven **absent** (not skipped) by a set difference whose reverse is empty. 🚨 **A failed run that looks like a receipt** — `testrun_clothrender_rhi.log` announces `Found 213`, completes 117, and carries **zero** `TEST COMPLETE` markers. ⛔ **LTO REFUTED and re-measured: four more census figures moved** (1 162→**1 165** `.obj`, 12→**15** project objects, 113→**114** `.rsp`, and the Editor link's `UnrealEditor-*.lib` count is **31** — which is where "22" lived). ⛔ **The newest `.exe` post-dates every Shipping build log**, so binary and receipt cannot be paired. 🔒 `BP_Threat` re-hashed, unchanged. 🔊 **The audio caps are both 32** and the config now says *why* at `:629-646`. 🧭 **Tower "UNVERIFIED" retracted a second time — the brief repeated a retired retraction.** 👁 **THE RENDER GATE RUN FIRST-HAND: four screens, and `Back` is below the fold on a page whose two `Back` tests are green** | ✅ the retractions survive · ⚠ **the figures are superseded by the blocks above** |
| **2026-12-08** | **top block (newest)** | **Editor wave + gate lane + docs integration.** ✅ **P0-2 DELIVERED on 5.9**: a **360.010 s** PIE night on `L_ParkNight` with the authored pawn and an evasive driver (`move_ticks=28465 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`), both beats vs a **moving** threat (4 628.8 / 3 124.4 cm), `Stalk`/`Charge` observed live at 82.4 / 58.1 s, `mirrored_events=7`; run 1 (threat frozen, 60/60 projections failed) kept as a degenerate-win history. Stage A: four levels load (314/227/108/51 actors); navmesh park 441/441 · tower 441/441 · home 418/441, islands 1 at 44/196; tower bake-band answered; menu + settings-top renders PASS by `Read`, settings-bottom + loading screen NOT PROVEN. ⛔ **Blocked, nothing written:** PhysicsAsset editor phase **rc=4** (5.9 `SkeletalBodySetups` not Python-reachable → Plan B-C++ needs research); level-materials `--real` (dry preflight **13 failures**, 47 objs vs 34 tabled). Unitsfix reimport **not owed** — the live chain already measures scale 1.0 / 181.8651 cm. Gate lane closed **302/301/1** `-nullrhi` and **309/308/1** RHI, 43 arms / 41 red / **0 unproven**, final build lint PASS. Release stays a **WAYPOINT** — recook in progress | ✅ current · ⚠ release row moves only on the recook receipt |
| **2026-12-09** | **top block (newest)** | **w18 wave + release.** Nine stage lanes (E2-E9) through one bounded editor process each; merged build+suite at `820b5bf`: Editor `Result: Succeeded`, lint **PASS 0 findings / 73 TUs**, `-nullrhi` **356/355/1** and RHI **363/362/1**, MISSING 0, both **equal to HEAD `29ec890` exactly** (suite-neutral). Final Shipping recook **landed**: `_ship\W18`, `BUILD SUCCESSFUL` / `EXITCODE=0`, attempt 3; attempts 1/2 **exit 25** on the IPv6-down Zen graph, fixed by `-DDC=(…)` + `-SkipZenStore`. Closed by measurement: PhysicsAsset **18 bodies / 17 constraints** (fresh-process `READBACK-PASS`, design's 17-body premise refuted), HOOD beat authored + played + judged against a neutral control, carousel audio + park anchor, physmat 4/4, settings-bottom scroll proof, loading-screen capture. ⛔ **W19 lanes are editing `Source/` uncommitted — the counts do not certify the working tree; build+suite pending.** | ⚠ the release's packaged-night run and the CS_03 eyes count are still owed; W19 pending |

---

## 0.4 Standing traps — these outlive any single receipt

1. **Kill → build → relaunch.** A live `UnrealEditor.exe` holds the Live Coding mutex; UBT then
   fails **in under a second** with `Unable to build while Live Coding is active` and **zero
   compile errors**. Use `_staging\rebuild_and_launch.ps1` (kill at `:9-10`, build at `:14`,
   re-arm `PackageRestoreData.json` at `:24-32`, launch at `:34-37`, poll for HTTP 200 at
   `:39-50`). Do not hand-roll a UBT call after it.
2. **A citation is `full-filename.log:LINE` plus the exact text, and BOTH halves must come from
   a command you ran in the current session.** Never inherit a line number from a brief, a
   predecessor's notes, or another document.
3. **Never report a zero without proving the instrument.** `rg` is not installed here;
   `Select-String -AllMatches` returns an **empty** `.Matches` on this box for a string that is
   genuinely present; `Measure-Object -Line` skips blank lines and under-counts. Count **lines**
   with `[System.IO.File]::ReadAllLines`. See §0.1.6's 100-vs-85 note for what this costs.
4. **`Saved\Logs\NightWithGrandpa.log` is truncated on every editor launch**, and the editor
   deletes backup logs mid-session — roughly one per 90 s. It is the best *current* evidence and
   **never** a stable one. Log-internal timestamps run ~5 h behind the `Log file open` stamp.
5. **`set_actor_transform` treats OMITTED fields as IDENTITY, not "no change."** A scale-only
   call silently zeroed 27 factory actors. Always send the complete transform.
6. **Auto-exposure makes single-frame screenshots unmeasurable.** `CaptureViewport` renders one
   frame before the eye adapts, so a dark scene reads as pure black. Judge renders with eyes,
   not with a brightness histogram.
7. **Mesh scale is invisible to bounds checks.** Park meshes are authored in **metres** and sit
   at actor scale 100; everything else is in **centimetres** at scale 1. Place a new mesh beside
   the 164 cm player capsule and look.
8. **⛔ A PAUSED WORLD IS A PERFECTLY GREEN MEASUREMENT OF NOTHING.** Found 2026-10-04, and it
   is the most expensive instrument error this project has made: **20+ runs** concluded the eye
   material was inert. `GameplayStatics.is_game_paused(world)` was `True` throughout, and while
   paused `GetTimeSeconds()` is **exactly 0.0 on 30/30 samples** while real time advances
   **33.1599 s** over a **32.431 s** wall span. Any `MaterialExpressionTime` node with
   `bIgnorePause=False` — the default — freezes by design. **The front end pauses the world on
   boot** (`[GNLog] menu world paused=1`), so *every* measurement taken behind a menu, and every
   measurement taken in the editor world where `BeginPlay` never runs, is a reading of a stopped
   clock. **A gate that reports a suspiciously stable number must have its pause state read
   before its statistic is believed.** Corollary: a control that un-pauses may move the
   antagonist 324 cm off spawn and photograph empty park — that is a camera problem, and only
   looking at the frame catches it.
9. **⛔ UHT appends a `_MAX` sentinel to EVERY `UENUM`.** A count over `GetValueByIndex` is off
   by one against any hand-written expectation, and the sentinel turns into a phantom enum key
   (`egnvoicelineid_max`). Quoted at `GNCutsceneReceiver.cpp:150`. **Skip by name, or enumerate
   `<Enum>::GetMax()` and stop before it.**
10. **⛔ UE 5.8's `FString::Find` binds a second positional `int32` as `InSubStrLen`, not as an
    out-parameter — and it COMPILES.** Passing `StartAt` there hands the engine an
    `INDEX_NONE` as a *length*: `Assertion failed: SubStrLen >= 0 [String.cpp.inl:466]`. The
    surviving overloads are `Find(SubStr, SearchCase, SearchDir, StartPosition) -> int32` and
    `Find(const ElementType*, int32 InSubStrLen, SearchCase, SearchDir, StartPosition) -> int32`.
    **Do not trust the type-checker on this overload set.** Paired with it:
    **`if (!Line.Find(...))` is inverted**, because `Find` returns an *index* — `!0` means
    "found at 0" and `!(-1)` means "not found". And `FString` has **no `LeftWhile`**.
11. **⛔ The 30.09 warning "no build log shows LTCG running" was read as evidence AGAINST LTCG.
    It was evidence about the LOG FORMAT.** See §0.1.3: the answer is in the object counts
    (**1 162** `.obj` into the Shipping link), not in a grep. **A log that does not print a flag is
    not a measurement that the flag is absent.**
12. **⛔ A Blueprint re-initialises its components from the archetype AFTER the native
    constructor runs.** So a component transform written in a C++ constructor **never reaches
    the shipping actor** — it lands on the bare C++ class and is discarded on the Blueprint
    instance, with no error anywhere. Measured: `AGNThreat` read `rel_yaw 90.0`, `BP_Threat_C`
    read `180.0`. **Write instance-only state in `BeginPlay`, as an absolute assignment, and log
    the readback** — `AddLocalRotation` is not idempotent, so "call it once more in `BeginPlay`"
    is the wrong fix for the wrong reason. The log line is the only thing that catches a
    Blueprint construction script overwriting it later.
    **Paired cost, stated by the code that depends on it** (`GNThreat.cpp:1067-1069`): the `BeginPlay`
    fix is **invisible to an editor-world capture, because `BeginPlay` does not run there.** Every
    acceptance capture for this class of change is PIE, without exception — and trap 8 says a PIE
    capture must first prove the clock is running.
13. **⛔ THE TARGET THAT BUILDS 95 % OF THE TIME IS BLIND TO AN EDITOR-ONLY DEPENDENCY.** Found
    2026-10-04, and it is the most expensive blind spot in the project's build story. `UnrealEd`
    **does not fail to compile** in an Editor target: `UnrealEd.Build.cs:12-15` is
    `if(!Target.bCompileAgainstEditor) { throw new BuildException(...); }`, and the throw only fires
    on a **non-editor** target. So a module can carry `UnrealEd` through any number of green Editor
    builds and break only the Shipping link.
    **Measured, not remembered: `a3f2e7b` at 2026-10-03 18:58:53 added `UnrealEd` to
    `GrandpaNight.Build.cs`; `49dede3` at 19:00:49 broke Shipping a second, independent way —
    `git log` puts them 116 seconds apart.** Two breaks, one evening, two minutes apart.
    And the last green Shipping receipt before them, `_staging\build_shipping9.log:36`
    `Result: Succeeded`, is dated **2026-09-30 02:09:48** — **89 hours earlier.** ⛔ **So Shipping
    was broken for three days and seventeen hours and nothing said so, because the target that runs
    constantly was structurally incapable of noticing.** Every Editor build in between was
    perfectly green: `WITH_DEV_AUTOMATION_TESTS` is 1 there and the missing accessor exists.
    **A green Editor build is a statement about a different macro, not about a Shipping build.**
    ⛔ The second break was worse than invisible: the automation macros do not exist in Shipping, so
    a file that compiled fine in the Editor could not compile at all in Shipping.
    **The fix for the first was DELETION, not a guard**, because `UPackage::SavePackage` is
    CoreUObject (`UObject/SavePackage.h`) and `FAssetToolsModule` was never referenced — guarding a
    dependency that was never needed preserves a lie. **Corollary: an Editor-only dependency is not
    a compile error, it is a Shipping-only error, so the gate that catches it must read the BUILD
    FILE and not the compiler output.** `Tests\GNModuleBoundaryTests.cpp` now does, with a positive
    control, because a gate that has never failed is not a gate. 🚨 **And it is not total: the gate
    covers `Build.cs`, not the test files' own guards — `GNMenuButtonAnimTests.cpp` is still
    unguarded, 1 585 lines, the only one of 23.**
14. **⛔ A SHARED FILE PATH BETWEEN TWO LANES IS A DATA RACE WITH A HUMAN SCHEDULER.** It has cost
    this project work **twice**: the 29.09 `GNCharacter.*` / `GrandpaNightGameMode.*` collision, and
    a `git checkout` at **13:32:58** on 04.10 that destroyed one lane's output mid-run
    (`Research\subtitle_audible_capture_2026-10-04.md:12-13`). ⛔ **The second fact is worse than the
    first: `git reflog` shows no `checkout:`/`reset:` entry at all** — because a checkout that
    destroys *uncommitted* work leaves no trace in the repository's own history. **The repository
    cannot corroborate the failure it caused.** `AGENTS.md` §2.1 rule 4 already requires strict
    single-owner paths; this is the receipt for that rule, not a restatement of it.
15. **⛔ A BAND THAT ONLY A FLAT PATCH CAN SATISFY IS A BAND NO PATCH SATISFIES.** Found
    2026-10-04. Criterion 1's flat-patch precondition, `min ≥ 0.55·max`, is satisfiable only by a
    **spatially flat** region — and a rect containing two eyes *and the dark hood between them*
    never is. Measured consequence: a 60×60 **two-eye** patch **passed at 0.378** while the
    **on-eye core nested inside it read 0.003**
    (`Research\emissive_headroom_result_2026-10-04.md:169-171`, `:422-425`). ⛔ **A pass at 0.378 on
    a core reading 0.003 is a level-mask-lighting statistic wearing the costume of an eye
    measurement.** The repaired gate now **refuses to report a criterion verdict on a non-flat
    patch** rather than producing a number — which is the correct behaviour for an instrument that
    cannot answer the question. **Generalise: before believing a ratio, ask what shape of region
    can satisfy it, and check that the region you measured is that shape.**
16. **⛔ A STALE LINE NUMBER IS WORSE THAN NO LINE NUMBER, because it reads as permission not to
    look.** Found 2026-10-04, ninth instance. `AGENTS.md` §2.4's four `DefaultEngine.ini` pointers
    were all off by **34 lines** (`:816`→`:850`, `:814`→`:848`, `:861`→`:895`, `:862`→`:896`) after
    the file grew to 898 lines — **while the values they point at never changed and the authoring
    was never wrong.** That is the exact failure mode this rule exists to prevent: a reader checks
    `:861`, finds a comment, concludes the navmesh config is wrong, and redoes finished work.
    The same pass found a citation pointing at `MovieSceneSequenceExtensions.cpp:87` — a file
    that does not exist on this machine. Both halves of a citation are load-bearing: *the file is
    on disk* and *the line is in it*.
17. **⛔ A GREEN ASSERTION ABOUT A ROW IS NOT A CLAIM THAT THE ROW IS ON SCREEN.** Found
    2026-10-04 20:39, by looking. `Saved\shots\gn_settings.png` shows the settings page with **10
    labelled rows and no `Back` row** — `Reflections` is clipped by the bottom edge — while
    `SettingsLastRowIsBackAndSaysSo` (`:6403`) and `SettingsBackRowNavigatesInsteadOfCycling`
    (`:6395`) are **both green**. The `UScrollBox` fix is real **in the widget tree** and the row is
    **below the fold in the frame**. ⛔ **`FWidgetRenderer` returns a byte-identical capture whether
    or not the scrollbar draws, so no test in this suite can settle it.** *A passing assertion is a
    claim about a field; a render is the only claim about the screen.* Full procedure and the other
    three screens: the render-gate section in the top block.
18. **⛔ A `git checkout` IS INVISIBLE IN THE REFLOG EXACTLY WHEN IT DESTROYS WORK — and a receipt
    with no terminator is not a receipt.** Two halves of one lesson, both measured 2026-10-04.
    `git reflog --date=iso -20` returns **20 `commit:` entries and not one `checkout:` or
    `reset:`**, so the 13:32:58 destruction of one lane's output left **no trace in the
    repository's own history** — the repository cannot corroborate the failure it caused. And
    `_staging\testrun_clothrender_rhi.log` announces `Found 213 automation tests`, completes 117,
    has the right filename and **zero `**** TEST COMPLETE ****` markers** where both complete logs
    carry exactly one. **It was killed mid-run and it looks exactly like a receipt.** *A receipt
    needs its terminator; a count without one is arithmetic on a partial file.*


---

## 0.5 Evidence index

| Fact class | File |
|---|---|
| ⛔ **CURRENT suite receipt — `-nullrhi` (E1 re-run)** | **`_staging\testrun_w99e1_nullrhi.log.copy`** — `Found 270` `:2850`, **269 Success / 1 Fail**, **270 `Test Completed.`, MISSING 0**. The only red is the by-design chase geometry (`:4942`); `SimConstraintsAreAuthored` **Success** (`:3864`, `:3866`). ⚠ the log is untracked in git and measures the uncommitted working-tree asset — §0.13.9 row 6 |
| ⛔ **PRE-E1 receipt — history** | **`_staging\testrun_w99w5_nullrhi.log`** — `Found 270` `:2862`, **268 Success / 2 Fail**, **270 `Test Completed.`, MISSING 0**; the extra red was `SimConstraintsAreAuthored` (`:3876`), since repaired |
| ⛔ **LAST RHI receipt — PRE-5.9, no HEAD run** | **`_staging\testrun_w91e_rhi.log`** — `Found 263`, **262 Success / 1 Fail**, 263 `Test Completed.` (re-counted 2026-12-07). **Never pair with the `-nullrhi` roster** |
| ⛔ **SUPERSEDED 2026-12-07 — the 2026-10-04 `-nullrhi` receipt, history** | **`_staging\testrun_affilcrouch_nullrhi.log`** — `Found 207` `:2672`, **203 Success / 4 Fail**, `**** TEST COMPLETE ****` `:5935` `EXIT CODE: -1` |
| ⛔ **SUPERSEDED 2026-12-07 — the 2026-10-04 RHI receipt, history** | **`_staging\testrun_clothrender2_rhi.log`** — `Found 213` `:3186`, **209 Success / 4 Fail**, `**** TEST COMPLETE ****` `:6552` `EXIT CODE: -1` |
| ⛔ **The four failures, both populations — 2026-10-04 (history)** | Same four names — `-nullrhi` `:3441`/`:3479`/`:3498`/`:4144`; RHI `:3959`/`:3997`/`:4016`/`:4672`. Table in the 2026-10-04 block below. **The HEAD suite has two reds, not four** |
| ⛔ **NOT a receipt** | **`_staging\testrun_clothrender_rhi.log`** — `Found 213`, **117** completed, **zero** `TEST COMPLETE` markers, last line `:5003` `Received RunTests EV100Reference`. Killed mid-run, one minute before the real RHI receipt |
| ⛔ **The 6 render tests absent under `-nullrhi`** | `RendersThePatch` `:4344` · `RendersWithMeasuredContrast` `:6141` · `MainHoverRendersTheAnimatedState` `:6221` · `PausePageRenders` `:6273` · `RendersPixels` `:6293` · `SettingsRenders` `:6434` — **all in the RHI log, in neither `-nullrhi` path set; the reverse difference is empty** |
| 🚨 **The `-ExecCmds` quoting rule** | `_staging\run_suite.ps1` (**151 lines**) — carries the quotes, prints the filter **as the engine receives it**, fails loudly on found=0. Broken form: `GrandpaNight+N`. Receipt of the working form: `testrun_affilcrouch_nullrhi.log:569` |
| 🚨 **Kill → build → relaunch** | `_staging\rebuild_and_launch.ps1` (**51 lines**) — kill, sleep 6, build, re-arm `PackageRestoreData.json`, launch, poll `http://127.0.0.1:8000/mcp` for HTTP 200 |
| ✅ **CURRENT Shipping build receipt — UE 5.9** | **`_staging\w99_build_shipping_1.log:141`** `Result: Succeeded`, 83 actions (`:136` `[83/83]`), 320.36 s (`:138`), output binary (`:139`) — measured 2026-12-07. On disk: `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` **190 835 712 B**, mtime **2026-12-06 19:26** |
| ⛔ **SUPERSEDED 2026-12-07 — the 2026-10-04 Shipping receipt, history** | **`_staging\build_shipping_engfix.log:36`** `Result: Succeeded`, 41.77 s `:37`, link `:28`. ⛔ **the `.exe` on disk is 21:10:17 and post-dates it — pair them only as two separate facts** |
| ✅ **Binaries NOW (2026-12-07)** | `.exe` **190 835 712 B** @ **2026-12-06 19:26** (the 5.9 link) · `UnrealEditor-GrandpaNight.dll` **5 411 328 B** @ **2026-12-07 09:57** — both measured on disk this pass. The 04.10 pair (**180 784 640 B** / **3 982 336 B**) is history |
| ⛔ **No numeric build exit code exists** | Every build log read in full; none records one. **§0.1.10 item 2 stands** |
| 🚩 **RENDER-GATE receipts, all 04.10.2026 20:39** | `Saved\shots\gn_menu_main.png` · `gn_settings.png` (**`Back` below the fold**) · `gn_calib_screen.png` (**left-edge clipping GONE, no tick labels**) · `gn_loading_screen.png`. ⚠ **`Saved\` is gitignored — commit the image with the claim** |
| 🔒 **`BP_Threat` protected state** | SHA256 **`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`**, **77 735 B**, mtime **30.09.2026 11:39:56**, clean vs HEAD |
| 🛑 **The Shipping-break gate** | `Tests\GNModuleBoundaryTests.cpp` (588 lines, `3e76cf5`); `GrandpaNight.Module.GateDetectsUnrealEd` `testrun_clothrender2_rhi.log:4201`, `…NoEditorOnlyDependency` `:4208`. 🚨 **and `GNMenuButtonAnimTests.cpp` is still unguarded — 1 585 lines, zero `#if`, 1 of 23** |
| 🛑 **The engine's throw** | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Editor\UnrealEd\UnrealEd.Build.cs:12-15` — `if` `:12`, `throw` `:14` |
| ✅ **v43 is shipped** | `GNThreat.cpp:1131` desired path · **`:1150`** `SetSkeletalMesh(V43)` · **`:1158`** the readback log. ⚠ **the 14:23 block's `:1085`/`:1104` are stale — the file is 2 206 lines** |
| **Face azimuth, two routes** | `GNThreat.cpp:1120` citing `_staging\build\face_azimuth_measure_GN_Grandpa_v43.json` (`"verdict": "PASS"`) — `Route A +90.000 deg and Route B +90.000 deg … agreement 0.000`. `UNVERIFIED (inherited)`: the 14:23 block cited `GNThreat.cpp:1072-1073`, which has moved |
| **Camera cut is a dedicated field** | `MovieScene.cpp:1379` `GetCameraCutTrack()` · `:1381` · `:1397` `SetCameraCutTrack` · `MovieSceneTimeHelpers.cpp:133` counts it **outside** the root list. ⛔ **NOT `MovieSceneSequenceExtensions.cpp` — that file does not exist here** |
| **Nav agent values + the false lead** | `Config\DefaultEngine.ini:896` (44 / 192 / step 45 / `bCanJump=False`) · header `:850` · `ClearArray` `:895` · **`bForceRebuildOnLoad=True` `:848`** · `bTickWhilePaused=False` false lead `:857` · the **wrong** `RecastNavMesh` pair `:801-802` under header `:800` |
| **`bCanJump=False` is inert** | **`GNThreat.cpp:924`** `GetCharacterMovement()->JumpZVelocity = 0.0f;` — ⛔ **not `:878`, and not `known-false-claims.md` §53's `:694`** |
| **Park navmesh** | `_staging\nav_island_report.txt` — `441/441`, `840 tried / 840 linked`, `ISLANDS=1 sizes=[441]`, EDITOR **and** PIE, `agent_radius=44.0; agent_height=192.0` |
| **Home navmesh** | `_staging\homecol_final4.json` — `tested=441 on_mesh=418`, `z=[0.0..260.0]`, with a 441/441 park control. ⛔ **its `ISLANDS=418` and `adjacency=0/840` are the broken-pathfinder artefact** |
| ⛔ **Tower navmesh — RETRACTED, it bakes** | `known-false-claims.md` §52 citing `_staging\pie_L_TowerNight.log:2907` / `:3218` (`agent radius 44.0`), `:3236` (`build time: 7.67s`) — `UNVERIFIED (inherited)` |
| **RT scene BuildMode by tier** | `Config\DefaultScalability.ini:170` `:206` `:256` = **0** (GI tiers 0-2) · `:305` = **1** (tier 3) · written by `GNGameUserSettings.cpp:1503` — `UNVERIFIED (inherited)` |
| **Path Tracing is a view mode** | `GNMenuSystem.h:261-267` · `GNMenuSystem.cpp:1786` (`VMI_PathTracing`, editor-bound) · `:1594-1602` (probe only) — `UNVERIFIED (inherited)` |
| **Tower cannot be climbed** | `Research\tower_audit_2026-10-04.md:689` (40 cm over 105 links) · `:313`/`:686` (45 cm step) · `:310`/`:762` (**274.4 cm** worst shortfall, 6 of 15 gaps) — `UNVERIFIED (inherited)`. ⚠ **orthogonal to the retraction above: the tower *bakes* and the tower still *cannot be climbed*** |
| **Factory has no second floor** | `Research\factory_audit_2026-10-04.md:493` · `factory_second_floor_2026-10-04.md:209` (deck top `-520.0`) — `UNVERIFIED (inherited)` |
| **Cloth asset** | `Content\GN_Character\CA_GN_Cloak.uasset` — working tree **1 406 888 B**, mtime **2026-12-07 11:52**, sha256 `d4dfdbc7…` is the **E1 repair, verified and suite-green** (`SimConstraintsAreAuthored` Success, `testrun_w99e1_nullrhi.log.copy:3864`). The **HEAD blob 1 401 344 B** (`git cat-file -s`) is the **pre-E1 red state** (`testrun_w99w5_nullrhi.log:3876`) until the asset is committed — **no commit is authorized here**. The **5 279 B** stub this row carried is history (04.10); `54f1187`; `Tests\GNClothAssetTests.cpp:72` |
| **The `git checkout` incident** | `Research\subtitle_audible_capture_2026-10-04.md:12-13` — ⛔ **`git reflog` cannot corroborate it** (20 `commit:` entries, zero `checkout:`/`reset:`); it is a lane's account |
| ⛔ **the eye-gate flat-patch band** | `Research\emissive_headroom_result_2026-10-04.md:169-171`, `:422-425` · `emissive_headroom_plan_2026-10-04.md:549`/`:556`/`:637` |
| ⛔ **the azimuth sweep** | `Research\eyes_flicker_gate_e4_2026-10-03.md:44-47` — the face is at **`az=270`** |
| ⛔ **wrong-sign predecessor** | `_staging\testrun_yawfix_nullrhi.log:3980` — `rel_yaw=90.000` |
| **Face yaw PIE receipt** | `Saved\Logs\NightWithGrandpa.log:3300` — `threat face yaw applied=1 rel_yaw=-90.000` — `UNVERIFIED (inherited)`, ⛔ **the live log truncates on every editor launch** |
| **Eye breath verdict** | **`Research\eyes_flicker_time_verdict_2026-10-04.md`** — paused clock `:38-40`, controlled comparison `:79-90`, saturation `:96-98` |
| **Eye breath authoring** | `_staging\build\eyes_flicker_author_e5_result.json`, `eyes_repair_breath_w_result.json` |
| **`EyeEmissive` cold verify** | `_staging\build\eye_emissive_cold_verify.json` — `cold_read_via_gate_path: 8.0`, `verdict: PASS` |
| **Eye-gate instrument failure** | `_staging\build\e4_instrument_check.json` — `criterion1_measurable: false` |
| **Face yaw reasoning + controls** | `Research\face_yaw_verdict_2026-10-03.md` |
| **Cloth author** | `Source\GrandpaNight\GNClothCollectionAuthor.h` / `.cpp`; `SavePackage` at `.cpp:1440`, include `:43` |
| ✅ **HDR calibration reachability** | `GNMenuSystem.h:564-566`; the refusal at `GNMenuSystem.cpp:921-925` `LogRefusal(…, TEXT("no-widget-class"))`; the fix `GrandpaNightGameMode.cpp:380`; the row `GNMenuWidget.cpp:2258`. ✅ **re-derived this pass** — ⛔ **the 14:23 block's `GNMenuSystem.h:806-807` / `.cpp:734-738` / `GameMode.cpp:369-380` are stale pointers to the same facts** |
| LTCG permission | `Source\GrandpaNight.Target.cs:13`, `Source\GrandpaNightEditor.Target.cs:13` — `UNVERIFIED (inherited)` |
| `bOverrideBuildEnvironment` | `Source\GrandpaNightEditor.Target.cs:14`, `Source\GrandpaNight.Target.cs:25` — `UNVERIFIED (inherited)` |
| ⛔ **The render gate — the procedure itself** | `docs\topic\known-false-claims.md` §38 — *"The render gate needs no written procedure"*, recorded as an **absence** on 30.09 |
| ⛔ **The `EditorStartupMap` trap** | `Config\DefaultEngine.ini:2` `GameDefaultMap` · **`:3` `EditorStartupMap`** — both `L_ParkNight`. Any measuring script must `load_level` and assert the map name **three** ways |
| ⛔ **The `query_extent` default** | `(0,0,0)` matches nothing → **1 681** false "no floor" readings. Docstring at `_staging\homecol_final2.json:5`; `known-false-claims.md` §40, §60 |
| **Shipping link census** | `Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp` — **1 381 lines**, **1 165** `.obj`, **123** `.lib`, `/LTCG` `:15`, **15** project objects, mtime 04.10.2026 **16:03:48** |
| **Editor link census** | `Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\UnrealEditor-GrandpaNight.dll.rsp` — **117** lines, **13** `.obj`, **56** `.lib` of which **31** are `UnrealEditor-*.lib` (**this is where "22" lived**), `/LTCG` `:14`, mtime **20:29:50** |
| Compile flags | **114** `.rsp` under `Intermediate\` — `/GL` in **26**, `/Ox` **25**, `/Ot` **25**, `/LTCG` **3**, **`/O2` 0** |
| 🔒 **Voice licence** | `AUDIO_SOURCES.md:17-24` — **VoxCPM2 / Apache-2.0**, **not** CPML; `:114` the 44 lines `YES*`; `:127-128` the headline. Archive `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928` is **SUPERSEDED, does not ship** |
| 🔊 **Audio caps** | `DefaultEngine.ini:26` `AudioMaxChannels=32` · **`:654`** `+QualityLevels=(…,MaxChannels=32)` · `:618-619` voice-cap-not-speakers · `:621-627` the two 8s are unrelated · `:629-646` why 8 was silent and culled · `:648-653` why 32. Fixed by `2249ad2` |
| ⛔ **retired receipts, kept not deleted** | `testrun_unbreak_nullrhi.log` / `_rhi.log` (206/197-9, 212/203-9) · `testrun_yawcorrect_nullrhi.log` (184/179/5) · `testrun_texrestore_nullrhi.log` (178/178) · `testrun_wave_full.log` (161/156/5) · `testrun_full_100.log` (100/100) · `build_shipping_final.log` (the 11:46 link) |
| ⛔ **older receipts, kept not deleted** | `Editor build receipt` — `_staging\build_setrender.log`, `Result: Succeeded` · `The 30.09 error ledger` — `_staging\build_*.log`, **24** files, `Result:` lines · `Test suite receipt` — `_staging\testrun_pc.log`, **68/0**, `:2680`, `:3770` · `Link flags + object list` — `Intermediate\…\UnrealEditor-GrandpaNight.dll.rsp:14`, `:44-49`; `.lib.rsp:5` · `This pass's verification log` — `Research\build_report_rewrite_2026-09-30.md`. ⚠ **all six are `UNVERIFIED (inherited)` — carried forward unverified from the 2026-09-30 index, and all superseded by the receipts above** |
| Engine version | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version` — ✅ **engine source IS on this machine** at `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` |
| Canonical build wrappers | `.buildfix\build-msvc.ps1` · `_staging\rebuild_and_launch.ps1` · `_staging\run_suite.ps1` · `fa322e3`'s repeatable Shipping script |
| DLSS / Reflex runtime | `Saved\Logs\NightWithGrandpa.log:2931`, `:2959`, `:1553` — `UNVERIFIED (inherited)`, **the live log rotates on every launch** |
| DLSS config | `Config\DefaultEngine.ini:485`, `:495`, `:500`, `:577-578` — `UNVERIFIED (inherited)` |
| ⛔ **this pass's register** | **the top block's `UNVERIFIED` table**, items A-L |
| Archived 4 201-line text | `git show 82b6a00:BUILD_REPORT.md` |
| Retraction register | `docs/topic\known-false-claims.md` — ⚠ **§51's closing sentence and §53's `:694` both carry stale pointers; see the top block** |
