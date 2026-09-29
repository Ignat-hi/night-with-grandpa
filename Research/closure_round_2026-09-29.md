# Closure round — 2026-09-29 (sole editor lane)

Editor lane. Owned `Saved/shots/`, the two `Content/Art/Tower/SM_Tower_*.uasset`,
`L_TowerNight.umap`, and this file. No `Source/`, no `Config/`, no script, no git.
`Config/` aggregate SHA256 identical before and after:
`0FD41D9059EC511075CC4E646B98629151E81D28C706959096F2CDF1FDCBBD4B`.

Editor relaunched 10:28:19 (no build — no source changed). `PackageRestoreData.json`
armed to `RestoreEnabled:false` first; MCP served HTTP 200 at 10:29:24.

---

## CLOSURE 1 — the checkerboard. CLOSED. Option (b).

Chose **(b) direct slot assignment**, not the ingest re-run. Reasons: the ingest is a
165 KB script that rebuilds 34 materials and rewrites ~34 meshes, of which this lane
owns two; `stage5_slots()` is nested inside `if not args.skip_materials:`
(`ingest_level_materials.py:3009-3016`) so any flag combination that skips the fix is
one typo away; and option (b) touches exactly the two assets in my ownership list.
The slot NAMES were already correct — they are the OBJ `usemtl` names the FBX importer
wrote — only `StaticMaterials[0].MaterialInterface` was missing.

In-engine confirmation before the fix (`get_material_slots`):

| asset | slot name | before | after |
|---|---|---|---|
| `SM_Tower_Ground` | `GN_Ground_Concrete002` | (unset → WorldGrid default) | `/Game/Art/AC_Concrete002/M_Concrete002_Ground` |
| `SM_Tower_ShaftShell` | `GN_Tower_Metal` | (unset → WorldGrid default) | `/Game/Art/LevelMats/M_Tower_Metal` |

Both are the assignments the generator's own table specifies
(`ingest_level_materials.py:634` and `:637`). Saved via `AssetTools.save_assets`.

### Byte scan — the proof

| file | before | after | bytes before → after |
|---|---|---|---|
| `SM_Tower_Ground.uasset` | **4** | **0** | 77 977 → 78 805 |
| `SM_Tower_ShaftShell.uasset` | **4** | **0** | 80 383 → 80 776 |

Positive control: `M_Concrete002_Ground` now appears 4× in the ground, `M_Tower_Metal`
4× in the shell. The two `_W3` scratch assets were already 0 before and after.

### The flagged caveat — CHECKED, and it is still open

`M_Concrete002_Ground` is **borrowed**, and the borrow is deliberate:
`ingest_level_materials.py:711-716` already records the identical concern verbatim —
park meshes are authored in metres at actor scale 100, `SM_Tower_Ground` is centimetres
at scale 1, `UTiling` is repeats per **metre**, so the same material shows a different
repeat on the two, and "a render is needed to say whether that reads as wrong."

`M_Concrete002_Ground` is in `Content/Art/AC_Concrete002/`, the Park set. So the
caveat is **confirmed real, not dismissed**: the Tower ground and the Park ground
cannot both be at the authored tile with one material. This is an art call and it is
**not closed by this round**. If the Tower ground reads wrong, the fix is a second
concrete material at the scale-1 tile — a new asset, not a change to the borrow.

**FINDING, OUT OF SCOPE, NEEDS AN OWNER:** the byte scan of the Home set found the
same defect class, unfixed —

```
SM_Home_Ground.uasset   77 088 B   WorldGridMaterial=4
all 19 other SM_Home_*.uasset                WorldGridMaterial=0
```

`SM_Home_Ground` is not in this lane's ownership and was not touched. It is the same
one-line fix as above. It **is** visible in the re-shot exterior capture.

---

## CLOSURE 2 — the holed shaft shell. CLOSED, except a deliberate non-delete.

Source `E:\GNight\_staging\geo\out\SM_Tower_ShaftShell.obj`, 3 212 B, written
**10:25:46** — i.e. after the 09:31:10 in-engine import, so the diagnosis holds.
Verified at source before importing: 40 `v`, 40 `vt`, 0 `vn`, **10 faces, all quads
= 20 triangles**, one `usemtl GN_Tower_Metal`, extents X 1 040.04 / Y 1 040.01 /
Z 1 442.00.

Imported under a **fresh** name, per the stale-`get_bounds` contract:

```
StaticMeshTools.import_file
  folder_path /Game/Art/Tower   asset_name SM_Tower_ShaftShell_V2
  source_file  E:/GNight/_staging/geo/out/SM_Tower_ShaftShell.obj
  import_materials=false   import_textures=false
```

`import_materials=false` is deliberate: letting the importer materialise the `usemtl`
group is what produces the WorldGrid default in the first place. Consequence: the
importer collapsed the single `usemtl` group to a slot literally named `defaultMat`
(not `GN_Tower_Metal`), and the material had to be set on that name. Slot *name* has no
rendering effect; the material assignment is what counts and it was set and read back.

### Read-back — assertions PASS

| | expected | measured |
|---|---|---|
| bounds X | 1 040 | **1 040.0** ✅ |
| bounds Y | 1 040 | **1 040.0** ✅ |
| bounds Z | 1 442 | **1 442.0** ✅ |
| triangles | 20 | **20** ✅ |
| vertices | — | 40 |

min `(-520, -520.014, -721)` · max `(520.038, 520, 721)`. Old asset was the same
bounds but **40** triangles — the extra 20 are the hole's border. Bounds being
identical is expected: the rebuild closed a hole, it did not change the extents.

### Repoint and save

Actor `L_TowerNight…:PersistentLevel.StaticMeshActor_23`, label `SM_Tower_ShaftShell`,
component `StaticMeshComponent0`. Its transform is `location (0,0,991) rot (0,0,0)
scale (1,1,1)`, and V2's bounds are **identical** to the old asset's, so the mesh
occupies exactly the same world space. **`set_actor_transform` was therefore never
called** — the identity-transform trap (27 actors zeroed) is not reachable on this
path. Only the component's `staticMesh` was written, via `set_properties` with a
JSON **string** `values` and a single key (contract 1: all-or-nothing).

`SceneTools.save_actor` **refused** — `'SM_Tower_ShaftShell' is not an external actor
asset and cannot be saved individually. Save the level instead.` The level was saved
with `AssetTools.save_assets` on the map package:

```
L_TowerNight.umap   114 532 B  10:23:05  ->  131 719 B  10:35:53
```

Save confirmed. Post-save referencers:

```
SM_Tower_ShaftShell     <- [SM_Tower_ShaftShell_W3]                  (level no longer)
SM_Tower_ShaftShell_V2  <- [L_TowerNight]                            ✅
```

**"Fix Up Redirectors" was not needed and was not run.** No asset was deleted or moved,
so UE created no redirectors. Budget not spent.

### The old asset was NOT deleted — deliberate, and here is why

`AssetTools.get_referencers` on the old asset returns **two** consumers, not one:

- `L_TowerNight` — now repointed ✅
- `SM_Tower_ShaftShell_W3` — **still pointing at the old holed mesh**

`SM_Tower_ShaftShell_W3` is itself an orphan (`get_referencers` on it returns `[]`),
1 424 B, 40 triangles, already correctly materialed. Deleting the old asset now would
leave a **dangling reference** from an asset this lane does not own. So the delete was
skipped and reported instead. To finish the cleanup, in this order:

1. repoint or delete `SM_Tower_ShaftShell_W3`, then
2. `AssetTools.delete` on `/Game/Art/Tower/SM_Tower_ShaftShell`.

Neither is safe for this lane to do unilaterally. The old asset is now unreferenced by
any level, so it is inert — it costs 80 KB and breaks nothing.

---

## CLOSURE 3 — the navmesh. **The premise is REFUTED. The tile count is 196.**

### The separating measurement, as asked

`Build > Build Paths` pressed **by hand** through the real Slate widget tree, not by
console command. The editor UI is Russian-localised; the item is **`Создать пути`**
(Сборка menu). Located by opening `Сорка`→`Сборка` (menu ref `m6`), snapshotting the
open popup, and reading the item's own label. Widget refs go stale between snapshots
and must be re-resolved immediately before each click.

First press, `L_ParkNight` loaded (59 actors):

```
LogNavigationDataBuild: Display: UNavigationSystemV1::Build started...
LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default
        class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
LogNavigationDataBuild: Verbose:    RebuildAll bIsLoadTime=false,
        NavData->NeedsRebuildOnLoad()=true, bIsInGame=false,
        NavData->SupportsRuntimeGeneration()=false, BuildBounds.IsValid=0
LogNavigationDataBuild: Display:    ANavigationData::RebuildAll load time: 0.00s
LogNavigationDataBuild: Display:    FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 0.02s
LogNavigationDataBuild: Verbose: Navigation data generation finished for
        RecastNavMesh-Default (RecastNavMesh /Game/…/L_ParkNight…:RecastNavMesh-Default)
LogNavigationDataBuild: Display: UNavigationSystemV1::Build total execution time: 0.02s
```

**`BuildBounds.IsValid=0` looks exactly like the predicted cause and is a red herring.**
Traced in the engine source: `UNavigationSystemV1::SetBuildBounds` has exactly **one**
caller in the entire engine — `WorldPartitionNavigationDataBuilder.cpp:409`. Nothing
in the ordinary bounds-volume chain ever calls it, so on a non-world-partitioned map
`BuildBounds` is *always* invalid and `DirtyTilesInBuildBounds()` at
`NavigationSystem.cpp:4485-4489` never runs. That is normal, and it is not the bug.

The real tile path is `ANavigationData::RebuildAll` (`NavigationData.cpp:637`) →
`FRecastNavMeshGenerator::RebuildAll` (`RecastNavMeshGenerator.cpp:5786`) →
`MarkNavBoundsDirty()` (`:5803`), which iterates **`InclusionBounds`** (`:6701`), not
`BuildBounds`. `InclusionBounds` is filled by `UpdateNavigationBounds()` (`:5564`).

With `LogNavigation` raised to Log the chain is visible and healthy:

```
LogNavigation: FRecastNavMeshGenerator::UpdateNavigationBounds
LogNavigation:   … TotalNavBounds: Min=(X=-6000 Y=-6000 Z=-900), Max=(X=6000 Y=6000 Z=1100).
LogNavigation: Using max of 36 workers to build navigation.
```

`TotalNavBounds` is valid and is exactly the bounds volume's box. The volume is
registered and the generator sees it.

### The tile count

With `LogNavigationDirtyArea` and `LogNavigationDataBuild` at VeryVerbose, one more
hand press:

```
LogNavigationDirtyArea: VeryVerbose: (navmesh: RecastNavMesh-Default)
        Dirty area trying to dirty 196 tiles (out of which 196 are newly added/not pending)
        | Source =  | Bounds size = X=12000.000 Y=12000.000
```

Marker counts over that build window:

| marker | count |
|---|---|
| `Dirty area trying to dirty` | 1 (reporting **196**) |
| `Building tile: (x,y)` | **196** |
| `Tile generation task #` | **196** |
| `ComputeRasterizationMasks` | **196** |
| `AppendGeometry adding … vertices` | 276 |

Tiles carry real data, not empty shells —
`Recast: >> Cache[-7,-7:0] = 0.16kB (full:8.00kB rate:0.02%)`.

**196 tiles. Not zero.** Verdict: **candidate (i) is refuted** (tile tasks are created
in bulk, 196 of them) **and candidate (ii) is refuted** (they rasterise and produce
cache data). Neither is the blocker.

### Why the scripted lane measured zero

`ProcessTileTasksAndGetUpdatedTiles build time: 0.02s` **is not the build duration.**
`RebuildAllStartTime` is set at `:5804` and the line is emitted at `:7622`; the 196
tasks are dispatched to 36 workers and complete asynchronously while the game thread
keeps ticking. That line prints **identically (0.02s / 0.03s)** whether the build
produced 0 tiles or 196 — it was measured in both. Reading it as a tile count is the
bug. The real counters are `LogNavigationDirtyArea` (dirty tiles per area) and
`LogNavigation: Building tile:` (one line per tile); both are Verbose-gated and
silent by default, which is how a successful bake reads as a failed one.

Corroborating: the "known-good" reference bake in `NightWithGrandpa_2.log` contains
only the same two `RebuildAll` lines and **no** `ProcessTileTasksAndGetUpdatedTiles`
line at all. It is a load-time rebuild, and it is not evidence that tiles were made
either.

### Requested checks

- **`ANavMeshBoundsVolume` exists in `L_ParkNight`** — yes, `NavMeshBoundsVolume_0`,
  class `NavMeshBoundsVolume`, transform `loc (0,0,100) scale (60,60,10)`, bounds
  X/Y `[-6000, 6000]`, Z `[-900, 1100]`. It **does** cover the ground, and
  `TotalNavBounds` above is its box.
- **`RecastNavMesh-Default` is the instance being generated** — confirmed three ways:
  the `RebuildAll` line names `class /Script/NavigationSystem.RecastNavMesh agent
  radius 44.0`, the completion line names `RecastNavMesh-Default` with its full
  path, and `get_actor_bounds` on it returns a fitted non-zero box
  `[-5928, 5928] × [20, 560]`.
- Agent values on that instance: `agentRadius 44`, `agentHeight 192`,
  `agentMaxSlope 44`, `tileSizeUU 1000`, `tilePoolSize 1024`, `bForceRebuildOnLoad true`,
  `navMeshResolutionParams` 3 entries at `cellSize 38/19/19`, `cellHeight 10`,
  `agentMaxStepHeight 45`. The 44/192 authored in `DefaultEngine.ini` **is** live on
  the instance. §2.4 stays closed.

### Two loose ends worth an owner

1. `L_ParkNight` also contains **`AbstractNavData-Default`** (zero bounds) alongside
   `RecastNavMesh-Default`. Not the cause of this build, but an unexpected second nav
   actor in a shipped level.
2. Log line: `LogNavigation: Warning: Recreating dtNavMesh instance
   (RecastNavMesh-Default) due mismatch in number of bytes required to store
   serialized maxTiles (serialized: 27, 5 bits) vs calculated required (243, 8 bits)`.
   The stored tile budget disagrees with the computed one. Not investigated — outside
   this lane's closures.

### Persistence

The open question "nothing was serialised" — **nav data does serialise.** Saving
`L_ParkNight` after a successful build:

```
L_ParkNight.umap   191 515 B  06:50:10  ->  191 663 B  10:49:45     (+148 B)
```

Note this lane's ownership list named only `L_TowerNight.umap`. `L_ParkNight.umap` was
saved because closure 3 required pressing Build Paths in the Park and because
persistence was the open question; flagging the write explicitly rather than leaving
it implicit.

---

## CLOSURE 4 — the gate re-shot. Two poses corrected.

### Constraint I did not cross

`_staging/build/capture_eyes_gate.py` is **not** in this lane's ownership and the brief
says do not edit any script. The two broken poses are hardcoded literals in its
`LEVELS` table at `:358` and `:371`, and the script has **no** pose-override hook
(checked for env var, argv flag, and JSON sidecar — `MODE` is a constant and
`-ExecutePythonScript=` forwards neither argv nor the environment). So the captures
were driven directly over MCP, writing into `Saved/shots/`, and **the script was not
modified**. Its transport and its refusal behaviour were left exactly as they were.

**Consequence, stated plainly:** the gate's cvar neutralisation was **not** applied.
Its console commands are not reachable from `EditorAppToolset`, and the editor command
bar was not reachable by ref. Capture conditions, recorded read-only, are:

```
r.AntiAliasingMethod      = 4   (TSR)
r.TemporalAA.Upsampling    = 1
r.NGX.DLSS.Enable          = 1
r.ScreenPercentage.Default = 100
r.DefaultFeature.AutoExposure = 1
```

So these frames are single-frame temporal reconstructions with no history, the exact
confound the script exists to remove. **They are not valid for judging a fine
checker/lattice pattern**, and no such verdict is offered below. All six annotation
keys were sent, and 6 settle frames were taken with the last kept.

### `gate_towernight_04_catwalk_void` — re-aimed from inside the shaft

Old pose `(400, 0, 2000) pitch 0` — 288 cm above the shell top (1 712) and inside its
520 cm half-width, i.e. looking *over* the shell. New pose **`(0, 0, 1350) yaw 0
pitch 45`**: 362 cm below the ceiling, so at 45° the ray rises 362 and runs 362
horizontally — inside the 520 half-width, so it lands on the ceiling and not the wall.
6 frames, last kept, 442 678 B.

Render verdict: the camera is now unambiguously **inside** the shaft, and the surfaces
are **rusty metal with continuous texture** (`M_Tower_Metal` / Rust004) — the
WorldGrid checker is **not** present on the shell. A fine regular lattice is visible
on the wall bands; per the neutralisation caveat above that is **not** called a
checkerboard. The upper band of the frame is dark and a render alone does not settle
whether that is unlit ceiling or void — which is why the ray test below decides it.

### Ray column test, aimed at the shell by its exact mesh path

Target `/Game/Art/Tower/SM_Tower_ShaftShell_V2` — full path, no substring, so it
cannot match a sibling (the previous test matched `SM_TowerShaft` and certified a
broken mesh for a session). Ceiling plane derived, not assumed:
actor `z = 991` + mesh max `z = 721` = **1 712**. Half-width 520.

`trace_world` returns a distance, or `null` for no hit, and names no actor — so it
was calibrated against the shell's own known-solid surfaces first. That calibration
mattered, and it reversed the first reading:

| ray | result | meaning |
|---|---|---|
| centre → (520,0,1000) | `500` | shell **wall** hit — collision exists |
| centre → (0,520,1000) | `499.99` | shell **wall** hit — collision exists |
| centre → down to z=0 | `204.99` | floor/deck hit at z≈795 |
| **outside, down z 1800→1400** | **`88.0`** | **hit at z = 1712 — the ceiling** |
| inside, up z 1400→1800 | `170.0` | hit at z≈1570 — a **separate deck mesh** |

Five-point exterior column, all fired from z=1800 downward, closed top predicts `88.0`:

| | (0,0) | (200,0) | (−200,0) | (0,200) | (0,−200) |
|---|---|---|---|---|---|
| hit distance | **88** | **88** | **88** | 78.99 | 80 |
| implied z | **1712** | **1712** | **1712** | 1721 | 1720 |

**The shaft ceiling is closed.** 5/5 rays from outside stop exactly on the predicted
plane; the two slightly higher hits are consistent with the generator's deliberate
per-vertex epsilon offsets.

Two negative results, kept because they were nearly mistaken for the answer:

- Rays fired from **z=1700** to 1740 (12 cm below the ceiling, 40 cm segment) returned
  `null` at 48 of 49 grid points. That reads as "the ceiling is missing" and it is
  **wrong** — it is an artifact of the very short segment against the epsilon-offset
  geometry. The 500 cm and 1400 cm segments through the same plane hit correctly.
- The first 49-ray column classified a `null` returnValue as an error, printing 48
  `ERR` and 0 `ESCAPE`. A `null` from `trace_world` means **no hit**. The classifier
  was wrong before the conclusion was, and the conclusion would have been reported as
  a hole on that basis.

**Lateral note:** shell walls collide at 500 cm, not 520 — a 20 cm inset. Not
investigated; irrelevant to the ceiling question.

### `gate_homedawn_04_exterior` — re-aimed at the house

Old pose `(780, -900, 400) yaw 0 pitch -22`. The house occupies
X `[-26, 1587]`, Y `[-667, 186]`, Z `[-7, 420]` (measured from 18 `StaticMeshActor`
bounds in `L_HomeDawn`). From `y = -900` the house is in the **+Y** direction, but
`yaw 0` faces **+X** — the camera was pointed 90° away from the house, at bare ground.
The brief's diagnosis is exact.

New pose **`(780, -1500, 300) yaw 90 pitch -8`**: south of the house, facing +Y,
slightly down. 6 frames, last kept, 485 513 B. **The house is now in frame** — walls,
entry opening and the courtyard well, front-on, filling the frame width.

That frame is heavily over-exposed, and the ground shows a **real** checker. Byte
proof: `SM_Home_Ground.uasset` = **4** occurrences of `WorldGridMaterial` (see
Closure 1). Every other Home mesh is 0, including `SM_Home_Walls`, so the pattern on
the **walls** cannot be WorldGrid and is left **unresolved** between its own texture
and the TSR lattice — not separable without the neutralisation this lane could not
apply. The **ground** checker is confirmed real and is an unfixed instance of the
Closure 1 defect, outside this lane's ownership.

---

## Net

- Closure 1 closed by byte scan, 4 → 0 on both Tower meshes. Option (b).
- Closure 1 caveat (`M_Concrete002_Ground` park/centimetre tile mismatch) **checked,
  confirmed still open**, escalated as an art call. Plus an unfixed sibling found in
  `SM_Home_Ground`.
- Closure 2 closed: V2 imported fresh, bounds 1040×1040×1442 and 20 triangles both
  asserted PASS, level repointed and **saved** (114 532 → 131 719 B), old asset
  deliberately **not** deleted to avoid dangling `SM_Tower_ShaftShell_W3`.
- Closure 3: **196 tiles, not zero.** Both stated candidates refuted. The measured
  culprit is a misread of `ProcessTileTasksAndGetUpdatedTiles build time`, which is a
  submission window, not a build duration. Named chain:
  `UpdateNavigationBounds():5564` → `InclusionBounds` → `MarkNavBoundsDirty():6701`
  → `MarkDirtyTiles()`. `BuildBounds.IsValid=0` is normal on a non-partitioned map.
- Closure 4: both poses corrected and re-shot; the shaft ceiling is **closed** by
  5/5 exterior rays on the exact plane; the ground checker is **real** and traced to
  `SM_Home_Ground`.
- `Config/` **untouched**, aggregate SHA256 unchanged.
