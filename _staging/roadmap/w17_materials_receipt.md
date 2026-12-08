# W17 — Materials apply: 13 tower props tabled, real ingest run, slot verdict

**Lane:** w17 materials-apply (the only editor lane this wave). **Date:** 2026-12-08.
**Scope:** the 13 authored Tower props that no table covered; the hardcoded denominators in
the pack; one real ingest run (`-Rhi`) and one read-only slot dump. No UBT, no git ops, no
`Source/`, no `Config/`.

## 1. The table change (ingest_level_materials.py)

- **13 `TOWER_MESHES` entries** appended (z spans re-measured off each OBJ's vertex lines this
  session — all 13 match the proposal exactly: Plinth 0..120, ServicesBracket -9..15, ValveWheel
  0..66.5, VentCap 0..57, Winch 0..45.7, AntennaMast 0..194, CableDrum 0..90, CableTray 0..70,
  ConduitRun -5..125, Gauge 0..105, Insulator 0..60, SignPlate 0..12, VentLouvre 0..40).
- **13 `ASSIGN` rows** inserted after the Tower block. Actor counts sum to 27; TOWER_MESHES now
  derives 28 meshes / 50 actor-slots, HOME stays 19/19, so **47 meshes / 69 actor-slots** with no
  constant to edit (`TOTAL_ACTOR_SLOTS`/`TOTAL_MESHES` derive from the lists).
- Verified before the run: 13/13 OBJs on disk with the exact `usemtl` spellings; 13/13 `.uasset`
  in `Content/Art/Tower`; `M_Tower_Metal.uasset` (20 964 B) and `M_Tower_Concrete.uasset`
  (22 672 B) present; `_staging/geo/out` holds exactly 47 `SM_*` OBJs in the ingest filter set.
- Prose denominators updated (34/42 → 47/69) at the header and section comments, with a
  2026-12-08 history note in the `2026-09-29 THE ARITHMETIC MOVED` block. All 34/42 mentions
  that remain are explicitly history.

### The live-family decision (owner ruling)

The three ambiguous rows **follow the live mesh asset**, so the ingest's writes are no-ops on
their families and no shipped look flips:

| Mesh | Row written | Live mesh slot 0 (source) |
|---|---|---|
| `SM_Tower_CableDrum` | `M_Tower_Metal`, slot name `M_Tower_Concrete` | Metal (`_staging/meshmat_report.json`) |
| `SM_Tower_Insulator` | `M_Tower_Metal`, slot name `M_Tower_Concrete` | Metal (id.) |
| `SM_Tower_Plinth` | `M_Tower_Concrete`, slot name `GN_Tower_Metal` | Concrete (id.) |

The slot-name field stays the OBJ `usemtl` verbatim (stage 5 warns on a mismatch; all three read
back matching). ⚠ The ruling text lives in the lane brief; `_staging/roadmap/owner_rulings_2026-12-08.md`
has **9 entries and no materials row** — the docs lane should fold it in.

## 2. Denominator fixes (the wrapper and its siblings)

- `dry_preflight.ps1`: the literal check `actor-slots covered by the table: 42 of 42` is replaced
  by a regex that recomputes covered == total from the line the ingest prints. A green run after
  any future table extension can no longer report FAIL.
- `slot_dump.py`: `TOWER_MESHES`/`HOME_MESHES` are now parsed out of the ingest; the
  `EXPECTED_TABLE_NOTE` compares ASSIGN against that inventory instead of the literal 34.
- `README.md`: premise/acceptance denominators updated to 47/69 and 47/47.

## 3. Dry preflight — FAIL before, PASS after

- **Before** (precondition, from the brief): `logs/dry_preflight_20261208-055534Z.log:697`
  `*** 13 FAILURES -- do NOT run --real ***`, `:699` verdict FAIL `failures=13` — 13
  `MISSING FROM THE TABLES` lines at `:156-168`.
- **After:** `logs/dry_preflight_20261208-084854Z.log` — `:168` `47 SM_*.obj on disk, 47 in the
  tables above`; `:180` `every row in the tables has its mesh asset`; `:592` `actor-slots covered
  by the table: 69 of 69`; `:715` `INGEST_LEVEL_MATERIALS VERDICT: PASS mode=DRY exit=0
  failures=0 unfilled=0 engine_slots=0`. Wrapper: `DRY_PREFLIGHT VERDICT: PASS` (all 7 checks OK,
  including the recomputed `actor_slots_covered`). `run_real.ps1` re-ran it at
  `logs/dry_preflight_20261208-091213Z.log` with the same PASS.

## 4. Real ingest

### Attempt 1 — `-nullrhi` (runner default): FAIL at stage 3, renderer limitation

`logs/ingest_real_20261208-085106Z.log.copy:5002` (and 18 siblings):
`recompile_material raised RuntimeError: Cannot compile material ...: this editor has no
renderer, so materials can't be compiled. Run without -nullrhi`. Stage results: `:5207`
`stage 3: 0 built, 18 failed`; stage 4 0/7; stages 5/5b skipped; `:5464` verdict FAIL
`failures=28`. **No mesh slot was touched** (the skip is fail-safe by design). The dump still
measured: `logs/slot_dump_20261208-085106Z.log.copy:3721` `CONFORMANCE: NOT-YET ...
pipeline_mismatch=7 ... affected_mismatch=9` — the pre-run baseline.

### Attempt 2 — `-Rhi` (the pack's documented switch): PASS

`logs/ingest_real_20261208-091211Z.log.copy`:
- `:6275` `stage 3: 18 built, 0 failed`; `:6371` `stage 4: 7 created, 0 failed`
- `:6483` `stage 5: 47/47 meshes repointed, 0 left unfilled`
- `:6597` `slots on a /Engine/ material : 0 (none)`
- `:7232` **`INGEST_LEVEL_MATERIALS VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0
  engine_slots=0 -- stage 5 repointed 47/47 meshes, sentinel read 47/47 mesh assets and 47
  slots, 0 /Engine/ and 0 null`**

`_staging/build/level_materials_report.json` (V5.1): `mode=REAL`, `stage5_meshes_ok=47`,
`stage5_meshes_expected=47`, `sentinel_meshes_read=47`, `sentinel_slots_read=47`,
`engine_slots=0`, `null_slots=0`, `meshes_total=47`, `actor_slots_total=69`, `unfilled=[]`.
Assets re-saved (stage 6, mtimes 2026-12-08 14:13:12 +0500, e.g. `SM_Tower_Plinth.uasset`,
`M_Tower_Metal.uasset`). Levels were not re-saved; the ingest writes mesh assets only.

## 5. Slot verification (`slot_dump.py`, fresh editor, read-only)

`logs/slot_dump_20261208-091211Z.log.copy:4525`:
`SLOT_DUMP VERDICT: PASS levels=4/4 mesh_assets=48 pipeline=47/47 actor_slots=762 engine=45
null=176 mismatch=0 unreadable=0 problems=0`; `:3671` `MESH_TOTAL ... pipeline_slot0_read=47
slots=48 engine=0 null=0 mismatch=0 extra=1`.

**All 13 tabled meshes read `OK`** with the exact expected material, e.g.
`SM_Tower_CableDrum | M_Tower_Metal | M_Tower_Metal | slot M_Tower_Concrete | OK`;
`SM_Tower_Plinth | M_Tower_Concrete | ... | OK`. No `WorldGridMaterial` remains on any tabled
mesh slot (mesh_engine=0, mesh_null=0, and the ingest's own sentinel read 47/47 with 0/0).

### Residual: `CONFORMANCE: NOT-YET` — exact and out of this lane's authority

`:4526` `pipeline_mismatch=0 pipeline_slot0_read=47/47 affected_engine=6 affected_null=0
affected_mismatch=3 override_engine=0`.

- **`affected_mismatch=3`** is exactly three ACTOR-level overrides that predate this run and are
  the shipped look, not a mesh-slot defect:
  `StaticMeshActor_37` (Tower_Plinth, override `M_Tower_Metal` vs table `M_Tower_Concrete`) and
  `StaticMeshActor_55/56` (Tower_Drum_Z2/Z3, override `M_Tower_Concrete` vs table
  `M_Tower_Metal`). Clearing them would flip the on-screen look; changing the tables to match
  them contradicts the owner ruling. V5.4's blind spot is correctly reporting the
  mesh-vs-override disagreement. The run reduced affected_mismatch 9 → 3 (the six mesh-driven
  mismatches cleared).
- **`affected_engine=6`** is six Tower kit-prop slots (slot 1/2) on Poly Haven meshes **not in
  the ingest inventory**: `SM_FacAAA_old_military_compressor` (glass), `SM_FacAAA_
  modular_electric_cables` ×2 (boxes), `SM_FacAAA_modular_fire_escape`, `SM_FacAAA_
  industrial_pipe_lamp` (glass), `SM_FacAAA_hanging_industrial_lamp` (glass) — all reading
  `WorldGridMaterial` before and after. Pre-existing, outside the 47; the gate counts every
  Tower/Home actor slot reading `/Engine/`, not only pipeline meshes, so `affected_engine=0` is
  unreachable without editing those assets (a look change) or narrowing the gate.
- Consequently `run_real.ps1` exits 1 (`RUN_REAL VERDICT: FAIL ingest=PASS dump=PASS
  conformance=NOT-YET`), while both measured gates it wraps are green. Manifest:
  `logs/run_real_20261208-091211Z.manifest.txt`.

## 6. Cleanup

- No editor remains: `Get-Process UnrealEditor,UnrealEditor-Cmd` count = **0** after each run and
  at the end (the runner kills after its marker, waits 10 s, and re-checks before the dump).
- The runner re-armed `Saved/Autosaves/PackageRestoreData.json` to `RestoreEnabled=false`.
- No UBT, no git operation, no `Source/`/`Config/` change.

## 7. UNVERIFIED / open

1. **V5.5 eyes gate not run** — no pre/post captures of Tower. The three ambiguous families are
   unchanged by construction (the ingest wrote each mesh the family it already carried) and the
   10 sourced rows were already those families, but whether the rebuilt/compiled material graphs
   render identically is unverified.
2. **Actor counts are census-derived** (27 Tower props, `_staging/w42_tower_rot_census.json`,
   2026-10-17) — not re-enumerated this session. They enter reporting arithmetic only.
3. **`affected_mismatch=3` / `affected_engine=6` remain open** (see §5) — a render-gated look
   decision (clear the overrides) or a gate-scope decision (exclude non-pipeline meshes), both
   reserved to the owner/orchestrator.
4. The owner ruling is **not yet in `owner_rulings_2026-12-08.md`**; this receipt cites the lane
   brief.
5. `slot_dump.py`'s `extra=1` is `SM_Tower_ShaftShell_V2` (unchanged by this lane).

## 8. REGRESSION FOUND AFTER THIS LANE CLOSED — physical material on `SM_Home_Ground`

**Found by the w17 suite, not by this lane's own gates, and that is the finding.**
`GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable` is red:
`_staging/testrun_w17_nullrhi.log.copy:4800` `physmat census mesh=/Game/Art/Home/SM_Home_Ground
slots=1 distinct_ordinals=1 [Default]`; `:4808` `... resolves to ordinal 0, expected 1
(EGNSurfaceSlot::WetConcrete) ... [GNPhysicalMaterialTests.cpp(466)]`. The other three floors
are `[WetConcrete]` (`:4796-:4799`). The same census was `[WetConcrete]` before this lane:
`_staging/testrun_gate_baseline_nullrhi.log.copy:4663` (2026-12-07 17:52) and
`_staging/testrun_w9_final2_nullrhi.log.copy:4595`. No Content write was made after that
report; no editor has been launched since.

### 8.1 The three questions, answered read-only

1. **Which material did stage 5 write?** `SM_Home_Ground` slot 0 went from
   `/Game/Art/LevelMats/M_Home_Courtyard_Gravel` (pre-run dump
   `logs/slot_dump_20261208-085106Z.log.copy:2862`, verdict `MISMATCH` against the table) to
   `/Game/Art/LevelMats/M_Home_Courtyard` (`logs/slot_dump_20261208-091211Z.log.copy:3640`,
   verdict `OK`). It was one of the 7 pipeline mismatches attempt 2 closed. The write is a
   MESH slot repoint; the material asset itself was not repointed.
2. **Did `M_Home_Courtyard` ever carry `PM_GN_WetConcrete`?** No. Byte scan of the package
   (import/name table, `grep -a`): `M_Home_Courtyard.uasset` has **0** occurrences of
   `PM_GN_WetConcrete` and **0** of any `PM_GN_*`, in both the committed HEAD blob
   (21 968 B) and the rebuilt working file (21 276 B). `M_Home_Courtyard_Gravel.uasset`
   (13 278 B, mtime 2026-12-06 19:56, untouched by this lane) has **1**, in HEAD and on
   disk. It is one of five assets in `Content/` that name the physmat (with `M_Asphalt002`,
   `M_Concrete002_Ground`, `M_Tower_Concrete`, and the PM asset itself). This is the expected
   storage: `AssignSurfaceToMeshSlots` writes `UMaterial::PhysMaterial` **on the material
   asset occupying the slot** — `GNPhysicalMaterialAuthor.cpp:860-861` *"THE MATERIAL'S
   PACKAGE CARRIES THE ASSIGNMENT, NOT THE MESH'S"*; review `_staging/w99_review_RV13.md`
   §14 records the same mechanism. So the Home floor's WetConcrete surface was authored on
   Gravel, because Gravel was the slot material then.
3. **Did the stage-3 rebuild drop a `PhysMaterial`?** No. The ingest contains **zero**
   `PhysMaterial`/`physical_material` code (grep this session: no matches). `new_material()`
   reuses an existing asset and empties only its **material expressions**
   (`ingest_level_materials.py:2451-2520`, `delete_all_material_expressions` at `:2471-2475`);
   `UMaterial::PhysMaterial` is a material property (`Engine/Public/Materials/Material.h:462-464`),
   not an expression, and is never touched. The pre-ingest HEAD blob proves the property was
   not there to drop. **The regression is the slot repoint alone**: the mesh was moved off the
   only material that carried the authored surface.

### 8.2 Repair: one editor session, no build — and NOT the assign path the test names

**Plain answer: one editor session is required.** The repair is a `.uasset` slot-pointer write,
which no data script can perform outside the editor; it needs **no C++ build, no new asset and
no physmat authoring**. The data half is one row in `ingest_level_materials.py`.

- ⛔ **The test's hint — `AuthorPhysicalMaterials` then `AssignSurfaceToMeshSlots` — is not
  viable for the new target.** `M_Home_Courtyard` is now the slot material of **two** meshes,
  `SM_Home_Ground` and `SM_Home_Courtyard` (`slot_dump_20261208-091211Z.log.copy:3640` and
  `:3620`). Phase 1 of `AssignSurfaceToMeshSlots` refuses a material with more than one
  on-disk referencer when the write would change the ordinal
  (`GNPhysicalMaterialAuthor.cpp:744-759`, `slot.material_shared`). Forcing it would also flip
  `SM_Home_Courtyard` from `[Default]` to `[WetConcrete]` and break the green
  `CensusDistinguishesTwoMeshes` fixture, which asserts exactly that pair
  (`testrun_w17_nullrhi.log.copy:4783`, `A ... -> [WetConcrete] | B ... -> [Default]`).
- ✅ **The correct repair is to restore the pre-ingest slot**: repoint `SM_Home_Ground` slot 0
  back to `M_Home_Courtyard_Gravel`, which already carries `PM_GN_WetConcrete`. That restores
  the shipped look, restores ordinal 1, creates nothing, and writes one mesh asset. It is the
  same principle as owner ruling #10 (follow the live asset family; do not flip a shipped look
  without a render gate) — here the live family is also the one the physmat bus is authored on.
- **Data half — ✅ APPLIED 2026-12-08 (see §9.1 and §9.4; the `BORROW` line is still owed):**
  `ingest_level_materials.py:727` `"SM_Home_Ground": ("M_Home_Courtyard", "GN_Ground_Courtyard", 1)`
  → `("M_Home_Courtyard_Gravel", "GN_Ground_Courtyard", 1)`, plus the README premise row
  (`_staging/roadmap/materials/README.md:45`, current candidate column) **and its standing
  recommendation at `:47-50`** ("accept the pipeline table"). That recommendation is the
  instruction this lane followed, and it was written without knowing the physmat bus was
  authored on the live family; it now needs the exception: a pipeline row may not be applied
  to a mesh whose live material carries the authored physical surface until the surface is
  re-authored on the pipeline material behind a render gate. The slot-name field stays
  `GN_Ground_Courtyard` (the OBJ `usemtl`; the live slot name already reads that on Gravel,
  `slot_dump_20261208-085106Z.log.copy:2862`). With the row changed, the expected table and
  the repaired tree agree and `run_real.ps1`'s conformance gate stops counting this as a
  pipeline mismatch.
- ⚠ **If the owner instead wants the pipeline material (`M_Home_Courtyard`) kept in the slot**,
  the surface has to move with it: duplicate it per-mesh, author `PM_GN_WetConcrete` on the
  duplicate, and repoint — a look decision that needs the V5.5 render gate. That is not the
  recommended default because the current mesh has shipped with Gravel.

### 8.3 Gate extension — `slot_dump.py` now reads physical materials

Added the **PHYSICAL MATERIAL TABLE (V5.5)**: the expected roster is parsed out of
`Source/GrandpaNight/Tests/GNPhysicalMaterialTests.cpp`'s `Targets[]` (no duplicate list), each
target mesh's slot-0 material is resolved through the engine getter
`UMaterialInterface::GetPhysicalMaterial()` (`Engine/Public/Materials/MaterialInterface.h:757-758`,
`UFUNCTION(BlueprintCallable)`; the same call the C++ census makes, and it applies the
`bOverridePhysMaterial` parent fallback and the `GEngine->DefaultPhysMaterial` substitution that
a raw field read would miss), and the ordinal is read from `UPhysicalMaterial::SurfaceType`
(`PhysicsCore/Public/PhysicalMaterials/PhysicalMaterial.h:180-181`, `EditAnywhere`).
`conformance_ok` now also requires `physmat_fail == 0`; the verdict lines print
`physmat=<measured>/<roster>` and `physmat_fail=N`, and the JSON carries `physmat_rows`.
Verified read-only this session: the file parses (`ast.parse`), a replication of its own
`scan_write_calls` logic over the new source reports **0** write-prefixed call sites, and the
roster regex yields exactly the four targets. **The new block has
NOT been executed in an editor yet** — it runs with the next `slot_dump` invocation, and on the
current tree it must report `SM_Home_Ground ... [Default]` as `PHYSMAT_FAIL`.

## 9. REGRESSION CLOSED — repair applied 2026-12-08, and the launcher that never parsed

### 9.1 The editor window, and what the session actually wrote

**The editor was opened ONCE, by the orchestrator, through this pack's launcher.** This lane
opened no editor of its own; the data/docs half of this section ran with zero editors alive.

| Event | Evidence (commands run this session) |
|---|---|
| editor opened | `materials/logs/physmat_repair_wrapper.log:2` `EDITOR_OPEN tag=physmat_repair script=…fix_home_ground_physmat.py log=…physmat_repair_20261208-163345Z.log timeout=900s rhi=False`; `:3` `EDITOR_PID tag=physmat_repair pid=31984` |
| script ran | `physmat_repair_20261208-163345Z.log.copy:2819` `EDITOR_OPEN script=fix_home_ground_physmat.py stamp=20261208-163414Z` |
| editor closed, proven | wrapper `:5` `EDITOR_CLOSED tag=physmat_repair alive=0`; `:10` `EDITOR_RUN VERDICT: PASS tag=physmat_repair … alive_after=0` |

**Files written, by mtime (`ls -l --time-style=full-iso`, local +05:00):**

| File | Bytes | mtime |
|---|---|---|
| `Content/Art/Home/SM_Home_Ground.uasset` | 73 509 | 2026-12-08 21:34:14.110 (the repair: slot 0 pointer) |
| `Content/Art/LevelMats/M_Home_Courtyard_Gravel.uasset` | 13 222 | 2026-12-08 21:34:14.118 (re-saved by the idempotent confirmation) |

A `find Content -name '*.uasset' -newermt '2026-12-08 21:20' ! -newermt '2026-12-08 21:45'`
sweep returns **exactly those two files**. `M_Home_Courtyard.uasset` still reads
14:13:12 (the ingest's write) — the shared material was NOT touched. Both repaired assets are
**uncommitted in the working tree** (`git status --porcelain` = ` M` for both).

### 9.2 The measurement: before, after, and the refusal

From `materials/logs/physmat_fix_20261208-163414Z.json` (`steps.census_before/.census_after`)
and the log copy (`:2824`…`:2860`), all four floors, same editor process:

| Mesh | before | after |
|---|---|---|
| `SM_Ground_Park_Geo` | `[1] WetConcrete` | `[1] WetConcrete` |
| `SM_FactoryFloor_v2` | `[1] WetConcrete` | `[1] WetConcrete` |
| `SM_Tower_Ground` | `[1] WetConcrete` | `[1] WetConcrete` |
| `SM_Home_Ground` | **`[0] Default`** (`:2830`) | **`[1] WetConcrete`** (`:2860`) |

- `slot0_before` `/Game/Art/LevelMats/M_Home_Courtyard.M_Home_Courtyard`, slot name
  `GN_Ground_Courtyard`; `slot0_after_set_material`
  `/Game/Art/LevelMats/M_Home_Courtyard_Gravel.M_Home_Courtyard_Gravel`, same slot name
  (the slot NAME never changed, which is why the path-only gate was green while the ordinal fell).
- `mesh_save = saved` (`:2847`); the documented `AssignSurfaceToMeshSlots` then ran as an
  idempotent confirmation and passed (`:2852` `assign[confirm_after_repoint] passed=True failures=''`).
- **The test's hinted path was measured first and refused, free of side effects.** On the
  unrepaired slot the call returned `passed=False`, failures
  `slot.material_shared: /Game/Art/Home/SM_Home_Ground slot 0 -- /Game/Art/LevelMats/M_Home_Courtyard.M_Home_Courtyard is referenced by 2 on-disk package(s) … DUPLICATE the material for this mesh first`
  (`:2835`), with `numbers = {"slots_written": 0, "slots_refused": 1, "saved": 0, "mutated_before_refusal": 0}` —
  and `count_material_referencers(M_Home_Courtyard) = 2`, `(M_Home_Courtyard_Gravel) = 0`.
- Verdict: `:2863` `PHYSMAT_FIX VERDICT: PASS slot0=…/M_Home_Courtyard_Gravel.M_Home_Courtyard_Gravel physmat=PM_GN_WetConcrete all_four_ordinals=1 assign=pass probe=slot.material_shared`;
  JSON `verdict.problems = []`.
- ⚠ **The census is in-session.** The write and the read happened in one editor process, so this
  proves the asset's in-memory state and that the mesh saved; a **fresh-process** read
  (`slot_dump.py`, whose §8.3 physmat block is still unexecuted) is the half that would prove the
  values survive a reload. Not run — no editor is authorized to this lane now. Residual, not a pass.

### 9.3 Data/docs half — applied (BORROW closed and dry-verified)

- ✅ `_staging/build/ingest_level_materials.py:727-732` — the ASSIGN row now reads
  `"SM_Home_Ground": ("M_Home_Courtyard_Gravel", "GN_Ground_Courtyard", 1)`, preceded by a 5-line
  comment stating the physmat reason and pointing at §8/§9. (Was `:727` as a one-liner; the
  comment moved the row to `:732`.) The slot-name field is unchanged, and still correct: the live
  slot name already reads `GN_Ground_Courtyard`.
- ✅ **`BORROW` now carries the row (`:811-816`): `"SM_Home_Ground": "/Game/Art/LevelMats",`** —
  applied 2026-12-08 on the orchestrator's GO. Why it is required: `M_Home_Courtyard_Gravel` has no
  recipe, so stage 5 resolves a material name only from `built`/`made` or through `BORROW[obj]`
  (`:2940-2959`); otherwise it calls `unfilled(obj, …)` (`:880-894`), which fails the closing
  verdict (`:3053-3056`). Because `D_MAT` IS `/Game/Art/LevelMats`, the borrow is a read-only
  opt-in ("this name is not a recipe — load it"), not a location change; `:813-814` says so in place.
- ✅ **Verified by the dry preflight only (no editor, explicit `--dry-run`), as instructed:**
  `materials/logs/dry_preflight_20261208-165511Z.log:172` `[0b-ter] BORROWED MATERIALS -- already
  in the project, read-only, NOT rebuilt here`; `:174` `SM_Home_Ground  /Game/Art/LevelMats/M_Home_Courtyard_Gravel  yes, 13222 B`;
  `:574` `SM_Home_Ground  GN_Ground_Courtyard  M_Home_Courtyard_Gravel  1  Home_Ground`;
  `:717` `INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=DRY exit=0 failures=0 unfilled=0 engine_slots=0`.
  Wrapper: `DRY_PREFLIGHT VERDICT: PASS exit=0 mode=DRY`, all 7 checks OK (including
  `every_row_has_mesh_asset`, `actor_slots_covered`, `failures_zero`); the run copied the previous
  reports first (`level_materials_report_20261208-165511Z.{txt,json}`) and rewrote
  `_staging/build/level_materials_report.{txt,json}` (0.4 s, `finished_utc 16:55:13Z`).
  ⚠ **Scope of that proof, stated so it is not read as a slot verdict:** the dry path ECHOES the
  tables and does not execute stage 5 (`report.json` `stage5.ran = false`; the verdict's own reason
  reads *"no slot verdict (stages 5/5b need the editor)"*). It proves the row now resolves as a
  borrow in the planner — not that stage 5 wrote it. That proof is the next `--real` run's.
- ✅ `_staging/roadmap/materials/README.md` §0 — "four meshes" → **three** (all tower, all open art
  calls); the `SM_Home_Ground` row is marked resolved with the history (what the 2026-12-08 run
  did, why the row must not go back to `M_Home_Courtyard`). ⚠ The §0 block still carries the
  "open item, pending authorization" paragraph written before the GO; it is now historical, not a
  blocker — the line it asks for is at `:815`.
- `slot_dump.py`'s expected-path rule is unaffected: `BORROW[obj] + "/" + name` else
  `D_MAT + "/" + name` (`slot_dump.py:311-313`) — both resolve to `/Game/Art/LevelMats`, so the
  dump agrees with the repaired tree either way. **The dump cannot catch a missing `BORROW`;
  only the ingest can.** That asymmetry is why the gate extension in §8.3 reads the ORDINAL from
  the material rather than comparing paths.

### 9.4 FINDING — the hand-written launcher never parsed, and its safety check could not fire

1. **It died before an editor existed.** `materials/logs/physmat_repair_parse_error_20261208-2125.err:1`
   is a `ParserError` at `run_editor_script.ps1:140`: the `-f` operator sat on the line AFTER a
   parenthesized `Write-Output ("…"` group, and PowerShell closes that group at the newline,
   orphaning `-f`. Two such sites (`:140-141`, `:175-176`). The orchestrator joined both to single
   lines; `[Parser]::ParseFile` reports `errors=0` (re-measured this session).
2. ⛔ **Once it parsed, it lied about its own guard — this is the serious half.**
   `Assert-NoEditor` and `Wait-ForMarker` wrote their progress lines with `Write-Output` **inside
   functions that return a bool**. PowerShell collects every pipeline write into the return value,
   so the wrapper printed `MARKER … found=System.Object[]` (wrapper `:4`, `:10`) and **no progress
   line reached the log at all** — the `[tag] t=Ns editor_up=…` lines this launcher was written to
   emit do not exist in `physmat_repair_wrapper.log`. The safety consequence: `if (-not
   (Assert-NoEditor 'precondition'))` applies `-not` to a two-element array, which is always
   false, so **the pre-flight could never refuse a live editor; it would have started a second
   one.** Fixed this session: both functions now write with `[Console]::Out.WriteLine`, and the
   real function body was invoked directly — `return_type=Boolean value=True count=1`, parser
   `errors=0`.
3. **Rule for this pack:** a launcher is an instrument. "It ran" is not "it parsed", and "it
   printed PASS" is not "its guard worked". Any new `.ps1` here gets `[Parser]::ParseFile` and a
   direct invocation of each bool-returning function before it is used on the editor.

### 9.5 Residuals (none of them a green)

- **Fresh-process physmat read — DEFERRED to editor wave E6** (orchestrator's 2026-12-08
  sequencing; this lane holds no editor). The next `slot_dump.py` run executes the §8.3 block for
  the first time and must read all four floors `ordinal=1`, `physmat_fail=0`, with
  `SM_Home_Courtyard` still `[Default]`. Until then the only physmat evidence is the repair
  session's own in-process census (§9.2).
- **`BORROW["SM_Home_Ground"]`** — ✅ closed (§9.3); dry-verified as a planner resolution.
- **Stage 5 has not re-run since the repair.** The dry preflight cannot execute it, so "the ASSIGN
  row now writes Gravel" is table logic plus the code path, not a `--real` receipt.
- **The suite has not been re-run since the repair.** `MoreThanOneSurfaceIsResolvable` should now
  pass (the census it asserts is the one measured above), but that is a prediction, not a receipt;
  only the merged build+suite lane (§ w17_merged_build_brief) can turn it into one.
- **Both repaired `.uasset` files are uncommitted, pending the checkpoint.** The orchestrator
  commits after verifying this receipt; until then `git status` is the record of what changed.
- **`M_Home_Courtyard_Gravel.uasset` shrank 13 278 → 13 222 B** on resave (the idempotent assign
  saves its package). Logical content unchanged; the byte delta is a package resave, measured, not
  explained further.
