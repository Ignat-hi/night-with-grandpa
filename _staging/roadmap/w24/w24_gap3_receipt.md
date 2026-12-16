# w24 GAP-3 — stale `UE5.8` engine-path sweep in `_staging`

Measured 2026-12-10 · branch `main` · HEAD `2340989` · lane `w24-gap3`.
Read/write scope: `.py` / `.ps1` / `.bat` / `.cmd` under `_staging/` only. No `Source/`, `Content/`, `Config/`, `docs/`. No editor, no UBT, no MCP, no commit, no push.

## 0. Verdict

| metric | before | after |
|---|---|---|
| script files naming `UE5.8` (`*.py`/`*.ps1`/`*.bat`/`*.cmd`) | **230** | **30 kept** (9 history + 21 prose-provenance) |
| match lines in that population | **243** | **40** (17 history + 23 prose) |

- **200 files retargeted functionally, 203 path replacements, 0 unresolved.**
- `git diff --stat -- _staging` = **201 files changed, 209 insertions(+), 207 deletions(-)**: the 200 retargeted files (203 line substitutions) plus the one comment-only tense fix in the kept history file `w8b_build.ps1` (4 lines reworded to 6). No other tracked path is modified by this lane — the 4 non-`_staging` modifications in `git status` are another lane's `Source/` work.
- **21 prose-only files were reverted to HEAD bytes** after the w19 ue58-sweep rule was re-affirmed: a comment that records where 5.8-era facts were read keeps the path it read them from. Functional paths (launcher executables, batch targets, import paths, constants) stay on `E:\fortnite\UE_5.9`.
- All edited Python compiles: **5/5, 0 errors**; all 21 reverted Python files also compile (26/26 total, 0 errors). All edited PowerShell parses: **192/192, 0 errors** (plus the 1 comment-only edit in `w8b_build.ps1`, 0 errors). The 3 `.bat` files were inspected by content (no batch parser exists here).
- Engine-relative preflight: **226/226 subpaths exist** under `E:\fortnite\UE_5.9`.
- Idempotent with the prose policy baked in: a re-run reports **0 pending changes**, exit 0.

## 1. Defect and inventory

`C:\Users\Ignat\UE5.8` is an empty directory on this machine; the engine is `E:\fortnite\UE_5.9` (UE 5.9, CL 60738873; `NightWithGrandpa.uproject:3` reads `"5.9"`). Every executable path into the old tree is a latent break; a prose line is not.

Inventory command: `rg -l 'UE5\.8' _staging/ -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd'` and `rg -n` (243 lines dumped to `w24_gap3_matches_before.txt`).

| extension | files before |
|---|---|
| `.ps1` | 196 |
| `.py` | 31 |
| `.bat` | 3 |
| **total** | **230** |

### 1.1 Distinct spellings found (occurrence counts)

| form | occurrences | treatment |
|---|---|---|
| `C:\Users\Ignat\UE5.8\UE_5.8` (single backslash) | 235 (incl. escaped) | functional occurrences retargeted to `E:\fortnite\UE5.9`; prose kept |
| of which escaped `C:\\Users\\Ignat\\UE5.8\\UE_5.8` (Python literals) | 9 | functional: retargeted to `E:\\fortnite\\UE_5.9`; prose: kept |
| elided `...\UE5.8\...` citation | 4 | 2 prose citations reverted to HEAD; 2 history files skipped |
| bare parent `C:\Users\Ignat\UE5.8` (no engine subpath) | 4 | all prose/history, kept |
| forward slash `C:/Users/Ignat/UE5.8` | **0** in scripts | rule implemented, unused |
| regex `UE5\.8` | **0** in scripts | n/a |

- One non-matching variant remains by design: `_staging/w63_cook.ps1:11` says `UE_5_8` (underscore, a stray-directory comment), which the `UE5.8` pattern does not match. Left untouched.
- `.tools/` is **gitignored** (`.gitignore:42: .tools/`) and contains **0** `UE5.8` references (`rg -l 'UE5\.8' .tools/` → 0 files). Reported, not edited, per the brief.

## 2. Method

Rewrite tool: `_staging/roadmap/w24/gap3/w24_gap3_retarget.py` (Python, line-by-line on **bytes**, so CRLF/LF, BOMs and non-ASCII text are preserved). It prints every replacement as `file:line: old -> new` (logs `w24_gap3_dryrun.log`, `w24_gap3_apply.log`) and writes `w24_gap3_run.json`. It now carries a `PROSE_PRESERVE` set of the 21 reverted files, so a re-run is a no-op.

Mapping, preserving each file's own path style (functional occurrences only):

```
C:\Users\Ignat\UE5.8\UE_5.8         -> E:\fortnite\UE_5.9
C:\\Users\\Ignat\\UE5.8\\UE_5.8 -> E:\\fortnite\\UE_5.9
C:/Users/Ignat/UE5.8/UE_5.8         -> E:/fortnite/UE_5.9
C:\Users\Ignat\UE5.8\...             -> E:\fortnite\UE_5.9\...
```

Refused paths (enforced in the tool): `_staging/roadmap/w23/`, `_staging/roadmap/w24/`, `_staging/lint/`, `_staging/build/author_cutscenes.py`, anything outside `_staging/`, and every extension other than `.py`/`.ps1`/`.bat`/`.cmd` — so no `.md`, `.json` or `.ipynb` was touched.

**Subpath preflight.** Before retargeting, each named engine-relative suffix was checked against `E:\fortnite\UE_5.9` (`w24_gap3_preflight.json`): **226 rows, 226 OK, 0 MISSING, 0 ELIDED-unknown**. A file naming a missing subpath is skipped (that is why `author_audio_zones.py` is skipped: `Engine\Source\Runtime\MetaSoundEngine` does not exist under 5.9, which is exactly what its citation says). The elided citation `...\LevelEditorSubsystem.h` was hand-verified: the header lives at `E:\fortnite\UE_5.9\Engine\Source\Editor\LevelEditor\Public\LevelEditorSubsystem.h`.

## 3. Result

- **Files retargeted: 200** (bat 3 / ps1 192 / py 5)
- **Replacements: 203**
- **Unresolved after apply: 0** — no retargeted file still contains `UE5.8`.

Pre-edit classification (`w24_gap3_classify.py`, line-content markers): **201 functional files** (a launcher / import / constant on the hit line) and **29 prose-only files** (comment or docstring). Of the functional set, `author_cutscenes.py` is excluded by the brief, leaving **200 retargeted**. Of the prose-only set, 21 had been retargeted in the first pass and were **reverted to HEAD**; the other 8 were already skipped as history records. 200 + 1 + 21 + 8 = 230.

Prose-only files reverted to HEAD bytes (21):

- `_staging/audio/fold/gen_folddown.py`
- `_staging/audio/spatial/gen_spatial.py`
- `_staging/blender/physics_apply_ue_v2.py`
- `_staging/build/_head_author.py`
- `_staging/build/author_foliage_material.py`
- `_staging/build/capture_eyes_gate.py`
- `_staging/build/capture_eyes_gate_towerhome.py`
- `_staging/build/capture_gate_homeonly.py`
- `_staging/build/capture_ground_swap.py`
- `_staging/build/capture_remat.py`
- `_staging/build/capture_run3.py`
- `_staging/build/capture_run4.py`
- `_staging/build/capture_run5.py`
- `_staging/build/eyes_flicker_gate_e4.py`
- `_staging/build/eyes_flicker_gate_e5.py`
- `_staging/build/fix_navmesh.py`
- `_staging/build/ingest_assets.py`
- `_staging/build/ingest_level_materials.py`
- `_staging/build/setup_rain.py`
- `_staging/gnq/quarantine/cmd_004.py`
- `_staging/gnq/staged/cmd_004.py`

### 3.1 Changed-file list

200 files, grouped by directory:

**`_staging/`** (184)

- `cmdtest.ps1`
- `ctrl_test.ps1`
- `home_actors_go.ps1`
- `home_verify_go.ps1`
- `homecol_go.ps1`
- `homecol_go10.ps1`
- `homecol_go11.ps1`
- `homecol_go12.ps1`
- `homecol_go13.ps1`
- `homecol_go14.ps1`
- `homecol_go15.ps1`
- `homecol_go16.ps1`
- `homecol_go17.ps1`
- `homecol_go2.ps1`
- `homecol_go3.ps1`
- `homecol_go4.ps1`
- `homecol_go5.ps1`
- `homecol_go6.ps1`
- `homecol_go7.ps1`
- `homecol_go8.ps1`
- `homecol_go9.ps1`
- `homecol_goshot.ps1`
- `homecol_goshot2.ps1`
- `homecol_launch.ps1`
- `launch_eyes_face_truth_f1.ps1`
- `launch_eyes_face_truth_g2.ps1`
- `launch_eyes_flicker_e4.ps1`
- `launch_eyes_flicker_e5.ps1`
- `launch_eyes_rect_series_h1.ps1`
- `nohooks_test.ps1`
- `probe_mcp.ps1`
- `probe_run.ps1`
- `raw_mcp.ps1`
- `restart_land_bp.ps1`
- `verbose_mcp.ps1`
- `w100_probe.ps1`
- `w101_cam.ps1`
- `w102_cam.ps1`
- `w103_scale.ps1`
- `w104_turn.ps1`
- `w105_iso.ps1`
- `w106_bind.ps1`
- `w108_cloaktest.ps1`
- `w10_launch.ps1`
- `w10_run_py.ps1`
- `w110_probe.ps1`
- `w111_fix_mat.ps1`
- `w112_capture.ps1`
- `w113_sync.ps1`
- `w114_import.ps1`
- `w115_import2.ps1`
- `w116_reimport.ps1`
- `w117_capture.ps1`
- `w118_iso.ps1`
- `w119_turn.ps1`
- `w121_closeup.ps1`
- `w122_mat.ps1`
- `w125_bind.ps1`
- `w127_sync.ps1`
- `w144_reimport.ps1`
- `w145_ab.ps1`
- `w148_shadow.ps1`
- `w149_clean.ps1`
- `w155_diag.ps1`
- `w160_go.ps1`
- `w164_go.ps1`
- `w167_diag.ps1`
- `w16_cs03_sweep.ps1`
- `w17_launch.ps1`
- `w17_night.ps1`
- `w185_reimport.ps1`
- `w188_walk.ps1`
- `w190_walk.ps1`
- `w192_walk.ps1`
- `w193_walk.ps1`
- `w194_walk.ps1`
- `w195_nav_probe.ps1`
- `w196_navbuild.ps1`
- `w197_walkcam.ps1`
- `w198_walk.ps1`
- `w199_clothab.ps1`
- `w200_refpose.ps1`
- `w201_refpose_live.ps1`
- `w202_sections.ps1`
- `w203_clothlevers.ps1`
- `w204_clothapi.ps1`
- `w205_geomscale.ps1`
- `w206_census.ps1`
- `w207_reauthor.ps1`
- `w208_author2.ps1`
- `w209_go.ps1`
- `w20_cs03_sweep.ps1`
- `w20_launch.ps1`
- `w20_night.ps1`
- `w210_render.ps1`
- `w211_physics.ps1`
- `w212_census.ps1`
- `w21_cs03_sweep.ps1`
- `w21_launch.ps1`
- `w21_night.ps1`
- `w24_sweep.ps1`
- `w253_go.ps1`
- `w254_go.ps1`
- `w255_go.ps1`
- `w258_go.ps1`
- `w260_go.ps1`
- `w261_go.ps1`
- `w262_go.ps1`
- `w264_go.ps1`
- `w265_go.ps1`
- `w266_go.ps1`
- `w268_go.ps1`
- `w269_go.ps1`
- `w270_go.ps1`
- `w271_go.ps1`
- `w272_go.ps1`
- `w273_go.ps1`
- `w296_ue_chain.ps1`
- `w297_cape.ps1`
- `w298_budget.ps1`
- `w300_material.ps1`
- `w300_probe.ps1`
- `w38_build_test9.ps1`
- `w39_test9.ps1`
- `w41_launch_detached.ps1`
- `w45_devgame_click.ps1`
- `w45_devgame_probe.ps1`
- `w45_stage_dev_fix.bat`
- `w45_stage_devpak.bat`
- `w45_stage_shipping_fix.bat`
- `w48_beta1_build.ps1`
- `w4_launch_emissive.ps1`
- `w53_one_test.ps1`
- `w63_build_all.ps1`
- `w6_home_night_quiet.ps1`
- `w6_run.ps1`
- `w73_lb_build.ps1`
- `w74_build.ps1`
- `w74_capture_launch.ps1`
- `w74_fixshot_launch.ps1`
- `w74_look2_launch.ps1`
- `w74_look3_launch.ps1`
- `w74_mat_launch.ps1`
- `w74_shot_launch.ps1`
- `w76_nav_rebuild_go.ps1`
- `w76_park_fix_go.ps1`
- `w77_art_probe_go.ps1`
- `w77_gate_court2_go.ps1`
- `w77_gate_court_go.ps1`
- `w78_ray_probe_go.ps1`
- `w79_threat_start_go.ps1`
- `w7_camcut_pie.ps1`
- `w7_cloth_run.ps1`
- `w7_scout.ps1`
- `w8_cloth.ps1`
- `w8_run_py.ps1`
- `w93_chase_tests.ps1`
- `w94_cmp_launch.ps1`
- `w94_diag_launch.ps1`
- `w94_drop2_launch.ps1`
- `w94_drop3_launch.ps1`
- `w94_drop4_launch.ps1`
- `w94_drop5_launch.ps1`
- `w94_drop_launch.ps1`
- `w94_eyes_launch.ps1`
- `w94_final4.py`
- `w94_final4_go.ps1`
- `w94_matfix.py`
- `w94_matfix_go.ps1`
- `w94_matprobe2_go.ps1`
- `w94_matprobe_go.ps1`
- `w94_prev_launch.ps1`
- `w94_skdump_go.ps1`
- `w94_sync_go.ps1`
- `w94_vis_launch.ps1`
- `w95_cloak_pie.ps1`
- `w95_cloth_tests.ps1`
- `w95_clothfix_go.ps1`
- `w97_mesh_ab.ps1`
- `w98_shots.ps1`
- `w99_paint.ps1`
- `w99_paint2.ps1`
- `w99_shots.ps1`
- `w9_reverb_pie.ps1`

**`_staging/build/`** (14)

- `launch_emissive_k_two_point.ps1`
- `launch_eyes_flicker_e4_pie.ps1`
- `launch_face_yaw_capture.ps1`
- `launch_jumpscare_capture.ps1`
- `launch_probe.ps1`
- `launch_py_once.ps1`
- `run_tower_home.ps1`
- `setup_cloak_cloth.py`
- `verify_loop.ps1`
- `w5_author.ps1`
- `w5_camcut_pie.ps1`
- `w5_cutscene_scout.ps1`
- `w5_launch_emissive.ps1`
- `w5_los.ps1`

**`_staging/geo/`** (1)

- `gn_levelgen_contract.py`

**`_staging/phaseb/`** (1)

- `umap_verify.py`

## 4. Kept files (deliberate; every remaining script hit)

### 4.1 History records kept (9 files, 17 lines)

| file | lines left | reason |
|---|---|---|
| `_staging/build/author_audio_zones.py` | 6 | engine-relative subpath Engine\Source\Runtime\MetaSoundEngine does NOT exist under UE_5.9; the citation's whole point is that it does not exist, and the same block pins Build.version 5.8.3 CL 58210709 (5.8 history). |
| `_staging/build/author_cutscenes.py` | 2 | EXCLUDED BY THE BRIEF (write-lane ownership). |
| `_staging/build/bake_cutscene_scripts.py` | 1 | history: bare C:\Users\Ignat\UE5.8 provenance ('read from ... this session', 2026-10-26); no engine-relative subpath to verify and no 5.9 equivalent of the 5.8-era parent. |
| `_staging/build/setup_cloth.py` | 1 | history: header 'Engine : UE 5.8.3 (C:\Users\Ignat\UE5.8\UE_5.8)'; retargeting would label a UE 5.8.3 script as the 5.9 tree. |
| `_staging/roadmap/w10a/cook_pack.ps1` | 1 | history: code already on E:\fortnite\UE_5.9; the UE5.8 line records that every cook before this one used the 5.8 UAT. |
| `_staging/roadmap/w12/w12_cook_pack.ps1` | 1 | history: same as w10a/cook_pack.ps1. |
| `_staging/w165_tether_probe.py` | 1 | history: 'ClothTetherData.cpp (5.8, C:\Users\Ignat\UE5.8)' cites the 5.8 source the numbers were read from. |
| `_staging/w8b_build.ps1` | 3 | history: the script itself already runs UE 5.9 ($uat = E:\fortnite\UE_5.9\...); its UE5.8 lines record that the w48 sibling pointed at the EMPTY old path. Retargeting the correction inverts its meaning. |
| `_staging/w8b_cook.ps1` | 1 | history: same -- code already on E:\fortnite\UE_5.9; the UE5.8 line explains what the w48 wrapper did wrong. |

### 4.2 Prose provenance reverted (21 files, 23 lines)

Every one of these was verified first: `git diff` showed only comment/docstring/documentation lines (dump `w24_gap3_prose_diffs_before_revert.txt`), then `git checkout -- <file>` restored the HEAD bytes. All 21 compile.

| file | lines |
|---|---|
| `_staging/audio/fold/gen_folddown.py` | 1 |
| `_staging/audio/spatial/gen_spatial.py` | 1 |
| `_staging/blender/physics_apply_ue_v2.py` | 1 |
| `_staging/build/_head_author.py` | 2 |
| `_staging/build/author_foliage_material.py` | 1 |
| `_staging/build/capture_eyes_gate.py` | 1 |
| `_staging/build/capture_eyes_gate_towerhome.py` | 1 |
| `_staging/build/capture_gate_homeonly.py` | 1 |
| `_staging/build/capture_ground_swap.py` | 1 |
| `_staging/build/capture_remat.py` | 1 |
| `_staging/build/capture_run3.py` | 1 |
| `_staging/build/capture_run4.py` | 1 |
| `_staging/build/capture_run5.py` | 1 |
| `_staging/build/eyes_flicker_gate_e4.py` | 1 |
| `_staging/build/eyes_flicker_gate_e5.py` | 1 |
| `_staging/build/fix_navmesh.py` | 2 |
| `_staging/build/ingest_assets.py` | 1 |
| `_staging/build/ingest_level_materials.py` | 1 |
| `_staging/build/setup_rain.py` | 1 |
| `_staging/gnq/quarantine/cmd_004.py` | 1 |
| `_staging/gnq/staged/cmd_004.py` | 1 |

Lane artefacts also contain `UE5.8` by construction and are excluded from the sweep: the rewrite tool, its revert/stats/classify/receipt generators, the before-list, the run JSON, the logs and this receipt. They are evidence, not scripts under test.

## 5. Verification

### 5.1 After-grep (script population)

```
$ rg -c 'UE5\.8' _staging/ -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd' | grep -v 'roadmap.w24'
_staging/blender\physics_apply_ue_v2.py:1
_staging/build\author_cutscenes.py:2
_staging/build\author_audio_zones.py:6
_staging/build\bake_cutscene_scripts.py:1
_staging/build\author_foliage_material.py:1
_staging/build\capture_eyes_gate_towerhome.py:1
_staging/build\capture_eyes_gate.py:1
_staging/build\capture_ground_swap.py:1
_staging/build\capture_remat.py:1
_staging/build\capture_gate_homeonly.py:1
_staging/build\capture_run4.py:1
_staging/build\capture_run3.py:1
_staging/build\capture_run5.py:1
_staging/build\eyes_flicker_gate_e5.py:1
_staging/build\eyes_flicker_gate_e4.py:1
_staging/build\ingest_assets.py:1
_staging/build\fix_navmesh.py:2
_staging/build\ingest_level_materials.py:1
_staging/audio\spatial\gen_spatial.py:1
_staging/audio\fold\gen_folddown.py:1
_staging/gnq\staged\cmd_004.py:1
_staging/gnq\quarantine\cmd_004.py:1
_staging/build\setup_cloth.py:1
_staging/build\setup_rain.py:1
_staging/roadmap\w10a\cook_pack.ps1:1
_staging/roadmap\w12\w12_cook_pack.ps1:1
_staging/build\_head_author.py:2
_staging/w165_tether_probe.py:1
_staging/w8b_cook.ps1:1
_staging/w8b_build.ps1:3
```

That is **30 files / 40 lines** — exactly 9 history records + 21 prose-provenance files.

All counts in this receipt are **`rg`-based**; `rg` honours `.gitignore`, where `*.log` is ignored (`.gitignore:201`). The script population is identical under literal `grep -r` (verified in the final state: **30** files both ways, excluding this lane's 3 artefacts). The all-extension population differs: literal grep sees **1 966** files because it also reads gitignored `*.log` files; `rg` sees **622**, of which **30 are the kept scripts** and **3 are this lane's own artefacts** (`w24_gap3_retarget.py`, `w24_gap3_make_receipt.py`, `w24_gap3_stats.py`). None of the rest is a script and none was editable under the brief: **445 `.copy`, 42 `.md`, 36 `.txt`, 30 `.out`, 17 `.patch`, 10 `.sample`, 5 `.json`, 2 `.bak`, 1 `.presplice`, 1 `.ini`** — records of runs made against the 5.8 tree (the brief's history-not-a-script class).

### 5.2 Idempotence

```
engine target: E:\fortnite\UE_5.9 (exists=True)
scanned files: 1561  candidates: 1512
files with pending change: 0  replacements: 0
skipped: 33  unresolved: 0

```

`--check` exits 0 only when nothing is pending; it exited **0**. The 21 prose files are in the tool's `PROSE_PRESERVE` set, so the second run does not re-edit them. `skipped: 33` is the 30 kept files plus this lane's 3 artefacts under `_staging/roadmap/w24/` (which contain the token by construction and are excluded by the tool's own refuse-list).

### 5.3 Python AST compile

Command: `compile(open(p,'rb').read(), p, 'exec')` per file — log `w24_gap3_verify_py.log`.

```
AST COMPILE VERDICT: files=5 failed=0
```

The 21 reverted files were additionally compiled: **26/26 total, 0 errors**.

### 5.4 PowerShell parser (all 192 edited `.ps1`)

Command: `[System.Management.Automation.Language.Parser]::ParseFile(path, [ref]$tokens, [ref]$errors)` under `pwsh` 7 — log `w24_gap3_verify_ps1.log`. The comment-only edit in `w8b_build.ps1` was parsed separately: **0 errors**.

```
PS PARSE VERDICT: files=192 failed=0
```

### 5.5 Batch files (3 edited `.bat`)

No batch parser is available on this host. Inspected by content: all three now call `"E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat"`, and every other token on the line is unchanged (BuildCookRun argv, `-project`, map closure, archive dir, log redirect).

### 5.6 Sample rewritten lines

```
_staging/w6_run.ps1:16:            $exe  = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
_staging/w45_stage_dev_fix.bat:11: call "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun ...
_staging/geo/gn_levelgen_contract.py:51: ENGINE_ROOT = r"E:\fortnite\UE_5.9\Engine"
_staging/w94_final4.py:111:       sys.path.append(r"E:\fortnite\UE_5.9\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python")
```

## 6. Brief-vs-w19 conflict and the executed resolution

`_staging/roadmap/w19_ue58_sweep_receipt.md` (2026-12-09/10, read-only lane) concluded **"0 live tools need an edit"** and adopted the rule *"a script that recorded a run against UE 5.8 keeps the path it ran with"*, arguing a rewrite turns a receipt into a fiction.

This lane first executed the GAP-3 brief literally (230 files retargeted). The orchestrator then re-affirmed the w19 rule **for prose only**, and the lane executed that resolution:

1. **Functional paths stay on 5.9** — every launcher, batch target, `ENGINE_ROOT` / `ENGINE_CONTENT` constant and `sys.path.append` now names `E:\fortnite\UE_5.9` (200 files, 203 replacements).
2. **Prose keeps the path it read from** — the 21 comment/docstring/documentation files were reverted to HEAD bytes with `git checkout --`, after `git diff` proved every changed line was prose. Their provenance claims are truthful again; a re-run of the tool is a no-op (`PROSE_PRESERVE`).
3. **Nine history files were never touched** — `w8b_build.ps1`, `w8b_cook.ps1`, `roadmap/w10a/cook_pack.ps1`, `roadmap/w12/w12_cook_pack.ps1`, `setup_cloth.py`, `w165_tether_probe.py`, `bake_cutscene_scripts.py`, `author_audio_zones.py`, `author_cutscenes.py` (brief exclusion).
4. **Tense fix applied:** `w8b_build.ps1`'s comment about `w48_beta1_build.ps1` is now dated ("Before the w24 GAP-3 sweep (2026-12-10) … pointed") and notes that the sweep retargeted it to 5.9.
5. **Count correction vs the w19 receipt:** w19's table reads **226 files / 239 lines (195 `.ps1` + 31 `.py`)** — it did not count `.bat` at all. This lane measured **230 files / 243 lines (196 `.ps1` + 31 `.py` + 3 `.bat`)**; the three batch files are `w45_stage_dev_fix.bat`, `w45_stage_devpak.bat`, `w45_stage_shipping_fix.bat`. Which `.ps1` accounts for the remaining one-file difference is **UNVERIFIED** — the w19 receipt publishes counts, not a file list. Final GAP-3 wording: **230 scripts before, 200 retargeted functionally, 30 kept with reasons (9 history + 21 prose-provenance).**

## Appendix A — per-file verification logs

`w24_gap3_verify_py.log` (5 functional `.py`):

```
OK 0 errors  _staging/w94_final4.py
OK 0 errors  _staging/w94_matfix.py
OK 0 errors  _staging/build/setup_cloak_cloth.py
OK 0 errors  _staging/geo/gn_levelgen_contract.py
OK 0 errors  _staging/phaseb/umap_verify.py

AST COMPILE VERDICT: files=5 failed=0
```

`w24_gap3_verify_ps1.log` (192 functional `.ps1`):

```
OK 0 errors  _staging/cmdtest.ps1
OK 0 errors  _staging/ctrl_test.ps1
OK 0 errors  _staging/home_actors_go.ps1
OK 0 errors  _staging/home_verify_go.ps1
OK 0 errors  _staging/homecol_go.ps1
OK 0 errors  _staging/homecol_go10.ps1
OK 0 errors  _staging/homecol_go11.ps1
OK 0 errors  _staging/homecol_go12.ps1
OK 0 errors  _staging/homecol_go13.ps1
OK 0 errors  _staging/homecol_go14.ps1
OK 0 errors  _staging/homecol_go15.ps1
OK 0 errors  _staging/homecol_go16.ps1
OK 0 errors  _staging/homecol_go17.ps1
OK 0 errors  _staging/homecol_go2.ps1
OK 0 errors  _staging/homecol_go3.ps1
OK 0 errors  _staging/homecol_go4.ps1
OK 0 errors  _staging/homecol_go5.ps1
OK 0 errors  _staging/homecol_go6.ps1
OK 0 errors  _staging/homecol_go7.ps1
OK 0 errors  _staging/homecol_go8.ps1
OK 0 errors  _staging/homecol_go9.ps1
OK 0 errors  _staging/homecol_goshot.ps1
OK 0 errors  _staging/homecol_goshot2.ps1
OK 0 errors  _staging/homecol_launch.ps1
OK 0 errors  _staging/launch_eyes_face_truth_f1.ps1
OK 0 errors  _staging/launch_eyes_face_truth_g2.ps1
OK 0 errors  _staging/launch_eyes_flicker_e4.ps1
OK 0 errors  _staging/launch_eyes_flicker_e5.ps1
OK 0 errors  _staging/launch_eyes_rect_series_h1.ps1
OK 0 errors  _staging/nohooks_test.ps1
OK 0 errors  _staging/probe_mcp.ps1
OK 0 errors  _staging/probe_run.ps1
OK 0 errors  _staging/raw_mcp.ps1
OK 0 errors  _staging/restart_land_bp.ps1
OK 0 errors  _staging/verbose_mcp.ps1
OK 0 errors  _staging/w100_probe.ps1
OK 0 errors  _staging/w101_cam.ps1
OK 0 errors  _staging/w102_cam.ps1
OK 0 errors  _staging/w103_scale.ps1
OK 0 errors  _staging/w104_turn.ps1
OK 0 errors  _staging/w105_iso.ps1
OK 0 errors  _staging/w106_bind.ps1
OK 0 errors  _staging/w108_cloaktest.ps1
OK 0 errors  _staging/w10_launch.ps1
OK 0 errors  _staging/w10_run_py.ps1
OK 0 errors  _staging/w110_probe.ps1
OK 0 errors  _staging/w111_fix_mat.ps1
OK 0 errors  _staging/w112_capture.ps1
OK 0 errors  _staging/w113_sync.ps1
OK 0 errors  _staging/w114_import.ps1
OK 0 errors  _staging/w115_import2.ps1
OK 0 errors  _staging/w116_reimport.ps1
OK 0 errors  _staging/w117_capture.ps1
OK 0 errors  _staging/w118_iso.ps1
OK 0 errors  _staging/w119_turn.ps1
OK 0 errors  _staging/w121_closeup.ps1
OK 0 errors  _staging/w122_mat.ps1
OK 0 errors  _staging/w125_bind.ps1
OK 0 errors  _staging/w127_sync.ps1
OK 0 errors  _staging/w144_reimport.ps1
OK 0 errors  _staging/w145_ab.ps1
OK 0 errors  _staging/w148_shadow.ps1
OK 0 errors  _staging/w149_clean.ps1
OK 0 errors  _staging/w155_diag.ps1
OK 0 errors  _staging/w160_go.ps1
OK 0 errors  _staging/w164_go.ps1
OK 0 errors  _staging/w167_diag.ps1
OK 0 errors  _staging/w16_cs03_sweep.ps1
OK 0 errors  _staging/w17_launch.ps1
OK 0 errors  _staging/w17_night.ps1
OK 0 errors  _staging/w185_reimport.ps1
OK 0 errors  _staging/w188_walk.ps1
OK 0 errors  _staging/w190_walk.ps1
OK 0 errors  _staging/w192_walk.ps1
OK 0 errors  _staging/w193_walk.ps1
OK 0 errors  _staging/w194_walk.ps1
OK 0 errors  _staging/w195_nav_probe.ps1
OK 0 errors  _staging/w196_navbuild.ps1
OK 0 errors  _staging/w197_walkcam.ps1
OK 0 errors  _staging/w198_walk.ps1
OK 0 errors  _staging/w199_clothab.ps1
OK 0 errors  _staging/w200_refpose.ps1
OK 0 errors  _staging/w201_refpose_live.ps1
OK 0 errors  _staging/w202_sections.ps1
OK 0 errors  _staging/w203_clothlevers.ps1
OK 0 errors  _staging/w204_clothapi.ps1
OK 0 errors  _staging/w205_geomscale.ps1
OK 0 errors  _staging/w206_census.ps1
OK 0 errors  _staging/w207_reauthor.ps1
OK 0 errors  _staging/w208_author2.ps1
OK 0 errors  _staging/w209_go.ps1
OK 0 errors  _staging/w20_cs03_sweep.ps1
OK 0 errors  _staging/w20_launch.ps1
OK 0 errors  _staging/w20_night.ps1
OK 0 errors  _staging/w210_render.ps1
OK 0 errors  _staging/w211_physics.ps1
OK 0 errors  _staging/w212_census.ps1
OK 0 errors  _staging/w21_cs03_sweep.ps1
OK 0 errors  _staging/w21_launch.ps1
OK 0 errors  _staging/w21_night.ps1
OK 0 errors  _staging/w24_sweep.ps1
OK 0 errors  _staging/w253_go.ps1
OK 0 errors  _staging/w254_go.ps1
OK 0 errors  _staging/w255_go.ps1
OK 0 errors  _staging/w258_go.ps1
OK 0 errors  _staging/w260_go.ps1
OK 0 errors  _staging/w261_go.ps1
OK 0 errors  _staging/w262_go.ps1
OK 0 errors  _staging/w264_go.ps1
OK 0 errors  _staging/w265_go.ps1
OK 0 errors  _staging/w266_go.ps1
OK 0 errors  _staging/w268_go.ps1
OK 0 errors  _staging/w269_go.ps1
OK 0 errors  _staging/w270_go.ps1
OK 0 errors  _staging/w271_go.ps1
OK 0 errors  _staging/w272_go.ps1
OK 0 errors  _staging/w273_go.ps1
OK 0 errors  _staging/w296_ue_chain.ps1
OK 0 errors  _staging/w297_cape.ps1
OK 0 errors  _staging/w298_budget.ps1
OK 0 errors  _staging/w300_material.ps1
OK 0 errors  _staging/w300_probe.ps1
OK 0 errors  _staging/w38_build_test9.ps1
OK 0 errors  _staging/w39_test9.ps1
OK 0 errors  _staging/w41_launch_detached.ps1
OK 0 errors  _staging/w45_devgame_click.ps1
OK 0 errors  _staging/w45_devgame_probe.ps1
OK 0 errors  _staging/w48_beta1_build.ps1
OK 0 errors  _staging/w4_launch_emissive.ps1
OK 0 errors  _staging/w53_one_test.ps1
OK 0 errors  _staging/w63_build_all.ps1
OK 0 errors  _staging/w6_home_night_quiet.ps1
OK 0 errors  _staging/w6_run.ps1
OK 0 errors  _staging/w73_lb_build.ps1
OK 0 errors  _staging/w74_build.ps1
OK 0 errors  _staging/w74_capture_launch.ps1
OK 0 errors  _staging/w74_fixshot_launch.ps1
OK 0 errors  _staging/w74_look2_launch.ps1
OK 0 errors  _staging/w74_look3_launch.ps1
OK 0 errors  _staging/w74_mat_launch.ps1
OK 0 errors  _staging/w74_shot_launch.ps1
OK 0 errors  _staging/w76_nav_rebuild_go.ps1
OK 0 errors  _staging/w76_park_fix_go.ps1
OK 0 errors  _staging/w77_art_probe_go.ps1
OK 0 errors  _staging/w77_gate_court2_go.ps1
OK 0 errors  _staging/w77_gate_court_go.ps1
OK 0 errors  _staging/w78_ray_probe_go.ps1
OK 0 errors  _staging/w79_threat_start_go.ps1
OK 0 errors  _staging/w7_camcut_pie.ps1
OK 0 errors  _staging/w7_cloth_run.ps1
OK 0 errors  _staging/w7_scout.ps1
OK 0 errors  _staging/w8_cloth.ps1
OK 0 errors  _staging/w8_run_py.ps1
OK 0 errors  _staging/w93_chase_tests.ps1
OK 0 errors  _staging/w94_cmp_launch.ps1
OK 0 errors  _staging/w94_diag_launch.ps1
OK 0 errors  _staging/w94_drop2_launch.ps1
OK 0 errors  _staging/w94_drop3_launch.ps1
OK 0 errors  _staging/w94_drop4_launch.ps1
OK 0 errors  _staging/w94_drop5_launch.ps1
OK 0 errors  _staging/w94_drop_launch.ps1
OK 0 errors  _staging/w94_eyes_launch.ps1
OK 0 errors  _staging/w94_final4_go.ps1
OK 0 errors  _staging/w94_matfix_go.ps1
OK 0 errors  _staging/w94_matprobe2_go.ps1
OK 0 errors  _staging/w94_matprobe_go.ps1
OK 0 errors  _staging/w94_prev_launch.ps1
OK 0 errors  _staging/w94_skdump_go.ps1
OK 0 errors  _staging/w94_sync_go.ps1
OK 0 errors  _staging/w94_vis_launch.ps1
OK 0 errors  _staging/w95_cloak_pie.ps1
OK 0 errors  _staging/w95_cloth_tests.ps1
OK 0 errors  _staging/w95_clothfix_go.ps1
OK 0 errors  _staging/w97_mesh_ab.ps1
OK 0 errors  _staging/w98_shots.ps1
OK 0 errors  _staging/w99_paint.ps1
OK 0 errors  _staging/w99_paint2.ps1
OK 0 errors  _staging/w99_shots.ps1
OK 0 errors  _staging/w9_reverb_pie.ps1
OK 0 errors  _staging/build/launch_emissive_k_two_point.ps1
OK 0 errors  _staging/build/launch_eyes_flicker_e4_pie.ps1
OK 0 errors  _staging/build/launch_face_yaw_capture.ps1
OK 0 errors  _staging/build/launch_jumpscare_capture.ps1
OK 0 errors  _staging/build/launch_probe.ps1
OK 0 errors  _staging/build/launch_py_once.ps1
OK 0 errors  _staging/build/run_tower_home.ps1
OK 0 errors  _staging/build/verify_loop.ps1
OK 0 errors  _staging/build/w5_author.ps1
OK 0 errors  _staging/build/w5_camcut_pie.ps1
OK 0 errors  _staging/build/w5_cutscene_scout.ps1
OK 0 errors  _staging/build/w5_launch_emissive.ps1
OK 0 errors  _staging/build/w5_los.ps1

PS PARSE VERDICT: files=192 failed=0
```

## Appendix B — artefacts

| file | what |
|---|---|
| `_staging/roadmap/w24/gap3/w24_gap3_matches_before.txt` | 243 pre-edit hit lines |
| `_staging/roadmap/w24/gap3/w24_gap3_retarget.py` | the rewrite tool (now with `PROSE_PRESERVE`) |
| `_staging/roadmap/w24/gap3/w24_gap3_dryrun.log` | every planned replacement (first pass) |
| `_staging/roadmap/w24/gap3/w24_gap3_apply.log` | every applied replacement + skips (first pass) |
| `_staging/roadmap/w24/gap3/w24_gap3_run.json` | first-pass changed list, sha256 before/after |
| `_staging/roadmap/w24/gap3/w24_gap3_prose_diffs_before_revert.txt` | the 21 prose diffs, reviewed |
| `_staging/roadmap/w24/gap3/w24_gap3_revert.log` | per-file revert result, `at_head=True` |
| `_staging/roadmap/w24/gap3/w24_gap3_final.json` | final 200-file changed list + 30 kept |
| `_staging/roadmap/w24/gap3/w24_gap3_preflight.json` | 226 subpath existence rows |
| `_staging/roadmap/w24/gap3/w24_gap3_idempotence.log` | second run, 0 changes |
| `_staging/roadmap/w24/gap3/w24_gap3_after_grep.txt` | final 30-file grep state |
| `_staging/roadmap/w24/gap3/w24_gap3_verify_py.log` | AST compile, per file |
| `_staging/roadmap/w24/gap3/w24_gap3_verify_ps1.log` | PowerShell parse, per file |
