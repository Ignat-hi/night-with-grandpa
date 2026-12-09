# w19 ue58-sweep — UE5.8 engine-path triage in `_staging`

Measured 2026-12-09/10 · lane `ue58-sweep` · read-only except this file · no editor, no UBT, no MCP, no build, no commit.

**Verdict: 0 live tools need an edit.** 226 `_staging` scripts name `UE5.8`, and 197 of those references are
functional engine paths — but every functional one predates the 5.9 migration by at least two weeks. The four
files modified after the migration mention `UE5.8` only in prose (comments, one throw message, one docstring).
GAP-3's "220 scripts still name the empty `C:\Users\Ignat\UE5.8`" is true as a **records** count and false as a
**live-tool** risk.

## 1. Population and ground truth (measured this session)

| item | value | how |
|---|---|---|
| files naming `UE5.8` | **226** = **195** `.ps1` + **31** `.py` | `rg -l 'UE5\.8' _staging --glob '*.ps1'` / `--glob '*.py'`, counted |
| hit lines | **239** = 198 ps1 + 41 py | `rg -c` summed |
| dead path form | `C:\Users\Ignat\UE5.8\UE_5.8\…` (0 files embed `UE5.8\Engine`; the root is a variable/prefix) | context-frequency extraction |
| 5.9 targets exist | `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` (546 232 B), `…\UnrealEditor-Cmd.exe` (546 232 B), `…\Engine\Build\BatchFiles\Build.bat` + `RunUAT.bat`, `…\Engine\Binaries\ThirdParty\Python3\Win64\python.exe` | `ls` |
| migration commit | `ce1fa9e` — **2026-12-07 09:26:09 +0500** ("UE 5.9 migration") | `git log -1 --format='%h %ci %s' ce1fa9e` |
| newest functional UE5.8 ref | **2026-11-23 01:34:10** `_staging\w300_probe.ps1` | mtime sort over the functional set |
| outside `_staging` | `.buildfix` and `.tools`: **0** `UE5.8` hits (verified with rg, grep and `rg -c`; an earlier reading of six `.buildfix` names was `ls` output, not grep hits) | |

## 2. Classification — what each reference IS

Rule: a line leading with `#` is prose; otherwise a ps1 path in `Start-Process`/`-FilePath`/`$var = '…'`/quoted
argument position, or a py `ENGINE_ROOT =`/`ENGINE_CONTENT =`/`sys.path.append`, is **functional**.

| class | files | definition |
|---|---|---|
| `ENGINE_EXE` | **193** | engine exe/bat/python path handed to a launcher — 193 real path lines across 192 files (UnrealEditor.exe 181, UnrealEditor-Cmd 7, Build.bat 3, RunUAT.bat 1, python.exe 1; `build\run_tower_home.ps1` carries two) plus `w8b_build.ps1`, classified here only because its throw message at `:86` names RunUAT |
| `ENGINE_TREE` | **8** | engine source/content/plugins root — **5 functional** + **3 docstring citations** |
| `LOG_OR_COMMENT` | **25** | comment, receipt quotation, historical prose |
| **sum** | **226** | |

Functional subset = **192 ps1 + 5 py = 197**. Prose-only = **29** (3 ps1 + 26 py).

Functional py files (the only py files that USE a UE5.8 path at runtime):

- `_staging\phaseb\umap_verify.py:45` — `ENGINE_CONTENT = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Content"` (CLI default, `:335`)
- `_staging\geo\gn_levelgen_contract.py:51` — `ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"` (NavMesh header reads, `:53`/`:56`)
- `_staging\build\setup_cloak_cloth.py:184` — `ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8"`
- `_staging\w94_matfix.py:157` — `sys.path.append(r"…\UE5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python")`
- `_staging\w94_final4.py:111` — same `sys.path.append`

Docstring-only `ENGINE_TREE` (not paths used at runtime): `_staging\build\author_foliage_material.py:142`,
`_staging\build\eyes_flicker_gate_e4.py:26`, `_staging\build\eyes_flicker_gate_e5.py:26`.

`LOG_OR_COMMENT` (25): `audio\fold\gen_folddown.py`, `audio\spatial\gen_spatial.py`,
`blender\physics_apply_ue_v2.py`, `build\_head_author.py`, `build\author_audio_zones.py`,
`build\author_cutscenes.py`, `build\bake_cutscene_scripts.py`, `build\capture_eyes_gate.py`,
`build\capture_eyes_gate_towerhome.py`, `build\capture_gate_homeonly.py`, `build\capture_ground_swap.py`,
`build\capture_remat.py`, `build\capture_run3.py`, `build\capture_run4.py`, `build\capture_run5.py`,
`build\fix_navmesh.py`, `build\ingest_assets.py`, `build\ingest_level_materials.py`, `build\setup_cloth.py`,
`build\setup_rain.py`, `gnq\quarantine\cmd_004.py`, `gnq\staged\cmd_004.py`, `roadmap\w10a\cook_pack.ps1`,
`w165_tether_probe.py`, `w8b_cook.ps1`.

## 3. Live-tool tests and results

| test | candidates | result |
|---|---|---|
| **(a) imported by a py whose own engine refs are already 5.9** | all 31 py; all 5 functional modules checked by name | **0 live.** Only imports of a UE5.8-bearing module: `geo\gen_home.py:2510` and `geo\gen_tower.py:1367` import `gn_levelgen_contract`; `phaseb\claimed_vs_verified.py:23` imports `umap_verify`. All three are **mtime 2026-10-17** and name neither 5.8 nor 5.9 elsewhere. No 5.9-referencing py imports any of the 31. |
| **(b) re-run name pattern + mtime > 2026-11-01** | 195 ps1 | **1 candidate: `_staging\roadmap\w10a\cook_pack.ps1`** (mtime 2026-12-09 17:30). It is **already 5.9** — `:40 $UAT = 'E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat'`; its only UE5.8 string is the comment at `:7`. No edit needed. |
| **(c) cited as a runner in `w17*`/`w18*`/`w19*` receipts or `docs/ROADMAP.md`** | 23 distinct runner names extracted (`w19_run.ps1`, `w18_run.ps1`, `run_suite.ps1`, `run_real.ps1`, `build-msvc.ps1`, `w22_sweep.ps1`, `run_w10a_night2.ps1`, `lint.ps1`, `copy_reports.ps1`, `run_editor_script.ps1`, `dry_preflight.ps1`, `w17_sab_build.ps1`, `cs03_reshoot.ps1`, `w8b_build.ps1`, `w17_run_named.ps1`, `run_w18_hud.ps1`, `rebuild_and_launch.ps1`, `packaged_night.ps1`, `mcp.ps1`, `litellm-proxy.ps1`, `cook_pack.ps1`, `build-shipping.ps1`, `ask-eyes.ps1`) | Only **2** are in the UE5.8 population: `w8b_build.ps1` and `cook_pack.ps1` — both point at 5.9 and mention UE5.8 only as the dead old path. Every other cited runner has **0** `UE5.8` hits and names `UE_5.9`. |
| **refinement: mtime ≥ migration commit** | all 226 | **4 files**: `w8b_build.ps1` (2026-12-07 15:15), `w8b_cook.ps1` (2026-12-07 18:50), `roadmap\w10a\cook_pack.ps1` (2026-12-09 17:30), `build\ingest_level_materials.py` (2026-12-08 21:54). All four cleared below. |

**Live-tool list needing edits: EMPTY.** (The strict Nov-1 cutoff used literally would flag ~110 November wave
scripts; every one is a one-off record of a run made against 5.8, and the newest functional reference is
2026-11-23 — before the 5.9 tree existed on disk.)

## 4. The four post-migration files — why each is cleared

- `_staging\w8b_build.ps1` — `:5`/`:6` comments ("RunUAT at C:\Users\Ignat\UE5.8\… which does not exist … EMPTY
  directory"), `:86` throw message ("the old UE5.8 path was empty"). Functional engine path is 5.9 at `:22`.
- `_staging\w8b_cook.ps1` — `:7` comment. Functional engine path is 5.9 at `:21`.
- `_staging\roadmap\w10a\cook_pack.ps1` — `:7` comment. Functional engine path is 5.9 at `:40`.
- `_staging\build\ingest_level_materials.py:70` — docstring provenance line ("ENGINE FACTS, all read out of
  C:\Users\Ignat\UE5.8\UE_5.8 this session. Not assumed."). No path is used; editing it would falsify the
  record of where the facts were read.

## 5. Exact edits

**None. 0 files changed** (cap of 25 not approached). No bulk rewrite, no path substitution.

## 6. Verification evidence

- Parse checks (PowerShell `[ScriptBlock]::Create`, run for the three post-migration ps1):
  - `PARSE_OK E:\GNight\_staging\w8b_build.ps1`
  - `PARSE_OK E:\GNight\_staging\w8b_cook.ps1`
  - `PARSE_OK E:\GNight\_staging\roadmap\w10a\cook_pack.ps1`
- Syntax check for the post-migration py (compile only, no `.pyc` written):
  `COMPILE_OK ingest_level_materials.py`
- Because 0 files were edited, the "re-grep the fixed file" step is not applicable; the cleared files were
  re-grepped for `UE5.8` (lines quoted in §4) and for the functional 5.9 path.
- Supporting counts: `rg -l 'UE5\.8' _staging --glob '*.ps1' | wc -l` → 195; `--glob '*.py'` → 31;
  `rg -c` sums → 198 + 41 lines.

## 7. Historical files left untouched — 226, and the rule

All 226 files are byte-untouched. **Rule: a script that recorded a run against UE 5.8 keeps the path it ran
with.** Rewriting `C:\Users\Ignat\UE5.8\UE_5.8` inside `_staging\w94_*.ps1`, `w300_*.ps1`, `w7*_*.ps1`, etc.
would turn a receipt into a fiction: the log beside it proves the run happened at the old path. The same rule
protects the four post-migration prose mentions, which exist precisely to say the old path is dead.

Notes / residuals:

- `_staging\w63_cook.ps1:11` contains `UE_5.8` (underscore) but not `UE5.8`; it is a comment about a stray Beta1
  directory and names no path. Not part of the 226.
- GAP-3 wording should read "**226** `_staging` scripts name `C:\Users\Ignat\UE5.8` (197 functional paths, all
  pre-migration; 29 prose)". The old "220" is close but was not measured per file.
- **UNVERIFIED:** no historical script was executed, so "these scripts would fail if re-run today" is untested
  and not needed — they are records, not workflow entry points. Classification is static line inspection.
- **UNVERIFIED:** the sweep covers `UE5.8`/`UE_5.8` literals only; any dead engine root computed or stored
  elsewhere (env var, config file) is outside this lane's scope.
