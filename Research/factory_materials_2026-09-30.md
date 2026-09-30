# Factory materials — L_FactoryNight, 2026-09-30

**Lane:** factory-material authoring. **Owner files:** this report and
`_staging/build/author_factory_materials.py`. **Nothing else was written, and no asset was
created in `Content/`.**

> **THE SCRIPT IS UNEXECUTED against the engine.** It was never run inside Unreal, never run
> through `UnrealEditor-Cmd`, and no UBT build was invoked — another lane owns the engine. The
> only thing that was executed is stage 0 (the standalone dry path) plus `py_compile`. Every claim
> about the *runtime* behaviour of the graph builders is therefore `UNVERIFIED` and is marked so.

---

## 1. The finding, restated correctly

The audit's conclusion is right and its two supporting details are not. Both corrections matter
because they change what the fix has to touch.

**Right:** `L_FactoryNight` is not a greybox, and it has no material family of its own. 82
distinct `SM_*` tokens resolve to **15** real mesh assets, and the authored five sit on a
placeholder.

**Wrong #1 — the material count.** The audit says the level "uses only 3 materials, all borrowed
ambientCG". Measured: it references **11 distinct materials**, and **5 of them are the authored
LevelMats set**. Per-mesh byte scan of all 15 `.uasset`s:

| mesh asset | bytes | materials its own asset references |
|---|---:|---|
| `SM_FactoryFloor_v2` | 78 620 | `Factory/defaultMat` |
| `SM_FactoryWall_v2` | 24 006 | `Factory/defaultMat` |
| `SM_FactoryMachine_v2` | 24 777 | `Factory/defaultMat` |
| `SM_FactoryColumn_v2` | 19 664 | `Factory/defaultMat` |
| `SM_FactoryShelf_v2` | 25 243 | `Factory/defaultMat` |
| `SM_industrial_caged_sconce` | 867 236 | `AC_MetalPlates006/M_MetalPlates006` |
| `SM_modular_airduct_rectangular_01` | 1 183 325 | `AC_MetalPlates006/M_MetalPlates006` |
| `SM_modular_factory_facade` | 3 441 415 | `M_MetalPlates006`, **`M_Tower_Concrete`**, **`M_Tower_Glass_Grime`**, **`M_Home_Metal`**, **`M_Home_Well`** |
| `SM_overhead_crane` | 3 642 269 | `AC_MetalPlates006/M_MetalPlates006` |
| `SM_rollershutter_door` | 45 478 | `M_MetalPlates006`, **`M_Home_Metal_Painted`** |
| `SM_wooden_ladder` | 286 953 | **`M_Home_Wood`** |
| `SM_Barrel_01` | 107 536 | **`M_Home_Metal`** |
| `SM_concrete_road_barrier` | 3 104 847 | `AC_Concrete002/M_Concrete002_Ground` |
| `SM_industrial_wall_lamp` | 191 938 | `M_MetalPlates006`, **`M_Tower_Glass_Grime`** |
| `SM_large_iron_gate` | 1 202 401 | **`M_Home_Metal`** |

So the 39-slot pass *did* reach this level, but only through the ten Poly Haven meshes it dragged
in. The **five authored factory meshes got nothing** — and those five are the entire shell of the
room. The real defect is narrower and sharper than "no material family": **one 9 337 B
placeholder is holding the whole hall.**

**Wrong #2 — the floor's material.** The audit says the floor is a "WorldGrid-material floor".
It is not. `SM_FactoryFloor_v2.uasset` references `/Game/Art/Factory/defaultMat` and **no
`/Engine/` path at all**, and `defaultMat.uasset` is 9 337 B containing **one**
`MaterialExpressionVectorParameter`, **zero** `TextureSample` nodes and **zero** `/Engine/`
dependencies — a flat single-parameter grey, a real placeholder, not the engine default. The
floor mesh exists, is imported, and is untextured-by-placeholder. See §4 for why the render still
looks like a grid, which is a real and separate finding.

**The floor's actual before-state, measured:**

| | |
|---|---|
| geometry | `SM_FactoryFloor.obj` — 13 824 verts, 4 608 faces, **12 000 × 5 × 12 000 cm** |
| that is | a **120 m × 120 m** slab, 5 cm thick, single flat plane, no interior subdivision |
| why it is priority 1 | it is the hall's entire centre, and it has no material at all |

Every other authored mesh is small next to it: wall 12 000 × 76.83 × 900 cm, column
136 × 136 × 800, machine 400 × 209 × 354, shelf 800 × 200 × 600. The floor is 30× the wall's area
in plan and there is nothing else in the middle of the room to break it up.

**The wall's current state, established as asked.** `SM_FactoryWall_v2` is on `defaultMat`. The
amber coursed wall in `f20_along_s_wall.png` is a **different actor** — `SM_modular_factory_facade`
— wearing **`M_Tower_Concrete`**, a material named after a different level. Verified with my own
eyes on the capture (`read` on `Saved\shots\factory_png\f20_along_s_wall.png`, then a 3× crop of
the wall and a 5× crop of the floor): the wall shows a regular rectangular coursing under saturated
amber light; the floor shows a flat grey with a fine two-level grid.

**Recommendation on the wall: keep the facade, author the shell separately.** Renaming or
replacing the facade's material would touch a Poly Haven mesh the tower/home lanes also read
(`M_Tower_Concrete` is shared), and two different wall materials in one hall is correct — a hall's
own lining is not a modular prefab panel. The facade stays; `M_Factory_Wall` is authored for the
authored wall mesh, deliberately a *different* material from the facade's.

---

## 2. The real texture inventory

Every asset below was confirmed **present on disk at its package path** with its byte size, and
every pixel size was **measured**, not copied from a table. Nothing is invented; there is no
`M_Factory_*` material and no factory-specific texture anywhere on disk, which is why all four
sets below are borrowed read-only.

### LevelMats texture sets — `/Game/Art/LevelMats/T/<set>/`

| set | maps on disk | bytes | source px | aspect |
|---|---|---|---:|---|
| `Bricks097` | Color, NormalDX, Roughness, AmbientOcclusion | 846 474 / 922 214 / 399 656 / 368 248 | **1024 × 512** | **2:1 → V halved** |
| `Rust004` | Color, Metalness, NormalDX, Roughness | 1 276 245 / 336 369 / 1 984 302 / 562 953 | **1024 × 1024** | 1:1 |
| `Plaster007` | Color, NormalDX, Roughness, AmbientOcclusion | 1 179 170 / 1 824 696 / 752 866 / 673 267 | **1024 × 1024** | 1:1 |
| `Asphalt033` | Color, NormalDX, Roughness, AmbientOcclusion | 1 241 614 / 2 224 768 / 727 634 / 944 192 | 1024 × 1024 | 1:1 |

Pixel sizes measured by reading the JPEG SOF marker out of the ambientCG zips in
`_staging/downloads/ambientcg/materials`: `Bricks097_1K-JPG.zip` (5 172 084 B),
`Rust004_1K-JPG.zip` (8 155 677 B), `Plaster007_1K-JPG.zip` (8 071 422 B),
`Asphalt033_1K-JPG.zip` (9 722 569 B). All six members of each zip share one size.

### The ambientCG set the level already borrows

| set | maps on disk | bytes | source px | aspect |
|---|---|---|---:|---|
| `Concrete002` | Color, Normal, Rough | 1 273 724 / 2 555 231 / 799 329 | **NOT MEASURED** | `UNVERIFIED` |

`Concrete002_1K-JPG.zip` is **not** in the downloads tree — that set was imported by a different
script. Rather than guess its aspect, the script measures the live `UTexture2D` at runtime via
`BlueprintGetSizeX/Y` and **fails the run** if the runtime measurement disagrees with the table.
**This is the one number in the plan that is not backed by a measurement, and it is called out
rather than papered over.**

### What does NOT exist — stated, not worked around

- **No ambientCG or Poly Haven set with a cast-concrete AO channel.** `Concrete002` has Color /
  Normal / Rough and no AmbientOcclusion, so `M_Factory_Floor` will have
  **`MP_AMBIENT_OCCLUSION` unwired**. On a 120 m flat plane AO is what makes a slab sit in a room
  rather than float on it. This is the material's largest remaining weakness and no substitution
  among the 15 sets on disk fixes it.
- **No brick/CMU specific to the factory.** `Bricks097` is generic and is used as a coursed-block
  stand-in, flagged as a substitute in the recipe.
- **No `defaultMat` replacement texture** — `defaultMat` is itself the thing being replaced.
- **No `M_Factory_*` asset of any kind exists yet.** The 39-slot pass created none (13 Home, 4
  Tower, 1 GN, 0 Factory — counted).

### Licences

All four sets are ambientCG, already in the project under the existing CC0 1.0 dedication
(docs.ambientcg.com/license). The script **downloads nothing, purchases nothing, logs into
nothing, and adds no source**. Per `AGENTS.md` §2.6 there is no licence question to answer here
because there is no new asset.

---

## 3. What the script authors

Three materials by default, plus one MPC, plus two opt-in extras. All material assets land in
`/Game/Art/LevelMats/`, following the Home/Tower family.

| # | material | set | maps | tile | UTil/VTil | wet | why this set |
|---|---|---|---|---:|---|---:|---|
| 1 | **`M_Factory_Floor`** | `Concrete002` | Color, Normal, Rough | 400 cm | 0.25 / 0.25 | 0.55 | already the level's exterior concrete; floor and road barrier read as one family. 30 repeats across 120 m, 2.56 px/cm. Metallic **0.0 const** — no metalness map exists, and a constant is the honest statement. **No AO.** |
| 2 | **`M_Factory_Wall`** | `Bricks097` | Color, NormalDX, Roughness, AO | 300 cm | 0.3333 / **0.1667** | 0.45 | the only coursed masonry set of the 15; a 9 m jointless plane reads as smooth grey. **2:1 albedo measured → V halved.** Substitute, flagged: at 300 cm it reads as concrete block, not brick. |
| 3 | **`M_Factory_Machine`** | `Rust004` | Color, Metalness, NormalDX, Roughness | 100 cm | 1.0 / 1.0 | 0.25 | 12 machines in two bays. **Not** `MetalPlates006` — that is already on 7 of the level's props, so it would merge the machines into the ventilation. Metallic **0.15 const** — paint over iron is a dielectric, the project's own rule. `PaintTint` published for per-bay instances. |
| — | **`MPC_FactoryWet`** | — | — | — | — | 0.75 | new, so the factory's water dial is independent of `MPC_TowerWet` (1 986 B, left untouched). |

**Opt-in, `--with-extras`:** `M_Factory_Column` (`Plaster007`, 200 cm) and `M_Factory_Shelf`
(`Rust004`, 80 cm, a finer tile than the machines so the two are not one material at two scales).
**Without the flag, stage 4 records those two meshes as `UNFILLED` — deliberately, as a failure,
not a skip.** A silent skip would leave the placeholder in place while printing a clean verdict,
which is the exact shape of every false all-clear in this project's history.

**Slot writes — 5 mesh assets, all currently on `defaultMat`:**
`SM_FactoryFloor_v2`, `SM_FactoryWall_v2`, `SM_FactoryMachine_v2`, `SM_FactoryColumn_v2`,
`SM_FactoryShelf_v2`. The write is on the **mesh asset**, not the actor, so every instance is
fixed by one call and the level needs no re-save. The ten Poly Haven meshes are **not written**.

**Actor reach (from the `.umap` name table; `UNVERIFIED` until the level is opened):** 25 duct ·
13 ceiling · 12 machine · 5 barrel · 4 wall · 4 pillar · 4 shelf = **67** actor labels, + 15 mesh
asset names = the 82 tokens, exactly.

### The one thing it cannot fix on its own

**`SetMaterial(0, M)` on the floor's mesh asset is necessary and NOT sufficient.** The floor's own
asset does not carry a grid, and the render does. `WorldGridMaterial` is in the `.umap` import
table, which a package only does if it references it. The only consistent reading is a
**per-actor `override_materials` on a placed `StaticMeshActor`** — and a per-actor override cannot
be read or cleared without opening the level. The script therefore ships **stage 8
(`--with-level --clear-overrides --save-level`)**, off by default, and its closing verdict
**qualifies its own success line**: without it, the floor's on-screen appearance is reported as
`UNVERIFIED` even when every mesh-asset write verified. Attributing the override to a *specific*
actor is `UNVERIFIED` from disk.

---

## 4. Verification strategy

The project's rule is that a check which cannot fail is not a check, and that a check reporting
success while the thing it checks is failing is worse than no check. So the verification is
designed to be able to fail, in five independent layers:

1. **Preflight measures, it does not assume.** Geometry read off the `.obj`s; every borrowed
   texture's existence checked on disk at its package path (a missing map is a hard failure, not a
   fetch); texture aspect measured from the zip SOF markers; UV scale cross-checked against the
   measured extents.
2. **The UV cross-check, and the false failure it caused.** `CM_PER_UV = 100` because
   `gen_factory.py:17` sets `UV_SCALE = 0.01` ("1 UV unit == 1 m"), and it is cross-checked so
   every tiling number in the plan rests on a measurement. **The first version of that check was
   wrong and produced a false FAILURE**, which is the dangerous half of the inversion — it would
   have blocked a correct run. It compared `u_span × 100` against the longest world axis and
   rejected `SM_FactoryMachine` (554 cm of UV on a 400 cm mesh). The geometry was right; the check
   was wrong. The reason is in the OBJ header — *"Z-up on write (positions and normals both swap
   components 1↔2)"* — combined with `gen_factory.py:20-30`, which projects each triangle onto
   whichever two axes its normal leaves out, so on a closed box `u` and `v` are a **union over
   faces**, not any one axis. The machine's `u` max is `3.540` = its 354 cm height and its `u` min
   is `-2.000` = its 200 cm X half-extent: two different faces. The sound invariant needs no axis
   assumption at all — a UV cannot name a distance the geometry lacks, so
   `max|uv| × CM_PER_UV` must **equal** the largest absolute world coordinate. Measured, it is
   exact on all five: **6000, 6000, 354, 800, 600 cm, ratio 1.0000**. That is the real proof.
3. **Read-back after every write.** `set_material(0, M)` is confirmed by re-reading
   `static_materials` and comparing package paths. Materials are re-read independently in
   **stage 3b**, which walks the live `UMaterial` objects rather than trusting stage 3's
   bookkeeping, and cross-checks them: a null-texture sample, a texture sampled by two nodes
   (the `<T_><T_>` doubling that shipped in 13 of the sibling's 18 materials), a duplicated
   parameter name, or a declared map with no live node all fail the run.
4. **A sentinel that shares no bookkeeping with the writer.** Stage 5 re-reads all 15 meshes and
   counts `/Engine/`, null, **and `defaultMat`** slots. `defaultMat` is a **failure**, not a
   warning — a slot on it *is* the defect this script exists to remove. The sibling's sentinel
   existed only because "a stage that only checks what it just wrote cannot catch a mesh it never
   wrote"; here the same check is pointed at the actual placeholder.
5. **A verdict that cannot report a false PASS.** Derived from `FAILS` — the one list every
   `fail()` is obliged to reach — and never from a preflight-local return. Written to
   `factory_materials_report.txt` as a greppable `AUTHOR_FACTORY_MATERIALS VERDICT:` line on
   **every** exit path including the exception path, because under `-ExecutePythonScript=` the
   exit code is Unreal's and a teardown fault would hide it. The header repeats that a caller
   **must not** read the exit code of an editor-driven run.

### A second inverted verifier, found and fixed during this lane

The first dry run printed:

```
AUTHOR_FACTORY_MATERIALS VERDICT: PASS  mode=DRY exit=0 failures=1 ... -- dry run: 0 warning(s), 0 failures
```

**A PASS and a recorded FAILURE in the same line**, from a run that had just refused to certify the
geometry. The gate read `preflight`'s own `healthy` return, which is derived from two narrow lists
(`borrowed_missing`, `unfilled`); a `fail()` from any *other* check lands in `FAILS` and in
neither. This is `author_audio_zones.py:4450-4474`'s exact bug shape — four working graphs
reporting four failures — reproduced independently in a new file, which is the argument for
structural defences over code review. Fixed by making the gate read `FAILS`.

**Both directions are now proven, not asserted:**

- positive: `VERDICT: PASS mode=DRY exit=0 failures=0`, all five UV checks `EQUAL`, exit 0;
- negative (a deliberately wrong `CM_PER_UV = 40` injected): five FAILs,
  `VERDICT: FAIL mode=DRY exit=1 failures=5`, exit 1.

---

## 5. What it cannot do without an engine run

Everything below is `UNVERIFIED` and no claim is made about it:

- **Any node creation.** All 22 `MaterialExpression*` classes are created through
  `MaterialEditingLibrary.create_material_expression` and never exercised. The script's
  `probe()`/`need()` layer turns a missing class into a report line rather than a traceback, but a
  class that exists and misbehaves is not covered.
- **The `"UVs"` pin.** Hardcoded from the sibling's measurement
  (`ingest_level_materials.py:1873-1877`), with a one-shot `probe_pins()` fallback that prints
  the real pin names on a miss. Not re-measured here.
- **`create_asset`, `set_material`, `recompile_material`, `load_map`, `save_dirty_packages`** —
  every editor call, including whether the material factory, MPC factory and
  `MaterialLibraryFactory` instantiate cleanly in 5.8.
- **Aspect of `Concrete002`** — the one unmeasured number (§2).
- **Whether `get_editor_property("color_space_mode")` reads sanely**, and therefore whether any
  borrowed grayscale map is silently gamma-crushed. The script reports this per texture and
  refuses to change it, because it may not write a borrowed texture.
- **The actor → mesh mapping** for all 67 actors, and **which actor holds the floor's
  `WorldGridMaterial` override**. Only stage 8 can resolve either.
- **The whole visual result.** No render was taken. Per the project's render gate, a feature is not
  done until both an assertion and a render exist; this has the former pending and the latter
  not started.

---

## 6. Run order and the single highest-value next action

**Highest value, and it is not a material: clear the floor's per-actor override.**

`M_Factory_Floor` will be built, wired and verified on the mesh asset, and the floor will still
look like a grey grid — because a `WorldGridMaterial` override on a placed actor outranks the
asset. Fixing the 120 m slab's *material* while its *actor override* stands is the definition of
a fix that does not fix, and it is one property on one actor.

Concretely: in the editor, select the floor `StaticMeshActor`, and in the Details panel clear
**Materials → Element 0** (or run
`--ExecutePythonScript=…/author_factory_materials.py --real --with-level --clear-overrides
--save-level`, which does it and reads the clear back). Then capture and *look*.

Everything else queues behind an engine run that another lane owns:

1. `--dry-run` standalone — **already run, PASS, 0 failures** (§4). Re-run after any table edit.
2. `--real` in the editor — authors 3 + 1, writes 5 slots, sentinel-verifies. Expect a **FAIL** if
   `--with-extras` is omitted, by design (§3).
3. `--real --with-level --clear-overrides --save-level` — the override.
4. Capture `L_FactoryNight` and judge with eyes. Watch for: the 400 cm floor tile at 2.56 px/cm
   reading as flat at 1–3 m; the 300 cm wall tile reading as block coursing rather than brick;
   the machines separating from the ducts by *tint and scale* rather than by hue alone.

**Two follow-ups, in order of value:** (a) the floor has no AO channel and no ambientCG substitute
exists on disk — it needs either a new cast-concrete SKU or an explicit decision to ship the slab
unoccluded; (b) `SM_modular_factory_facade` wears `M_Tower_Concrete`, `M_Tower_Glass_Grime`,
`M_Home_Metal` and `M_Home_Well` — four materials named after two other levels. That is a
housekeeping problem, not an art one, but it is why "which material is the factory's wall" has no
answer today.

---

## Appendix — evidence index

| claim | how it was established |
|---|---|
| level is 263 119 B, 82 `SM_*` tokens, 15 mesh assets, 67 actor labels | byte scan of `Content\GrandpaNight\Maps\L_FactoryNight.umap` string + name tables |
| the five authored meshes are on `defaultMat` and nothing else | byte scan of each `Content\Art\Factory\SM_Factory*_v2.uasset` package string table |
| `defaultMat` is a flat single-parameter placeholder | byte scan of `Content\Art\Factory\defaultMat.uasset`: 1 `MaterialExpressionVectorParameter`, 0 `TextureSample*`, 0 `/Engine/` refs, 9 337 B |
| the ten Poly Haven meshes carry 5 authored LevelMats | byte scan of each `PH_Industrial` / `PH_Props` `.uasset` package string table |
| wall reads as coursed masonry, floor as flat grid | `read` on `Saved\shots\factory_png\f20_along_s_wall.png`, plus 3× and 5× crops |
| the five meshes' geometry and the 120 m slab | vertex/face/extent scan of `_staging\geo\SM_Factory*.obj` |
| `UV_SCALE = 0.01` | `_staging\geo\gen_factory.py:17` |
| per-face planar projection and the Z-up write swap | `_staging\geo\gen_factory.py:20-30`, OBJ file header |
| `CM_PER_UV = 100` confirmed on all five | `max|uv| × 100` vs largest world coordinate, ratio **1.0000** ×5 (stage 0, both runs) |
| texture pixel sizes, incl. `Bricks097` 1024 × 512 | JPEG SOF marker read from `_staging\downloads\ambientcg\materials\*.zip` |
| 15 borrowed `.uasset`s present at their package paths | `os.path.isfile` on each `/Game/...` → disk mapping, stage 0 section B |
| `"UVs"` pin, the bare-`False` connect, sRGB/`ColorSpaceMode`, factory-instance, `delete_asset` residency, per-actor-override scope limit | `ingest_level_materials.py:1873-1877`, `:2321-2364`, `:1880-1901`, `:2482-2484`, `:2405-2478`, `:3025-3034` |
| the inverted-verifier shape | `author_audio_zones.py:4450-4474` |
| `r.Substrate.EnableLayerSupport=False` | `Config/DefaultEngine.ini:204` |
| paint-over-metal is a dielectric, constant metallic | `ingest_level_materials.py:553-562`, `:504-510` |
| the sibling's own `WRITES` claim is inaccurate | `ingest_level_materials.py:117-120` vs its `stage5_slots` writing `/Game/Art/Tower` and `/Game/Art/Home` |
| script compiles | `python -m py_compile` → exit 0 |
| stage 0 passes, and can fail | dry run → `VERDICT: PASS exit=0 failures=0`; injected bad `CM_PER_UV` → `VERDICT: FAIL exit=1 failures=5` |
| no file in `E:\GNight` was created or removed by the dry runs | directory diff of `_staging\build` before/after: `[]` |

**Byproduct:** `py_compile` wrote
`_staging/build/__pycache__/author_factory_materials.cpython-313.pyc`. That `__pycache__`
directory already existed with another lane's `.pyc` in it; nothing else was touched. The script's
own two report files were deliberately redirected outside the repo for both dry runs, so
`_staging/build/factory_materials_report.{txt,json}` do **not** exist — they are not mine to
leave, and the engine lane will create them on the first real run.
