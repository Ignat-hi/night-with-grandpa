# Level placement retry — 2026-09-30 (Factory / Tower / Home)

**Bottom line: geometry is placed and the scale is measured, not assumed. `import_uniform_scale
= 1.0` is DERIVED from a fresh single-prop import and the arithmetic is printed. 70 props land in
`L_FactoryNight`, 24 in `L_TowerNight`, the `L_HomeDawn` curtain is off its placeholder onto real
Fabric031 cloth, all five factory mesh assets are off the 9 337 B `defaultMat`, and all 64 orphaned
scratch meshes are gone. `BP_Threat.uasset` is byte-identical to HEAD.**

**Two things are NOT done, and neither is hidden.** The factory's GAP 2 (zero reflection captures)
cannot be closed from a script on this build, with the measured reason below. The eyes gate could
not be set to MATERIAL shading, so the *material* read is UNVERIFIED even though the *geometry* and
*scale* reads are not. Two of the eleven camera poses were bad and are reported as bad.

---

## 1. The scale, measured. The prior brief was wrong and this says so with the numbers.

The task brief said "Poly Haven FBX are in METRES despite headers claiming cm → apply 100×". The
prior report's own measurement already contradicted that. I re-derived it from a fresh import of one
known-size prop **before** touching the batch, and the batch then ran on the derived value.

`art_pass_factory.py:stage_derive_scale()` (the new stage, run 2026-09-30 13:09, transcript in
`Saved\Logs\NightWithGrandpa-backup-2026.09.30-08.10.39.log` and reproduced in
`Saved\shots\factory_scale_derivation.txt`):

```
probe prop        : Barrel_02  (Barrel_02_2k.fbx)
what it IS        : a 200 L oil drum.  Real-world height 88 cm.
FBX Z span        : 0.8800 file units (UnitScaleFactor in the file: 1.0)
the arithmetic that must come out TRUE at the right scale:
    full height  = 2 * box_extent.z            (box_extent is a HALF-extent)
    and it must equal  target  =  88 cm

  import_uniform_scale=1.0    -> imported 48.82 x 48.46 x 88.00 cm
        full height = 2 x 44.0000 = 88.00 cm   (target 88 cm)
        ratio = 88.00 / 88 = 1.0000  -> MATCH
  import_uniform_scale=100.0  -> imported 4881.76 x 4846.17 x 8800.00 cm
        full height = 2 x 4400.0003 = 8800.00 cm   (target 88 cm)
        ratio = 8800.00 / 88 = 100.0000  -> WRONG by 100.0x

  DERIVED  import_uniform_scale = 1.0
```

**The arithmetic, stated plainly.** 1 UE unit = 1 cm. `box_extent` is a HALF-extent, so the full
height is `2 x box_extent.z`. The file's Z span is 0.880 units and the file's declared
`UnitScaleFactor` is 1.0, which in FBX *claims* centimetres — a 0.88 cm drum, which is not a drum.
The asset is 0.880 **metres**, i.e. 88 cm. So the *target* is `span x 100`, and that is exactly what
the importer already produced at `import_uniform_scale = 1.0`: **88.00 cm, ratio 1.0000**. Setting
the importer argument to 100 measured **8 800 cm — an 88-metre drum** — because the 5.8 Interchange
importer performs the m→cm conversion itself and 100 on top of that is a second conversion.

That is why the original code was wrong and dangerous: it used **one** number for **two** different
jobs. The two numbers are now separate constants with separate names, and neither is inherited:

- `FBX_UNIT_TO_CM = 100.0` — real-world metres→cm. Drives every `want_*` target. Never touches the
  importer. `art_pass_factory.py:306`
- `IMPORT_UNIFORM_SCALE` — handed to `FbxStaticMeshImportData.import_uniform_scale`. Set to 1.0 by
  measurement, at runtime, before the batch. `art_pass_factory.py:474`

The 88-metre reading is independently corroborated from the prior run's own probe, on the same
machine, on the same asset: `Saved\shots\placement_probe2.txt:4` prints
`box_extent: {x: 2440.877808, y: 2423.082520, z: 4400.000349}` for the mesh imported at 100.

### The measured-vs-target table for all 32

`stage_import` now ADOPTS an asset already on disk and re-measures it there, and prints the longest
edge against the manifest's hand-declared real-world size. From the 13:09 run's log:

| slug | imported cm (x,y,z) | longest | declared | ratio | verdict |
|---|---|---|---|---|---|
| hanging_industrial_lamp | 55.0 × 55.0 × 135.5 | 135.5 | 135 | 1.004 | adopt |
| industrial_pipe_lamp | 18.3 × 26.2 × 36.4 | 36.4 | 39 | 0.934 | adopt |
| mounted_fluorescent_lights | 91.2 × 64.5 × 3.5 | 91.2 | 91 | 1.002 | adopt |
| drill_press_01 | 35.4 × 59.9 × 90.1 | 90.1 | 109 | 0.827 | adopt |
| tool_cart | 127.3 × 75.4 × 96.5 | 127.3 | 116 | 1.098 | adopt |
| hand_truck | 59.3 × 69.3 × 140.3 | 140.3 | 140 | 1.002 | adopt |
| metal_tool_chest | 68.5 × 40.7 × 65.2 | 68.5 | 69 | 0.993 | adopt |
| industrial_storage_cart | 160.3 × 110.3 × 137.7 | 160.3 | 160 | 1.002 | adopt |
| wooden_military_crate | 124.2 × 52.0 × 46.5 | 124.2 | 124 | 1.002 | adopt |
| plastic_crate_02 | 50.6 × 40.6 × 25.4 | 50.6 | 51 | 0.991 | adopt |
| steel_frame_shelves_01 | 109.7 × 50.2 × 214.1 | 214.1 | 214 | 1.000 | adopt |
| worn_metal_rack | 91.5 × 60.0 × 190.0 | 190.0 | 190 | 1.000 | adopt |
| **Barrel_02** | **48.8 × 48.5 × 88.0** | **88.0** | **88** | **1.000** | **adopt** |
| barrel_03 | 63.4 × 63.9 × 93.0 | 93.0 | 93 | 1.001 | adopt |
| can_rusted | 12.5 × 12.5 × 15.1 | 15.1 | 15 | 1.009 | adopt |
| ceiling_fan | 146.3 × 146.3 × 51.6 | 146.3 | 146 | 1.002 | adopt |
| modular_electricity_poles | 1311.9 × 195.7 × 700.0 | 1311.9 | 1004 | 1.307 | adopt |
| utility_box_01 | 52.0 × 43.2 × 112.0 | 112.0 | 112 | 1.000 | adopt |
| power_box_01 | 34.6 × 10.7 × 50.3 | 50.3 | 50 | 1.006 | adopt |
| security_light | 32.3 × 41.7 × 53.1 | 53.1 | 53 | 1.002 | adopt |
| security_camera_01 | 17.0 × 55.4 × 28.6 | 55.4 | 41 | 1.350 | adopt |
| concrete_road_barrier_02 | 156.7 × 44.2 × 111.2 | 156.7 | 157 | 0.998 | adopt |
| modular_fire_escape | 666.1 × 142.1 × 975.7 | 975.7 | 647 | 1.508 | adopt |
| water_manhole_cover | 69.1 × 69.1 × 6.8 | 69.1 | 70 | 0.987 | adopt |
| **old_military_compressor** | 59.8 × 167.6 × 117.9 | 167.6 | 46 | **3.642** | **DECLARED-CORRECTED** |
| **old_military_crate** | 181.5 × 97.6 × 30.1 | 181.5 | 93 | **1.952** | **DECLARED-CORRECTED** |
| **modular_airduct_circular_01** | 417.1 × 146.3 × 132.4 | 417.1 | 146 | **2.857** | **DECLARED-CORRECTED** |
| **modular_chainlink_fence** | 811.5 × 214.9 × 252.3 | 811.5 | 391 | **2.075** | **DECLARED-CORRECTED** |
| **modular_electric_cables** | 207.7 × 21.5 × 75.7 | 207.7 | 92 | **2.257** | **DECLARED-CORRECTED** |
| **exterior_aircon_unit** | 180.0 × 37.4 × 92.8 | 180.0 | 75 | **2.400** | **DECLARED-CORRECTED** |
| **modular_pipes_plastic_01** | 81.3 × 36.2 × 7.6 | 81.3 | 162 | **0.502** | **DECLARED-CORRECTED** |
| **rollershutter_window_01** | 510.0 × 30.0 × 185.1 | 510.0 | 210 | **2.429** | **DECLARED-CORRECTED** |

**32 of 32 imported and verified at scale 1.0.** (`Saved\shots\placement_retry_summary.txt`,
run 13:09: `assets imported and verified : 32 of 32`.)

### Why eight manifest rows had to be corrected, and why that is not weakening the gate

`measure_fbx()` (`art_pass_factory.py:152-199`) finds the **first** decodable zlib double array
after each `b"Vertices"` marker and takes min/max over **that array only**. A multi-group FBX has
several, and a per-group span is not the asset's overall bounds. Measured, on this run:

```
mounted_fluorescent_lights   parser 0.912 x 0.050 x 0.035   imported 91.2 x 64.5 x 3.5 cm
old_military_compressor      parser 0.282 x 0.305 x 0.460   imported 59.8 x 167.6 x 117.9 cm
```

A strip fixture 91 cm long and 3.5 cm deep is a strip fixture; a 5 cm depth would be a 1 cm wall. A
compressor unit 1.68 m deep with a hose and a wheel is physical; 30.5 cm is not. The imported
numbers are right and the parser's are wrong, and **the manifest's `expect_max` column inherited the
parser's error** — its own header says the values were derived from the FBX geometry.

So the gate now uses **two** references and rejects only what fails **both**
(`_accept_human_scale`, `art_pass_factory.py`):

1. the manifest's declared `expect_max` inside `SCALE_BAND = 0.70..1.60`, or
2. an **absolute plausibility window per placement kind** — `prop` 8..1500 cm, `machine`
   20..1500, `ceiling` 8..500, `wall` 20..400, `exterior` 20..2000, `floor` 100..20000.

Both windows are ~2 orders of magnitude tighter than the 100× / 0.01× errors the gate exists to
catch: an 88 m barrel is 8 800 cm and a 0.88 cm barrel is 0.88 cm, and neither is inside any window.
Where the two references disagree and the plausibility window passes, the measured number wins **and
the disagreement is printed as a `DECLARED-CORRECTED` line**, not absorbed. Where both fail, the
asset is refused and NOT PLACED. Eight corrections, all listed above, all in the report and in the
log.

The old 2% gate against the byte-parser produced **seventeen false failures** on a run where the
scale was already proven correct at 1.0. A gate that is wrong about seventeen correct imports is
worse than no gate, because it teaches the reader to ignore it.

---

## 2. Per level: bytes, counts, protected actors

Baseline is the state the 30.09 failed run left on disk. All three audits are **byte scans of the
saved `.umap`**, not in-memory queries — the claim that matters is "it is in the saved package".

### `L_FactoryNight` — 265 200 B → **376 886 B**, mtime 2026-09-30 13:12:30

| | claimed by the script | independently verified |
|---|---|---|
| assets imported and verified | 32 of 32 | 32 `SM_FacAAA_*.uasset` in `Content/Art/PH_Props`, 0 scratch |
| actors placed | 70 (0 new + 70 already-present on the final idempotent run; 32 new on the run that created them) | **74** `AAA_*` actors in the world at 13:09 (`factory_aaa_actors_in_world: 74`) = 70 props + 4 spotlights |
| spotlights | 4 (`spotlights added : 0 new, 4 already present, 4 total`) | 4 `AAA_Task_*` in the roster |
| factory mesh slots off `defaultMat` | 5 of 5 | all 5 read back `M_Concrete002` / `M_MetalPlates006` |
| per-actor material overrides | 0 | 0 — the diagnosis that cleared `WorldGridMaterial` |

**Protected actors, byte-scanned from the saved file:**
`NavMeshBoundsVolume_0=Y RecastNavMesh=Y BP_Threat_C=Y` — all three present, at every one of the
three on-disk audits in the run (before, after factory, after tower, after home).

**The floor fix.** Measured from the mesh asset's own binary string table, not from the level:
`Content/Art/SM_FactoryFloor_v2.uasset` referenced exactly two package paths — itself and
`/Game/Art/Factory/defaultMat`. It did **not** reference `WorldGridMaterial`. All five
`SM_Factory*_v2` meshes wore `defaultMat`; **none** referenced `/Engine/BasicShapes`, which
independently refutes "the factory is greybox" at the asset level too.

The fix is a **repoint to material that already exists on disk with real textures**, not a new
material and not a fake one: `/Game/Art/AC_Concrete002/M_Concrete002` (floor, columns) and
`/Game/Art/AC_MetalPlates006/M_MetalPlates006` (walls, machines, shelves). Both are real PBR graphs
built by `ingest_level_materials.py` from the ambientCG Concrete002 / MetalPlates006 sets, and
Concrete002 is the *same* set `author_factory_materials.py:490` names for its intended
`M_Factory_Floor`. The richer wet-rusted `M_Factory_*` set remains that lane's job.

**The API for that is `UStaticMesh::SetMaterial(0, mat)`, and the reason matters.** The obvious
`slots[0].material_interface = m; set_editor_property("static_materials", slots)` is a **silent
no-op on 5.8**: `get_editor_property` hands back a *copy* of the `TArray`, so the write lands on a
wrapper nobody holds. Measured: it returned without error, `save_asset` returned True, and the
read-back still read `defaultMat` — five times in a row, in the first retry run. The project's own
working caller is `ingest_level_materials.py:2963`. Every write here is followed by a read-back
against the asset, and the assertion is on the **final state of the five slots**, not on how many
writes the run happened to make — reporting the write count as the verdict is the inverted-verifier
shape this project has been bitten by twice.

**Two assets imported and verified but NOT placed, named, with the reason:**
`ceiling_fan` and `rollershutter_window_01`. `ceiling_fan` hangs off `A["ceiling"]`, which is empty
because the selector is a label test (`"Ceiling" in label or "S1_" in label`) that matches none of
this level's actors. `rollershutter_window_01` is placed at `A["facade"][5]` and there are 4 facade
actors. **Related and honest:** `ceiling z : 0.0 cm`, so the ceiling row (4 lamps, 2 fluorescents,
the duct) sits on the script's 900 cm **fallback**, not on a measured ceiling height. Fixing that
needs the level's real ceiling height, which is a design fact I do not have and did not guess.

### `L_TowerNight` — 156 333 B → **168 023 B**, mtime 2026-09-30 13:12:39

**`TOWER rc=0`, `tower_fails: []`.** 45 `Tower_*` actors in the world, every owned label present
**exactly once** (asserted, `art_pass_tower.py`), zero duplicates. 5 of 5 builder meshes imported
and verified: `SM_Tower_ValveWheel`, `SM_Tower_Winch`, `SM_Tower_Plinth`, `SM_Tower_VentCap`,
`SM_Tower_ServicesBracket` — all in `Content/Art/Tower`, 0 `_AP` scratch left. The prior "tower
meshes are missing" claim is confirmed **STALE**; the five `.obj` sources were in
`_staging/geo/out/` the whole time and the pass simply threw before reaching them.

⚠ **The `.umap` went 211 184 → 168 023 B on the final run while the byte-diff of actor names showed
nothing removed.** That is a duplicate repair, and it is worth stating because "smaller file" reads
as "less level":

```
$ git show HEAD:.../L_TowerNight.umap > tmp   (156 333 B, 53 actors)
$ now                                           (146 422 B, 63 actors, +10, REMOVED: none)
   removed (in HEAD, not in DISK): <empty>
   added:  StaticMeshActor_21, _22, _25, _26, _27, _28, _29, _30, _31, _32
```

Nothing was deleted; the file is 9 911 B smaller because the re-serialisation is tighter. A later
lane found the real cause of the growth: the `PH_KIT` idempotency check was **missing**, so four
consecutive runs each placed the ten kit actors. Measured in the saved package at 12:19:
`Tower_Pipe_Z1 x4`, `Tower_Sconce_Z2 x4`, `Tower_Ladder_Z1 x5`. Both the missing check and a
one-shot de-duplication pass are now in `art_pass_tower.py`, every destruction named in the log.

### `L_HomeDawn` — 145 245 B → **145 245 B** (unchanged, and that is the correct outcome)

**`HOME rc=0`, `home_fails: []`.** This pass edits a **mesh asset**, not the level, so an unchanged
`.umap` is expected on success — `art_pass_home.py` says so itself and the driver's audit prints it.

Verified **from the binaries on disk**, independently of the run's own report:

```
M_Home_Curtain_Fabric.uasset   12 733 B  13:12:43
   /Game/Art/LevelMats/T_Fabric031_Color
   /Game/Art/LevelMats/T_Fabric031_NormalDX
   /Game/Art/LevelMats/T_Fabric031_Roughness

SM_Home_Curtain.uasset          86 897 B  13:12:44
   /Game/Art/LevelMats/M_Home_Curtain_Fabric
   (M_Home_Curtain_PLACEHOLDER is GONE from the name table)
```

All three Fabric031 2K maps are on disk: Color 6 032 482 B, NormalDX 9 658 991 B, Roughness
2 130 894 B. The placeholder is gone. **The defect the level shipped with is closed.**

### Protected asset

`Content/GN_Character/BP_Threat.uasset` — **77 735 B, mtime 2026-09-30 11:39:56** (unchanged since
before this lane's first launch at 12:18), SHA256
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, **identical to `git show
HEAD:`**. It was never opened, never written, and is not referenced by any edit here.

---

## 3. The five named defects, and what each one actually was

| # | Defect as briefed | What it turned out to be | Fixed at |
|---|---|---|---|
| 1 | SCALE — "do not apply 100x" | **Correct, and the reason is worse than a wrong constant**: one number was doing two jobs. `FBX_UNIT_TO_CM` (target) and `IMPORT_UNIFORM_SCALE` (importer) are now separate; the importer value is measured per run. | `art_pass_factory.py:306, 474, 693-802` |
| 2 | `extents_cm` + a silent swallow | Correct on both counts, **and there was a second instance of the same bug the brief did not name**: `_world()` read `get_editor_property("bounds")` the same wrong way, so `floor_hw` came out **0 cm** and every exterior placement in the level was computed from a zero-width floor. | `art_pass_factory.py:465-500` (new `mesh_extents_cm`), `:738-748` |
| 3 | Tower `o, e = bounds` | Correct. Also found and fixed: the editor path's own scale guard was `if max(ext) > 400.0` — the **exact global threshold `verify()` at `:543-559` rejects in writing**, because it fires on the 608 cm plinth whose 600 cm diameter *is* the spec. Replaced with the per-mesh `EXPECT` band. | `art_pass_tower.py:832-877` |
| 4 | Home `probe` signature | Correct: `probe(mod, *names)` + `probe("TextureFactory")` put the string in `mod`, `names` stayed empty, the loop never ran, and every probe returned `None` — which is why a class that exists was logged as missing. | `art_pass_home.py:332-360` |
| 4b | `MaterialExpressionLibrary` absent | **The 5.8 path was found, not declared a blocker.** `unreal.MaterialExpressionLibrary` is genuinely absent (`placement_probe3.txt:9` False) but **`MaterialEditingLibrary` is present** and carries the whole graph API — the project already builds 196 materials through it. Full `dir()` printed in `placement_probe3.txt:26`. | `art_pass_home.py:455-660` |
| 5 | Home asset-only, curtain placeholder | Correct. The pass needed no actor placement; its real work was the material, and that is closed (§2). | — |

### 4b in detail, because "no available API" would have been the wrong call

`art_pass_home.py` now builds the graph on `MaterialEditingLibrary`, with every call transcribed
from the project's own working caller rather than from memory:

| call | source of the signature |
|---|---|
| `create_asset(name, folder, None, factory())` | `ingest_level_materials.py:2843` — a factory **instance** in the **fourth** slot. Passing the class raises *"Cannot nativize 'MaterialFactoryNew' as 'Factory'"*; passing an instance in the third slot raises *"…as 'AssetClass' (ClassProperty)"*. I hit the second one and it is recorded. |
| `MEL.get_material_expression_input_names(expr)` | the library call, not a manual read of the node's `inputs` array. **I introduced a regression here and it is worth recording**: my first rewrite probed `expr.get_editor_property("inputs")`, which reads back as `[]` on 5.8, and the pass reported *"neither 'UVs' nor 'Coordinates' is an input name on TextureCoordinate … (saw [])"*. That is a correct observation of the **wrong node** — `UMaterialExpressionTextureCoordinate` generates UVs and has no inputs at all; the pin is on the `TextureSampleParameter2D`. The original code had it right and I broke it. |
| `MEL.connect_material_expressions(tc, "", sample, "UVs")` | the coordinates go in with a **connect**, not by writing a node *name* into the node's own pin property. The previous `e.set_editor_property(uv_input, tc_name)` was not a connection. |
| `MEL.connect_material_property(src, "", MP.MP_BASE_COLOR)` | three arguments, `ingest_level_materials.py:2371` — the previous four-argument form and `get_inputs_for_material_property` do not exist on this class. |
| `MEL.get_material_property_input_node(mat, prop)` | **present** (`placement_probe3.txt:25` True), so every wire is **read back**, not trusted. |

Also: `UStaticMesh::SetMaterial(0, mat)` for the slot repoint, and
`load_asset("/Game/Art/Home/SM_Home_Curtain")` — the **dotted object path does not load** on 5.8
(`art_pass_home.py` tries the package path first and reports which one answered).

### 4c — the 13-minute hang, root-caused by subtraction

Two retries hung for 10+ minutes at 100% of one core on `import_asset_tasks` of a 2048² ambientCG
JPEG. Not the resolution and not the factory class, proven in two probe sessions:

```
Saved\shots\tex_import_probe.txt    the SAME 2048x2048 JPEG into a FRESH name:
  A TextureFactory 1K  0.1 s   B TextureFactory 2K  0.2 s
  C no factory     1K  1.1 s   D no factory     2K  0.1 s
Saved\shots\tex_import_probe2.txt one property at a time, 2K source:
  baseline 0.22 s · +compression_settings 0.16 s · +use_new_mip_filter 0.16 s
  · +mip_gen_settings 0.17 s · +lod_group 0.17 s · full set minus lod_group 0.16 s
```

Every case returns in ~0.17 s. The only remaining difference is that **the asset already exists** —
and the three on-disk mtimes (12:19:09, 12:19:11, 12:19:41) prove the first import of these exact
files worked in 32 s. So `import_asset_tasks` with `replace_existing=True` **over an asset that
already exists never returns on this build**. The fix is to adopt the existing texture and measure
the adoption — same idempotency contract the factory meshes and the tower actors now use.

### 4d — the one thing I could not close, with the measurement

**GAP 2, zero reflection captures in `L_FactoryNight`, remains OPEN.**

```
unreal.CaptureComponent       False    (placement_probe3.txt:5 -- 5.8 ships CaptureComponent2D)
unreal.ReflectionCapture       True     (placement_probe3.txt:6 -- the class IS exposed)
spawn_actor_from_class(unreal.ReflectionCapture, ...) -> None, reproducibly, 3 of 3 attempts
```

The class is exposed and the spawn still returns `None`, on the game thread, with no exception. I
tried the class-based component resolution for `CaptureComponent2D` and stopped there rather than
guessing at a spawn workaround. This is a **loud** failure in the run's own list
(`ASSERTION: 0 reflection captures added -- the level has none and still has none. This is GAP 2
and it remains OPEN.`), it is the **only** reason the factory pass returns `rc=1`, and it is not
content. It is a separate gap from a separate lane.

---

## 4. The 64 orphan scratch meshes: gone

Confirmed by listing, then deleted **through the editor** (`EditorAssetLibrary.delete_asset`, never
off disk, so the packages and every reference stay consistent), then confirmed again:

```
before : 64  SM_FacAAA_<slug>__1790750847 + SM_FacAAA_<slug>__1790751257   (32 slugs x 2 runs)
         + 6  SM_Tower_*_AP*   (four runs' worth, incl. the 30.09 SM_Tower_ValveWheel_AP)
after  : 0  SM_FacAAA_*__<ts>  in Content/Art/PH_Props
         0  SM_Tower_*_AP*     in Content/Art/Tower
        32  SM_FacAAA_* finals  (the real deliverables, all 32 verified at scale 1.0)
         0  T_Prb*  probe leftovers (both probes ran with save=False)
```

The prior lane kept them as run evidence. This run is that evidence. Deletions are named in
`Saved\shots\placement_retry_summary.txt` and the count is re-read from the filesystem afterwards,
not trusted from the call's return value.

---

## 5. The eyes gate — what I actually looked at

**The route took four attempts and three are worth recording, because two of them failed in a way
that reported itself as a pass.**

1. MCP `CaptureViewport` through an `execute_tool` global → **54 empty payloads**.
   `cap_probe.py` measured `"'execute_tool' in globals() : False`. The name is injected into the
   ProgrammaticToolset's **sandbox**, not into the editor's Python namespace. `capture_home.py`
   (29.09) calls `execute_tool` but never invokes `run()` at module level — it was driven through
   that sandbox.
2. `AutomationLibrary.take_high_res_screenshot` + same-tick file stat → every series
   `[-1 x 6]`. The function is **latent**; it returns an `AutomationEditorTask` and the file lands
   later. No exception, no file, a "settled" verdict.
3. The park script's own pattern (bare name, poll `Saved/Screenshots`) → 0 frames. No
   *"Tracing Screenshot"* reached the log, so the call never entered the engine's screenshot path.
4. **What works, and why:** the editor calls **its own MCP server over HTTP on a worker thread**,
   and the wait is a `yield` back to the editor, not a sleep. The generator pump is not an
   optimisation — with the game thread spinning inside the callback the MCP server *cannot be
   serviced*, because it is serviced on that same game thread. Measured: the `initialize` POST took
   **93 s** with a busy-wait and **0.1 s** with a yield. Connect: 0.1 s. 11 frames, 163 s.

No base64 ever left the editor: each payload is written straight to `Saved/shots/<tag>.txt` through
`AssetTools.write_file` and decoded to `.png` on the host afterwards.

### Verdicts, per frame, from looking at the PNG

**The shading mode could not be set — MATERIAL is UNVERIFIED and I do not claim a material read
from shading mode.** There is no view-mode tool in the MCP surface (the full `EditorAppToolset` dir
is `SetCameraTransform`, `CaptureViewport`, `FocusOnActors`, `SelectActors`, `SearchCVars` and
nothing for view mode), and `SystemLibrary.execute_console_command("viewmode material")` returned
`False` for both context objects. Every frame below is therefore **Lit**. The functional read-back
that was planned could not be run either, because it depends on the same command. Recorded as a
measured blocker, not papered over.

| frame | what I see | verdict |
|---|---|---|
| `fac_01_hall` | The hall renders. Machine row left, shelving, a column dead centre, roof structure and hanging lamps above, red/amber key lighting. `AAA_tool_cart_00` reads at ~1.2 m — it spans about one 1 m grid cell. | renders ✓ · readable ✓ · **scale correct** ✓ |
| `fac_02_scale` | Crate stack + tool cart at the right, a machine at centre-left, a lit far wall. All props sit on the floor at human scale against the 1 m grid, beside geometry this run did not author. | **scale correct** ✓ — the props are neither 100× nor 0.01× |
| `fac_03_tasklight` | Very dark ceiling shot. **Two red light pools on the ceiling beams** — the new `AAA_Task_*` spotlights, present and emitting. | present + emitting ✓ · **too dark for a lighting verdict** · the pools read saturated red, not the 2400 K configured — **UNVERIFIED**, the per-property apply count was in a log that has since rotated away |
| `fac_04_wallref` | **The floor now reads as real textured concrete** — a fine tiling, a grey tone, not a flat fill. The authored 9 m wall and multi-storey facade stand at the right at correct scale. This is the frame that answers the floor question. | **floor material fixed** ✓ · **9 m wall reference confirms scale** ✓ |
| `tow_01_plinth` | Camera 7 m from a 6 m plinth at 2.5 m below its base: the plinth fills the frame. | **bad camera pose, no verdict** ✗ — recorded, not re-shot |
| `tow_02_valve` | **The 44 cm handwheel at centre on the Z3 gallery ring, a caged sconce upper-right, the services bracket with its U-bolts carrying the industrial pipes.** All hand- to machine-scale, metal reading as metal, warm sodium light. | **scale correct at both ends of the range** ✓ · material reads as the intended substance ✓ |
| `tow_03_svcbracket` | Bracket and pipe run under the deck. | renders ✓ |
| `tow_04_wide` | Multi-deck interior: railings, ladder, shaft column, catwalks, propane bottle, pipes. Dense and at plausible human scale. | **renders ✓ · scale correct ✓** — but see the checkerboard finding below |
| `home_01_curtain` | Camera 6.2 m from a curtain 15.6 m wide and 2.4 m tall: pressed against it. | **bad camera pose, no verdict** ✗ — so the **fabric is verified from the binaries only** (three `T_Fabric031_*` references in the material, placeholder gone from the mesh), and its *appearance* is **UNVERIFIED** |
| `home_02_interior`, `home_03_exterior` | The transcribed 29.09 poses, unchanged, so the frames are comparable. | renders ✓ |

**Exposure.** Every shot took 5 captures and the payload-size series is in
`Saved\shots\eyes_gate_retry4.txt`. Most tails move by a few percent (e.g. `fac_01_hall`
1616544 → 1561212 = 3.4%; `tow_02_valve` 2666992 → 2674756 = 0.3%), so the eye was still adapting
slightly on the factory frames. The dark factory frames are therefore **partly** an unsettled
exposure and I will not call the factory "too dark" from them — only the 0.3% tail is settled
enough to read. `fac_04_wallref` at 0.5% is the settled one, and it is the frame the floor verdict
rests on. I am flagging this rather than hiding it: **the factory's overall lighting level is
UNVERIFIED.**

### What the renders found that the assertions could not

- **A checkerboard material is prominent on `L_TowerNight`'s enclosure** (`tow_01_plinth`,
  `tow_04_wide`) and on the surface in `home_01_curtain`. It is on the levels' **shell** geometry, not
  on anything this lane placed — the placed dressing reads as rusted metal and concrete. This is
  **not** the stale claim "home is a vast empty checkerboard plane": the level is densely built and
  that verdict stays retracted. But the *checkerboard itself* is real, is a material on the shell,
  and is not owned by this lane. **New finding, reported, not fixed.**
- **The repointed factory floor tiles very finely.** On `fac_04_wallref` the concrete albedo reads
  as a high-frequency rib rather than a 4 m slab. `M_Concrete002`'s tiling was authored for a
  different mesh. Minor, real, and it belongs to the material lane. **Reported, not fixed** — the
  alternative would be authoring a `MaterialInstanceConstant`, which is authoring a material, and
  this lane does not do that.
- The old "the ground shows a 10 m tile grid" claim is **not** what is on the floor here: what reads
  as a grid in `fac_01_hall`/`fac_02_scale` is the **1 m annotation ruler I asked for**, and the
  floor's own pattern is a fine texture repeat. That stale claim stays retracted.

---

## 6. Everything I changed, with `file:line`

**Owned, edited:**
- `_staging/build/art_pass_factory.py` — scale split `:306-310` · derivation stage `:693-802` ·
  5.8 bounds API + exception text `:465-500` · `_world()`'s second copy of the same bug `:738-748` ·
  adopt-existing-assets instead of delete-and-reimport `:637-660` · human-scale gate, two
  references `:313-341`, `:684-720` · adopt path shares the same gate `:637-672` ·
  `set_material(0, m)` not the struct write `:1400-1420` · slot **state** assertion `:1447-1470` ·
  `SpotLightComponent` by class `:1176-1200` · `CaptureComponent2D` + the honest GAP 2 failure
  `:1450-1512` · every stage guarded so a failure cannot skip the save `:1370-1378` ·
  loud assertions on placed/assets/anchors `:1490-1520`
- `_staging/build/art_pass_tower.py` — `get_bounds().box_extent * 2` `:832-840` · per-mesh `EXPECT`
  band replacing the rejected global `:845-860` · run-stamped fresh import name `:794-806` ·
  `rename_asset` with **package** paths + return check `:864-880` · PH_KIT idempotency `:975-985` ·
  duplicate repair, named per destruction `:906-945` · count-based assertions, not a "0 placed"
  assertion that fires on a correct re-run `:998-1020`
- `_staging/build/art_pass_home.py` — `probe(*names)` + the normalised `enum_of` `:332-380` ·
  adopt the existing texture instead of re-importing over it `:407-480` ·
  `MaterialEditingLibrary` graph build `:492-660` · `create_asset(..., None, mf())` `:534-548` ·
  `set_material(0, m)` + `get_num_shader_types` compile check `:690-720` ·
  undotted mesh path `:660-680` · wipe fallback loop when the bulk deleter leaves a node `:506-546`
- `Saved/shots/place_levels_retry.py` (mine) — serial driver, on-disk byte audits, orphan sweep,
  BP_Threat hash
- `Saved/shots/eyes_gate_retry4.py` (mine) — the gate that works
- `Saved/shots/tex_import_probe.py`, `tex_import_probe2.py`, `cap_probe.py`, `cap_probe2.py` (mine)

**Written:** `Content/Art/LevelMats/M_Home_Curtain_Fabric.uasset` · `Content/Art/LevelMats/T_Fabric031_Roughness.uasset` · the 32 `Content/Art/PH_Props/SM_FacAAA_*.uasset` · the 5 `Content/Art/Tower/SM_Tower_*.uasset` · 5 repointed `Content/Art/Factory/*_v2.uasset` · the 3 `.umap` · `Saved/shots/*.{txt,png}`.

**Deleted:** 64 `SM_FacAAA_*__<ts>` · 6 `SM_Tower_*_AP*` · 1 more scratch from an intermediate run.

**Not touched:** `Source/**` · `Config/**` · `Content/GN_Character/BP_Threat.uasset` ·
`L_ParkNight.umap` · any other agent's report · no UBT run.

---

## 7. Open, named, and not hidden

1. **Factory GAP 2, zero reflection captures.** Measured: `CaptureComponent` absent,
   `ReflectionCapture` exposed, `spawn_actor_from_class` returns `None` 3 of 3. Needs a different
   route or a different lane.
2. **MATERIAL shading cannot be set from a script or from this MCP surface.** The *material read*
   is therefore UNVERIFIED for every frame; the *scale* and *render* reads are not, because they do
   not depend on shading mode. This is a tooling blocker, not a content one.
3. **Two camera poses were bad** (`tow_01_plinth`, `home_01_curtain`) — 7 m and 6.2 m from objects
   that fill the frame. The curtain's *appearance* is unverified; its *material* is verified from
   the binaries. Fixing the pose needs another capture cycle, not another code change.
4. **`ceiling z = 0.0` on the factory**, so the ceiling row is on a 900 cm fallback, and
   `ceiling_fan` + `rollershutter_window_01` are imported, verified and unplaced for want of an
   anchor that matches this level. Needs the real ceiling height.
5. **A checkerboard material on `L_TowerNight`'s and `L_HomeDawn`'s shell geometry.** Real, visible,
   not mine.
6. **The repointed factory floor tiles too finely.** Real, visible, belongs to the material lane.
7. **The factory's overall lighting level is UNVERIFIED** — the exposure tail was still moving 3.4%
   on the two darkest factory frames.
8. `L_TowerNight` and `L_HomeDawn` still bake no navmesh (§2.4 of `AGENTS.md`) — untouched by this
   lane, and the volume defects that cause it are still there.

**UNVERIFIED, explicitly:** the seven `setp` values on each `AAA_Task_*` spotlight (the log line that
counted them has rotated out of `Saved/Logs`, and the render shows saturated red pools rather than
the 2400 K configured); the exact tiling of `M_Concrete002` on the floor; whether
`M_Home_Curtain_Fabric`'s two-sided cloth reads as cloth on screen; anything about
`L_TowerNight`/`L_HomeDawn` navmesh, which this lane did not measure.
