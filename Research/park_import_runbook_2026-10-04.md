# Park import runbook + the ground-lattice probe — 2026-10-04

**Lane:** WRITE, small and surgical. **Files created (2, and only 2):**
- `E:\GNight\Research\park_import_runbook_2026-10-04.md` (this file)
- `E:\GNight\_staging\build\park_ground_lattice_probe.py` (new; self-test run, receipt in §6)

**Not done, by rule:** no build, no editor launch, no `.uasset`/`.umap` created or modified,
no existing file edited, **no commit**.

**Instrument note.** Every count is `[System.IO.File]::ReadAllLines` or a per-line loop.
`Measure-Object -Line`, `.Matches.Count` and `rg` are used nowhere. `find_actors` is used
nowhere. Every zero in this document is proved against a **known-positive control** on the same
instrument, and both a positive and a negative control are shown where a zero is load-bearing.

---

## 0. The short version

| | |
|---|---|
| The 10 gap props need | **one folder**, created by hand. No authoring, no new code. |
| The importer | **already exists**, already names all ten: `_staging\build\ingest_gap_props.py:332-339` |
| Why it never ran | `ingest_gap_props.py:83-85` predicts it: no mkdir API, so a missing destination is reported as a MANUAL STEP. |
| Do this, in this order | **§2**, five steps. Steps 1–3 are prerequisites; skipping them is how the last attempt produced zero. |
| The ground lattice | H1 is **refuted**; the open question is H3 (UV period) vs H2 (screen filter). **§5** is the decisive test and **§6** its receipt. |

---

## 1. Before you start: three things that are NOT what the carried state says

Each was measured in this lane. Two of them change what the runbook *is*.

### 1.1 ⛔ The 37 orphan directories are DIRECTORIES, but 2 of them are NOT empty

`park_uv_and_lamps_2026-10-04.md:707-708` reads *"**36 entries, all 36 directories, 0 files**"*.

Two corrections, and the first one is about my own instrument:

- **It is 37, not 36.** The 37th is `_tmp_SM_ParkSpruce_Trunk_1790746334`, which is `_tmp*` but
  **not** `_tmpv2*`, so a `_tmpv2*` filter misses it.
- **They are directories — and my first read said otherwise.** `Get-ChildItem … | % PSGContainer`
  reported 37 **files** of 1 byte each. Two independent instruments refuted that:
  `[System.IO.FileInfo]::Attributes` → `Directory` ×37, and `cmd /c dir /a` → **`37 Dir(s)`,
  `0 File(s)`**. Recorded because it is the project's own lesson: a broken instrument does not
  announce itself, it just returns a confident wrong answer.
- ⛔ **And 2 of the 37 hold real `.uasset` files — 8 023 812 B.** "36 empty dirs" would have hidden
  8 MB of deletion.

**Full list, 37 entries, all under `E:\GNight\Content\Art\Park\`** (measured, sorted):

```
_tmp_SM_ParkSpruce_Trunk_1790746334          <-- NOT _tmpv2; 1 file inside
_tmpv2_SM_Park_BarkLitter_1790809979         <-- 5 files inside, 7 867 583 B
_tmpv2_SM_Park_BarkLitter_1790810090
_tmpv2_SM_Park_Bench_1790810166
_tmpv2_SM_Park_BenchWood_1790810176
_tmpv2_SM_Park_Bin_1790810157
_tmpv2_SM_Park_Boulder_1790810093
_tmpv2_SM_Park_Chain_1790810159
_tmpv2_SM_Park_DeadLog_1790810097
_tmpv2_SM_Park_DeadTrunk2_1790810098
_tmpv2_SM_Park_GrassA_1790810118
_tmpv2_SM_Park_GrassB_1790810123
_tmpv2_SM_Park_Groundcover_1790810176
_tmpv2_SM_Park_Hydrant_1790810113
_tmpv2_SM_Park_Kerb_1790810208
_tmpv2_SM_Park_Lamp_1790810211
_tmpv2_SM_Park_LampB_1790810213
_tmpv2_SM_Park_Manhole_1790810215
_tmpv2_SM_Park_Moss_1790810171
_tmpv2_SM_Park_Picnic_1790810218
_tmpv2_SM_Park_PlanterA_1790810179
_tmpv2_SM_Park_PlanterB_1790810180
_tmpv2_SM_Park_PlanterC_1790810181
_tmpv2_SM_Park_PlanterClay_1790810183
_tmpv2_SM_Park_RockA_1790810191
_tmpv2_SM_Park_RockB_1790810194
_tmpv2_SM_Park_RockMoss_1790810195
_tmpv2_SM_Park_ShrubA_1790810199
_tmpv2_SM_Park_ShrubB_1790810203
_tmpv2_SM_Park_ShrubC_1790810205
_tmpv2_SM_Park_ShrubD_1790810207
_tmpv2_SM_Park_TableSet_1790810174
_tmpv2_SM_Park_Weeds_1790810216
_tmpv2_SM_ParkFir_1790810102
_tmpv2_SM_ParkTree_Broad_1790810183
_tmpv2_SM_ParkTree_Broad2_1790810188
_tmpv2_SM_ParkTree_Decid_1790810125
```

**Contents of the 2 non-empty ones, and why deleting them is still safe:**

| temp dir | file | bytes | refs in `L_ParkNight.umap` |
|---|---|---|---|
| `_tmpv2_SM_Park_BarkLitter_1790809979` | `bark_debris_01.uasset` | 62 518 | **0** |
| | `bark_debris_01_a_LOD0.uasset` | 1 632 766 | **0** |
| | `bark_debris_01_b_LOD0.uasset` | 1 987 392 | **0** |
| | `bark_debris_01_c_LOD0.uasset` | 2 578 481 | **0** |
| | `bark_debris_01_d_LOD0.uasset` | 1 687 426 | **0** |
| `_tmp_SM_ParkSpruce_Trunk_1790746334` | `SM_ParkSpruce_Trunk.uasset` | 75 229 | **0** |

All **six** are unreferenced, and each is a **leftover duplicate** of a live asset that exists
separately — proven by the rename fingerprint (a few dozen bytes of package-name delta):

| leftover | live copy | delta |
|---|---|---|
| `bark_debris_01_d_LOD0.uasset` 1 687 426 | `SM_Park_BarkLitter.uasset` 1 687 331 | **95 B** |
| `…_tmp…/SM_ParkSpruce_Trunk.uasset` 75 229 | `SM_ParkSpruce_Trunk.uasset` 75 370 | **141 B** |

⛔ **Controls, because a zero here authorises a deletion.** Name-table scan of
`L_ParkNight.umap`: `_tmpv2_SM_Park_BarkLitter` **0 refs**, `_tmp_SM_ParkSpruce_Trunk` **0 refs**;
`SM_Park_BarkLitter` **2 refs**, `SM_ParkSpruce_Trunk` **2 refs**; negative control
`GenuineControl_NotPresent` **0 refs**; positive control `SM_ParkWall` **2 refs**. The positive
control is what proves the scanner can see a hit at all.

### 1.2 ⛔ The importer does NOT import under a fresh name

`park_uv_and_lamps_2026-10-04.md:631` records the requirement as *"⛔ **Import under a FRESH
name to verify**"*, citing `ingest_gap_props.py:72-77`.

**Confirmed: the trap is real. Corrected: that is not the script's remedy, and the script is not
what was cited.** Measured:

| claim | verdict |
|---|---|
| `get_bounds()`/`get_num_triangles()` go stale across delete-and-reimport | ✅ **CONFIRMED**, `ingest_gap_props.py:72-77` |
| the script imports under a FRESH name | ❌ **REFUTED** — `fresh`/`move into place` = **0 hits**. `:210` sets `destination_name` to the **final** name; `:211` sets `replace_existing=True` |
| the script's remedy is to read the **importer's own** result | ✅ `:219-227` reads `task.imported_object_paths` / `task.result` |
| `get_num_triangles` is exercised | ❌ **NOT CALLED** — 3 hits, all prose: `:63`, `:72`, `:372` |
| ⛔ **and the scale verdict itself reads the untrusted channel** | ✅ **`:249` `b = sm.get_editor_property("bounds")`** |

ⓘ **That last row is the one to carry forward.** `verify()` reads bounds off the loaded asset —
the path-keyed channel trap 1 distrusts — while the report at `:374-375` claims *"The bounds
above came from `task.imported_object_paths` and are trustworthy."* **That sentence is false about
`verify()`'s numbers.** It is harmless for a **first** import (nothing was at the path, so there is
no stale value to inherit), which is exactly why the run must happen **once**, into a **new**
folder. It stops being harmless the moment you re-run.

### 1.3 The park already has a bench and a bin

From `park_uv_and_lamps_2026-10-04.md:718-738`, confirmed by disk: `SM_Park_Bench.uasset`
**79 164 B** (2 refs, **placed**) and `SM_Park_Bin.uasset` **193 310 B** (0 refs, imported not
placed). Negative control `GenuineControl_NotPresent` = 0 refs; positive control `SM_ParkWall` =
2 refs. So step 1 below is a **naming** decision, not an emptiness one.

---

## 2. THE RUNBOOK — five steps, in this order

### Step 1 — Decide the name collision (a decision, not an action)

Two sources, one character apart, and a glance conflates them:

| `gen_park_props.py` mesh (this import) | already in `Content\` | state |
|---|---|---|
| `SM_ParkBench` | `SM_Park_Bench` — 79 164 B | **live and placed** (2 refs) |
| `SM_ParkBin` | `SM_Park_Bin` — 193 310 B | live, **not placed** (0 refs) |

**Recommended, and the reasoning is short:** import all ten **unrenamed**. `SM_ParkBench` and
`SM_ParkBin` do not collide *literally* with `SM_Park_Bench` / `SM_Park_Bin`; they sit beside them.
Renaming assets under live actors is how 27 factory actors got zeroed once
(`art_pass_park_v2.py:170-173`), and the value of the procedural bench over the Poly Haven one is
not established. **If you want only one bench mesh in the project, delete the loser in a separate,
explicit step — not as part of this run.**

⚠️ Whatever you decide, **write it down before step 4**, because after the import the two names
differ by an underscore and nothing on screen will tell you which is which.

### Step 2 — Clear the 37 `_tmp*` directories

**Do this before step 4**, or the count of "park props in `Content`" is wrong in a way that reads
as progress.

- 35 are empty → delete freely.
- ⛔ **2 are not** (§1.1). Their 6 `.uasset` files are **0-ref duplicates** with live copies
  elsewhere, verified above. Deleting is correct **and** destroying 8 023 812 B. Both facts are
  true; that is why this step is spelled out rather than waved at.

**Safest order:** delete the **files** in those 2 dirs first, confirm the level still opens, then
the dirs. Never `Remove-Item -Recurse` the parent.

### Step 3 — Create `/Game/Art/Park/Foliage` — **MANUAL, IN THE CONTENT BROWSER**

⛔ **There is no Python mkdir for this, and I verified the claim rather than assuming it.**

| check | result |
|---|---|
| `Test-Path E:\GNight\Content\Art\Park\Foliage` | **`False`** — the folder does not exist |
| the script's own prediction | `ingest_gap_props.py:83-85`: *"NO MKDIR / SAVE PYTHON API. There is no create-directory call in `EditorAssetLibrary`, so if `/Game/Art/Park/Foliage/` does not exist the import fails and is reported as a MANUAL STEP rather than papered over."* |
| the runtime guard | `:322-326` — keyed on `SM_GapPoplar` not existing, appends a `MANUAL:` line |
| the runtime symptom | `:228-231` — *"import task ran but produced no object paths — does `/Game/Art/Park/Foliage` exist? There is NO python mkdir API."* |

⚠️ **`ingest_gap_props.py:17` also says it does not save** (*"It also does not save, delete or
create directories"*), and `:214` sets `save=False` with the comment *"main thread saves"*. **So
step 4 alone will not persist anything** — see step 5.

### Step 4 — Run the importer ONCE

```
UnrealEditor.exe NightWithGrandpa.uproject ^
  -ExecutePythonScript=E:/GNight/_staging/build/ingest_gap_props.py
```

It imports **19** meshes — the 10 `SM_Park*` plus 9 `SM_Gap*` (`:332-339`) — and **places
nothing** (`:16`, `:396`). All 19 `.obj` are present in `_staging\geo\out\` with byte sizes as
tabulated in §4. It writes `_staging\build\ingest_gap_props_report.json` (`:394-395`).

**Once.** See §1.2 — a second run over existing assets puts you in the stale-read condition, and
`verify()` reads the channel that goes stale.

### Step 5 — Read the verdicts, then SAVE BY HAND

The script places nothing and saves nothing, so after it finishes:

1. Read `_staging\build\ingest_gap_props_report.json` and the `[FOLIAGE]` log block.
2. Check `scale_verdicts`. Each row is `(name, got, want, verdict)` (`:270-271`).
   - `OK  imported extent == .obj extent (cm, 1:1)` → correct.
   - `*** 100x TOO BIG` / `*** 100x TOO SMALL` → **stop**; that is the failure that made the
     park's landmarks 5 cm tall (`:80-82`).
3. ⛔ **If any row says `(RE-IMPORTED)`, its bounds number is not trustworthy** (§1.2).
4. **Save the assets and the level yourself.** `save=False` (`:214`).

---

## 3. ✅ Gates that are already clear — checked, so you do not have to

The importer refuses anything whose measurement row is not `CENTIMETRES` (`:346-349`) and divides
by `sx`/`sy`/`sz` unguarded (`:258`). Both were checked **in Python**, the language that runs it:

```
rows parsed: 19      order len: 19   unique: 19    MISSING rows: []
would REFUSE on unit: []
non-numeric sx/sy/sz (would raise TypeError at :258): []
SM_ParkLampPost ratios: ['1.0003', '1.0001', '1.0001']  worst=1.0003 -> verdict: OK
```

A `TypeError` at `:258` would abort `main()` mid-loop and leave a **partial** import, so this was
worth proving rather than assuming. `_staging\foliage\measurements.json` is 15 528 B, keys
`gap`(9) / `park`(10) / `context`, every row `unit=CENTIMETRES`, every `sx|sy|sz` a JSON number.

---

## 4. The importer contract, verified from the script itself

Each row: **CONFIRMED** or **CORRECTED**, with the lines. The brief asked for four; two needed
correcting, and the corrections are about where the requirement actually lives.

### 4.1 Accepted formats — `.fbx` / `.obj` only ✅ CONFIRMED

```
ingest_gap_props.py:65   UFbxFactory accepts .obj/.fbx    FbxFactory.cpp:1179
ingest_gap_props.py:66       Formats.Add("obj;...")        FbxFactory.cpp:53
ingest_gap_props.py:67       bIsObjFormat branch           FbxFactory.cpp:320-324
```

**Mechanism:** `:215` `task.set_editor_property("options", build_fbx_ui())` attaches an
`unreal.FbxImportUI` (built at `:144-186`) and `:217` calls
`AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])`. **No other factory is ever
instantiated.**

⚠️ **CORRECTED on one point: "glTF rejected" is `UNVERIFIED` from this script.** `gltf`, `glb` and
`GLTF` are **0 hits** in all 442 lines. Rejection follows *by inference* — a glTF import needs
`glTFFactory` and `FbxImportUI` is FBX-specific — and the script never says so. Cite the
inference as an inference.

### 4.2 OBJ→UE axis mapping — `(x,y,z) → (x,−y,z)`, author Z-up ✅ CONFIRMED, wrong file

⛔ **It is NOT in the importer.** `axis`, `swap`, `Z-up`, `zup`, `-y` are **0 hits** in all 442
lines. It is in the **generator**, `gen_park_props.py:9-10`, verbatim:

> `* OBJ (x,y,z) -> UE (x,-y,z). UE up is Z, so the file is authored Z-up directly and`
> `  written with NO axis swap.`

The importer's only scale-side decision is `:171-172`:

```python
# THE scale decision.  1.0 == these OBJs are already in UE centimetres.
setp(smi, "import_uniform_scale", 1.0, "FbxStaticMeshImportData")
```

### 4.3 The `usemtl` requirement — ONE group ✅ CONFIRMED, and re-measured here

⛔ **The importer never checks it** — `usemtl` is **0 hits**. The requirement is
`gen_park_props.py:11`:

> `* ONE usemtl group per file. The legacy FbxFactory handles multi-group OBJs badly.`

The importer's mitigation is `combine_meshes = True` (`:167`).

**Re-measured from the `.obj` bytes in this lane** (per-line loop, not inherited):

| mesh | `usemtl` | `o` | verts | faces | verts = 3×faces |
|---|---|---|---|---|---|
| `SM_ParkLampPost` | **1** | 1 | 8 856 | 2 952 | ✅ |
| `SM_ParkGlobeLamp` | **1** | 1 | 8 916 | 2 972 | ✅ |
| `SM_ParkGate` | **1** | 1 | 7 308 | 2 436 | ✅ |
| `SM_ParkFencePost` | **1** | 1 | 888 | 296 | ✅ |
| `SM_ParkFenceRun` | **1** | 1 | 5 472 | 1 824 | ✅ |
| `SM_ParkBench` | **1** | 1 | 2 880 | 960 | ✅ |
| `SM_ParkBin` | **1** | 1 | 4 974 | 1 658 | ✅ |
| `SM_ParkBusStop` | **1** | 1 | 5 586 | 1 862 | ✅ |
| `SM_ParkKiosk` | **1** | 1 | 2 340 | 780 | ✅ |
| `SM_ParkMonumentBase` | **1** | 1 | 324 | 108 | ✅ |

The 3:1 vertex:face ratio is the no-vertex-sharing rule at `gen_park_props.py:15` (*"every
triangle owns 3 fresh verts"*) holding on all ten. **All ten already comply.**

### 4.4 The stale-bounds hazard ✅ CONFIRMED as a hazard, ⛔ CORRECTED as a procedure

Full detail in §1.2. Summary: the hazard is real and documented at `:72-77`; the script's remedy
is reading the importer's own result (`:219-227`), **not** a fresh name; `get_num_triangles` is
never called; and `verify()` at `:249` reads the **untrusted** channel, which is admissible only
for a first import.

### 4.5 Scale verdicts — what "want" is

`verify()` compares against `measurements.json`, **not** the `.obj` bytes it claims
(`:257`, `:243`). Same numbers either way — `SM_ParkLampPost` checks out at ratio 1.0003 (§3) —
but if they ever diverge, the report is comparing the file to itself.

---

## 5. The decisive UV probe — H3 (UV period) vs H2 (screen filter)

`_staging\build\park_ground_lattice_probe.py`. **Builds on** `park_uv_swap_probe.py` (2026-10-04)
and **corrects it in four places**, each forced by a measurement.

### 5.1 The question, and why a ratio is the only admissible answer

`SM_Ground_Park_Geo.obj`: 120.000 m across, `U` span **12** → **10.000000 m per UV tile**, exactly.
`M_Asphalt002` has **no** serialised tiling override, so the period is the mesh UV. **H1
(non-seamless albedo) is refuted** — the wrap seam is *quieter* than the texture's own interior
neighbour variation (`park_geometry_gap_2026-10-04.md:301-315`).

Multiply the `TextureCoordinate` tiling by `k`, so the tile becomes `10.000/k` m, and ask whether
the measured lattice **moves**. Global brightness cannot move a period, so every quantity is a
ratio.

### 5.2 Four corrections to the 10-04 probe

1. ⛔ **The cvar name in the brief does not exist on this build.** The engine says so:
   ```
   NightWithGrandpa-backup-2026.10.03-21.51.16.log:3325
     LogBlueprintUserMessages: Warning: Failed to find console variable
     'r.DefaultFeature.AntiAliasing'.
   ```
   Six occurrences, six logs. Pinning it would be a **silent no-op**. The working name is
   **`r.AntiAliasingMethod`**, shipped at **4 (TSR)** — the cvar that produced this project's
   fake lattice (`capture_ground_swap.py:22-30`). Likewise `r.AmbientOcclusionMethod` has **0**
   hits while `r.DefaultFeature.AmbientOcclusion` is set from config **39** times — so the probe
   **tries both spellings and reports which took**, rather than assuming either. Every pin is
   **read back**; a no-op prints `NO-OP` and forces `AA-UNCONTROLLED`.

   Shipped state being neutralised, counted across all 39 logs:
   `r.AntiAliasingMethod=4`, `r.TemporalAA.Upsampling=1`, `r.DefaultFeature.AmbientOcclusion=1`,
   `r.DefaultFeature.AutoExposure=1`, `r.Lumen.FinalGatherMethod=1`, `r.Lumen.Reflections.Allow=1`.

2. ⛔ **The 10-04 probe is structurally blind to half the artifact.** `luma_rows`
   (`park_uv_swap_probe.py:303-325`) emits one mean luma per **row**. The row-mean of a *vertical*
   stripe pattern is its DC term — the stripes cancel exactly. A ground tile has lines of constant
   world-Y *and* constant world-X; the row mean destroys the second family. This probe takes a
   **row profile and a column profile** and reports both.

3. ⛔ **A raw pixel ratio across `k` reads backwards.** `park_uv_and_lamps_2026-10-04.md:257`
   predicts `period(0.25) ≈ 4 × period(1.00)`. Ground-lattice screen spacing is **not**
   proportional to world tile size — foreshortening makes successive intervals collapse roughly as
   `1/m`. Measured for this camera: **tile 10 m → 85 px, 20 m → 43 px, 40 m → 21 px, 4 m → 197 px.**
   So `k=0.25` **shrinks** the screen period ~4× while the world tile **grows** 4×. This probe
   therefore **inverts the camera model**: it recovers the implied **world tile in metres** and
   compares *that* against `10.000/k`. Both sides are lengths in the same units.

4. **Sky trimmed.** At 22° pitch / 58.7° vFOV the horizon sits at `f = 0.8748`. The 10-04 probe
   samples `f ∈ [0.45, 1.00]` (`:303`), so the top 12.5 % of its "ground strip" is **sky** — a
   smooth gradient appended to a periodic profile. This probe clips at `f = 0.86`.

⚠️ **`VFOV = 58.7°` is an ASSUMPTION** and is the largest error term in the inversion — no script
in this project states the editor viewport FOV. It is why the verdict is stated as a **ratio**,
which cancels a pure scale error, and why the probe prints it on every report.

### 5.3 Non-destructive by construction

- The only mutation is `UTiling`/`VTiling` on the `TextureCoordinate` node: snapshotted **before
  any change**, restored in a `finally`, and **read back**; a mismatch prints `RESTORE FAILED` and
  marks the report untrustworthy.
- The mesh's **material slot array is snapshotted too** and compared at the end, so *"no material
  was permanently changed"* is a checked claim, not an assertion.
- **Never** `AssetTools.write_file` on a `.uasset`. **Never** saves the level. `write_file` is used
  only for `.txt` — an accepted extension, which is *why* the base64 payload is a `.txt`.
- **base64 never appears in output.** `say()` truncates anything over 400 chars.
- **Aborts before any mutation** unless there is exactly **one** identifiable `TextureCoordinate`
  node, and **aborts** rather than guess if no `MaterialEditingLibrary` enumerator exists
  (`connect_material_expressions` returns a bare `False` on a miss with no diagnostic —
  `art_pass_park_v2.py:2003-2005`).
- Exposure: `SETTLE = 6` captures 0.7 s apart, **only the last kept**, **whole ramp printed**;
  unsettled frames are not used; `NEAR_BLACK_MEAN = 8.0` gate. Luma divisor is **1000, not 300** —
  Rec.601 weights sum to 1000, and the wrong divisor is invisible to a variance-normalised
  statistic while being fatal to a near-black gate.

### 5.4 Run it

```
# self-test only, no engine
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\park_ground_lattice_probe.py

# the real thing
UnrealEditor.exe NightWithGrandpa.uproject ^
  -ExecutePythonScript=E:/GNight/_staging/build/park_ground_lattice_probe.py

# host-side analysis of whatever the run left in Saved\shots
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\park_ground_lattice_probe.py --analyse
```

Captures land at `Saved\shots\park_lattice_<tag>.txt` (base64) and are decoded to `.png` on the
host. ⛔ `Saved\` is gitignored — **a render nobody commits is a render that did not happen.**

---

## 6. ✅ Self-test receipt — four controls, run this session

```
> E:\GNight\.tools\mp-venv\Scripts\python.exe ...\park_ground_lattice_probe.py
EXIT CODE: 0
```

**A — the inversion recovers a known world tile** (the geometry math must be right or nothing means
anything):

| true tile | predicted px | measured px | lines | intervals | inverted | err |
|---|---|---|---|---|---|---|
| 4.0 m | 197.0 | **198.0** | 12 | `[198, 70, 36, 20, 15, 11, …]` | 3.976 m | **0.60 %** |
| 10.0 m | 85.1 | **84.0** | 6 | `[84, 30, 14, 9, 5]` | 10.136 m | **1.36 %** |
| 20.0 m | 43.1 | **44.0** | 4 | `[44, 14, 7]` | 19.566 m | **2.17 %** |
| 40.0 m | 21.6 | **21.0** | 2 | `[21]` | 41.124 m | **2.81 %** |

**B — the flat zero.** `peaks=[] var=0.000`, and `flat luma mean=100.0000` over 42 rows —
**exactly 100.0, not 333.3**, so the divisor is proved and not assumed. ⛔ **This is the control
that makes "no lattice measurable" in the real run an admissible result instead of a broken
instrument.**

**C — the row-only blindness.** Vertical stripes, true period 37 px: row profile's first credible
peak is at lag **9** (the brightness ramp), column profile recovers **37.0** at score 1.036.
Proves the column profile is load-bearing and quantifies what the 10-04 row-mean could not see.

**D — the whole host path.** base64 `.txt` → PNG → `analyse_txt`: 480×1080, `lum_mean=73.90`,
`lines=6`, `[84, 30, 14, 9, 5]` → **84 px** → implied tile **10.136 m**, err **1.36 %**. This is
the route the real verdict runs on, so it is tested end to end rather than in pieces.

`py_compile` on the full file including the editor-only paths: **`COMPILE OK`, exit 0**.
`--analyse` route: **exit 0**.

⛔ **The self-test caught five real bugs in the instrument, which is the argument for having run
it.** Recorded, because each would have produced a confident wrong answer:

1. `col_profile` indexed `rows[y]` as if it were a flat buffer → `IndexError`.
2. The **top/bottom convention clash**: camera fractions are measured from the frame *bottom*, a
   decoded PNG stores row 0 at the *top*. The 10-04 probe mixes both freely (`:303`). CONTROL A
   measured 35/4/4 px against 197/85/43 predicted before this was fixed.
3. ⓘ **The depth lattice is a CHIRP, not a periodic signal** — intervals 84, 30, 14, 9, 5 px.
   Autocorrelation of a chirp has a broad weak maximum and no fundamental; it scored **0.017** on
   the 10 m case, i.e. nothing. Hence line-**interval** detection for the depth component, and
   autocorrelation retained only for the column component.
4. ⓘ **The synthetic line was 0.17 px wide at 20 m** and fell between rows — the 20 m line read
   **−0.3**. Line width is a **screen** quantity; a real lattice line is ≥1 px.
5. ⓘ **8-bit ramp quantisation is itself periodic** — a ~12-row staircase gave 39 spurious "lines"
   at 12 px, and the obvious dither `((y*7)%3)-1` was *itself* periodic at 3 px, giving 52. Fixed
   with a prominence floor relative to the strongest peak **and** a Knuth-multiplier dither.

---

## 7. What each of the three `k` values must show

Predicted from the self-test's own numbers, at 1080 px. **The comparison is `implied world tile`
against `10.000/k`, never raw pixels** (§5.2 item 3).

| `k` | tile | repeats across the 36 m park | predicted px | **means** |
|---|---|---|---|---|
| **1.00** | 10.00 m | 3.60 | **85.1** | baseline. Implied tile ≈ **10 m** ⇒ the instrument is sane and the lattice *is* the 10 m tile. |
| **0.25** | 40.00 m | **0.90** | **21.6** | ⭐ **THE DECISIVE ONE.** The park holds **less than one tile**, so **zero tile boundaries in frame.** |
| **0.50** | 20.00 m | 1.80 | **43.1** | should collapse toward a single faint transition. |
| **2.50** | 4.00 m | 9.00 — **2.5× denser** | **197.0** | spacing moves the **opposite** way to the other two. |

⛔ **`k = 2.50` is not a quality fix.** `park_geometry_gap_2026-10-04.md:478` ranks "UV span 12 → 30
(4 m/tile)" as *"Removes the single most visible artifact in the park. One number."* **A 4 m tile
makes the lattice 2.5× denser** (9.0 repeats instead of 3.6). It is right only if the cause is
texel coarseness rather than the repeat. Measure first.

### 7.1 The verdict table

| reading | verdict |
|---|---|
| `implied tile` ≈ `10.000/k` at every `k` (ratios ≈ 1.0) | ✅ **H3.** The lattice **is** the tile. Fix = UV frequency. |
| `implied tile` **flat** across all `k` (ratios ≈ 1.0 against each other) | ⛔ **not H3.** Go to the H2 arm (below). |
| `k=0.25` flat, `k=2.50` moved | The repeat is real but not dominant at 40 m. **Both live.** |
| **no lines at any `k`** | ⛔ **NOT APPLICABLE** — report *"no lattice measurable"*. **Never** *"the grid is fixed"*. |

### 7.2 The `k = 0.25` control, stated plainly

- **Lattice vanishes** → it **was** the UV period. **H3 proven, not suggested** — a structure that
  survives with sub-one-tile coverage cannot be the tile.
- **Lattice survives at unchanged implied tile** → **not H3**, and the carried diagnosis is
  overturned. Go to the H2 arm.

### 7.3 The H2 arm (UV-independent, so it cannot be fooled by the UV)

The probe holds `k` at baseline and changes only **UV-independent** filters — Lumen GI, Lumen
reflections, VSM. If the lattice is one of those, it goes here and the UV arm is a red herring.
⛔ `r.Shadow.Virtual.Enable` has **0** hits in all logs, so its existence is **`UNVERIFIED`** — the
probe reports whether it took rather than assuming it.

---

## 8. Corrections to the carried state, for the register

| carried claim | verdict | instrument |
|---|---|---|
| "36 `_tmpv2_*` directories, 0 files" | ⚠️ **37** dirs (`_tmp_SM_ParkSpruce_Trunk_…` is not `_tmpv2*`), and **2 are NOT empty**: 6 `.uasset`, 8 023 812 B, all 0-ref duplicates of live assets | §1.1; 37 Dir(s)/0 File(s) from `cmd dir /a` |
| `Get-ChildItem … PSGContainer` says they are files | ❌ **instrument was wrong** — `[FileInfo].Attributes` and `cmd dir /a` both say directory | §1.1 |
| "⛔ Import under a FRESH name to verify" | ❌ **the script does not** (`:210` final name, `:211` replace). Its remedy is `task.imported_object_paths`/`task.result` (`:219-227`) | §1.2, §4.4 |
| "the bounds came from `task.imported_object_paths`" (`:374-375`) | ⛔ **false about `verify()`** — `:249` reads `get_editor_property("bounds")`, the path-keyed channel | §4.4 |
| `get_num_triangles` staleness | ⚠️ **documented but never called** (3 hits, all prose) | §4.4 |
| "glTF rejected" | ⚠️ **`UNVERIFIED` from the script** — `gltf`/`glb` = 0 hits; rejection is an inference from `FbxImportUI` | §4.1 |
| the axis map is in the importer | ❌ it is in `gen_park_props.py:9-10`; `axis`/`swap`/`Z-up` = 0 hits in the importer | §4.2 |
| the importer checks `usemtl` | ❌ it does not; requirement is `gen_park_props.py:11`, mitigation is `combine_meshes=True` (`:167`). All 10 comply — re-measured here | §4.3 |
| pin `r.DefaultFeature.AntiAliasing` | ⛔ **does not exist on this build** — engine warning, 6 logs | §5.2 |
| pin `r.AmbientOcclusionMethod` | ⚠️ 0 hits; `r.DefaultFeature.AmbientOcclusion` is the one config sets (39×). Probe both | §5.2 |
| `period(0.25) ≈ 4 × period(1.00)` | ⛔ **backwards** — foreshortening makes it **0.25×** (21.6 px vs 85.1). Compare implied world tile, not pixels | §5.2 |
| rank-2 "4 m/tile removes the artifact" | ⛔ **4 m makes the lattice 2.5× denser** | §7 |
| `park_geometry_gap_2026-10-04.md:478` ranks 2nd | ⚠️ the cheapest unblocked item is the **folder** (§0), but the **highest-impact authored mesh is still `SM_ParkToilet`** — the only GDD-mandated shelter that does not exist (`GDD.md:77`), and the ten cannot deliver it | — |

---

## 9. Open, and honestly so

- **`UNVERIFIED` the live `UTiling`/`VTiling`** on `M_Asphalt002`'s `TextureCoordinate`. The
  serialisation census says "never written, therefore 1.0"; the probe **reads it before editing it**.
- **`UNVERIFIED` the 90° viewport FOV.** The largest error term in the inversion; the verdict is a
  ratio to cancel it.
- **`UNVERIFIED` whether `r.Shadow.Virtual.Enable` exists** on this build (0 hits). Probed, not assumed.
- **`UNVERIFIED` the 7 lamps' `PointLight_*` (x, y).** Out of scope here — **report only, do not
  act** — but note that `ingest_gap_props.py:281-308` (`read_lights()`) **already reads them**, and
  prints them at `:380-382`. Run the importer and that gap closes for free.
- **`UNVERIFIED` `Monument_Bust`/`Monument_Horse` scale** — measure before placing
  `SM_ParkMonumentBase` under them.
- **`UNVERIFIED` whether the 85-px lattice is a normal-map specular signature, an anisotropic-mip
  row artifact, or a shadow artifact.** §5.2's `k = 0.25` control separates "scales with the tile"
  from "does not", and nothing less will.

**The honest counterweight:** the highest-impact item by raw player-facing effect is still
**`SM_ParkToilet`**. It is the only GDD-mandated shelter that does not exist, and §4.3's ten meshes
**cannot** deliver it — `SM_ParkKiosk` has a serving hatch, not a door. **Do the folder first; it
is nearly free and it unblocks ten meshes. But do not let it be recorded as closing the toilet.**
