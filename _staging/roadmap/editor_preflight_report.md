# Editor-wave preflight — instruments vs. current tree

**Lane:** read-only preflight, 2026-12-07. **Scope:** the editor wave's runbooks and instruments
(`unitsfix_editor_runbook.md`, `unitsfix_physics_runbook.md`, `w10_editor_pack_shotlist.md`,
Q5/Q6 scripts, map sizes, `Config/`, ROADMAP §5.1 paths). **Not in scope by instruction:**
`Source/`, `Binaries/`, `Intermediate/` (a sibling lane, w-gate, is editing `Source/` between
builds). No build, no editor, no MCP call, no PowerShell execution — only `stat`/`sha256sum`/
`grep`/`git cat-file`/`py_compile`/PowerShell **parse** checks. The only file written is this
report. Every measured value below came from a command run in this session.

**Verdict totals: 62 PASS · 7 DRIFT · 0 MISSING · 1 UNVERIFIED** (70 checked rows).

Headline: **no input artifact is missing and every pinned sha256/size in the editor runbook
matches disk byte-for-byte. The drift is concentrated in three hardcoded *line numbers/pointers*
and two *quoted baseline figures*, one of which (the RHI suite count) will directly corrupt the
wave's post-run arithmetic if used.**

---

## 1. `_staging/roadmap/unitsfix_editor_runbook.md`

| # | Item | Claimed | Measured (this session) | Verdict | Evidence |
|---|---|---|---|---|---|
| 1.1 | Candidate FBX | 2,422,588 B, sha256 `6ADC7B5E…3FD0A` | `2422588`, sha256 `6adc7b5ee0cfa9dc742133b4cc94570fb2a0b232fb36c6e4c72adb4b6393fd0a` | **PASS** | `stat`/`sha256sum Art/GN_Grandpa_v43_unitsfix.fbx` |
| 1.2 | Shipped FBX | sha256 `83D00CB7…FF203`, untouched rollback source | `83d00cb78aa7e600d12984fd2505c3fc415ba0a7955812b6c7b0a34007cff203`, 2,393,500 B | **PASS** | `sha256sum Art/GN_Grandpa_v43.fbx` |
| 1.3 | `CA_GN_Cloak.uasset` (working tree, E1 repair) | 1,406,888 B, sha256 `d4dfdbc7b629…` | `1406888`, `d4dfdbc7b6294e87a092af3f57b7d44ddde09dd7d8fa5233bf86ee0442332a54` | **PASS** | `sha256sum` + `stat` |
| 1.4 | `CA_GN_Cloak` committed blob is the pre-E1 1,401,344 B | 1,401,344 B | `git cat-file -s HEAD:Content/GN_Character/CA_GN_Cloak.uasset` = **1401344** | **PASS** | git output; `e1_cloth_receipt.md:44` confirms the same pair |
| 1.5 | Shared skeleton asset | `/Game/GN_Character/GN_Grandpa_Skeleton` exists | `Content/GN_Character/GN_Grandpa_Skeleton.uasset`, 11,642 B | **PASS** | `stat` |
| 1.6 | Four AnimSequence assets | `…_Charge/_Grab/_Idle/_Walk` exist | 143,875 / 129,945 / 132,136 / 134,846 B | **PASS** | `stat` on all four |
| 1.7 | Physics asset (pre-rebuild) | `GN_Grandpa_PhysicsAsset.uasset` exists | 5,183 B | **PASS** | `stat` |
| 1.8 | Materials | `GN_Face`, `GN_Metal`, `GN_Cloth` exist | 21,186 / 16,147 / 11,921 B | **PASS** | `stat` |
| 1.9 | Mesh asset | `/Game/GN_Character/GN_Grandpa_v43` exists | `GN_Grandpa_v43.uasset`, 8,135,357 B, mtime 2026-12-06 19:56:49 | **PASS** (runbook pins no size; see 1.16) | `stat` |
| 1.10 | Skeleton parent-map source files | `probe_my_candidate.json` / `probe_orig.json` (no directory given) | Found at `_staging/art/grandpa_unitsfix/probe_my_candidate.json` and `…/probe_orig.json` (also `probe_prior_candidate.json`) | **PASS** (path note) | `find _staging -name 'probe_*candidate*.json' -o -name 'probe_orig.json'` |
| 1.11 | Reference docs | `w30_CLOTH_NARROW.md`, `w116_reimport.py`, `w94_anims.py`, `build/w35_probe10.py`, `e1_cloth_receipt.md`, `blender_grandpa_unitsfix_receipt.md` | All exist: 7,294 / 8,758 / 4,916 / 9,106 / 5,326 / 19,741 B | **PASS** | `stat` loop |
| 1.12 | Runner scripts | `run_suite.ps1`, `run_level_pie.ps1`, `w99_e1_clothfix_go.ps1`, `w99_e1_clothfix.py` | 27,876 / 29,095 / 3,404 / 3,358 B; usage blocks at `run_suite.ps1:70-72` and `run_level_pie.ps1:50`; re-arm block at `w99_e1_clothfix_go.ps1:16-21`; repair call at `w99_e1_clothfix.py:52-64` | **PASS** | `sed` excerpts |
| 1.13 | Log citations | `pyscript_w9bind5.log.copy:3177` `GetSectionClothingAsset(0,2) -> ChaosClothAssetSKMClothingAsset_0`; `pyscript_w9bind.log.copy:3157` required-arg error; `testrun_w9_final2_nullrhi.log.copy:2844` Found 287, `:5287` the one red; `e1_cloth_receipt.md:76-77` tethers=3716 line | All four lines read back exactly as cited | **PASS** | `sed -n` on each |
| 1.14 | Autosave re-arm target | `Saved\Autosaves\PackageRestoreData.json` exists with `"RestoreEnabled": true` | 94 B, UTF-16, content `{ "RestoreEnabled": true, "Packages": [] }` | **PASS** | `cat` (renders with NULs, as UTF-16) |
| 1.15 | §7 driver scripts (`unitsfix_probe.py`, `unitsfix_import_mesh.py`, `unitsfix_import_anims.py`) | "written by the executing lane" — not on disk | Absent, as the runbook itself states | **PASS** (by design) | file listing |
| 1.16 | `GN_Grandpa_v43.uasset` size (from AGENTS §4 / the wave brief) | 7,475,717 B | **8,135,357 B**, mtime 2026-12-06 19:56:49; `git cat-file -s HEAD:…` = **8,135,357** (the 5.9 migration resave, committed) | **DRIFT** | `stat` + `git cat-file -s` |
| 1.17 | Pre-import premise: skeleton `root` local ≈100, `spine_02` composed ≈100 | Instrument's positive control | Requires the editor; not checkable read-only | **UNVERIFIED** | — |

No input file named by this runbook is MISSING.

---

## 2. `_staging/roadmap/unitsfix_physics_runbook.md` + `_staging/build/rebuild_physics_v2.py`

| # | Item | Claimed | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 2.1 | Script size | 48,089 B | `48089` | **PASS** | `stat` |
| 2.2 | Script sha256 | `40bf5fbd4659b741e61fb86f6672924b28f6222b315b8c1e28f10610b532b95b` | Exactly that | **PASS** | `sha256sum` |
| 2.3 | `py_compile` | "passes" (runbook §11) | `python -m py_compile _staging/build/rebuild_physics_v2.py` → `PY_COMPILE_OK` | **PASS** | command output |
| 2.4 | Constants in the script | mesh 181.865133 cm, S = 1.077722 | `TABLE_S = 1.077722` (:146), `TABLE_MESH_HEIGHT_CM = 181.865133` (:147) | **PASS** | `grep -n` |
| 2.5 | Same numbers in BOTH documents | physics: 181.865133 / 1.077722; editor: 181.8651 / 1.07772 (P3/P4) | Same value, editor text at lower precision (4 dp / 5 dp); editor gate `±0.1 cm` and `1.0775–1.0779` both admit it | **PASS** (precision note only) | `grep` in both runbooks |
| 2.6 | Backup inputs exist, non-empty | `GN_Grandpa_v43.uasset`, `GN_Grandpa_PhysicsAsset.uasset` | 8,135,357 B / 5,183 B | **PASS** | `stat` |
| 2.7 | Script backup dir matches runbook | `E:\GNight\_staging\roadmap\backup_physicsasset`, files `("GN_Grandpa_v43.uasset","GN_Grandpa_PhysicsAsset.uasset")` | `:96` `"backup_dir": r"E:\GNight\_staging\roadmap\backup_physicsasset"`; `:144` same two names | **PASS** | `grep -n` |
| 2.8 | Design of record | `_staging/roadmap/design_physicsasset.md` | 42,530 B | **PASS** | `stat` |
| 2.9 | Prior failure receipt | `_staging/blender/out/physics_apply_report.json` | 13,005 B | **PASS** | `stat` |
| 2.10 | Units source | `blender_grandpa_units.md:79` carries 181.865133 | Line 79 = "Mesh world bbox dims (108.512151, 64.970446, **181.865133**) cm" | **PASS** | `sed -n '75,82p'` |
| 2.11 | Log citations in `testrun_w99e1_nullrhi.log.copy` | `:3864/:3866` cloth Success + `tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm hem=7.2`; `:3940-3946` span 189.4–199.7 + `pin seats mean_err=0.0cm`; `:4801` `profile=Custom`; `:6067/:6069` `bodies=2` | All read back exactly; `bodies=2` occurs 3× in the file | **PASS** | `sed` + `grep -c` |
| 2.12 | Target asset `GN_Grandpa_v43_PhysicsAsset.uasset` absent | Script takes WRITE path when absent/≤2 bodies | Absent on disk — the expected pre-state for run 1 | **PASS** (by design) | `stat` → MISSING on disk, matching the runbook's `PRECHECK asset_exists=0` |
| 2.13 | `Config/DefaultEngine.ini` has no `[/Script/Engine.CollisionProfile]` | 0 sections | `grep -n CollisionProfile` → no output | **PASS** | `grep` |
| 2.14 | Script markers and table values | `RESULT rc=<n> <STATUS>` + `DONE`; table R_asset 8.734 / 7.192 / 3.596 / 37.421 | `:208-209` emit both markers; `:117-133` hold the table values (8.734 / 7.192 / 3.596 / 37.421) | **PASS** | `grep -n` |

NOTE: the runbook does not itself pin the script's sha256/size; the values supplied in the
wave brief match disk exactly (rows 2.1–2.2).

---

## 3. `_staging/roadmap/w10_editor_pack_shotlist.md`

| # | Item | Claimed | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 3.1 | Launch script | `_staging/roadmap/w10a/run_w10a.ps1 -BuildLog <build.log>` | Exists, 11,166 B; `param(... [string] $BuildLog = '', [switch] $SkipSuite, [string] $SuiteTag = 'w10a_rhi' ...)` at `:27-34` | **PASS** | `stat` + `grep -A8 '^param('` |
| 3.2 | Pack modules | `w10a_master.py`, `w10a_common.py`, `render_capture.py`, `level_probe.py`, `navmesh_probe.py`, `pie_night.py` | All exist under `_staging/roadmap/w10a/` (11,469 / 27,472 / 56,495 / 10,266 / 19,118 / 14,373 B). The list cites them by bare filename; `run_w10a.ps1:38` resolves `$MASTER = Join-Path $HERE 'w10a_master.py'`, so the wave must run them from the `w10a/` directory | **PASS** (path note) | `ls` + `find` |
| 3.3 | Cutscene harness | `_staging\run_camcut_pie.ps1 -MapName L_HomeDawn`; `Stop-Process` at `:115` | Exists, 21,823 B; `Stop-Process UnrealEditor, UnrealEditor-Cmd` at `:115` | **PASS** | `stat` + `sed -n '113,117p'` |
| 3.4 | Cutscene Python driver | `_staging/build/cutscene_camcut_pie.py` | 34,105 B | **PASS** | `stat` |
| 3.5 | `render_capture.py` functions and line numbers | `capture_menu :996`, `capture_settings :1017`, `capture_loading :1075`, `capture_hud :1155`, `capture_hires :962`, `probe_summary :548`, `umg_unverified_reason :568`; **no** `capture_calibration`/`capture_result`/`capture_pause` | Every line matches; exactly those seven `def`s exist and the three claimed-missing ones are absent (shot list §8 requires adding them) | **PASS** | `grep -n '^def capture_|^def shot|def probe_summary|def umg_unverified_reason'` |
| 3.6 | `pie_night.py` | `HUD_AT` 90/300 at `:53`; outcome break `:200-202`; `play_night :151`; `summarise :231` | All match | **PASS** | `sed` + `grep` |
| 3.7 | `level_probe.py` identity claims | way2 wrapper `:130-134`, way2b probe `:136-147`, way3 `:149-161`, `check_identity :89`, `run_all :201` | All match: `world_has_get_map_name` branch, `GameplayStatics.get_current_level_name`, log-grep way 3 | **PASS** | `sed -n` |
| 3.8 | `navmesh_probe.py` | `agent_measure :229-265`; park-control adjacency skip `:404-409` | Matches (`def agent_measure` at :229; skip branches at :404-409) | **PASS** | `sed -n` |
| 3.9 | `w10a_master.py` | phases `:120-188` with **no** nav_factory; `pie_map_load_lines :143`; stale SUMMARY `:226-228` | Identity/park phase starts :120; `pie_map_load_lines` :143; the "UMG in CaptureViewport" SUMMARY line at :226-228 still present (shot list §8 item 7 correctly flags it) | **PASS** | `sed -n` |
| 3.10 | `w10a_common.py` | `save_png :705-713`, `png_metrics :615`, shots root `_staging\shots\w10a` | `def save_png` :705, `def png_metrics` :615, `SHOTS = r"E:\GNight\_staging\shots\w10a"` :51 | **PASS** | `grep -n` |
| 3.11 | `GNMenuLayout::LegendBlockHeight` correction | Shot list §1 item 6 says it does **not** exist; text sections priced by `TextSectionHeight(int32)` at `GNMenuWidget.cpp:455-472`; A3 uses `TextSectionHeight` | Shot list carries the correction; no row requires `LegendBlockHeight`. Source (read-only, transient): `TextSectionHeight` at `GNMenuWidget.cpp:455`, `LegendBlockHeight` 0 hits | **PASS** | `grep -n` in shot list + one read-only grep in `Source/` (state at read time only) |
| 3.12 | Navmesh config line | D2: "`Config/DefaultEngine.ini:936` … `AGENT_CFG_LINE = 936`" | **File is now 979 lines. Line 936 is `bAllowClientSideNavigation=False`.** The `+SupportedAgents=… AgentRadius=44.000000,AgentHeight=196.000000` line is **`:977`** (`!SupportedAgents=ClearArray` at `:976`). `w10a_common.py:93` hardcodes `AGENT_CFG_LINE = 936` | **DRIFT** | `sed -n '930,940p' Config/DefaultEngine.ini`; `grep -n 'SupportedAgents'`; `grep -n AGENT_CFG_LINE w10a_common.py` |
| 3.13 | Evidence doc/PNG paths | `w23_CS03_FRAMING.md`, `w24_HOLD_SOLVE.md`, `loading_screen_audit.md`, `Research/UI_SPEC.md`, `Research/w89_controls_legend_2026-11-04.md`, `w87_hud_objective_visible/gone.png`, `w92_dawn_win_screen.png`, `w8b_packaged_caught.png` | All exist (2,430 / 2,079 / 21,799 / 73,424 / 22,941 B; PNGs 1.25 MB / 1.25 MB / 1.08 MB / 28 KB); `Research/evidence/cutscene_camcut_pie/` directory exists | **PASS** | `stat` + `ls -d` |
| 3.14 | Prep receipt reference | `w10a_prep_receipt.md §8` | File 21,139 B; `## 8. How to run it (the editor lane's runbook)` present | **PASS** | `grep -n '^## '` |
| 3.15 | E11 suite baseline | "Current receipt: 287/286/1 nullrhi; **RHI 294/291/3 with two real render reds**" | nullrhi 287/286/1 is the last nullrhi receipt (confirmed at `testrun_w9_final2_nullrhi.log.copy:2844`, `:5287`). **RHI is now 309 found / 308 Success / 1 Fail** — `_staging/testrun_renderfix3_rhi.log.copy` banner `:3608` `Found 309`, red `:6152` (the by-design chase test), counts 309/308/1 from its own `Test Completed` lines. The two render reds are fixed (`w12_render_fix_receipt.md`, 15,381 B) | **DRIFT** | `sed` + `grep -c` on the copy (309 / 308 / 1) |

---

## 4. Q5/Q6 scripts (`_staging/roadmap/materials/`, `_staging/roadmap/editor/`)

| # | Item | Claimed (ROADMAP §5.1) | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 4.1 | `park_census.py` exists, compiles | exists | 40,091 B; `python -m py_compile` → OK | **PASS** | `stat` + py_compile output |
| 4.2 | `park_census.py` line count | 976 lines | **973** lines | **DRIFT** (line-count only) | `wc -l` |
| 4.3 | `park_census.py` method claims | loads once, 3-way name assert, `get_all_level_actors` (never `find_actors`), `set_level_viewport_camera_info` + `take_high_res_screenshot` | All present: `:399` `eas.get_all_level_actors()`, `:643` `set_level_viewport_camera_info`, `:617` `take_high_res_screenshot`; `:66` comment records why `find_actors` is not used | **PASS** | `grep -n` |
| 4.4 | `run_real.ps1` | 447 lines; ready to run | 447 lines, 18,895 B; PowerShell parser: `PARSE_OK`; params `-MaterialsDir`, `-EditorExe` (default `UnrealEditor-Cmd.exe`), `-Project`, `-IngestScript`, `-DumpScript`, `-PreflightTimeoutSeconds 300`, `-IngestTimeoutSeconds 900`, `-DumpTimeoutSeconds 900`, `-NoFabric`, `-Rhi`, `-SkipDump`. Invocation: `pwsh -NoProfile -File E:\GNight\_staging\roadmap\materials\run_real.ps1` (defaults; README `:88`) | **PASS** | `wc -l`, parser, `grep -A12 '^param('` |
| 4.5 | `dry_preflight.ps1` | 210 lines | 210 lines, 8,251 B; `PARSE_OK`; params `-MaterialsDir`, `-PythonExe` (default `.tools\mp-venv\Scripts\python.exe`), `-IngestScript`, `-TimeoutSeconds 300`, `-ReportsAlreadyCopied`. Invocation: `pwsh -NoProfile -File E:\GNight\_staging\roadmap\materials\dry_preflight.ps1` (README `:64`) | **PASS** | same |
| 4.6 | `slot_dump.py` | 780 lines, read-only, 0 write calls | 780 lines, 33,127 B; py_compile OK; count of `save_asset|save_loaded_asset|create_asset|import_asset|delete_asset|set_editor_property` = **0** | **PASS** | `wc -l`, py_compile, `grep -c` |
| 4.7 | `copy_reports.ps1` | 118 lines | 118 lines, 4,528 B; `PARSE_OK`; params `-Destination`, `-Stamp`, `-IncludeRound4Log`, `-Force` | **PASS** | `wc -l`, parser |

`copy_reports.ps1`'s historical "executed PASS + refusal exit 2" claim was **not re-run** (it
copies files; read-only lane). Parse check only.

---

## 5. Map sizes vs ROADMAP §2 (2026-12-07 figures)

| Map | Claimed | Measured | Verdict | Evidence |
|---|---|---|---|---|
| `L_ParkNight.umap` | 674,835 B | **674,835 B** (mtime 2026-12-06 19:58:15; git blob same) | **PASS** | `stat -c '%n %s %y'` |
| `L_FactoryNight.umap` | 449,064 B | **449,064 B** (19:58:14) | **PASS** | same |
| `L_TowerNight.umap` | 246,340 B | **246,340 B** (19:58:16) | **PASS** | same |
| `L_HomeDawn.umap` | 201,263 B | **201,263 B** (19:58:15) | **PASS** | same |

All four at `Content/GrandpaNight/Maps/`. No size drift at all.

---

## 6. `Config/DefaultEngine.ini`

| # | Item | Claimed | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 6.1 | `EditorStartupMap` | park (shot list D1/§0 assume it) | `:3` `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` | **PASS** | `grep -n` |
| 6.2 | `GameDefaultMap` | park | `:2` `GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` | **PASS** | `grep -n` |
| 6.3 | RecastNavMesh section values | `AgentRadius=44`, `AgentHeight=196` | Header `:872`; `AgentRadius=44.000000` `:873`; `AgentHeight=196.000000` `:874` | **PASS** | `sed -n '872,875p'` |
| 6.4 | NavigationSystemV1 authored agent | `!SupportedAgents=ClearArray` + `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000 …)` | Header `:931`; `!SupportedAgents=ClearArray` `:976`; `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000 …)` `:977` | **PASS** | `grep -n 'SupportedAgents'` |
| 6.5 | AGENTS §2.4 pointer set | header `:890`, `!ClearArray :935`, `+SupportedAgents :936`, RecastNavMesh header `:841`, pair `:842-843`, "file is 938 lines" | **All stale.** Measured: `:931` / `:976` / `:977` / `:872` / `:873-874`; file is **979 lines**. The ini grew ~41 lines since the truth pass | **DRIFT** (content correct, pointers wrong) | `grep -n` + `wc -l` |
| 6.6 | `[/Script/Engine.CollisionProfile]` absent | physics runbook §9 item 1 | 0 matches | **PASS** | `grep -n CollisionProfile` |
| 6.7 | `PackageRestoreData.json` `RestoreEnabled` | re-arm regex needs `"RestoreEnabled": true` | Present (UTF-16) | **PASS** | `cat` |

---

## 7. ROADMAP §5.1 paths (Q1/Q5/Q6/Q7)

| # | Item | Claimed | Measured | Verdict | Evidence |
|---|---|---|---|---|---|
| 7.1 | MetaSound assets | 4 `MS_GN_*` assets | `Content/Audio/MetaSound/` holds `MS_GN_Ambience` 48,394 B, `MS_GN_Footstep` 54,085 B, `MS_GN_Stinger` 54,069 B, `MS_GN_Whisper` 54,065 B | **PASS** | `ls -la` |
| 7.2 | Cook exclusion pointers | `Config/DefaultGame.ini:144-146` excludes `/Game/Audio/SFX` and the cook list `:150-153` has no MetaSound dir | Substance holds, **pointers moved**: the "NOT added on purpose" block naming `/Game/Audio_Lossy`, `/Game/Audio/MetaSound` and `/Game/Audio/SFX` is at **`:173-177`**; the `+DirectoriesToAlwaysCook` list is **`:179-182`** | **DRIFT** (pointer only) | `grep -n 'NOT added on purpose|Audio/SFX|MetaSound'` + `sed -n '168,190p'` |
| 7.3 | Quarantine dir | `Audio/QUARANTINE_NONSHIPPABLE/` exists | 4 Sangam FLACs, 8.9–24.5 MB each, mtime Sep 13 | **PASS** | `ls -la` |
| 7.4 | Q7's "no fix-spec file exists (`_staging/roadmap/loading_screen_fix_spec.md` absent)" | Absent | **EXISTS**: 42,946 B, mtime **2026-12-07 17:20:47** (written after the ROADMAP row) | **DRIFT** | `stat` |
| 7.5 | Q5 line counts | run_real 447 · dry_preflight 210 · slot_dump 780 · copy_reports 118 | Exactly 447 / 210 / 780 / 118 | **PASS** | `wc -l` |
| 7.6 | Q1/Q5/Q6 receipt docs | `design_metasound.md`, `materials_prep_receipt.md`, `park_census_prep_receipt.md`, `loading_screen_audit.md` | All exist: 31,808 / 16,940 / 15,387 / 21,799 B; the loading audit's §3.2 "no tick labels in `GNLoadingScreen`" is present at `:86-90` | **PASS** | `stat` + `grep -n` |

---

## 8. What the editor wave should NOT rely on

| # | DRIFT/MISSING | Implication |
|---|---|---|
| D1 | **`w10a_common.py:93` `AGENT_CFG_LINE = 936`** (and shot list D2's `Config/DefaultEngine.ini:936`). The real `+SupportedAgents` line is **`:977`**; line 936 is `bAllowClientSideNavigation=False`. | `level_probe.cfg_lines()` will quote **the wrong config line** as `supported_agents_936`, and the `authored_agent` derivation from it will either fail or report garbage. D2/E2's "config re-read this session" evidence is invalid until the constant is changed to **977** (or, better, found by text match on `+SupportedAgents=`). Fix before launch 1; it is one integer in a lane-owned `_staging` script. |
| D2 | **AGENTS §2.4 navmesh line pointers** (`:890`/`:935`/`:936`, `:841`/`:842-843`, "938 lines") | The values themselves are correct and present; only the line numbers are stale (file is 979 lines; measured `:931`/`:976`/`:977`/`:872`/`:873-874`). Any lane told to "re-read line 936" lands in the wrong section. Re-point before quoting. |
| D3 | **RHI baseline: shot list E11 (and AGENTS §4) says 294/291/3; the current receipt is 309/308/1** (`_staging/testrun_renderfix3_rhi.log.copy`, banner `:3608`, red `:6152`). | The wave's post-run arithmetic will be compared against the wrong population. Use **309/308/1** as the RHI pre-wave baseline (nullrhi remains 287/286/1 as the last receipt; ROADMAP itself predicts 302 nullrhi after the w12–w15 additions — arithmetic, not a receipt). Never pair 287 with 309 as one count. |
| D4 | **ROADMAP §5.1 Q1 cook-exclusion pointers `:144-146` / `:150-153`** | Substance still true; the block is now `:173-177` (comments) and `:179-182` (cook list). W12's "must add MetaSound to the cook list" instruction stands; edit the right block. |
| D5 | **ROADMAP §5.1 Q7 says `loading_screen_fix_spec.md` is absent; it exists** (42,946 B, 2026-12-07 17:20:47). | The "fix from the audit's G1–G11 because no spec exists" instruction is superseded — read the spec first. |
| D6 | **ROADMAP §5.1 Q6 says `park_census.py` is 976 lines; measured 973.** | Cosmetic only; the file compiles and its method claims hold. Do not treat the line count as a checksum. |
| D7 | **AGENTS §4 `GN_Grandpa_v43.uasset` = 7,475,717 B; measured 8,135,357 B** (git HEAD blob identical; mtime 2026-12-06 19:56:49 — the 5.9 migration resave). | No runbook step pins this size, so no instruction is wrong — but any pre/post backup manifest must hash **the current bytes**, and a lane that "verifies the asset is unchanged" against the October figure will report a false change. The editor runbook's §4.1 manifest procedure is correct precisely because it measures, not inherits. |

**MISSING: none.** The following absences are *by design*, not faults:
`Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset` (run 1 creates it);
`_staging/unitsfix_probe.py` / `unitsfix_import_mesh.py` / `unitsfix_import_anims.py` and their
JSON outputs (the editor runbook says the executing lane writes them);
`_staging/backup/unitsfix_2026-12-07/` (operator step §4.1);
`_staging/physicsasset_v2_run{1,2}.log`, `_staging/roadmap/physicsasset_probe.json`,
`_staging/roadmap/impl_physicsasset_receipt.md` (outputs of the physics runs).

---

## 9. UNVERIFIED (cannot be checked read-only)

| Item | Why |
|---|---|
| Pre-import skeleton `root` local ≈(100,100,100), `spine_02` composed ≈100 (editor runbook stop condition 1 and P1/P2 positive control) | Needs a live editor + `get_reference_pose()`; the probe is the test |
| UE-side import result: `update_skeleton_reference_pose` accepted, mesh `GetBounds()` ≈181.9 cm, derived scale ≈1.0777 | Needs the editor; both runbooks explicitly mark these UNVERIFIED |
| `unreal.GNClothAuthorLibrary.census_cloth_binding` / `bind_cloth_asset_to_section` / `repair_cloth_sim_constraints` Python exposure on 5.9 | Needs the editor (the E1 log proves them on the pre-migration build; Source is being edited by w-gate right now) |
| `rebuild_physics_v2.py` engine-side calls (`create_physics_asset`, `agg_geom` whole-struct writes, `constraint_setup`) | Script has never been executed (its own §11); py_compile and file-level checks only |
| Source line pointers in both runbooks (`GNThreat.cpp:1171-1172`, `:1274-1298`, `:1353-1362`, `:1108-1113`, `:1056`; `GNMenuWidget.cpp` rows) | Deliberately not judged: `Source/` is transient while the w-gate lane edits it. One read-only symbol grep was taken and is labelled "state at read time" |
| `park_census.py` engine route, shot-list runtime estimates (~25–35 min, ~9 min boot), frame routes (`UMG_ROUTE_FOUND` vs `_win.png`) | Need the editor |
| `copy_reports.ps1`'s historical "PASS + refusal exit 2" execution claim | Not re-run (writes files); parse check only |
| MCP `unreal` server availability | Server reports ECONNREFUSED this session; **not needed by these runbooks** — they drive the editor via `-ExecCmds="py …"`, not MCP |
| Post-wave suite/census/PIE outcomes | No run has happened |

---

## 10. Bottom line for the orchestrator

The editor wave can start on this tree **after two one-line `_staging` fixes**: `AGENT_CFG_LINE
936 → 977` in `_staging/roadmap/w10a/w10a_common.py:93` (or make it text-derived), and replacing
the 294/291/3 RHI baseline in the wave's receipt template with **309/308/1**. Everything else is
pointer rot in documents (`AGENTS.md` §2.4/§4, `ROADMAP.md` §5.1 Q1/Q6/Q7) that must not be
quoted, and the runbooks' pinned shas all match disk exactly — including the uncommitted E1
cloth repair they warn about.
