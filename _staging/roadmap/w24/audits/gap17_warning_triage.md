# GAP-17 warning triage — L8 (2026-12-16/17)

Read-only audit; no editor, UBT, build, or source/config/content edit was performed by this lane.
Only file written: this file. All paths are under `E:\GNight\`.

Scope of logs scanned: **47 unique `.log.copy` / suite logs**, 204,734 lines / 28,670,287 bytes:
`_staging/roadmap/w19/logs/*.log.copy` (11), `_staging/roadmap/w20/logs/*.log.copy` (5),
`_staging/roadmap/w23/editor/logs/*.log.copy` (14), `_staging/roadmap/w24/gap19/*.log.copy` (14),
`_staging/testrun_w23merged_{rhi_rhi,nullrhi_nullrhi}.log.copy` (2),
`_staging/testrun_w24sab_nullrhi_nullrhi.log` (1).

---

## 1. GAP-17 current state (citations)

**ROADMAP still carries the old wording.** `docs/ROADMAP.md:712`:

> "GAP-17 — 5.9 editor pass owed: per-level migration-warning triage + one native-`Read` level frame per map. … no one has opened the four levels in the 5.9 editor, classified the migration warnings the log did not surface, or judged a level frame. … Assigned to the w19 editor lane; the park is the minimum, the other three maps are the actual gap."

That text is stale against the project's own receipts, and it already contradicts another ROADMAP row:
`docs/ROADMAP.md:202` records the **W19 editor pack — 9 PASS / 1 UNVERIFIED**, with **level frames 4/4 PASS** (park 1 220 866 B, factory 493 215 B, tower 1 202 402 B, home 687 865 B).

What later waves actually did:

- **w19 `level_frames` opened all four maps in the 5.9 editor**, one bounded process per map via
  `W19_LEVEL`, RHI up, read-only (no save). Per-map PASS verdicts and frame bytes:
  `_staging/roadmap/w19_editor_receipt.md:110-133` (Park, `frame_bytes=1220866`),
  `:137-163` (Factory, `frame_bytes=493215`), `:167-189` (Tower, `frame_bytes=1202402`),
  `:193-220` (Home, `frame_bytes=687865`). Stage design and PASS predicate are in
  `_staging/roadmap/w19/level_frames.py:1-105`; manifest notes `_staging/roadmap/w19/w19_manifest.md:12-18`, `:133-164`.
- **The w19 "triage" was token counts, not warning classification.** `level_frames.py:351-405` counts
  only the regex tokens `LogLevel:`, `LogProperty:`, `Warning:`, `Error:`, `LogPython:` over `script`
  / `load` / `whole_log` windows; non-zero warnings were reported as findings, not gated
  (`w19_editor_receipt.md:125-128`, `w19_manifest.md:133-164`). No per-class triage existed before
  this audit.
- **The w19 lane explicitly did not run the native-`Read` gate** on any frame
  (`w19_editor_receipt.md:125-127`, `:433`). Its per-level logs also exposed a real defect: 14 unique
  `LevelMats` assets logged `Failed to compile Material for platform PCD3D_SM6, Default Material will
  be used in game` (`w19_editor_receipt.md:408-419`).
- **w20 fixed that defect and re-captured AFTER frames for all four maps.**
  - Generator fix `sampler_type_for()` in `_staging/build/ingest_level_materials.py`
    (`_staging/roadmap/w20/w20_levelmats_receipt.md:34-50`).
  - Live asset fix: `w20_lmats_20261209-224125Z.log.copy:3921`
    `W20 LMATS VERDICT: PASS fixed_materials=14 nodes_changed=39 saved=14 compiled_failures=0`
    (`w20_levelmats_receipt.md:141-148`); 36 pre-fix compile-failure lines are in that same log
    before the last fix line (`w20_levelmats_receipt.md:187-190`).
  - Fresh-process read-back: `w20_lmats_verify_20261209-225727Z.log.copy:3578`
    `W20 VERIFY VERDICT: PASS nodes=53 bad=0 missing_texture=0 load_failures=0`
    (`w20_levelmats_receipt.md:215-232`).
  - AFTER frames (same `level_frames.py`): Park `w20_lf_park_...:3625` 1 218 760 B; Factory
    `w20_lf_factory_...:3613` 529 933 B; Tower `w20_lf_tower_...:3628` 1 187 185 B; Home
    `w20_lf_home_...:3634` 711 129 B (`w20_levelmats_receipt.md:247-261`). `Failed to compile
    Material` per map went 15→0, 23→0, 29→0, 73→0, and 0 globally in all four AFTER logs
    (`w20_levelmats_receipt.md:265-280`).
  - **Lead native-`Read` verdict on the AFTER frames** is recorded in `w20_levelmats_receipt.md:291-306`:
    Home (checkerboard gone, planks/plaster real), Tower (checkerboard gone, concrete/metal real),
    Park (unchanged control), **Factory floor still uniform grey — visually UNVERIFIED**
    (`:300-306`, UNVERIFIED register `:332-338`).
- **w23 added five park-only frames judged by the orchestrator's native `Read`.**
  `_staging/roadmap/w23/w23_editor_receipt.md:189-199`: `park_census_20261210_183254_bird.png`,
  `..._eye.png`, `park_art_20261210_184530_carousel_near.png`, `..._plaza_diag.png`,
  `..._gate_south.png`; verdict "textured and readable in all five frames — not a [greybox]"
  (`:199-204`), all under `_staging/roadmap/w23/editor/frames/`. The rest of w23 is park-only
  (census/art frames) or non-level: tower nav probe PASS with no frame (`:231-284`), RU/EN language
  switch FAIL (`:288-360`), park skip+subtitle PIE PASS (`:364-421`). w23 did not open Factory,
  Tower, or Home for frames.
- **w22 status audit's park row is superseded by w23.** `_staging/roadmap/w22/w22_status_audit.md:68`
  says "Still no judged park art frame … UNVERIFIED"; that audit predates the w23 editor run and is
  overtaken by `w23_editor_receipt.md:189-204`.
- `_staging/roadmap/editor_wave_receipt.md` has no `migration` / `warning triage` / `GAP-17` hits; it
  is not evidence for this gap.

**Bottom line:** the "no one has opened the four levels in the 5.9 editor / no level frame" half of
GAP-17 is already done (w19 loaded all four and captured frames; w20 re-captured after the material
fix; native-Read verdicts exist for Park/Tower/Home, and Factory was viewed but its grey floor is
UNVERIFIED). What is genuinely still open is: (a) per-class warning triage from the logs (this
document), (b) any editor-UI-only migration diagnostics not written to logs (needs editor or a
waiver), (c) Factory floor re-judge/fix or waiver, (d) a real unresolved content warning
(`M_Tower_Glass_Grime` on Nanite), and (e) folding the ROADMAP row.

---

## 2. Warning census (47 logs, measured this session)

### 2.1 Requested classes — aggregate table

| class / token | count (47 logs) | where / sample | triage |
|---|---|---|---|
| `migration` (case-insens.) | **121** | all are `LogAssetRegistry: Display`; two templates: `FindShardedCacheFiles: 1 via .ref, 0 via migration fallback, 1 total` and `CleanupOrphanedCacheFiles: ... 0 old-style pre-migration (kept) ...`; e.g. `_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy:94`, `:97`; `_staging/roadmap/w19/logs/w19_credits_capture_20261209-220247Z.log.copy:94` | **Benign/known** — engine asset-registry shard-cache migration counters, zero Warning/Error tokens in any `migration` line |
| `LogLinker` | **0** | — | Clean |
| `LogAssetRegistry` | **609** | e.g. `gap19_pie_20261210-233009.log.copy:94`, `:96-98`; 0 of 609 lines carry `Warning:` or `Error:` | **Benign/known** — Display/info registry lines only |
| `deprecated` (case-insens.) | **66** | 46 × `LogDerivedDataCache: Warning: InstalledLocal: The FileSystem cache store is deprecated ... Migrate to Unreal Zen Storage` (newest PIE `:1373`); 8 × `LogPython: Warning: .../w19/level_frames.py:281: DeprecationWarning: EditorLevelLibrary ... set_level_viewport_camera_info` (e.g. `w20_lf_home_...:3568`); 6 × `gap19_pie_driver.py` `TraceTypeQuery.TRACE_TYPE_QUERY1` deprecation (newest PIE `:5126`, `:1032` etc.); 2 × `author_cutscenes.py` `add_spawnable_from_class`; 2+2 notes about the deprecated 5.5 extension being required in `/w23_bake_...` (`:3703`, `:3706`, `:3708`) | **Benign/known** — engine DDC deprecation notice + tooling-script deprecations; none is a level/content migration failure |
| `LogUObjectGlobals: Warning` | **6** | only suites: `testrun_w23merged_rhi_rhi.log.copy:4931` (`CA_DoesNotExist` inside `CensusFailsLoudlyOnAMaterial`, started `:4926`, Success `:4933`) and `:6525` (`GN_NoSuchAnimAsset` inside `PlayAnimRefusesAMissingAsset`, `:6522`/`:6527`); same at `testrun_w23merged_nullrhi_nullrhi.log.copy:4169`, `:5752`; 2 in `testrun_w24sab_nullrhi_nullrhi.log` | **Benign/test-induced** — deliberate negative-path test loads; zero in any editor/PIE log |
| `Failed to compile` | **641** | all in w19 logs: `w19_lf_park...` 15, `w19_lf_factory...` 23, `w19_lf_tower...` 29, `w19_lf_home...` 73 (`w20_levelmats_receipt.md:43-48`); `w19_cs03_20261209-215501Z.log.copy` 453 (first `:3271`, 13 of 14 mats pre-fix); `w19_credits_capture...` 3 (`:3247`), `w19_footstep_import...` 3, `w19_footstep_verify...` 3, `w19_pie_carousel...` 3; `w19/logs/w20_lmats_20261209-224125Z.log.copy` 36 pre-fix lines (`w20_levelmats_receipt.md:187-190`). **0** in all 33 w20/w23/w24/suite logs (including all 4 w20 AFTER logs, `w20_lmats_verify`, 14 w23 editor, 14 w24 gap19, 2 w23 suites, w24sab) | **Real defect, FIXED** by w20 (14 `LevelMats`, `sampler_type_for`); re-measured 0 in all four fresh AFTER logs (`w20_levelmats_receipt.md:265-280`) |
| `World Memory Leaks` | **3** | all three are a **quoted string inside the by-design red test's error text**, not an engine log line: `testrun_w23merged_nullrhi_nullrhi.log.copy:6308` and `testrun_w23merged_rhi_rhi.log.copy:7081` and `testrun_w24sab_nullrhi_nullrhi.log:6340`, in `EscapeAndLoseGatesResolveAgainstRealLevels`; substring is `'World Memory Leaks: 1 leaks objects and packages'` quoting AGENTS §3 trap 7 | **False positive** — no actual `UWorld` leak warning exists in any of the 47 logs |
| `Warning: Plugin` / `LogPluginManager: Warning` | **0** | — | Clean |
| `LogLevel:` | **0** | — | Clean |
| `LogProperty:` | **0** | — | Clean |
| any `Warning:` | **3 320** | across 47 logs | mostly shared engine/plugin noise + tests + product runtime; triaged below |
| any `Error:` | **1 047** | across 47 logs | mostly editor-boot self-test lines and test expected errors; not the GAP-17 warning gate |

### 2.2 Warning classes found by module (all `Log<Module>: Warning:` lines; sum = 3 320)

| module | count | sample path:line | triage |
|---|---|---|---|
| `LogGNLog` | 701 | newest PIE `gap19_pie_...:3628` (`threat nav projection FAILED (attempt 1/60) ... no-polygon-within-max-ladder-extent`), `:3750` (`nav snap refused reason=no-polygon-in-slab desired_z=126.8 ...`), `:3961` (`music cache OVER CAP after trim: 65.9MB > 48.0MB`), `:3758` (`cutscene input released controller=GNMenuPlayerController_0`). In suites e.g. `testrun_w23merged_nullrhi...:4383` `audio director resolve FAILED reason=no-UGameInstance`, `:4384` `menu resolve FAILED`, `:4639` jumpscare skips | **Mixed.** Editor/PIE product runtime warnings (nav projection / nav snap / input release / music cache) are real runtime observations, **not 5.9 migration warnings**; suite occurrences are test-fixture negative paths. Newest PIE detail: 114 warnings = 84 `nav snap refused`, 21 `threat nav projection FAILED` (attempts 1–21, `:3628`–`:4084`), 1 retrying (`:3629`), 6 `cutscene input released`, 2 music cache over cap. First PIE session (`PIE START :3690` … `STOP :4110`) never got the threat onto navmesh; a fresh StartPIE created a new PIE world (`:4112`–`:4119`) and projection **succeeded at rung=0** (`:4174`: `projected=(0,2600,20) ... rung=0`), followed by 4 more successes in later sessions. w23's park PIE also failed 2 attempts (`w23_skip_pie_...:3654`, `:3838`) then succeeded at `:3926` 2 attempts in. This is the documented slow-bake retry path (`Source/GrandpaNight/GrandpaNightGameMode.cpp:1720-1759`, `:1819-1835`), not a proven level fault. Needs gameplay/PIE lane review for first-session warm-up behaviour; not editor migration. |
| `LogAutomationController` | 671 | `testrun_w23merged_rhi...:7684` etc. (warnings echoed from product tests); the one by-design red test `:7081` | **Test-harness induced/known** — echoes product warnings emitted by unit-test negative paths; not level-load warnings |
| `LogMaterial` | 641 | see `Failed to compile` row; e.g. `w19_lf_home_...:3266` | **Real defect, FIXED w20** |
| `LogStreamlineAPI` | 444 | 13 per 36 editor/PIE logs; newest PIE `:1481` (`dlss_gEntry.cpp:143 Failed to obtain DLSS-G min spec requirements from NGX, using SL defaults`), `:1482` (`dlss_gEntry.cpp:345 Disabling DLSS-G since it is not supported on current hardware`), `:1497`–`:1537` (`pluginManager.cpp:807 Ignoring plugin 'sl.*' v2.14.1 ... duplicate of already-loaded v2.14.16`), `:1540` (`Ignoring plugin 'sl.dlss_g' since it is not supported on this platform`), `:4208` (`slFreeResources` callback absent) | **Benign/known** — NVIDIA Streamline/DLSS plugin duplication + hardware unsupported notices in editor environment |
| `LogWorld` | 246 | 82 per suite log, e.g. `testrun_w23merged_rhi...:5121` `CleanupWorld called on a world that has begun play, missing call to EndPlay (World_1)` inside test `ForcedExhaleIsExactlyTheStalkThreshold` (started `:5113`) | **Test-fixture induced** — world tear-down in tests; zero in editor/PIE logs |
| `LogUdpMessaging` | 184 | 4 per editor log; newest PIE `:1979` `Failed to join multicast group '230.0.0.1:6666' on detected local interface '26.71.113.198'` | **Benign/environment** |
| `LogStreamlineRHI` | 58 | newest PIE `:3564` `PIE mode (PlayMode_InViewPort) is not supported for Streamline features that require swap chain hooking...` | **Benign/known** — editor PIE-only mode notice |
| `LogConfig` | 47 | newest PIE `:729` `Set CVar [[r.PrecomputedVisibilityWarning:0]]` | **False positive** — token `Warning:` is part of a CVar name; not a warning |
| `LogDerivedDataCache` | 46 | newest PIE `:1373` FileSystem cache store deprecated | **Benign/known** — engine 5.9 DDC deprecation notice |
| `LogTextureGraph` | 46 | newest PIE `:2580` `serialize Var v-1: NOT FOUND for None` | **Benign/known** — engine plugin noise at boot |
| `LogModelContextProtocol` | 46 | newest PIE `:2806` EULA Licensed-Technology notice | **Benign/known** — editor plugin notice |
| `LogStaticMesh` | 38 | 36 × `M_Tower_Glass_Grime` on Nanite `SM_industrial_wall_lamp` (newest PIE `:3268`; every editor/PIE load incl all four w20 AFTER logs; `w20_lf_factory...:3268`, `w20_lf_park...:3267`, `w20_lf_home...:3269`, `w20_lf_tower...:3248`); 2 × same material on `SM_modular_factory_facade` in the two factory loads (`w20_lf_factory...:3552`, `w19_lf_factory...:3586`). Message: `Invalid material [M_Tower_Glass_Grime] used on Nanite static mesh [...]. Only opaque or masked blend modes are currently supported, [BLEND_TranslucentGreyTransmittance] blend mode was specified.` | **REAL content defect, unresolved** — present after the w20 material fix and in the newest (2026-12-10) PIE log; not one of the 14 compile-failing materials. Needs content/editor lane: fix material blend/slot or set Disallow Nanite (or record a written waiver). Visual consequence UNVERIFIED (no comparison frame) |
| `LogCrowdFollowing` | 37 | 1 per editor process, e.g. `w23_skip_pie_...:3550`, `w19_cs03_...:3567`: `Unable to find RecastNavMesh instance while trying to create UCrowdManager instance` | **Benign/known** — editor boot ordering, no map-specific correlation measured |
| `LogRivermax` | 36 | newest PIE `:3239` `Could not find RivermaxSetup registry key. Verify installation and reboot your machine.` | **Benign/environment** — optional NIC plugin not installed |
| `LogEOSSDK` | 23 | only `testrun_w24sab_nullrhi_nullrhi.log:4072-4094` (invalid HTTP response / libcurl SSL connect error for `https://api.epicgames.dev/...` via proxy `127.0.0.1:4444`) | **Benign/environment** — online-services call blocked by proxy in nullrhi suite; not editor migration |
| `LogPython` | 16 | all DeprecationWarning: 8 × w19 `level_frames.py:281` (`w20_lf_home...:3568`), 6 × w24 `gap19_pie_driver.py` `TraceTypeQuery` (newest PIE `:5126`), 2 × `author_cutscenes.py` MovieSceneSequenceExtensions | **Benign tooling** — deprecations in staging scripts, not project content |
| `LogGNClothAuthor` | 6 | `testrun_w23merged_nullrhi...:4167`, `:4170` (`stage 'cast' produced nothing: Material is ... NOT a UChaosClothAsset`; `CA_DoesNotExist did not load`) | **Test-induced negative-path warnings** (inside `CensusFailsLoudlyOnAMaterial`, Success) |
| `LogUObjectGlobals` | 6 | see requested table (`CA_DoesNotExist`, `GN_NoSuchAnimAsset` negative-path tests) | **Test-induced** |
| `LogHttp` | 4 | e.g. newest PIE `:4267` `HTTP request timed out after 3.00 seconds URL=https://www.google.com/generate_204` | **Benign/environment** — connectivity probe |
| `LogMemory` | 4 | 2 in `_staging/roadmap/w24/gap19/gap19_pie_20261210-213437.log.copy:3415` (`Freeing 33554432 bytes (32.0 MiB) from backup pool to handle out of memory.`) and 2 in `gap19_pie_attempt5_oom.log.copy`; followed by `LogOutputDevice: Warning` `:3424` and `LogWindows: Error: appError called ... Ran out of memory ... Файл подкачки слишком мал` `:3428-3429` | **Real environment/runtime failure in an earlier gap19 attempt**, not migration; latest PIE log (`233009`) has 0 `LogMemory` warnings |
| `LogConsoleManager` | 3 | `testrun_w23merged_nullrhi...:3890` `Performance warning: Console object named 'au.AllowAudioSpatialization' shows many (500) FindConsoleObject() calls` | **Test-induced performance warning** — tight test loop |
| `LogStreaming` | 3 | `testrun_w23merged_nullrhi...:5483` `Failed to read file '.../this_file_does_not_exist_ru.wav'` | **Test-induced negative path** (`BadIdAndMissingFileAreRefused`) |
| `LogOutputDevice` | 2 | same OOM logs `gap19_pie_20261210-213437.log.copy:3424` | **Real environment/runtime failure (earlier gap19 attempt)** |
| `LogDLSS` | 11 | `w23_skip_pie_...:3694` `r.ScreenPercentage for DLSS quality mode will be ignored because overridden by editor settings` | **Benign/known** — editor viewport override notice |
| `LogZenServiceInstance` | 1 | `gap19_pie_20261210-204157.log.copy:1505` `Local ZenServer AutoLaunch initialization timed out waiting for service to become healthy, waited 30.925 seconds` | **Benign/environment** — ZenServer startup timeout in an earlier gap19 attempt; no repeat in newest log |

### 2.3 Representative per-log counts (measured)

| log | lines | `Warning:` | `Error:` | migration | AssetRegistry | deprecated | Failed to compile | World Memory Leaks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy` (newest PIE) | 5 542 | 146 | 19 | 2 | 12 | 2 | 0 | 0 |
| `_staging/roadmap/w23/editor/logs/w23_skip_pie_20261210-141711Z.log.copy` | 4 068 | 37 | 17 | 2 | 12 | 1 | 0 | 0 |
| `_staging/roadmap/w23/editor/logs/w23_park_census_20261210-133219Z.log.copy` | 3 871 | 24 | 17 | 3 | 14 | 1 | 0 | 0 |
| `_staging/roadmap/w23/editor/logs/w23_art_frames_20261210-134507Z.log.copy` | 3 885 | 24 | 17 | 3 | 14 | 1 | 0 | 0 |
| `_staging/roadmap/w23/editor/logs/w23_bake_20261210-131343Z.log.copy` | 4 131 | 10 | 16 | 3 | 14 | 4 | 0 | 0 |
| `_staging/roadmap/w20/logs/w20_lf_park_20261209-232956Z.log.copy` (AFTER) | 3 844 | 24 | 17 | 3 | 14 | 2 | 0 | 0 |
| `_staging/roadmap/w20/logs/w20_lf_factory_20261209-233049Z.log.copy` (AFTER) | 3 831 | 26 | 17 | 3 | 14 | 2 | 0 | 0 |
| `_staging/roadmap/w20/logs/w20_lf_tower_20261209-233154Z.log.copy` (AFTER) | 3 847 | 25 | 17 | 3 | 14 | 2 | 0 | 0 |
| `_staging/roadmap/w20/logs/w20_lf_home_20261209-233249Z.log.copy` (AFTER) | 3 853 | 25 | 17 | 3 | 14 | 2 | 0 | 0 |
| `_staging/testrun_w23merged_rhi_rhi.log.copy` | 10 007 | 443 | 19 | 2 | 12 | 1 | 0 | 1 (quoted text) |
| `_staging/testrun_w23merged_nullrhi_nullrhi.log.copy` | 9 118 | 441 | 18 | 2 | 12 | 1 | 0 | 1 (quoted text) |
| `_staging/testrun_w24sab_nullrhi_nullrhi.log` | 9 150 | 488 | 20 | 2 | 12 | 1 | 0 | 1 (quoted text) |

Notes on adjacent non-warning noise (not requested classes, measured in newest PIE
`gap19_pie_20261210-233009.log.copy`): 16 × `LogAutomationTest: Error: Condition failed`
(`:2581`–`:2596`, preceded by engine self-test lines `LogTemp: Error test: UE::UnifiedErrorTest...`
`:2575`–`:2578`), and 1 × `LogRHI: Error: QueryStatistics failed for the current process use of
GPU0` (`:3670`). These are editor-boot/harness noise, not level migration warnings.

`_staging/roadmap/w24/gap19/gap19_pie.log` is the same size as the newest copy (777 082 B); it is
not a separate log. `Saved/Logs/` newest UE logs are not 5.9 evidence: `NightWithGrandpa.log`
(474 693 B) is dated 2026-11-07 and `UnrealPak.log` 2026-12-10 13:02; the rest are AutoSDKInfo
files. Newest 5.9 editor/PIE logs on disk are the copies in `_staging/roadmap/w24/gap19/`.

---

## 3. Level-frame coverage matrix (map × frame × native-Read verdict)

Legend: **LF1** = w19 `level_frames` frame; **AFTER** = w20 re-capture after the LevelMats fix;
w23 frames are park-only art/census captures (not PlayerStart frames).

| map | LF1 frame exists | AFTER frame exists | native-`Read` verdict | citations / residual |
|---|---|---|---|---|
| `L_ParkNight` | `_staging/roadmap/w19/level_frames/LF1_L_ParkNight_playerstart.png` 1 220 866 B | `AFTER_L_ParkNight_playerstart.png` 1 218 760 B | **Yes, via w20 lead** ("unchanged (control)", `w20_levelmats_receipt.md:299`) **and w23 five park frames** judged textured/readable, not greybox (`w23_editor_receipt.md:189-204`). w19 LF1 itself was not judged by w19 (`w19_editor_receipt.md:125-127`, `:433`) | `w19_editor_receipt.md:110-133`; `w20_levelmats_receipt.md:247-261`; frames `_staging/roadmap/w23/editor/frames/park_census_20261210_183254_{bird,eye}.png`, `park_art_20261210_184530_{carousel_near,plaza_diag,gate_south}.png` (measured on disk: 1 398 961 / 1 702 901 / 1 653 476 / 1 951 678 / 1 657 820 B) |
| `L_FactoryNight` | `LF1_L_FactoryNight_playerstart.png` 493 215 B | `AFTER_L_FactoryNight_playerstart.png` 529 933 B | **Viewed by lead, but NOT cleanly passed:** floor still uniform grey; explanation "not one of the 14; matches `affected_engine=6` WorldGridMaterial residual" is a hypothesis, **visually UNVERIFIED** (`w20_levelmats_receipt.md:300-306`, `:334-338`) | `w19_editor_receipt.md:137-163`; `w20_levelmats_receipt.md:250`; `pitch_nonzero=6` finding (six spotlights, `AAA_Task_00..05` pitch −62) recorded at `w19_editor_receipt.md:155-163` / `w20_levelmats_receipt.md:250`; no w23 factory frames |
| `L_TowerNight` | `LF1_L_TowerNight_playerstart.png` 1 202 402 B | `AFTER_L_TowerNight_playerstart.png` 1 187 185 B | **Yes — PASS** by lead: checkerboard gone; concrete and metal read as real materials (`w20_levelmats_receipt.md:298`) | `w19_editor_receipt.md:167-189`; `w20_levelmats_receipt.md:251`; w23 tower nav probe captured no frame (`w23_editor_receipt.md:231-284`) |
| `L_HomeDawn` | `LF1_L_HomeDawn_playerstart.png` 687 865 B | `AFTER_L_HomeDawn_playerstart.png` 711 129 B | **Yes — PASS** by lead: checkerboard gone; plank floor and plaster read as real materials (`w20_levelmats_receipt.md:296-297`) | `w19_editor_receipt.md:193-220`; `w20_levelmats_receipt.md:252`; open map-actor finding from w19: `BP_Threat_C_0` `mis_rotated=True` live `roll=180.0 pitch=0.0 yaw=180.0` vs declared intent −50.8 (delta −129.20°) (`w19_editor_receipt.md:210-220`, `:420-423`) — status not re-measured by this lane |

Frame-mechanism provenance notes:
- w19 LF1 JSON/provenance originals are preserved in `_staging/roadmap/w20/before/`; the map-keyed
  JSONs under `_staging/roadmap/w19/level_frames/` are the AFTER copies (`w20_levelmats_receipt.md:257-261`).
- Both LF1 and AFTER PNGs are present in `_staging/roadmap/w19/level_frames/` with sizes matching the
  receipts (measured by directory listing this session).
- **Does w23's park frame set count as partial evidence?** Yes, but **park only**, and it is an
  art/census camera set rather than the PlayerStart frame: five frames, native-`Read` judged
  (`w23_editor_receipt.md:189-204`). It does not cover Factory, Tower, or Home, and it does not
  resolve the Factory grey floor.
- w19's own receipt recorded that it did not run the native-`Read` gate on LF1 frames
  (`w19_editor_receipt.md:125-127`, `:429-436`); w23 also did not re-judge the w20 AFTER frames.

---

## 4. What remains, and what kind of lane closes it

1. **Non-editor (docs/meta lane): fold GAP-17 in ROADMAP.**
   Replace `docs/ROADMAP.md:712` with the measured state: w19 loaded all four maps and captured
   LF1 frames, w20 fixed 14 LevelMats and re-captured AFTER frames with lead native-`Read` verdicts
   (Park/Tower/Home passed; Factory floor grey UNVERIFIED), w23 added five judged park art frames;
   this audit supplies the per-class warning triage. The contradiction with `docs/ROADMAP.md:202`
   should be resolved in the same edit.

2. **Non-editor: per-level log-visible warning classification is deliverable from existing logs**
   (this document). Every one of the four w20 AFTER logs is free of `Failed to compile`, `LogLinker`,
   `LogUObjectGlobals: Warning`, real `World Memory Leaks`, `LogLevel:`, and `LogProperty:` lines.
   Their remaining warning payloads are the shared benign engine/plugin set (Streamline, DDC, Udp,
   TextureGraph, MCP, Rivermax, CrowdFollowing, plus the **real** `LogStaticMesh` Nanite warning).
   If GAP-17's "load log with warning count/classification" is satisfied by these logs plus this
   audit, the only irreducible editor-only piece is the next item.

3. **Editor lane (only an editor can close): editor-UI-only migration diagnostics.**
   The phrase "classified the migration warnings the log did not surface" refers to diagnostics
   that would appear only in the editor's MessageLog/Content Browser/notification UI, not in the
   text log. There are **zero** `migration` warning/error lines in 47 logs (only Display counters),
   and the full 5.9 resave already happened (`docs/ROADMAP.md:235`, citing 673/673 packages), so no
   log-visible migration warning is outstanding — but whether any UI-only migration diagnostic
   exists was not measured here and cannot be from logs. Either an editor lane opens each map and
   records/waives the UI message log, or GAP-17 records a written waiver for that residual.

4. **Content/editor lane: `M_Tower_Glass_Grime` on Nanite.** Real unresolved warning in every
   editor/PIE load (`LogStaticMesh`, 38 lines / 36 files): translucent material used on Nanite
   `SM_industrial_wall_lamp` and, in Factory, `SM_modular_factory_facade` (newest PIE `:3268`;
   `w20_lf_factory...:3552`; `w19_lf_factory...:3586`). Needs editor/content decision: change the
   material blend mode or slot assignment, or set `Disallow Nanite` as the warning suggests, then
   verify a fresh load has 0 lines; or record a written waiver. Not covered by the w20 fix.

5. **Editor/frame lane: Factory floor grey.** The w20 lead's native `Read` saw a uniform grey floor
   and left it **visually UNVERIFIED** (`w20_levelmats_receipt.md:300-306`, `:334-338`). Needs either
   a fresh editor frame/eye judgment tying the grey to the six `affected_engine=6` WorldGridMaterial
   slots (`_staging/roadmap/w17_materials_receipt.md` §5 referenced there) and a fix/re-capture, or a
   written waiver for GAP-17.

6. **Editor lane: map-actor findings reported by w19 but not gated.**
   - `L_HomeDawn` `BP_Threat_C_0` mis-rotated (`roll=180.0 yaw=180.0` vs intent −50.8,
     `w19_editor_receipt.md:210-220`, `:420-423`).
   - Factory six spotlights `AAA_Task_00..05` pitch −62 (`w19_editor_receipt.md:155-163`,
     `:137-163`; `pitch_nonzero=6`).
   - Park rotator scan is vacuous (`scanned=0`; `w19_editor_receipt.md:115-116`, `:128-129`,
     `:424`), so its zero is not evidence — any park rotation check needs a real scan in an editor
     lane. Each is a fix-or-waiver item, not a migration warning.

7. **Gameplay/PIE lane (not editor migration): newest PIE nav-projection warm-up.** In
   `gap19_pie_20261210-233009.log.copy`, the first PIE session logged 21 `threat nav projection
   FAILED` attempts (`:3628`–`:4084`) and 82 `nav snap refused` warnings; after a fresh StartPIE
   (`:4112`–`:4119`) projection succeeded at rung 0 (`:4174`). The retry/warn path is documented in
   `Source/GrandpaNight/GrandpaNightGameMode.cpp:1720-1759`, `:1819-1835` and the refusal logger in
   `Source/GrandpaNight/GNThreat.cpp:688-745`. Also `LogMemory` OOM warnings occurred only in earlier
   gap19 attempt logs (`gap19_pie_20261210-213437.log.copy:3415-3429`), not in the newest log.
   Triage belongs to the gap19/PIE lane, not to GAP-17's editor migration scope.

---

## 5. UNVERIFIED register

- **Editor-UI-only migration diagnostics**: unmeasured; no editor or UI was available to this lane.
  All log text shows zero migration warning/error lines, only `LogAssetRegistry: Display` cache
  migration counters (121 lines).
- **`M_Tower_Glass_Grime` visual/behavioral impact**: UNVERIFIED; warning presence is measured, but
  no frame-to-frame comparison or shader/Nanite fallback measurement was made.
- **Factory floor grey cause**: UNVERIFIED visually; the `affected_engine=6` attribution is the w20
  explanation offered, not tied to the camera by measurement (`w20_levelmats_receipt.md:300-306`,
  `:334-338`).
- **Status of w19 map-actor findings after w20/w23**: `BP_Threat_C_0` rotation and the six factory
  `AAA_Task_*` spotlights were not re-measured by this lane and no later fix was found in the
  receipts read; treat as open until an editor lane checks.
- **Log coverage**: this census covers the 47 log copies enumerated in the header (the directories
  specified in the lane brief). Other logs elsewhere in `_staging` or `Saved/Logs` were not swept;
  `Saved/Logs/NightWithGrandpa.log` is pre-5.9 (2026-11-07) and not suitable 5.9 evidence.
- **Shader permutations**: evidence is the absence of compile failures in the four w20 AFTER logs,
  not a per-permutation audit (`w20_levelmats_receipt.md:341-342`).
- **No build/editor/UBT was run by this lane**, by design; all conclusions are from existing files
  and logs measured this session.
