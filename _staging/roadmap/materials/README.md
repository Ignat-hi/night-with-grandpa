# Level materials -- ready-to-run pack (P1-7)

Derived from `E:\GNight\_staging\roadmap\design_materials.md` sections 4-5
(HEAD `b0cb55e`, UE 5.9). This directory contains scripts only; nothing here has
been executed against an editor, and no project file was changed when it was
written.

## Premise, corrected (design section 0 and section 2)

- `_staging/build/ingest_level_materials.py` contains **no mesh importer**. The
  2026-09-29 failure was three mesh `.uasset` files that did not exist yet, not a
  broken importer. They exist now and postdate the failed run (`d02e9ee`,
  11:00:25, after the 07:53 run).
- The current denominators are **34 mesh assets / 42 actor-slots**. "39/39" is
  the pre-2026-09-29 actor-slot count and was never a receipt.
- `_staging/build/level_materials_report.txt` is a **DRY** report. It says in its
  own text that it makes no slot claim (`:682`, verdict `:689`). Do not quote it
  as one.
- Stage 5b and stage 7 have **never run against a real editor**; they were
  proven against a fake `unreal` (`d02e9ee`). The first real run is their
  acceptance test.

## Files

| File | Role |
|---|---|
| `copy_reports.ps1` | Copies `_staging/build/level_materials_report.txt` and `.json` into this directory with a UTC stamp, SHA256-verified, refusing to overwrite without `-Force`. Risk R17. |
| `dry_preflight.ps1` | Runs the existing pipeline in DRY mode with the documented standalone command, bounded timeout, log in `logs/`. Copies the reports first unless `-ReportsAlreadyCopied`. |
| `slot_dump.py` | Read-only Unreal Python: mesh-asset slot table + per-actor slot table for all four levels. Loads the ASSIGN/BORROW tables out of the ingest script with `ast`, so expectation cannot drift. |
| `run_real.ps1` | The `--real` runner: refuses a live editor, copies reports, runs the dry preflight, launches the ingest with `-unattended`/`-nullrhi`, polls with a deadline, copies the log with retry, then runs `slot_dump.py`. |
| `README.md` | This file. |

## Order of operations

### 0. Decide before writing (design 4.3)

The pipeline's table disagrees with the current live candidates on four meshes:

| Mesh | Pipeline `ASSIGN` | Current candidate on disk |
|---|---|---|
| `SM_Tower_Ground` | `M_Concrete002_Ground` (BORROW) | `M_Tower_Concrete` |
| `SM_Tower_ShaftShell` | `M_Tower_Metal` | `M_Tower_Concrete` |
| `SM_TowerWindow` | `M_Tower_Metal` | `M_Tower_WindowGlow` |
| `SM_Home_Ground` | `M_Home_Courtyard` | `M_Home_Courtyard_Gravel` |

Recommended: accept the pipeline table and keep fabric ON (`run_real.ps1` sets
`GN_MATERIALS_FABRIC=1` by default; `-NoFabric` opts out). Record the decision in
the receipt before the run. Do not "just re-run it" -- that is the silent change
the design forbids.

### 1. Preserve the previous receipt

```powershell
pwsh -NoProfile -File E:\GNight\_staging\roadmap\materials\copy_reports.ps1
```

Expect `COPY_REPORTS VERDICT: PASS copied=2`. `run_real.ps1` and
`dry_preflight.ps1` do this automatically; the explicit call is useful when you
only want a snapshot.

### 2. Dry preflight

```powershell
pwsh -NoProfile -File E:\GNight\_staging\roadmap\materials\dry_preflight.ps1
```

This runs, with no editor:

```
E:\GNight\.tools\mp-venv\Scripts\python.exe
    E:\GNight\_staging\build\ingest_level_materials.py --dry-run
```

`--dry-run` is explicit because `MODE = "REAL"` (`:176`): a bare invocation is
the real pass. Expected checks, all printed by the script:

- `PREFLIGHT COMPLETE`
- `every row in the tables has its mesh asset in /Game/Art/Tower or /Game/Art/Home.`
- `actor-slots covered by the table: 42 of 42`
- `INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=DRY ... failures=0`

A DRY PASS proves the sources and recipe tables agree. **It proves nothing about
a material slot.**

### 3. Real run (one editor lane)

```powershell
pwsh -NoProfile -File E:\GNight\_staging\roadmap\materials\run_real.ps1
```

Optional switches: `-NoFabric`, `-Rhi` (drops `-nullrhi`, raises the default
ingest deadline to 1800 s), `-SkipDump`, `-IngestTimeoutSeconds`,
`-DumpTimeoutSeconds`.

The runner:

1. refuses if `UnrealEditor` / `UnrealEditor-Cmd` is alive (exit 2);
2. copies the two reports and hash-verifies them;
3. runs the dry preflight and stops on anything but PASS;
4. re-arms `Saved/Autosaves/PackageRestoreData.json`;
5. launches `UnrealEditor-Cmd.exe` with
   `-unattended -nopause -nosplash -log -NoLiveCoding -nullrhi
    -ExecutePythonScript=...ingest_level_materials.py -abslog=<log>`;
6. polls for `INGEST_LEVEL_MATERIALS VERDICT:`, kills the editor, waits 10 s,
   copies the log with a 10 x 2 s retry, and reads the **copy**;
7. launches a fresh editor with `slot_dump.py` and polls for `SLOT_DUMP VERDICT:`;
8. writes `logs/run_real_<stamp>.manifest.txt` with every path and verdict.

Exit codes: 0 PASS (requires the ingest verdict `PASS mode=REAL` with zero
failures/unfilled/engine slots AND `SLOT_DUMP VERDICT: PASS` AND
`SLOT_DUMP CONFORMANCE: PASS`), 1 FAIL, 2 REFUSED, 3 TIMEOUT. `-SkipDump`
deliberately drops the slot gate and is only useful for a diagnostic run.

## Acceptance -- all of it, or the run is not signed off

### V5.1 -- the run's own verdict, read from disk

The manifest names `ingest_log_copy`. It must contain:

```
INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=REAL exit=... failures=0 unfilled=0 engine_slots=0
```

and `_staging/build/level_materials_report.json` must carry
`verdict.stage5_meshes_ok == 34`,
`verdict.stage5_meshes_expected == 34`,
`verdict.sentinel_meshes_read == 34`,
`verdict.engine_slots == 0`,
`verdict.null_slots == 0`,
`unfilled == []`.

If the verdict says `mode=DRY`, the run did nothing and the report was
overwritten with a dry PASS -- the runner reports this explicitly.

**Never read the process exit code of an editor-driven run.** Under
`-ExecutePythonScript=` the exit status is Unreal's, and a teardown fault after
the script returns hides it (`ingest_level_materials.py:57-68`, `:3312-3315`).

### V5.2 -- byte scan, with a control

The design's snippet (`design_materials.md` 4.5 V5.2) scans the 48 Tower+Home
`SM_*.uasset` for `WorldGridMaterial` and requires positive controls
(`M_Tower_Metal` in `SM_Tower_Tank`, `M_Home_` in `SM_Home_Walls`). Zero is
necessary, not sufficient: a package name table keeps names it no longer
references. V5.3 is the sign-off.

### V5.3 -- per-slot dump

`slot_dump.py` writes `slot_dump_<stamp>.json` in this directory. Its own
`SLOT_DUMP VERDICT` line must be PASS (measurement completed: 4/4 levels,
34/34 pipeline meshes listed and slot-0-read, 0 unreadable, 0 problems). Its
`SLOT_DUMP CONFORMANCE` line is the material gate:

```
SLOT_DUMP CONFORMANCE: PASS scope=L_TowerNight+L_HomeDawn mesh_engine=0 mesh_null=0
    pipeline_mismatch=0 pipeline_slot0_read=34/34 affected_engine=0
    affected_null=0 affected_mismatch=0 override_engine=0
```

Every pipeline mesh's slot 0 must resolve to `/Game/Art/LevelMats/<expected>`
except the single allowed borrow
`/Game/Art/AC_Concrete002/M_Concrete002_Ground`. The dump covers the 34 pipeline
meshes **and** the 14 extra Tower props the ingest does not own.

A **pre-run** baseline is expected to read `VERDICT: PASS` with
`CONFORMANCE: NOT-YET` and `pipeline_mismatch=4` (plus the curtain if the fabric
decision differs). That is the documented state, not a defect in the instrument.

### V5.4 -- actor overrides (the sentinel's blind spot)

Stage 5b reads mesh assets only; `OverrideMaterials` on a placed actor is out of
its scope (`:3025-3035`). The actor table in `slot_dump_<stamp>.json` carries
`override` (`override` / `null-override` / `-`) and the summary field
`override_engine`. Acceptance requires `override_engine=0` and no actor-level
`MISMATCH`/`ENGINE`/`NULL` on Tower/Home.

### V5.5 -- the eyes gate

Not scripted here. Capture each level after the run and compare against the
pre-run frames. Treat a single TSR/DLSS frame as valid for gross absence only:
`Research/level_mesh_repoint_2026-10-01.md:72-86` records a data fix that did
not change the frame, and that contradiction is still open.

## Guard rails

- **A bare `-ExecutePythonScript=ingest_level_materials.py` is the REAL pass**
  (`MODE = "REAL"`, `:176`). It rewrites 27-30 textures, 18 materials,
  7 instances and 34 mesh slots. Never run it "just to see".
- Every ingest run, including the dry preflight, rewrites the two report files.
  That is why `copy_reports.ps1` exists and why the runners call it first.
- `save_dirty_packages(True, True)` saves every dirty package. Close unrelated
  work in that editor; the runner refuses a pre-existing editor for this reason.
- `-unattended` is load-bearing: the 5.9 target-upgrade modal is gated by
  `!FApp::IsUnattended()` and blocks before Python runs.
- The engine holds `-abslog` open until fully dead. The runners copy the log
  with a bounded retry and read the copy; an immediate read can throw and turn
  every count into 0-from-null.
- One editor lane per wave. UBT refuses to run while an editor is open.

## Not covered by this pack

- V5.5 eyes-gate captures and their judgement.
- The Factory floors: they are not in the ingest tables, but their actors do
  appear in the slot dump's actor table.
- Stage 3's material-graph pin names on 5.9 (`UVs` vs `Coordinates`). That
  failure is loud and fail-safe: stage 3 errors skip stage 5.
