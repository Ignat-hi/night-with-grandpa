# Materials prep lane -- receipt

Lane: author the ready-to-run script pack for the level-materials `--real` pass
(P1-7), from `_staging/roadmap/design_materials.md` sections 4-5.
Date: 2026-12-07. HEAD at write time: `b0cb55e` (working tree dirty; no commit made).

**Scope actually executed:** file authoring, Python compilation, PowerShell AST
parsing, one stub-`unreal` logic harness, and two real invocations of
`copy_reports.ps1` (pass + refusal). **Not executed:** the dry preflight (it
rewrites `_staging/build/level_materials_report.*`, which is outside this lane's
write scope), any Unreal editor, any UBT build, any git command that writes.

Written paths, and nothing else:

- `E:\GNight\_staging\roadmap\materials\copy_reports.ps1`
- `E:\GNight\_staging\roadmap\materials\dry_preflight.ps1`
- `E:\GNight\_staging\roadmap\materials\slot_dump.py`
- `E:\GNight\_staging\roadmap\materials\run_real.ps1`
- `E:\GNight\_staging\roadmap\materials\README.md`
- this receipt
- `E:\GNight\_staging\roadmap\materials\level_materials_report_20261207-prepcheck.{txt,json}`
  (the preserved historical reports, produced by the copy test below)

---

## 1. File table

| File | Lines | Role |
|---|---:|---|
| `materials/copy_reports.ps1` | 118 | R17 guard: copies `_staging/build/level_materials_report.txt` and `.json` into the materials dir with a UTC stamp, SHA256-verifies each copy, refuses to overwrite without `-Force` (exit 2). Optional `-IncludeRound4Log` also preserves `_staging/build_round4_logpython.txt`. |
| `materials/dry_preflight.ps1` | 210 | Runs the documented standalone invocation `E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_level_materials.py --dry-run`, bounded at `-TimeoutSeconds` (default 300), logs to `materials/logs/`, and asserts the five expected lines. Copies the two reports first unless `-ReportsAlreadyCopied`. |
| `materials/slot_dump.py` | 780 | Read-only Unreal Python. Mesh-asset slot table (all `SM_*` under `/Game/Art/Tower` + `/Game/Art/Home`) and per-actor slot table for all four levels. Expected material parsed from the ingest source with `ast` (no duplication). Emits the mandated table `actor path \| slot index \| material path \| expected material` plus JSON. |
| `materials/run_real.ps1` | 447 | The `--real` runner: refuses a live editor (exit 2), copies reports, runs the dry preflight, re-arms `PackageRestoreData.json`, launches the ingest with `-unattended -nopause -nosplash -log -NoLiveCoding -nullrhi -ExecutePythonScript=... -abslog=...`, polls with a deadline, retry-copies the log and reads the copy, then launches `slot_dump.py` in a fresh editor. Writes `logs/run_real_<stamp>.manifest.txt`. |
| `materials/README.md` | 206 | Order of operations and the V5.1-V5.5 acceptance checklist, including what a PRE-run `CONFORMANCE: NOT-YET` means and what a post-run PASS requires. |

No Source/Config/Content file was read-modified-written. No build, no editor, no
commit.

---

## 2. Syntax results

### 2.1 Python

`slot_dump.py` compiles to bytecode in memory (no `__pycache__` need; `compile()`
was used, not `py_compile`, so no artifact was written):

| Interpreter | Version | Result |
|---|---|---|
| system `python` (PATH) | 3.13 | `PY_COMPILE OK` |
| `E:\GNight\.tools\mp-venv\Scripts\python.exe` | 3.13.15 | `VENV_COMPILE OK` |

Command form: `python -c "compile(open(p, encoding='utf-8').read(), p, 'exec')"`.

### 2.2 PowerShell

`[System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens,
[ref]$errors)` under `pwsh` 7:

| File | Parse errors | Tokens |
|---|---:|---:|
| `copy_reports.ps1` | **0** | 603 |
| `dry_preflight.ps1` | **0** | 1 251 |
| `run_real.ps1` | **0** | 2 600 |
| **Total** | **0** | -- |

One parse defect was found and fixed during this lane: the final `Write-Output
("...{0}..." -f $a, $(if ...), $(if ...))` in `run_real.ps1` split over three
lines and the parser rejected the second-line `-f` continuation (2 errors at the
original lines 429/431). The subexpressions were hoisted into `$ingestWord` /
`$dumpWord` / `$confWord` variables before the format call. Re-parse: 0 errors.

### 2.3 Stub-`unreal` logic harness (no editor)

`slot_dump.py` was loaded under a fake `unreal` module (`get_editor_subsystem`
returns `None`, `load_asset` returns `None`) and its pure-data functions were
called against the REAL 3 479-line ingest file. Output, verbatim highlights:

```
[SLOTS] stdout write_through=True
[SLOTS] READ_ONLY_SCAN write_api_calls=0 (none)
[SLOTS] EXPECTED_TABLE ... ASSIGN=34 BORROW=1 FABRIC_ASSIGN=1 D_MAT=/Game/Art/LevelMats fabric=0
ASSIGN=34 BORROW=1 FABRIC_ASSIGN=1 CONTENT_ROOT='/Game/Art'
ASSIGN['SM_Home_Bed']   = ('MI_Home_Bed_Metal', 'M_SM_Home_Bed', 1)
ASSIGN['SM_Home_Stove'] = ('MI_Home_Stove_Sooted', 'M_SM_Home_Stove', 1)
EXPECTED entries: 34
  SM_Tower_Ground      -> /Game/Art/AC_Concrete002/M_Concrete002_Ground
  SM_Tower_ShaftShell  -> /Game/Art/LevelMats/M_Tower_Metal
  SM_Home_Ground       -> /Game/Art/LevelMats/M_Home_Courtyard
  SM_Home_Curtain      -> /Game/Art/LevelMats/M_Home_Curtain_PLACEHOLDER
fabric=1 SM_Home_Curtain -> /Game/Art/LevelMats/M_Home_Curtain_Fabric
classification: OK, MISMATCH, ENGINE, NULL, EXTRA -- all five matched
package_path: /Game/A/B.B -> /Game/A/B; /Engine/.../WorldGridMaterial.WorldGridMaterial -> /Engine/.../WorldGridMaterial; borrow path unchanged
HARNESS RESULT: PASS
```

What this proves beyond syntax:

1. The `ast` extractor applies the two post-table subscript overrides
   (`ASSIGN["SM_Home_Bed"]`, `ASSIGN["SM_Home_Stove"]`,
   `ingest_level_materials.py:714-715`), so the expected table really is the
   pipeline's final table, not the pre-override literal.
2. The BORROW resolution reproduces stage 5 exactly
   (`"%s/%s" % (BORROW[obj], mat_name)`, `:2898-2913`).
3. The `GN_MATERIALS_FABRIC` channel switches the curtain expectation exactly as
   `stage5_slots` does (`:2881-2886`).
4. The read-only AST self-scan finds zero write-ish call sites in the dump
   script itself.

The harness import also exercised the fatal path: with no editor subsystems the
script printed `SLOT_DUMP VERDICT: FAIL a required editor subsystem is
unavailable` and `DONE`, i.e. the runner's poll marker is printed on failure too.

---

## 3. `copy_reports.ps1` execution evidence

Run 1 (fixed `-Stamp 20261207-prepcheck`, so the result is reproducible):

```
COPY_REPORTS DEST ...\level_materials_report_20261207-prepcheck.txt  sha256=8CA11003125B2BA5ED890218867429548E7E13F4FB4CABBF94ACCA0E4455112D bytes=49357
COPY_REPORTS DEST ...\level_materials_report_20261207-prepcheck.json sha256=D93D8C8CBA876C9AD683DE921CFECAA025AC9E5D8A5E72D115CE675D19441E14 bytes=22036
COPY_REPORTS VERDICT: PASS copied=2 failed=0 refused=0 stamp=20261207-prepcheck
FIRST_EXIT=0
```

Run 2 (same stamp, proving the anti-overwrite guard):

```
COPY_REPORTS REFUSING to overwrite ...\level_materials_report_20261207-prepcheck.txt (use -Force, or a new -Stamp)
COPY_REPORTS REFUSING to overwrite ...\level_materials_report_20261207-prepcheck.json (use -Force, or a new -Stamp)
COPY_REPORTS VERDICT: FAIL copied=0 failed=0 refused=2 (destinations already exist)
SECOND_EXIT=2
```

Re-verified on the preserved copies in this session: the JSON's
`verdict.finished_utc` is `2026-09-29T05:38:09Z`, `verdict.mode` is `DRY`, and
the text file's verdict line (line **689** of 693) reads
`INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=DRY exit=0 failures=0 unfilled=0
engine_slots=0 -- dry run: 0 warning(s), 0 failures; no slot verdict (stages
5/5b need the editor)` -- i.e. exactly the DRY report the design warns must not
be quoted as a slot claim. (It is not the last line: three note lines about not
trusting the exit code follow it at `:691-693`.)

---

## 4. Per-API verification for `slot_dump.py`

Every `unreal.*` call in the dump, with the source that licenses it. "Proven"
means the same call is used in a project script that has run; "engine" means the
UE 5.9 source declares the reflection-exposed member.

| API used | Evidence |
|---|---|
| `unreal.get_editor_subsystem(unreal.LevelEditorSubsystem / UnrealEditorSubsystem / EditorActorSubsystem)` | `_staging/w6_home_census.py:36,40,41`; `_staging/build/levelL_verify.py:41-47` |
| `LevelEditorSubsystem.load_level(path)` | `_staging/w6_home_census.py:36-38` (comment records `EditorLoadingAndSavingUtils.load_level` is absent in 5.8); `_staging/build/levelL_verify.py:58` |
| `LevelEditorSubsystem.get_current_level().get_path_name()` | `_staging/w6_home_census.py:53-55` (map assert way 1) |
| `UnrealEditorSubsystem.get_editor_world()` + `.get_path_name()` + `.get_name()` | `_staging/w6_home_census.py:40,52,56-62` (map assert ways 2-3) |
| `EditorActorSubsystem.get_all_level_actors()` | `_staging/w6_home_census.py:41,68`; `_staging/build/probe_actor_slots.py:139-141` |
| `unreal.EditorAssetLibrary.list_assets(folder, recursive=False, include_folder=False)` | `_staging/audio/w6_census.py:82`; `_staging/audio/w6_probe_props.py:46`; `_staging/build/art_pass_park_v2.py:1406` |
| `unreal.load_asset(path)` | `_staging/w98_mesh_materials.py:34`; `_staging/build/probe_actor_slots.py:612` |
| `actor.get_components_by_class(unreal.StaticMeshComponent)` | `_staging/build/art_pass_park.py:132,473`; `_staging/build/art_pass_home_v2.py:1089`; engine `Actor.h:3806-3807` (`K2_GetComponentsByClass`, `ScriptName = "GetComponentsByClass"`) |
| `actor.get_class().get_name()`, `.get_actor_label()`, `.get_name()` | `_staging/w6_home_census.py:74,78,86` |
| `actor.get_path_name()` | `_staging/build/probe_actor_slots.py:123` (via `asset_path`), and the `load_object` path format at `w6_home_census.py:107` |
| `actor.get_actor_location()` | `_staging/w6_home_census.py:117-119`; `_staging/build/probe_actor_slots.py:206` (direct getter, not `get_actor_transform().rotation`, which `eyes_flicker_gate_e4.py:784` proves is a Quat here) |
| `component.get_editor_property("static_mesh")` | `_staging/build/probe_actor_slots.py:215` |
| `component.get_editor_property("override_materials")` | `_staging/build/probe_actor_slots.py:252`; engine `MeshComponent.h:31` (`UMeshComponent::OverrideMaterials`) |
| `mesh.get_editor_property("static_materials")` | `_staging/build/probe_actor_slots.py:231`; `design_materials.md:383`; engine `StaticMesh.h:1114-1115` (property), `:505-542` (`FStaticMaterial`) |
| slot `.get_editor_property("material_interface")` / `"material_slot_name"` | `_staging/build/probe_actor_slots.py:242,247`; `design_materials.md:390-395`; engine `StaticMesh.h:525-526`, `:529-530` |
| `unreal.StaticMeshComponent` (class object) | `_staging/build/probe_actor_slots.py:176`; `art_pass_park.py:132` |

Deliberately NOT used, with the documented forms recorded in the file header:

- `unreal.Rotator` -- correct keyword form is `(roll=, pitch=, yaw=)` (AGENTS.md
  section 2.5). The dump constructs no rotator.
- `unreal.Transform` -- correct keyword form is `location=/rotation=/scale=`,
  not `translation=/scale3d=` (same section). The dump constructs no transform.
- `set_actor_transform` -- MCP tool form is
  `(actor, xform, worldspace=True)`; the in-process method form used by
  `_staging/build/fix_tower_ladder.py:167` is `(xform, sweep, teleport)`. The
  dump is read-only and calls neither.
- `find_actors` -- not used at all; it filters on LABEL and fails toward
  manufacturing work (AGENTS.md section 2.5). The dump does a full census with
  `get_all_level_actors()` and enumerates every actor's own name and label.

---

## 5. UNVERIFIED items, each with the exact editor-run check

Nothing below can be settled without the editor lane. Each entry names the line
that will settle it.

| # | Unverified | Why | Exact check on the editor run |
|---|---|---|---|
| U1 | `LevelEditorSubsystem.load_level` / map assert on UE **5.9** | The pattern is proven on 5.8 (`w6_home_census.py`); the 5.9 Python surface is unmeasured | `slot_dump_<stamp>.log` must contain four lines `MAP_ASSERT level=L_* ... ok=True` (Park, Factory, Tower, Home) |
| U2 | `get_components_by_class(StaticMeshComponent)` on every actor class in 5.9 | Proven on 5.8; an actor class new to 5.9 could raise | Log must contain **no** `PROBLEM ... get_components_by_class raised` line; four `LEVEL_TOTAL level=L_...` lines, each with `mesh_components>0`; and the final verdict line's `levels=4/4` with a non-zero `actor_slots=` |
| U3 | `static_materials` / `material_slot_name` / `material_interface` reflection names on 5.9 | Proven on 5.8 (`probe_actor_slots.py:231-250`); 5.9 unmeasured | `MESH_TOTAL ... pipeline_slot0_read=34/34 ... unreadable=0` |
| U4 | The `ast` extraction running under the editor's own Python | The harness ran under CPython 3.13; the editor bundles its own interpreter | `EXPECTED_TABLE ... ASSIGN=34 BORROW=1 FABRIC_ASSIGN=1 D_MAT=/Game/Art/LevelMats` and `READ_ONLY_SCAN write_api_calls=0` in the dump log |
| U5 | `-ExecutePythonScript=` + `-unattended` + `-nullrhi` on 5.9 | E1 proved `-ExecCmds="py ..."` on 5.9; the last `-ExecutePythonScript=` run was 5.8 (2026-09-29) | Ingest log's first `NOTE mode REAL, from the MODE constant` and final `INGEST_LEVEL_MATERIALS VERDICT: ... mode=REAL`; dump log's `[SLOTS] slot_dump.py -- READ-ONLY ...` and `DONE` |
| U6 | `GN_MATERIALS_FABRIC` reaching the dump process | Both editors are children of `run_real.ps1`, so they inherit it, but the chain is untested | Dump log must read `EXPECTED_TABLE ... fabric=1` when `run_real.ps1` ran without `-NoFabric` |
| U7 | `UStaticMesh.set_material(0, ...)` on UE 5.9 (design risk R7) | The successful 31/34 run was 5.8; the 10-01 repoint used the `static_materials` array instead | Ingest log: `stage 5: 34/34 meshes repointed, 0 left unfilled`; report JSON `verdict.stage5_meshes_ok == 34` |
| U8 | Stage 5b / stage 7 in a real editor (design risk R15) | Never executed against a real editor; proven against a fake `unreal` (`d02e9ee`) | Ingest log: `B. /Engine/ sentinel: mesh assets read ... 34 of 34`, `slots on a /Engine/ material : 0`, `slots reading None : 0`; report JSON `verdict.sentinel_meshes_read == 34` |
| U9 | The four ASSIGN deltas (design 4.3) | The live material of each mesh is a name-table candidate until the dump reads the live slot | PRE-run dump: `SLOT_DUMP CONFORMANCE: NOT-YET ... pipeline_mismatch=4` (plus the curtain if the fabric decision differs). POST-run, if the pipeline table is accepted: `pipeline_mismatch=0` |
| U10 | Stage 3 pin names (`UVs` vs `Coordinates`) on 5.9 (design R6) | 5.8 measured `UVs`; 5.9 unmeasured | Ingest log: `stage 3: 18 built, 0 failed`; a pin miss prints `connect_material_expressions(...) returned False; tried ...` and skips stage 5 |

Two more facts are **measured**, not assumed, and are stated in the receipt so
the next lane does not inherit them second-hand:

- The venv interpreter exists and is Python 3.13.15:
  `E:\GNight\.tools\mp-venv\Scripts\python.exe` (255 200 B, executable).
- The preserved historical report is the 2026-09-29 DRY run
  (`finished_utc 2026-09-29T05:38:09Z`, 49 357 + 22 036 B), copied and hashed in
  section 3.

---

## 6. What each acceptance step must show (short form)

Exact wording lives in `materials/README.md`; this is the sign-off list.

1. **V5.1** ingest verdict line `PASS mode=REAL ... failures=0 unfilled=0
   engine_slots=0`, and report JSON `stage5_meshes_ok==34`,
   `stage5_meshes_expected==34`, `sentinel_meshes_read==34`, `engine_slots==0`,
   `null_slots==0`, `unfilled==[]`.
2. **V5.2** zero `WorldGridMaterial` across the 48 Tower+Home mesh assets, with
   both positive controls non-zero. Necessary, not sufficient.
3. **V5.3** `SLOT_DUMP VERDICT: PASS` and `SLOT_DUMP CONFORMANCE: PASS`
   (`mesh_engine=0 mesh_null=0 pipeline_mismatch=0 pipeline_slot0_read=34/34
   affected_engine=0 affected_null=0 affected_mismatch=0`).
4. **V5.4** `override_engine=0` and no actor-level `ENGINE`/`NULL`/`MISMATCH` on
   Tower/Home in the same JSON.
5. **V5.5** eyes gate, not scripted here. Single TSR/DLSS frames are valid for
   gross absence only (`Research/level_mesh_repoint_2026-10-01.md:72-86`).

The runner's exit 0 requires 1, 3 and 4; step 2 is a separate byte scan and step
5 is a human/render decision.

---

## 7. Return summary

- **Syntax:** Python compiles clean on 3.13 and on the project venv (3.13.15);
  all three PowerShell scripts AST-parse with **0 errors** (603 / 1 251 / 2 600
  tokens).
- **Logic:** the `ast` extractor reproduces the ingest's final 34-entry ASSIGN,
  the BORROW path, the two subscript overrides and the fabric variant; the
  read-only self-scan reports 0 write calls.
- **Execution evidence:** `copy_reports.ps1` PASS with 2 hash-verified copies,
  then exit 2 on the same stamp with both files refused.
- **Run order:** decide the four deltas -> `copy_reports.ps1` ->
  `dry_preflight.ps1` -> `run_real.ps1` -> V5.1-V5.5.
- **Not run:** dry preflight (writes outside this lane's scope), any editor,
  any build, any commit.
