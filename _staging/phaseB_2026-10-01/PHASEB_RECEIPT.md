# PHASE B RUN RECEIPT -- 2026-10-01, single editor lane

**Everything here was measured in this session. Nothing is inherited from a brief.**
Evidence directory: `E:\GNight\_staging\phaseB_2026-01-01\` -> actually
`E:\GNight\_staging\phaseB_2026-10-01\`.

## Acceptance gate, per level

| Level | bytes before -> after | mtime | actors before -> after | placed (claimed vs verified) | refs / missing | orphan | protected |
|---|---|---|---|---|---|---|---|
| L_ParkNight | 287 096 -> 585 866 | 04:55:54 | 131 -> 313 | claimed 199 (188 plan + 11 lamp housings); verified 193 net added, 251 `AAA_*` labels live | 289 / **0** | **0** | all 5 SURVIVED |
| L_FactoryNight | 376 886 -> 383 664 | 04:53:10 | 186 -> 188 | claimed 67 rows; **verified 0 placed** | 157 / **0** | **0** | all SURVIVED |
| L_TowerNight | 168 023 -> 217 507 | 04:40:47 | 77 -> 107 | claimed 30; **verified 30 placed, 0 dupes** | 77 / **0** | **0** | all SURVIVED |
| L_HomeDawn | 145 245 -> 145 245 (byte-identical, correct) | 09-29 21:06:52 | 49 -> 49 | claimed 4 materials; **verified 4 built + saved** | 19 / **0** | **0** | all SURVIVED |

Final orphan scan, `scan_umap_meshes.py`, decoded name tables:
`SCAN VERDICT: PASS -- zero referenced-but-missing assets in every level`
708 `.uasset` on disk. Park 55/55, Tower 53/53, Factory 51/51, Home 23/23.

`BP_Threat.uasset` SHA256 `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`,
77 735 B, `git status` clean. **Untouched.**

`Source/` and `Config/`: 0 modifications.

## Script defects found -- REPORTED, not patched on disk

All fixes below were applied **in memory only**, verified to match exactly one
site each, and printed into the result file. The four lane `.py` files are
unchanged on disk (factory was later edited by a concurrent agent -- see below).

1. `art_pass_park_v2.py:1775` -- `Stage("contract", 1)` gives a **comparison**
   stage a placement minimum, so `verdict()` can never pass. `--mode=apply`
   returns 4 forever. (`--mode=plan` passes, which is why the lane's own
   preflight reported green.)
2. `art_pass_park_v2.py:2080,2085,2093` -- calls `connect_material_expressions`
   (4-arg, expression->expression) where 5.8 exposes the 3-arg
   expression->material-property route as **`connect_material_property`**
   (`MaterialEditingLibrary.h:232`). Raises on `to_input_name (pos 4)`.
3. `art_pass_park_v2.py:1457-1459` -- UE4-era `AssetImportTask.import_materials/
   import_textures/import_animations`. UE 5.8's `AssetImportTask` has none of
   them (`AssetImportTask.h`: `bAsync, bAutomated, bReplaceExisting,
   bReplaceExistingSettings, bSave, DestinationName, DestinationPath, Filename,
   ImportedObjectPaths, Result`).
4. `art_pass_park_v2.py:1500` -- `c.split("/")` where `c` is the 4-tuple
   `(max_size, path, size, origin)` appended at `:1491`.
5. `art_pass_park_v2.py::_make_simple_material` -- **never calls `save_asset`.**
   Three of eight materials flushed to disk, five did not. Measured: the level
   then referenced `M_Park_Leaf/Grass/Groundcover/Moss/Wood`, and after a reload
   `load_asset` returned `None` for all five. Repaired by calling the lane's own
   `_make_simple_material` + the omitted `save_asset`
   (`phaseB_rebuild_lost_materials.py`); all five now on disk, 2 expressions each.
6. `art_pass_park_v2.py:REMOVE_V1 = False` -- v1 props were left in place and v2
   placed a second copy at the same coordinates. Measured: `AAA_Lamp_01` held by
   `StaticMeshActor_58` **and** `_107`, both at `(989, 989, 0)`, 11 groups.
   Also 11 lamps at scale **100** (`38705.6 / 387.1 = 100.0` exactly -- the
   FAMILY A value in a FAMILY B slot, a 3.87 m lamp standing 387 m tall).
   Removed by `phaseB_dedup_coincident.py`: 11 destroyed, 11 kept, level re-saved.
7. `art_pass_factory_v2.py:1264` -- `"%s/%s" % (DEST, PREFIX, slug)`, two
   placeholders, three arguments. `TypeError: not all arguments converted during
   string formatting`, raised inside `stage_place` -> **`placed: 0`**.
8. `art_pass_factory_v2.py:1616-1620` -- a `% label` with **no** placeholder in
   the literal. Same TypeError, on the GAP-2 ReflectionCapture path.
9. `art_pass_home_v2.py:619` -- `setp(task, "replace_existing", False)` omits the
   required `owner` positional that all 30 sibling calls pass.
10. `art_pass_factory_v2.py` has **no `load_map`** in `engine_main`: it reads the
    level that is *already open*. Run after Park it anchored on Park --
    `class_census StaticMeshActor=300` (Park's count) against Factory's measured
    157, `machines=0 shelves=0 walls=0 columns=0`. My error, corrected with an
    explicit `LOAD` step.
11. `art_pass_home_v2.py` likewise refuses to `load_map` mid-session and correctly
    failed STAGE 4 when the open world was Park. Fixed by `LOAD` first.

`phaseB_fmt_audit.py` (new, offline) found defects 7 and 8 statically in seconds;
the same class also sits at `art_pass_park_v2.py:1038,1200` and
`art_pass_tower_v2.py:1030,1035` in branches the preflights do not reach.

## Defects found by my own instrument, in my own instrument

- Placed-count by `get_name()` reads **0** against 324 actors: `AAA_*` is a
  **label** (inline FString), not a name (FName). Now counted by label, both
  printed.
- `get_actor_bounds` returns (Origin, BoxExtent**-half-size**). Computing
  `extent - origin` is not a size: it reported 9 "scale traps" of 4.5 m-164 m in a
  level whose largest real prop is ~4 m. Corrected to `2 * |extent|`.

## Still open

- **Factory placed 0 of 67 rows.** After the two format fixes the anchors resolve
  (machines 12, shelves 4, walls 17, columns 4, barrels 7, facade 4, ceiling 39,
  lights 17) but 18 imports fail `rename_asset` (leftovers from my first run) and
  7 fail the >5% height cross-check. GAP 2 (ReflectionCapture) remains open.
- **Tower: 8 of 8 new meshes fell back to `WorldGridMaterial`** -- their OBJ
  `usemtl` group does not resolve. 30 actors placed and saved correctly; the level
  correctly refuses to call it a pass (`RESULT FAIL (8)`). Those 8 render as the
  checkerboard.
- **Park: 4 v1 `AAA_DeadTrunk_*` at scale 100** (`30510.2 / 305.1 = 100.0`),
  20-30 m long, at positions that do **not** coincide with v2's, so the dedup's
  contract did not cover them. Rescale-or-delete is a content decision.
- **Park: 5 `AAA_Seat_*` never placed** (`modular_street_seating_1k.fbx` imported
  at `[186.2, 4.0, 4.0]` cm -- a slat, not a bench; the script's own scale gate
  refused it at 21.25 and was right to). Also: `_import_fresh_v2` keeps only the
  largest sub-mesh and reaps the rest, and 20 assets show `siblings_reaped > 1`
  (hedge 21, chain 21, bench 20, moss 12, hydrant 11, bin 9, shrub 9...).
- **Park: 30 `AAA_Shrub_*` label collisions at different positions** (v1 vs v2).
  Not a double placement; reported, untouched.
- **No renders. The eyes gate was not run.** No material or lighting verdict is
  claimed for any level.

## Concurrent-writer warning

The brief states I am the sole editor owner and that nothing else is competing.
**That stopped being true at 04:51.** `art_pass_factory_v2.py` grew
98 146 -> 100 082 B at 04:51:11 with a one-line edit to `:1264` -- the same
`%s/%s%s` fix I had been applying in memory -- and `run_home_real.py` (1 288 B,
not mine) appeared at 04:52:12. Two lanes are now pointed at
`L_FactoryNight`. I did not contest either file and did not commit.