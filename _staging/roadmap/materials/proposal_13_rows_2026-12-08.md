# Proposal — material rows for the 13 untabled tower props

**Status: APPLIED 2026-12-08 by the w17 materials-apply lane** — with one change: the three
ambiguous rows follow the LIVE mesh asset (owner ruling via the lane brief) instead of the
generator, so `SM_Tower_CableDrum` and `SM_Tower_Insulator` are `M_Tower_Metal` and
`SM_Tower_Plinth` is `M_Tower_Concrete` in both blocks below as applied. The ingest verdict is
PASS mode=REAL 47/47; receipt `_staging/roadmap/w17_materials_receipt.md`. The paragraphs below
are kept as the proposal's own record.

**As written: NOT APPLIED. Read-only materials-prep lane, 2026-12-08.**
Nothing in this file had been pasted into any script, and no ingest, preflight, editor, or
UBT command was run to produce it. It is a proposal for the owner of
`_staging/build/ingest_level_materials.py`.

Scope of this lane: this file only. No `Source/`, `Config/`, `Content/`, `.tools/`, no
materials-pack script, no table was edited.

---

## 0. The finding that changes the shape of the fix

**An `ASSIGN` row alone does nothing.** Every gate and writer in the ingest iterates the
metadata lists `TOWER_MESHES` / `HOME_MESHES`, not `ASSIGN`:

| Site | What it iterates | Consequence of ASSIGN-only |
|---|---|---|
| `ingest_level_materials.py:1245-1247` ([0b-bis] completeness) | `TOWER_MESHES + HOME_MESHES` (via `listed`) | the 13 objs stay "MISSING FROM THE TABLES" |
| `:1437-1447` ([0e] slot table) | `TOWER_MESHES`, then `eff.get(obj)` | rows never reach `n_slot`; total stays 42 |
| `:2887` (stage 5, the real writer) | `TOWER_MESHES + HOME_MESHES`, then `eff.get(obj)` | `NO RECIPE` → `unfilled()` for each |
| `:1299-1307` ([0b-qua] asset check) | `TOWER_MESHES + HOME_MESHES` | — |

`TOTAL_MESHES` / `TOTAL_ACTOR_SLOTS` are derived from the metadata lists
(`:376-379`), so a coherent change is **two blocks**: 13 `TOWER_MESHES` entries *and*
13 `ASSIGN` rows, with the per-mesh actor counts equal in both. Totals then become
**47 meshes / 69 actor-slots** (tower 23+27=50, home 19) with no constant to edit.

Verified this session: `TOTAL_ACTOR_SLOTS = sum(m[1] for m in TOWER_MESHES) + …`
(`:376-378`), so nothing hardcodes 42 in the ingest logic; only prose headers do
(`:10`, `:18`, `:21`, `:307`, `:312`, `:314`, `:655`, `:1197`, `:1206`).

---

## 1. The 13 rows

Material families in use (existing recipe names, `ingest_level_materials.py:441`
`M_Tower_Concrete` / `:451` `M_Tower_Metal`):

| # | Mesh (OBJ / asset) | Material asset path | Family | Slot name (`usemtl`) | Actors | Evidence | Status |
|---|---|---|---|---|---|---|---|
| 1 | `SM_Tower_AntennaMast` | `/Game/Art/LevelMats/M_Tower_Metal` | metal (Rust004) | `M_Tower_Metal` | 1 | `art_pass_tower_v2.py:474` `Mesh("SM_Tower_AntennaMast", MAT_METAL)`; obj `usemtl M_Tower_Metal` (`SM_Tower_AntennaMast.obj:886`); live readback Metal (`meshmat_report.json`) | SOURCED |
| 2 | `SM_Tower_CableDrum` | `/Game/Art/LevelMats/M_Tower_Concrete` | concrete (Plaster007) | `M_Tower_Concrete` | 2 | `art_pass_tower_v2.py:454` `Mesh("SM_Tower_CableDrum", MAT_CONCRETE)`; obj `usemtl M_Tower_Concrete` (`:1318`); `Research/art_tower_v2_2026-09-30.md:240`; **live reads Metal** (`repoint_meshmats.py:78`, `meshmat_report.json`) | **GUESS — live conflict** |
| 3 | `SM_Tower_CableTray` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `M_Tower_Metal` | 2 | `art_pass_tower_v2.py:396`; obj `:586`; live Metal | SOURCED |
| 4 | `SM_Tower_ConduitRun` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `M_Tower_Metal` | 2 | `art_pass_tower_v2.py:374`; obj `:622`; live Metal | SOURCED |
| 5 | `SM_Tower_Gauge` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `M_Tower_Metal` | 2 | `art_pass_tower_v2.py:342`; obj `:1078`; live Metal | SOURCED |
| 6 | `SM_Tower_Insulator` | `/Game/Art/LevelMats/M_Tower_Concrete` | concrete | `M_Tower_Concrete` | 2 | `art_pass_tower_v2.py:502` + rationale `:497-500`; obj `:1114`; brief `:325-328` ("no porcelain material … a stand-in, not a match"); **live reads Metal** (`repoint_meshmats.py:82`) | **CONFLICT — generator documented, live differs** |
| 7 | `SM_Tower_Plinth` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `GN_Tower_Metal` | 1 | `art_pass_tower.py:351` (v1) and `art_pass_tower_v2.py:223` (`WORLDGRID_BROKEN` fix target = `MAT_METAL`); obj `usemtl GN_Tower_Metal` (`:1798`); **live reads Concrete** (`repoint_meshmats.py:70`) | **CONFLICT — generator (twice) vs live** |
| 8 | `SM_Tower_ServicesBracket` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `GN_Tower_Metal` | 8 | `art_pass_tower.py:402`; `art_pass_tower_v2.py:224`; obj `:550`; live Metal | SOURCED |
| 9 | `SM_Tower_SignPlate` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `M_Tower_Metal` | 1 | `art_pass_tower_v2.py:440`; obj `:262`; live Metal | SOURCED |
| 10 | `SM_Tower_ValveWheel` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `GN_Tower_Metal` | 3 | `art_pass_tower.py:279`; `art_pass_tower_v2.py:225`; obj `:922`; live Metal | SOURCED |
| 11 | `SM_Tower_VentCap` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `GN_Tower_Metal` | 1 | `art_pass_tower.py:374`; `art_pass_tower_v2.py:226`; obj `:4126`; live Metal | SOURCED |
| 12 | `SM_Tower_VentLouvre` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `M_Tower_Metal` | 1 | `art_pass_tower_v2.py:416`; obj `:622`; live Metal | SOURCED |
| 13 | `SM_Tower_Winch` | `/Game/Art/LevelMats/M_Tower_Metal` | metal | `GN_Tower_Metal` | 1 | `art_pass_tower.py:311`; `art_pass_tower_v2.py:227`; obj `:574`; live Metal | SOURCED |

Neighbouring-row analogues already in the table: every metal row uses
`("M_Tower_Metal", "GN_Tower_Metal", n)` (`:670-682`), and the one concrete mesh row is
`SM_TowerPumpHall` → `("M_Tower_Concrete", "GN_Tower_Concrete", 1)` (`:669`). The 8 v2
props differ only in that their authored slot names are the resolvable `M_Tower_*`
(`art_pass_tower_v2.py:79-82`), not the v1 `GN_Tower_*`.

Actor counts = **27**, measured from the live `L_TowerNight` census
`_staging/w42_tower_rot_census.json` (2026-10-17 23:46; 77 rows): 1+2+2+2+2+2+1+8+1+3+1+1+1.
The census labels match the placement tables:
`art_pass_tower.py:426-456` and `art_pass_tower_v2.py:538-569`.

Both material assets exist on disk, verified this session:
`Content/Art/LevelMats/M_Tower_Metal.uasset` (20 964 B, 2026-12-06 19:56) and
`M_Tower_Concrete.uasset` (22 672 B, 2026-12-06 19:56). Both are recipes in the ingest
(`:441`, `:451`), so stage 5 resolves them from `built`, not from `BORROW`.

**Slot-name trap:** the five v1 meshes carry `GN_Tower_Metal` as their *slot name* — the
name that resolves to nothing, which is why v1 rendered the checkerboard
(`art_pass_tower_v2.py:63-82`). The target material is still `M_Tower_Metal`; the second
tuple field must stay `GN_Tower_Metal`. Stage 5 compares it verbatim to the live
`material_slot_name` and only WARNs on a mismatch (`:2956-2958`), and the live readback
(`meshmat_report.json`) is `GN_Tower_Metal` for exactly these five. Do **not** "correct"
it to `M_Tower_Metal`.

Each of the 13 objs carries exactly one `usemtl` and no `.mtl` sidecar (measured: one
`usemtl` line per file, zero `*.mtl` in `_staging/geo/out`), so the obj slot line is the
only material statement the source file makes.

---

## 2. Paste-ready blocks — **NOT APPLIED**

### 2a. `ASSIGN` rows (insert after the TOWER block, `ingest_level_materials.py:682`)

```python
    # ---- TOWER: the 13 authored props (5 from art_pass_tower.py, 8 from art_pass_tower_v2.py) ----
    "SM_Tower_Plinth":          ("M_Tower_Metal",      "GN_Tower_Metal",     1),
    "SM_Tower_ServicesBracket": ("M_Tower_Metal",      "GN_Tower_Metal",     8),
    "SM_Tower_ValveWheel":      ("M_Tower_Metal",      "GN_Tower_Metal",     3),
    "SM_Tower_VentCap":         ("M_Tower_Metal",      "GN_Tower_Metal",     1),
    "SM_Tower_Winch":           ("M_Tower_Metal",      "GN_Tower_Metal",     1),
    "SM_Tower_AntennaMast":     ("M_Tower_Metal",      "M_Tower_Metal",      1),
    "SM_Tower_CableDrum":       ("M_Tower_Concrete",   "M_Tower_Concrete",   2),
    "SM_Tower_CableTray":       ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_ConduitRun":      ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_Gauge":           ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_Insulator":       ("M_Tower_Concrete",   "M_Tower_Concrete",   2),
    "SM_Tower_SignPlate":       ("M_Tower_Metal",      "M_Tower_Metal",      1),
    "SM_Tower_VentLouvre":      ("M_Tower_Metal",      "M_Tower_Metal",      1),
```

### 2b. `TOWER_MESHES` entries (append before the closing `]` at `ingest_level_materials.py:351`)

`z0`/`z1` are the span measured off each OBJ's own vertex lines this session, same
convention as the existing `SM_TowerLadder` (`0, 420`) and `SM_TowerServiceSlot`
(`-178, 0`) entries; the world mount height is in the note.

```python
    # the 13 authored props -- art_pass_tower.py (5) + art_pass_tower_v2.py (8)
    ("SM_Tower_Plinth",          1, ["Tower_Plinth"],                                  0,   120, "plinth collar, 608 dia x 120, mounted at world z 1600 [D16]"),
    ("SM_Tower_ServicesBracket", 8, ["Tower_SvcBr_Z0_L1", "Tower_SvcBr_Z0_R1",
                                     "Tower_SvcBr_Z400_1", "Tower_SvcBr_Z400_2",
                                     "Tower_SvcBr_Z800_1", "Tower_SvcBr_Z800_2",
                                     "Tower_SvcBr_Z1200_1", "Tower_SvcBr_Z1200_2"],     -9,    15, "services hanger, 8 instances under decks Z0-Z3"),
    ("SM_Tower_ValveWheel",      3, ["Tower_Valve_Z3_a", "Tower_Valve_Z3_b",
                                     "Tower_Valve_Z3_c"],                                0,  66.5, "handwheel, 3 on the Z3 valve gallery"),
    ("SM_Tower_VentCap",         1, ["Tower_VentCap"],                                 0,    57, "vent cap on the lamp-room roof at world z 2160 [D21]"),
    ("SM_Tower_Winch",           1, ["Tower_Winch_Z6"],                                0,  45.7, "winch on the Z6 roof deck at world z 1980"),
    ("SM_Tower_AntennaMast",     1, ["Tower_Antenna"],                                 0,   194, "lattice aerial on the lamp-room roof at world z 2160"),
    ("SM_Tower_CableDrum",       2, ["Tower_Drum_Z2", "Tower_Drum_Z3"],                0,    90, "wooden cable drum, decks Z2 and Z3"),
    ("SM_Tower_CableTray",       2, ["Tower_Tray_Z2", "Tower_Tray_Z3"],                0,    70, "perforated tray, decks Z2 and Z3"),
    ("SM_Tower_ConduitRun",      2, ["Tower_Conduit_Z1", "Tower_Conduit_Z2"],         -5,   125, "conduit + 3 saddle clamps, decks Z1 and Z2"),
    ("SM_Tower_Gauge",           2, ["Tower_Gauge_Z3_a", "Tower_Gauge_Z3_b"],          0,   105, "pressure gauge, 2 on the Z3 valve gallery"),
    ("SM_Tower_Insulator",       2, ["Tower_Insul_a", "Tower_Insul_b"],                0,    60, "shed insulator on the lamp-room roof at world z 2280"),
    ("SM_Tower_SignPlate",       1, ["Tower_Sign_Z3"],                                 0,    12, "blank enamel plate, Z3; the legend is a decal (NEEDS-PHASE-B)"),
    ("SM_Tower_VentLouvre",      1, ["Tower_Vent_Z2"],                                 0,    40, "louvred vent, Z2"),
```

If both blocks land, every self-derived number moves on its own:
`47 SM_*.obj on disk, 47 in the tables above`; `TOTAL 69 actor-slots over 47 meshes`;
`actor-slots covered by the table: 69 of 69`; stage 5 `on 47 meshes`; verdict
`meshes_total 47 / actor_slots_total 69`.

---

## 3. How the 13 came to be untabled (history)

**They did not "re-enter". They were authored after the table was last extended, and the
table was never extended.** Measured:

- The OBJ sources are **untracked by design**: `.gitignore:96` is `_staging/**/*.obj`.
  The ingest's completeness oracle is the directory listing itself (`:1241-1247`), so
  "untracked in git" and "uncovered by the table" are the same condition here.
- The ingest table's **last commit is `d02e9ee`, 2026-09-29 11:00:25** (`git log --
  _staging/build/ingest_level_materials.py`: only four commits, this the newest).
- The props postdate it: five v1 OBJs written **2026-09-30 13:05:33**
  (`SM_Tower_Plinth`, `ServicesBracket`, `ValveWheel`, `VentCap`, `Winch`), eight v2 OBJs
  written **2026-10-01 04:35:34** (`Gauge`, `ConduitRun`, `CableTray`, `VentLouvre`,
  `SignPlate`, `CableDrum`, `AntennaMast`, `Insulator`). Generators:
  `_staging/build/art_pass_tower.py` (v1, `BUILDERS` `:417-421`) and
  `art_pass_tower_v2.py` (v2, `BUILDERS` `:513-522`). Their own mtimes are the 2026-10-17
  recovery touch, not authorship.
- The assets are committed and live: `8b3597f` 2026-09-30 14:09:50 and `0970ff9`
  2026-10-01 05:56:42 (`git log --diff-filter=A`); current files were resaved by the UE 5.9
  migration on 2026-12-06 19:58. `_staging/meshmat_report.json` (2026-10-17 15:14:41)
  read all 13 slots in-editor with `applied 49, failed 0`. The w42 census
  (2026-10-17 23:46) counts the 27 actors; `_staging/w43_tower_fix_applied.json`
  (2026-10-18 00:12) shows live labels and rotations for them.

**The "34/34 PASS" is a stale receipt, not a recent run.** The three preserved copies
(`level_materials_report_20261207-prepcheck.txt`, `..._20261208-055526Z.txt`,
`..._20261208-055535Z.txt`) each read `34 SM_*.obj on disk, 34 in the tables above`
(`:155`) and `PREFLIGHT COMPLETE -- 0 warnings, 0 failures` (`:669`). They are copies of
the report taken *before* the Dec 8 dry run: `copy_reports.ps1` runs first
(`dry_preflight.ps1:89-105`), and the failing run then overwrote
`_staging/build/level_materials_report.{txt,json}` at **2026-12-08 10:55:37 +0500**
(05:55:37Z). The copied report is internally undated; no materials-preflight log older
than Dec 8 survives in `_staging/roadmap/materials/logs/`.

- ⛔ **The "2026-10-17 PASS on the same script" attribution is UNVERIFIED.** What the tree
  records for Oct 17 is the mesh repoint run (`meshmat_report.json`, 15:14) and the tower
  census (23:46), not an ingest run. A 34/34 report describes a run whose directory held
  34 matching OBJs — i.e. a run from before the first prop OBJ was written
  (2026-09-30 13:05:33), or one against a `geo/out` that did not yet contain them. Which
  of those it was is not recorded.
- Instrument note: the one other `PREFLIGHT COMPLETE -- 0 warnings, 0 failures` line on
  disk, `_staging/w5_author.log.copy:3915` (2026-10-05 17:33), belongs to
  `_staging/build/run_cutscenes.py` — a *different* script emitting the same string. It is
  not evidence about the materials ingest.

---

## 4. Residual risk

1. **GUESS — `SM_Tower_CableDrum`.** Both the generator (`art_pass_tower_v2.py:454`) and
   the art brief (`Research/art_tower_v2_2026-09-30.md:240`) say `M_Tower_Concrete`, but
   the brief's "documented material compromises" paragraph (`:323-328`) names only the sign
   plate and the insulator — the drum's concrete choice is **undocumented**, and the mesh
   is described as a *wooden* drum (`art_pass_tower_v2.py:450`). The live asset reads
   `M_Tower_Metal` (`repoint_meshmats.py:78`, `meshmat_report.json`). Alternatives:
   `M_Tower_Concrete` (generator; proposed; pale dielectric, closest stand-in for weathered
   timber) vs `M_Tower_Metal` (live; rust-dark). Running `--real` with this row **flips the
   slot Metal → Concrete**.
2. **CONFLICT — `SM_Tower_Plinth`.** Generator says metal twice (`art_pass_tower.py:351`,
   `art_pass_tower_v2.py:223`); the later repoint pass and the live asset say concrete
   (`repoint_meshmats.py:70`). Proposal follows the generator, so `--real` **flips
   Concrete → Metal**. If the concrete collar was the intended art fix, keep
   `M_Tower_Concrete` and change only this row's first field.
3. **CONFLICT — `SM_Tower_Insulator`.** Generator's concrete choice is explicit and
   documented (`art_pass_tower_v2.py:497-502`, brief `:325-328`); the repoint pass ignored
   it and the live asset reads metal (`repoint_meshmats.py:82`). Proposal follows the
   documented generator, so `--real` **flips Metal → Concrete**. Alternative: keep
   `M_Tower_Metal` for zero visual change.
4. **Wrapper denominators will fail on a green ingest.** `dry_preflight.ps1:169` hardcodes
   the substring `actor-slots covered by the table: 42 of 42`; after this change the ingest
   prints `69 of 69` and the wrapper reports FAIL despite the ingest PASSing. The README's
   acceptance lines (`:78-80`, `:126-130`, `:154-166`: `34/34`, `42 of 42`,
   `pipeline_slot0_read=34/34`) are likewise stale. Update the wrapper/README with the
   table change, or make the wrapper read the numbers instead of matching a literal.
5. **`slot_dump.py` notice.** Its counters are dynamic (`len(expected)`, `:437`, `:701`),
   but `:299-301` prints a non-gating `EXPECTED_TABLE_NOTE ASSIGN=<n> (… says 34 meshes)`
   when `ASSIGN != 34`. Cosmetic, not a gate.
6. **Actor counts are census-derived.** The 27 come from the 2026-10-17 census, not a live
   enumeration this session. They enter only reporting arithmetic ([0e] / stage-5 totals),
   never a slot write, and both sides of every sum come from the same tables, so a level
   change since Oct 17 cannot make the arithmetic inconsistent — but the `69` would then be
   documentary rather than a census of the current level. Re-verify in the editor if a
   census matters.
7. **Out-of-scope observation.** The same census shows one live actor on
   `SM_Tower_ShaftShell_V2`, while the table covers `SM_Tower_ShaftShell` (a different
   asset). This is not one of the 13 and is not changed by this proposal; it does mean
   `slot_dump.py`'s "14 extra Tower props" (`:14`) becomes 1 extra after the table change
   (13 tabled + `_V2`).
8. **Prose headers in the ingest stay stale** (`:10`, `:18`, `:21`, `:307`, `:312`, `:314`,
   `:655`, `:1197`, `:1206` say 34/42). They are printed text, not logic; update them with
   the data change if the log is meant to be read as a receipt.

---

## 5. What was verified this session, and what was not

Verified by command:

- `dry_preflight_20261208-055534Z.log:156-168` — the 13 `MISSING FROM THE TABLES` lines and
  the FAIL verdict `:699`.
- Each of the 13 OBJs: one `usemtl` line, exact spelling and line number (table above);
  zero `*.mtl` sidecars in `_staging/geo/out`.
- Each OBJ's z span and bbox from its vertex lines (feeds §2b).
- `meshmat_report.json` — all 13 slots read back in-editor, with current
  `material_slot_name` and `material_interface`.
- `w42_tower_rot_census.json` — 77 rows, 27 actors across the 13 meshes, labels listed.
- `.gitignore:96`; `git log` of the ingest script (`d02e9ee`, 2026-09-29 11:00:25);
  `git log --diff-filter=A` for two prop assets (`8b3597f`, `0970ff9`).
- `Content/` existence and sizes for the 13 `.uasset` and the 2 materials.
- `art_pass_tower.py` / `art_pass_tower_v2.py` `Mesh(...)` calls and placement tables;
  `repoint_meshmats.py` pairs; `Research/art_tower_v2_2026-09-30.md` §4-§6.

Not done (deliberately): no preflight, no `run_real.ps1`, no editor, no UBT, no git write,
no edit to `ingest_level_materials.py`, `slot_dump.py`, `dry_preflight.ps1`, `README.md`,
`Source/`, `Config/`, `Content/`, `.tools/`.

Unverified: whether the owner wants the generator's family for the three conflicted meshes
or the live state; the run date of the preserved 34/34 report; the level's current actor
counts (census is 2026-10-17).
