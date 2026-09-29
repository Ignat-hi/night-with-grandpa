# Ground / shell material audit — the three meshes imported 2026-09-29

Lane: READ-ONLY planning. No editor, no UBT, no git, no `Config/`, no asset or `.umap` writes.
Scope: the material assigned to each of the three never-rendered meshes, and what a reviewer
must look for in the first capture.

**Bottom line:** the borrow is wrong and the flag it raised was correct.
`SM_Tower_Ground` → **REJECT**. `SM_Home_Ground` → **ACCEPT**. `SM_Tower_ShaftShell` → **ACCEPT with a flag**.

---

## 1. The UV convention, measured off the generated geometry (not assumed)

Both ground planes are on disk as OBJ. Measured, not inferred:

| mesh | world X span | U span | V span | 1 UV unit | repeats at `UTiling=1.0` |
|---|---|---|---|---|---|
| `SM_Tower_Ground` | 8000.05 cm | 80.00000 | 80.00000 | **100 cm** | **80** |
| `SM_Home_Ground` | 8000.05 cm | 80.00000 | 80.00000 | **100 cm** | **80** |

Sources: `_staging/geo/out/SM_Tower_Ground.obj`, `SM_Home_Ground.obj` (2167 B / 2163 B).
Producer: `gen_level_shells.py:275-287` `planar_uv()`, "Planar projection at real scale,
1 texture tile per 100 cm", `UV_TILE_CM = 100.0` at `:128`; OBJ header line `:251`
`# UV: planar, 1 texture tile = 100 cm`. Matches `gen_tower.py:143-145` and `gen_home.py:241`.

So, matching `ingest_level_materials.py:223` `CM_PER_UV = 100.0`:

```
repeats across the 8000 cm plane = 80 x UTiling
tile size in cm                 = 100 / UTiling
```

### The Park ground is on a DIFFERENT UV scale — this is the crux

| mesh | authored extent | U span | 1 UV unit | tile at `UTiling=1.0` |
|---|---|---|---|---|
| `SM_Ground_Park_Geo` | 120 units, actor scale (120,120,1) → 144 m | 12.00000 | **1000 cm** | **1000 cm** |

Measured from `_staging/geo/SM_Ground_Park_Geo.obj` (4225 v / 4225 vt, X/Y span 120, U/V span 12.0).
Actor scale per `write_foliage_plan.py:75` / `ground_checkerboard_root_cause.md:96`.

**The park mesh is 10× coarser per UV unit than the new grounds.** One `UTiling` therefore
cannot give both a 100 cm tile and a 1000 cm tile. Any material shared between them is
wrong on one of the two by exactly one decade.

---

## 2. The real tiling of `M_Concrete002_Ground`

**Recovered: `UTiling = VTiling = 1.0` (the C++ class default, never authored).**
**UNVERIFIED: whether a second scale is applied downstream in the graph (see 2.3).**

### 2.1 How it was recovered

`.uasset` name-table entries are `[int32 len][len ASCII bytes incl. null][4-byte hash]`.
A property name enters a package's name table only when it is actually serialised, and UE's
tagged-property serialiser skips properties equal to the class default. So:

* **`UTiling` / `VTiling` are ABSENT from the name table of `M_Concrete002_Ground.uasset`**
  (19,403 B). Confirmed three independent ways: a raw ASCII sweep of all 245 printable runs
  (≥4 chars); a length-prefixed entry probe; and a table parse from the `A` entry (119 names,
  ending `Texture2D`) which yields `idx['UTiling'] = ABSENT`.
* **Control passes.** Four sibling materials whose tiling *is* a recipe all carry both names:
  `M_Home_Courtyard`, `M_Tower_Metal`, `M_Tower_Concrete`, `M_Home_Floor` — all
  `UTiling` PRESENT, `VTiling` PRESENT. The probe discriminates; it is not finding nothing
  everywhere.
* Class default per the project's own engine citation —
  `ingest_assets.py:714-715`, quoting
  `Runtime/Engine/Public/Materials/MaterialExpressionTextureCoordinate.h:22`:
  `UTiling UTiling = 1.0f;`. `ingest_level_materials.py:47-49` cites the same header at `:22-26`.

There is no recipe for this material anywhere: `ingest_level_materials.py:85` lists
`/Game/Art/AC_Concrete002/M_Concrete002_Ground` as "never written" by that run, and
`ingest_assets.py` only downloads ambientCG zips. It was authored ad hoc in-editor on the
2026-09-26 park art pass, so the binary is the only source and the binary says the tiling
properties were never touched.

### 2.2 What the material actually is (also from the binary)

Imports at `0xEEB-0xF5D`: `MaterialExpressionConstant`, `MaterialExpressionMultiply`,
`MaterialExpressionTextureCoordinate`, `MaterialExpressionTextureSample`.
Export at `0x3B7C-0x3C8F`: `BLEND_Opaque`, `MDR_ColorNormalRoughness`, `MD_Surface`,
`MSM_DefaultLit`, `HasPerInstanceRandom=False`, `HasSceneColor=False`,
`HasVertexInterpolator=False`. Textures: `T_Concrete002_Color` / `_Normal` / `_Rough`.

**`MDR_ColorNormalRoughness` — there is no AO channel and no displacement.** On a flat
80 m plane that is a real loss: no cavity darkening at the slab edge or in the wet hollows.
(AmbientCG `Concrete002` does ship an AO map — the material simply does not consume it.)

### 2.3 UNVERIFIED — the one gap

The graph also contains `MaterialExpressionConstant` + `MaterialExpressionMultiply`, and the
name `R` (the Constant's property) IS present in the name table, so the Constant holds a
non-default value. If that Constant feeds the texture samples' `Coordinates` input, it is a
second UV scale on top of `UTiling=1.0`, and the effective repeat would be `80 x UTiling x R`.

I could not decode the Constant's `R` value: this build's export serialisation did not yield
to a tagged-property scan, and an aligned-float sweep found no `0.25`/`0.4` pair in this file
to calibrate against. **So the effective tiling is `80 x R` repeats and R is UNVERIFIED.**

**Decisive measurement, no editor needed:** open the material, click the `TextureCoordinate`
node, read UTiling/VTiling; then click the `Constant` and read `R`. If the Multiply is in the
`Coordinates` path, that product is the repeat count. 30 seconds, and it closes the gap.

Note this cuts both ways: if R is a *further* reduction, the ground could land near 20 repeats
by accident. That must be checked before any material is swapped.

---

## 3. What the tiling SHOULD be

Under the project's UV convention (`1 UV unit = 1 m`, `UTiling = 100 / tile_cm`,
`ingest_level_materials.py:227-235`):

* The audited concrete world size is **400 cm** — `ingest_assets.py:684`
  `WORLD_SIZE_CM = { ... "concrete": 400.0, ... }`.
* The project's own exterior-ground precedent is **400 cm** — `M_Home_Courtyard`, Asphalt033,
  `ingest_level_materials.py:449-455`, justified on texel density:
  "a 1000 cm tile over a 1K albedo is 1.02 px/cm … 400 cm gives 2.56 px/cm".

| | tile | `UTiling` | repeats over 8000 cm | texel density (1024²) |
|---|---|---|---|---|
| **Recovered** (UTiling=1.0) | 100 cm | 1.00 | **80** | 10.24 px/cm |
| **Expected** (400 cm) | 400 cm | **0.25** | **20** | 2.56 px/cm |

**Expected repeat count across the 8000 cm plane: 20.**

---

## 4. Verdicts

### 4.1 `SM_Tower_Ground` → `M_Concrete002_Ground` — ❌ **REJECT**

At `UTiling=1.0` the yard shows **80** repeats of one 1024² concrete texture over 80 m
— a 100 cm tile at 10.24 px/cm, four times finer than the project's own concrete audit and
the same 4× error against the expected 20 repeats. On a 1080p capture each 1 m tile is a few
pixels past ~15 m, so the yard degrades into grey mush and then into moiré (see §5).

The borrow's own stated rationale is self-defeating. `ingest_level_materials.py:707` justifies
it as "already in use on the park ground `SM_Ground_Park_Geo`" — but the park ground is the
*one* mesh in the project whose UV unit is 1000 cm rather than 100 cm. A single material
cannot be correct on both. (The tower spec also lists the park yard ground as
`M_Asphalt002`, `level_tower_spec_2026-09-27.md:1335`, so even the premise is unverified.)

**Replacement:** a new ground material in `/Game/Art/LevelMats` at `tile_cm=400.0`
⇒ `UTiling=VTiling=0.25`, built from the existing `T_Concrete002_*` maps so the yard keeps
the project's real concrete rather than the `Plaster007` substitute.

No drop-in exists today, and I am not going to pretend otherwise:
* `M_Tower_Concrete` — Plaster007, `tile_cm=200.0` ⇒ `UTiling` 0.5 ⇒ 40 repeats. Wrong by 2×,
  and it is a *wall* material (its own `why` at `:410-416` calls the set a substitute).
* `M_Home_Courtyard` — Asphalt033, `tile_cm=400.0` ⇒ `UTiling` 0.25. **Right number, wrong
  surface** — it is asphalt, and it is already carrying `SM_Home_Courtyard` at the same
  level. Reusing it would make the tower yard and the home courtyard the same material.
* `M_Concrete002` (16,062 B, same folder) — the real concrete, but its tiling is
  **UNVERIFIED** and it is the wall/facade material for the tower Z0 shell and plinth
  (`level_tower_spec_2026-09-27.md:1264`).

The correct move is the one `ingest_level_materials.py:715` itself names: *"the fix is a
second concrete material at the scale-1 tile, NOT a change to this borrow."* The
counter-argument at `:696-702` (avoid a duplicate short name / shader permutation set) does
not apply — the second asset is deliberate, at a **different tile**, and the existing name
keeps its park/tower-floor meaning.

### 4.2 `SM_Home_Ground` → `M_Home_Courtyard` — ✅ **ACCEPT**

Recipe, not a borrow. Asphalt033, `tile_cm=400.0` (`ingest_level_materials.py:449-455`)
⇒ `UTiling=VTiling=0.25` ⇒ **8000 / 400 = 20 repeats**. Exactly the expected value, at
2.56 px/cm, with the same texel-density justification already written down.

It also gives deliberate continuity with `SM_Home_Courtyard` (the courtyard proper), which is
the plan's recorded deviation **A4** — `gen_level_shells_report.json:39`,
`gen_level_shells.py:98-102`. Asphalt rather than concrete is defensible for a Soviet yard.

One thing to confirm on the capture: asphalt over the *whole* 80 m plane, not just the
courtyard. It will read as one continuous surface out to the horizon.

### 4.3 `SM_Tower_ShaftShell` → `M_Tower_Metal` — ⚠️ **ACCEPT WITH A FLAG**

Recipe, not a borrow: Rust004, `tile_cm=250.0` (`ingest_level_materials.py:417-419`)
⇒ `UTiling` 0.4. Wired like any other tower metal mesh (`:719-720`).

The interior concern is real but not a blocker. The shell is 1040 cm clear × 1442 cm tall with
20 cm walls (`gen_level_shells.py:351-358`), enclosing the shaft z 270→1712. Three specific
risks, none fatal:

1. **No ambient fill inside.** The metal is `metallic="map"` + `wetness=0.85`, driven by
   `MPC_TowerWet`. A sealed 1040 cm box lit only by the lamp-room glow will crush to black,
   and a rust *map* needs light to read at all.
2. **The 20 cm reveals sample almost nothing.** At a 250 cm tile, a 20 cm wall face covers 8%
   of a tile — effectively a constant colour. The shell's inner rim will look smeared versus
   the broad faces. This is the same texel-density problem the metal `why` already accepts
   for the 4 cm ladder rungs (`:430-432`); at 20 cm it is 5× better, so it is acceptable.
3. **All four walls get the same texture.** `planar_uv` is a dominant-axis drop with no
   wrapping, so opposite walls are mirrored, not wrapped. Visible as four identical panels.

**Alternative if it renders badly:** a darker, rougher interior variant off `M_Tower_Metal`
(metallic → constant 0.0, roughness +0.2) rather than a different texture set — the material
is right, the lighting case is wrong. Do not repoint the slot; the recipe is correct and
`M_Tower_Metal` is 19 of 23 tower slots.

---

## 5. What will look wrong on a huge flat plane — reviewer's checklist

1. **Tiling frequency.** 80 repeats over 80 m. Look for the ground turning to flat grey past
   ~15 m, then a shimmering interference pattern in the mid-field. This is the primary defect.
2. **Moiré / aliasing from the normal map.** At 10.24 px/cm the `T_Concrete002_Normal` high
   frequencies alias hard. Check with the camera at **ground level**, not a top-down capture —
   a top-down ortho-ish view hides this completely.
3. **The plane's edge.** Eye 404 cm above the top face, plane half 4000 cm ⇒ the edge sits at
   `atan(404/4000)` = **5.77° below the horizon** (`gen_level_shells.py:901-904`,
   `HOME_EYE = (780,-900,400)`, `HOME_GROUND_TOP = -4`). With no fog the 80 m plane ends in a
   hard straight line against the sky. Look for a visible seam/edge on the horizon.
4. **⚠ Fog — sources disagree, resolve before judging.** `gen_level_shells.py:908-910` asserts
   "L_HomeDawn has NO ExponentialHeightFog and NO LocalFogVolume (plan:445)". But
   `build_home_umap.py:877-891` **spawns `Fog_Dawn`** with `fog_density=0.018`,
   `fog_height_falloff=0.0025`, `start_distance=200.0`, `fog_max_opacity=0.62`. One of the two
   is stale. **UNVERIFIED which is true in the saved `.umap`.** Decisive check: `list_actors`
   on `L_HomeDawn` for `Fog_Dawn`. Note that even if it exists, `start_distance = 200 cm` means
   fog only begins 2 m out, and at `fog_max_opacity = 0.62` it will barely hide a 40 m edge —
   so the edge is a likely visible defect either way.
5. **Specular at grazing angles.** At 5.77° the view is near-tangent. A wet yard
   (courtyard `wetness=0.80`) will produce a long specular smear toward the light source, and
   Fresnel at grazing incidence will brighten the far ground. Look for a **bright band at the
   horizon** and for wet patches mirroring the dawn sky — it can read as a mirror lake.
6. **Silhouette rim band.** The plane is a 22 cm-thick box (`TWR_GROUND_T=22.0`,
   `gen_level_shells.py:147`). Its 5 side faces take a different dropped UV axis
   (`planar_uv` drops the dominant normal axis per face), so a 22 cm band samples a different
   slice of the texture. Look for a differently-coloured band along the plane's silhouette.
7. **No AO.** `MDR_ColorNormalRoughness` means the ambientCG AO map is unused. A flat plane
   with no cavity term can look plasticky. Only relevant to the rejected material.
8. **Do not judge brightness from one frame.** `CaptureViewport` renders a single frame before
   auto-exposure adapts, so a dark scene reads as pure black — `AGENTS.md §3` trap 4 /
   `Research/CAPTURE_EXPOSURE_ARTIFACT.md`. The 26.09 "86-95% black" figures were measurement
   artifacts. Judge tiling and edges, not exposure.

---

## 6. Recommended order of work

1. Read `UTiling`/`VTiling` and the `Constant` `R` on `M_Concrete002_Ground` in the editor
   (30 s). If `R` is not part of a `Coordinates` chain, the effective tiling is confirmed at
   1.0 / 80 repeats and §2.3 closes.
2. `list_actors` on `L_HomeDawn` for `Fog_Dawn` and resolve §5.4.
3. **Capture first, before swapping anything.** The current state is a known, quantified 80
   repeats. A baseline capture makes the 20-repeat fix measurable rather than a matter of
   opinion.
4. Then build the `tile_cm=400.0` concrete ground in `/Game/Art/LevelMats` and re-shoot.

No build, no `Config/`, no `.umap` write is required for steps 1–3.

---

## 7. Evidence index

| Claim | Source |
|---|---|
| Ground UVs = 1 tile/100 cm | `_staging/geo/out/SM_Tower_Ground.obj` U span 80.00000 over 8000.05 cm (measured) |
| Producer of that UV | `gen_level_shells.py:275-287`, `:128`, `:251` |
| `UTiling = 100 / tile_cm`, 1 UV = 1 m | `ingest_level_materials.py:223`, `:227-235` |
| `UTiling`/`VTiling` absent in the borrowed material | name-table probe on `M_Concrete002_Ground.uasset`; control = 4 recipe materials |
| `UTiling` class default 1.0 | `ingest_assets.py:714-715` → `MaterialExpressionTextureCoordinate.h:22` |
| No recipe for this material | `ingest_level_materials.py:85`, `:704-716` |
| Park ground is 1000 cm/UV | `_staging/geo/SM_Ground_Park_Geo.obj` U span 12.0 over 120 units; `write_foliage_plan.py:75` |
| Concrete audits at 400 cm | `ingest_assets.py:684` `WORLD_SIZE_CM` |
| 400 cm ground precedent | `ingest_level_materials.py:449-455` |
| Home ground recipe | `ingest_level_materials.py:449-455`, `:650` |
| Shaft shell recipe | `ingest_level_materials.py:417-419`, `:637` |
| 5.77° horizon | `gen_level_shells.py:810`, `:901-904`; `GROUND_HALF=4000` at `:146` |
| Fog conflict | `gen_level_shells.py:908-910` **vs** `build_home_umap.py:874-891` |
| Material graph/shading model | `M_Concrete002_Ground.uasset` imports `0xEEB-0xF5D`, export `0x3B7C-0x3C8F` |
| LevelMats inventory (18 built) | `Content/Art/LevelMats/` — 18 `M_*`, 8 `MI_*`, 1 `MPC_TowerWet` |
