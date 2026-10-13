# Park ground grid — the decisive test, specified and pre-loaded with its missing inputs

**Session date: 2026-10-08** (the filename is the one the brief asked for; the measurement
window is 2026-10-08, and one artifact changed *during* it — §0.2).

**Lane: READ-ONLY.** No editor, no build, no MCP. Exactly one file written (this one). Nothing
under `Content/**` was touched. Every number below is from a command run in this session against a
named artifact, or is marked `UNVERIFIED`.

---

## 0. The three things this session actually changed

| # | finding | why it matters |
|---|---|---|
| **1** | ⛔ **The ground's real material slot is `defaultMat` → `/Game/Art/AC_Asphalt002/M_Asphalt002`**, read from the mesh asset's own engine-written LOD record — *not* from the `.umap`. The brief's blocker ("`M_Asphalt002` reads 0 hits in the current `.umap`") is now **explained, not worked around**: the level never references it, because the *mesh* binds it internally. | The read-before-swap assertion is now answerable offline. |
| **2** | ⛔ **`M_MetalPlates006` is disqualified as the swap target.** Its Normal map has a **4.25× wrap discontinuity** (mean \|col 0 − col 1023\| = **39.84** against an interior-column baseline of **9.37**). | Swapping to it would **manufacture** a 10 m grid and read as "grid persists" — a **false positive**. The brief's proposed swap would have produced the wrong conclusion. |
| **3** | ✅ **The UV period is exact and it is the only 10 m period in the pipeline**: `u = x/10 + 0.5`, `v = y/10 + 0.5`, max residual **0.000000000** over all 4 225 vertices. Texture **1024²** ⇒ **0.9766 cm/texel**. | Gives the numeric pass/fail for the existing probe, and rules the other two causes out. |

### 0.1 ⛔ The test has been *specified* and *self-tested*, never *run*

`_staging\build\park_ground_lattice_probe.py` — **204 639 B, 2 450 lines** (this session's `Get-Item`).
`Research\park_lattice_findings_2026-10-04.md:471` states it plainly:

> *"**The real capture** | not run - no editor, by rule | §5.2. **A `Saved\` render is not committed
> and therefore did not happen.**"*

and `:474`:

> *"**Whether the 85-px lattice is H3 or H2** | still `UNVERIFIED` - and that is the entire point of
> §5.1 | one run of §5.2"*

⛔ So **H3 (lattice = UV period) vs H2 (screen-space artifact) is still open.** This lane does not
resolve it — no editor, by rule. **What this lane does is hand that run the three measured inputs it
was missing**, and correct one step in it (§4.3).

### 0.2 ⚠ `L_ParkNight.umap` changed *during* this session

| when | size | mtime | sha256 |
|---|---|---|---|
| first read of this session | **670 033 B** | 08.10.2026 **05:30:17** | not taken |
| `git cat-file -s HEAD:…` | 670 033 B | — | blob `a0d13e86…` |
| **final re-verification (all §2/§3 numbers)** | **669 675 B** | 08.10.2026 **08:53:54** | `9e3c59680eb61f7599f44c27a1aa29663d3fa8fe2a8bb0eed96376edce2384b1` |

`git status --porcelain -- …/L_ParkNight.umap` → **empty** (clean against `a2c685c`) *at the time it
was 670 033 B*. The in-package string `DateModified 2026.10.08-08.53.54` sits at byte **352165** and
matches the *new* mtime — so the editor re-saved the level at 08:53:54 while this lane was working.

⛔ **Every `.umap` number in §2 and §3 was re-measured against the 669 675 B / `9e3c5968…` artifact**,
and the re-measurement reproduced every byte offset quoted from the earlier copy. Anyone re-running
must re-check the size and hash before trusting a pointer, because the file is live.

`git log --oneline -1 -- …/L_ParkNight.umap` → `a2c685c` *"the 27-actor incident was scale 1 at
birth, and 'zeroed' arrived six hours later"*.

### 0.3 Unchanged artifacts (so the mesh/material findings are stable)

| file | size | mtime | sha256 |
|---|---|---|---|
| `Content\Art\Park\SM_Ground_Park_Geo.uasset` | **188 044 B** | 07.10.2026 18:26:53 | `629e572474ab2d40138d2a08cbfd2a22920d59679cbe2e97ee34c55960a01e2f` (git blob `f448a651…`) |
| `Content\Art\AC_Asphalt002\M_Asphalt002.uasset` | **16 911 B** | 07.10.2026 18:26:51 | `90a991fcdc0ec43e8ba1376c6f03b23573f21732adc22605c71c7636fc3aeb5e` |

---

## 1. THE ANSWER TO THE BLOCKER — the ground's current material slot

### 1.1 The three-tier rule, and the instrument that separates the tiers

A `.uasset` carries a **NAME TABLE** that keeps every name ever referenced. A name hit is therefore
an **upper bound**, not a reference — this is the project-wide trap, and it is why the three documents
disagreed. Three tiers, kept separate here:

| tier | what it is | strength |
|---|---|---|
| name-table hit | a string in the name table | **upper bound only** |
| import record | an `FObjectImport` — a load-bearing package reference | real |
| **resolved binding** | a material object written by the exporter that *had the live object graph* | **authoritative** |

**Instrument, and its known-positive control.** Name-table entries were parsed as a contiguous run
of `[int32 len][len bytes][4 bytes]` from byte 665, gated on ASCII printability and a sane `len`
(0…4096). Known-positive controls, all required to pass before any zero is reported:

| control | expected | measured |
|---|---|---|
| `ByteProperty` in the table | True | True (idx 56) |
| `ArrayProperty` | True | True (idx 20) |
| `StructProperty` | True | True (idx 172) |
| `StaticMeshActor` | True | True (idx 360) |
| `SM_Ground_Park_Geo` | True | True (idx 318) |
| `PlayerStart` | True | True (idx 297) |
| `Level` | True | True (idx 283) |
| run terminates cleanly | — | 368 ASCII-clean entries, byte 665 → 10 540 |

⛔ **A locator that used the ascending-sort invariant was wrong and was discarded.** The table is
*not* globally sorted: the external-package-path block (`/Engine/…`, `/Game/…`) is inserted after
`WorldSettings` (byte 5092), which is *before* it case-insensitively. A sort-based locator truncated
at **186** entries and then reported `SM_Ground_Park_Geo: False` — **a false negative on a real
reference, produced by an instrument that had not been proved.** The printability-only parse (368)
is the correct one. This is recorded because it is the same failure shape as §6.

### 1.2 The authoritative binding — `SM_Ground_Park_Geo.uasset` byte 9791

The mesh asset stores an engine-written LOD0 summary. Byte offsets are into
`SM_Ground_Park_Geo.uasset` (188 044 B):

| byte | string |
|---|---|
| **9 791** | `StaticMaterials` |
| **9 811** | `defaultMat` |
| **9 823** | `/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002` |
| 9 893 / 9 902 | `Triangles` = **8190**, `UVChannels` = **2** |
| 9 923 / 9 936 | `Vertices` = **4711** |
| 9 703 / 9 730 / 9 759 | `PhysicsSize` = 401378, `QualityLevelMinLOD` = 0, `SectionsWithCollision` = 1 |

> **`StaticMaterials` … `defaultMat` , `/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002` … `Triangles` 8190 … `UVChannels` 2 … `Vertices` 4711**

> ### ⇒ **`SM_Ground_Park_Geo` has exactly one material slot, named `defaultMat`, bound to `/Game/Art/AC_Asphalt002/M_Asphalt002`.**

This is tier 3. It was written by the exporter *while the object graph existed*, so it cannot be a
stale name. Contrast with the four raw `M_Asphalt002` string hits at bytes **4370 / 4587 / 9847 /
9860** — of which only 4587 is the name-table entry; **9 847 and 9 860 are this same LOD record**,
and 4 370 is inside the asset's import-data blob. A byte count alone would have been reported as
"4 references".

### 1.3 ⚠ The mesh asset's recorded source does not match the OBJ on disk

| | value |
|---|---|
| `RelativeFilename` (byte 9 027) | `../../../_staging/geo/SM_Ground_Park_Geo.obj` |
| `FileMD5` in the asset (byte 9 124) | `68242d258f2b4bbda48f778800cb2de2` |
| **MD5 of the OBJ on disk** (this session) | **`8C52E560FB2E4CEE064BF105B42B988C`** |

⛔ **They differ.** The mesh asset was **not** built from the `.obj` currently in `_staging\geo\`.
Every mesh-geometry number in §3 is therefore an **upper bound on a near neighbour**, not a reading
of the shipped mesh — and it is still the best available, because the differences it would have to
hide would have to *create* a 10 m periodicity in the height field, which §3.4 shows it does not.
`_staging\geo\` also holds `SM_Ground60.obj`, `SM_ParkGround.obj` and `SM_Ground_Park_Geo.gltf` —
four generations of the same ground.

### 1.4 What the level references — and what it does not

From the level's name table (§1.1's parse), the external packages it references are, in full:
`/Engine/EditorResources/LightIcons/S_LightError`, `/Script/CoreUObject`, `/Script/Engine`,
`/Script/NavigationSystem`, `/Script/PhysicsCore`, **`/Engine/EngineMaterials/WorldGridMaterial`**,
**`/Game/Art/AC_Concrete002/M_Concrete002`**, **`/Game/Art/AC_MetalPlates006/M_MetalPlates006`**,
`/Game/Art/Park/M_Park_Bark`, `M_Park_Conifer`, `M_Park_Shrub`, `PH_dead_tree_trunk`, `SM_Carousel`,
`SM_Gazebo`, **`SM_Ground_Park_Geo`**, `SM_Park_BarkLitter`, `SM_Park_BenchWood`, `SM_Park_Chain`,
`SM_Park_DeadLog`, `SM_Park_DeadTrunk2`, `SM_Park_GrassB`, `SM_Park_Groundcover`, `SM_Park_Hydrant`,
`SM_Park_Kerb`, `SM_Park_Lamp`, `SM_Park_Manhole`, `SM_Park_Moss`, `SM_Park_Picnic`,
`SM_Park_PlanterA/B/C/Clay`, `SM_Park_RockMoss`, `SM_Park_ShrubA/B/C/D`, `SM_Park_TableSet`,
`SM_Park_Weeds`, `SM_ParkFir`, `SM_ParkPine_Canopy`, `SM_ParkPine_Trunk`, `SM_ParkShrub`,
`SM_ParkSpruce_Canopy`, `SM_ParkSpruce_Trunk`, `SM_ParkTree_Broad`, `SM_ParkTree_Broad2`,
`SM_ParkTree_Decid`, `SM_ParkWall`, `SM_Barrel_01`, `SM_concrete_road_barrier`,
`SM_dry_branches_medium_01`, `SM_fern_02`, `SM_grass_medium_01`, `SM_horse_statue_01`,
`SM_industrial_wall_lamp`, `SM_large_iron_gate`, `SM_marble_bust_01`, `SM_nettle_plant`,
`RE_GN_Park_Gazebo`, `RE_GN_Park_Outdoor`, `BP_Threat`, `/Script/AIModule`, `/Script/UnrealEd`.

| material object-name | in the level's name table? |
|---|---|
| `WorldGridMaterial` | **True** |
| `M_Concrete002` | **True** |
| `M_MetalPlates006` | **True** |
| `M_Park_Bark` / `M_Park_Conifer` / `M_Park_Shrub` | **True** |
| **`M_Asphalt002`** | **False** |

> ### ⇒ **There is no level-side material override on the ground.** An override requires an import,
> and `/Game/Art/AC_Asphalt002/M_Asphalt002` is not one of them.

This retires the brief's blocker completely: the level is *not* the place to look, and the
three-way disagreement among documents is explained — the ground's material lives in the **mesh**,
which is where the engine put it.

⛔ **But `WorldGridMaterial` IS imported, and that must not be over-read.** Byte **362 555** holds
the label `Brush0`: the level contains a BSP brush, and a brush's default material is the world-grid
material. **That import is fully explained by the brush alone** and does **not** prove an override
on `PZ_Open_Ground`. *Which* object references `WorldGridMaterial` is **`UNVERIFIED`** (§7).

### 1.5 The byte-level actor census (immune to the `find_actors` label trap)

AGENTS.md §2.5 records that `find_actors(name=…)` filters on **label**, not actor name, and
"fails toward manufacturing work". So the census below comes from **bytes** — every
`PersistentLevel.<Name>` occurrence:

**314 distinct actor names.** By class prefix: `StaticMeshActor` **289**, `PointLight` **11**,
`AudioVolume` 3, **`PlayerStart` 2** (`PlayerStart_0`, `PlayerStart_1`), `TargetPoint` 1,
`DirectionalLight` 1, `SkyAtmosphere` 1, `SkyLight` 1, `ExponentialHeightFog` 1,
`NavMeshBoundsVolume` 1, `PostProcessVolume` 1, `RecastNavMesh` 1, `BP_Threat_C` 1.

`ActorLabel` strings present in the export-data band, with byte offsets:

| byte | label |
|---|---|
| **353 566** | **`PZ_Open_Ground`** |
| 354 401 / 355 202 | `PZ_Gazebo` / `PZ_Carousel` |
| 362 204 | `GN_Grandpa_Threat` |
| **362 555** | `Brush0` |
| 364 695 / 365 434 | `Moonlight` / `NightFog` |
| **383 290** | `NavMeshBounds_Park` |
| **383 565** | **`PS_Ignat`** |
| **383 830** | **`PlayerStart_PIEGate`** |
| 384 048 / 384 253 / 384 668 / 384 873 | `Lamp_0` / `Lamp_1` / `Lamp_2` / `Lamp_3` |
| 384 458 … 386 128 | `ParkLamp_E0`, `ParkLamp_N0/1/2`, `ParkLamp_S0/1`, `ParkLamp_W0` |
| 397 954 | `PPV_NightGrade` |

✅ **The brief's `PlayerStart_1` / label `PlayerStart_PIEGate` both exist in the current level.**
(`PS_Ignat` is the other player start's label.)

### 1.6 Level bounds — an independent cross-check on scale

Byte **352 211**: `V(X=6000.00, Y=6000.00, Z=1050.75)` after `LevelBoundsExtent`;
byte **352 274**: `V(Z=-9.38)` after `LevelBoundsLocation`.

The level is **±6 000 cm = 12 000 cm = 120 m** across in X and Y. §3 measures the ground mesh at
120 m in *mesh* units. ⇒ **the park is at actor scale 100**, independently of any inherited rule.
(⚠ `LevelBounds` is the AABB of *all* actors including `NavMeshBounds_Park`, so this confirms
consistency rather than proving the ground's own scale in isolation — §7 keeps the caveat.)

---

## 2. CAUSE VERDICT — what the grid is, and what it is not

Measured on `_staging\geo\SM_Ground_Park_Geo.obj` (689 351 B, 26.09.2026 21:39:19), 4 225 vertices /
4 225 UVs / 4 225 normals / 8 192 faces — subject to §1.3's MD5 caveat.

### 2.1 The lattice and the UV

| quantity | value |
|---|---|
| unique X | **65**, unique Y | **65** ⇒ **65 × 65 lattice**, 4 225 = 65·65 ✅ |
| X step / Y step | **1.875** (m, mesh units) — measured distinct step set `{1.875}` |
| X range, Y range | −60.000000 … 60.000000 ⇒ **120 m** |
| **10 m ÷ 1.875 m** | **5.333333 cells — NOT an integer** |
| unique Z | **1 501** (so it is a displaced surface, not a plane) |
| Z range | **−0.151100 … 0.071300** ⇒ **22.24 cm** peak-to-trough |
| UV range | `u`,`v` = **−5.500000 … 6.500000** ⇒ span **12.0** |
| **UV fit** | `u = x/10 + 0.5`, `v = y/10 + 0.5` — max residual **0.000000000** over all 4 225 verts |

> ### ⇒ **One UV tile = exactly 10 m of mesh, 12 tiles across the 120 m mesh.**

The brief's "65×65 lattice, step 1.8750 ⇒ 187.5 cm cells" is **confirmed**, and the parenthetical
"not a 100 cm tile" is also confirmed: the lattice is 187.5 cm, and the 10 m period is **not** the
lattice period.

### 2.2 Texel density

`M_Asphalt002` binds three textures (its name table, bytes 546→3 641, entries 97/99/100):
`T_Asphalt002_Color`, `T_Asphalt002_Normal`, `T_Asphalt002_Rough`. Each asset's interchange import
data names its source:

```
T_Asphalt002_Color   -> ../../../_staging/acg/Asphalt002_1K-JPG_pot/Asphalt002_1K-JPG_Color.png
T_Asphalt002_Normal  -> ../../../_staging/acg/Asphalt002_1K-JPG_pot/Asphalt002_1K-JPG_NormalDX.png
T_Asphalt002_Rough   -> ../../../_staging/acg/Asphalt002_1K-JPG_pot/Asphalt002_1K-JPG_Roughness.png
T_Asphalt002_Disp    -> ../../../_staging/acg/Asphalt002_1K-JPG/Asphalt002_1K-JPG_Displacement.jpg   <-- NOT bound
```

Measured with PIL: all three are **1024 × 1024**.

```
one UV tile   = 10.000 m = 1000 cm, carrying 1024 texels
texel density = 1000 / 1024 = 0.9766 cm/texel
whole ground  = 12 000 cm = 12 x 1024 = 12 288 texels  ->  same 0.9766 cm/texel
```

> ### ⇒ **≈1 texel per centimetre. Texture resolution is NOT the cause.** 0.98 cm/texel is
> high density; a resolution problem produces blur and mip mush, never a hard 10 m lattice.

ⓘ `T_Asphalt002_Disp` exists on disk but is **not** referenced by the material, and its source is
in a **different** folder (no `_pot`). Not on the playback path — no parallax artifact.

### 2.3 Is the texture seamless? Measured, with a positive control

Estimator: `seam_ratio = mean(|wrap-edge column step|, |wrap-edge row step|) / mean(interior
adjacent-column step)`. **A non-tileable image must score ≫ 1.**

| image | seam_ratio | wrap col | interior baseline |
|---|---|---|---|
| **`Asphalt002_1K-JPG_Color.png`** (shipped) | **0.864** | 14.41 | 18.67 |
| **`Asphalt002_1K-JPG_NormalDX.png`** (shipped) | **0.968** | 18.79 | 21.62 |
| **`Asphalt002_1K-JPG_Roughness.png`** (shipped) | **0.864** | 8.44 | 10.98 |
| **POSITIVE CONTROL** — same image cropped to 1000 px (breaks the wrap) | **1.346** | **32.78** | 18.75 |
| **POSITIVE CONTROL** — cropped to 900 px | **1.337** | **33.38** | 18.98 |
| NEGATIVE CONTROL — rolled by 311 px (must not move) | 0.974 | 18.52 | 18.67 |

The control separates cleanly on the same axis: a genuinely broken wrap scores **2.27× the interior
step** (32.78 vs 18.67); the shipped textures score **0.77×**. The wrap edge is *smoother than the
average interior column step*.

> ### ⇒ **The shipped asphalt textures are seamlessly tileable. A texture seam is NOT the cause.**

### 2.4 Is it the mesh? The commensurability argument, plus a spectrum

**Arithmetic (decisive, no render needed):** the mesh lattice is **1.875 m**; a 10 m grid is
**5.333…** cells. ⛔ **The two periods are incommensurate**, so a lattice-aligned artifact *cannot*
produce a 10 m grid — it would have to appear at 1.875 m, 3.75 m, 5.625 m, … or smear.

**Spectrum of the height field** (65×65 Z grid, `rfft2` of the mean-removed surface; rows = cycles
along Y, cols = along X):

| period | bin | \|F\| |
|---|---|---|
| 120 m | 1 | **39.61** |
| 1.875 m (the lattice itself) | 64 | **38.79** |
| 60 m | 2 | 22.08 |
| 20 m | 6 | 25.73 |
| 40 m / 30 m | 3 / 4 | 25.03 / ~4.4 |
| **10 m** | **12** | **0.064** (along Y) · **1.276** (along X) |

Global mean \|F\| over all bins = 0.397. The 10 m bin sits **3.2 %–31 %** of the dominant
amplitude and **below the mean bin** on the Y axis.

> ### ⇒ **The height field carries no 10 m component. The mesh is NOT the cause.**

### 2.5 The verdict

| candidate cause | verdict | evidence |
|---|---|---|
| texture **resolution** | ❌ **REFUTED** | 0.9766 cm/texel (§2.2) |
| texture **seam / non-tileability** | ❌ **REFUTED** | seam_ratio 0.864/0.968/0.864 vs control 1.346 (§2.3) |
| **mesh / normals** | ❌ **REFUTED** | 10/1.875 = 5.333 non-integer; 10 m FFT bin at 3–31 % of peak (§2.4) |
| **UV tiling period** | ✅ **the only surviving 10 m period in the pipeline** | `u = x/10 + 0.5` exact (§2.1) |

> ### VERDICT: the grid is a **UV-tiling-period artifact, not resolution, not a seam, not geometry.**
>
> ⛔ **with one honest rider:** the *texture on that tile* is verifiably seamless, so a **correctly
> rendered** 10 m tiling of it should show **no** grid. The grid therefore cannot be fully explained
> by "10 m tiling + a good texture" alone. Either
> **(a)** it is H3 in the probe's terms — the repeat is the tile — and the *contrast* that exposes it
> comes from something the seam test cannot see (mip transition, anisotropic filtering, or the
> material's own graph), **or**
> **(b)** the visible floor is **not** `PZ_Open_Ground`'s `M_Asphalt002` at all.
>
> ⛔ **This is exactly the H3-vs-H2 question, and it stays `UNVERIFIED`.** §2 removes three causes; it
> does not close it. The rider is stated because a verdict that pretends to more than it measured
> is the failure mode this project keeps paying for.

### 2.6 ⚠ The material DOES multiply the UVs — and `UTiling` is not the number

`M_Asphalt002`'s name table (368-entry-equivalent run, 130 ASCII-clean entries at bytes 546→3 641)
contains exactly four expression classes:

| idx | name |
|---|---|
| 121 | `MaterialExpressionConstant` |
| 122 | `MaterialExpressionMultiply` |
| 123 | `MaterialExpressionTextureCoordinate` |
| 124 | `MaterialExpressionTextureSample` |

and **does NOT contain** `UTiling`, `VTiling`, `Const`, or `CoordinateIndex` (also no
`TextureSampleParameter2D`).

> ⇒ the graph is `TextureCoordinate × Constant → TextureSample`. ⛔ **The tiling factor is a value on
> the `MaterialExpressionConstant` node, not a `UTiling`/`VTiling` property.** That constant's value
> is **`UNVERIFIED`** (§7).
>
> **Consequence for the arithmetic:** the *effective* tile is **10 m ÷ K** for the unmeasured K. If
> K = 1 the texel density is 0.9766 cm/texel (§2.2). **Do not assume K = 1** — measure the observed
> period P from the render and use `100·P/1024 cm/texel`.

---

## 3. ⛔ THE SWAP TARGET IN THE BRIEF IS WRONG

The brief says: *"swap that slot to `M_MetalPlates006`, re-render, and measure whether the grid
persists."* Measured on that material's own source textures:

| `MetalPlates006_1K-JPG` source | seam_ratio | wrap col | interior baseline | verdict |
|---|---|---|---|---|
| `Color.jpg` | 0.929 | 4.56 | 3.70 | usable |
| `Roughness.jpg` | 0.877 | 6.85 | 5.65 | usable |
| **`NormalDX.jpg`** | **2.335** | **39.84** | **9.37** | ⛔ **4.25× the interior step** |
| `NormalGL.jpg` | 2.328 | 39.78 | 9.37 | ⛔ same file, other convention |
| **`Metalness.jpg`** | **2.123** | 2.41 | 1.12 | ⛔ broken |
| `Displacement.jpg` | 0.518 | 5.91 | 9.02 | (not bound by the material) |

> ### ⇒ **`M_MetalPlates006`'s normal map does not tile. Swapping to it would introduce a hard 10 m
> seam of its own, which is visually identical to "the grid persists".**
>
> **A "grid persists after the swap" reading from this material is a FALSE POSITIVE and proves
> nothing about the cause.** This is the single most consequential finding in this document, because
> the brief's test as written would have returned a confident, wrong answer.

**Better swap targets, ranked by measured seamlessness at 1 024²:**

| candidate | Color | Normal | Rough | verdict |
|---|---|---|---|---|
| **`M_Concrete002`** (already imported by the level, so zero new dependencies) | **1.063** | **1.474** ⚠ | **1.048** | acceptable, but its normal map is marginal |
| `M_MetalPlates006` | 0.929 | **2.335** ⛔ | 0.877 | ⛔ **rejected** |
| **a constant-colour material with no texture** | — | — | — | ⭐ **best: it cannot manufacture any lattice at all** |

⭐ **Recommended: swap to a textureless material.** The test's question is *"does the 10 m period come
from the texture?"* A constant-colour material has no period, so any surviving grid is decisive in
the other direction — and it cannot confound the result the way a second tiled material does. If a
texture swap is still wanted for confirmation, `M_Concrete002` is the in-tree choice.

---

## 4. THE TEST — executable spec, with a numeric criterion

### 4.0 Preconditions

- Build is green (AGENTS.md §2.3: **kill → build → relaunch**; use
  `_staging\rebuild_and_launch.ps1`, never a hand-rolled UBT call).
- **Re-check the artifact first** (§0.2): `L_ParkNight.umap` was 670 033 B at 05:30 and 669 675 B at
  08:53 the same day. Record size + sha256 before and after; **a pointer into a live `.umap` is not
  evidence**.
- The editor lane is **single-owner** (AGENTS.md §2.1 rule 5). No second agent touches MCP, UBT, or
  `Config/`.

### 4.1 STEP 0 — read before you mutate (the assertion the brief demands)

The probe already implements this as an **abort gate** (`park_lattice_findings_2026-10-04.md:356`):
abort unless there is **exactly one** identifiable `TextureCoordinate` node and the tiling float is
reachable.

⛔ **Correction from this session:** that gate will fail, because §2.6 shows `UTiling`/`VTiling` do
not exist as serialised properties on `M_Asphalt002`. The probe must read the
`MaterialExpressionConstant`'s `R` value instead. Record, before any mutation:

1. the **material slot array** of `PZ_Open_Ground`'s `StaticMeshComponent0`, verbatim;
2. the **`MaterialExpressionConstant` `R` value** (= K of §2.6);
3. **which** `TextureSample` node feeds which of `BaseColor` / `Normal` / `Roughness`;
4. every cvar about to be pinned, **read back**, with `NO-OP`/`NOT-FOUND` printed — in particular
   `r.AntiAliasingMethod` (shipped **4** = TSR) and **not** `r.DefaultFeature.AntiAliasing`, which
   is **not a console variable on this build** (`park_lattice_findings_2026-10-04.md:362-366`).

**Expected read, per §1.2** — the assertion is `defaultMat → /Game/Art/AC_Asphalt002/M_Asphalt002`:

> **If the live slot is anything else, STOP.** Every conclusion below is void, and the first finding
> of this lane is wrong about the current level.

### 4.2 Pin the camera and the exposure

- **Camera**: identical for every capture. Take it from the real spawn — actor **`PlayerStart_1`**,
  label **`PlayerStart_PIEGate`** (both confirmed present, §1.5) — plus a fixed offset
  (e.g. eye height 164 cm, pitch **−25°**, yaw fixed). ⛔ **The exact transform is `UNVERIFIED`** —
  see §7.1 for how to obtain it in one call.
- ⛔ **Never trust a `CaptureViewport` brightness reading.** It renders one frame before the eye
  adapts (`Research\CAPTURE_EXPOSURE_ARTIFACT.md`; AGENTS.md §4). Pin, and **read back**:
  `r.EyeAdaptation` off or `AutoExposureMinBrightness == AutoExposureMaxBrightness`, and
  `r.DefaultFeature.AutoExposure=False`. Confirm the frame is **not** `NEAR-BLACK-CHECK-FRAME`
  (the probe's `NEAR_BLACK_MEAN = 8.0` gate).
- Anti-aliasing pinned identically for all captures — a screen-space AA/TAA difference can *create*
  a periodic pattern, which is the H2 arm.

### 4.3 The sweep, and the numeric criterion

Set `K := K₀ · k` on the `MaterialExpressionConstant`, for **k ∈ {0.25, 0.50, 1.00, 2.50}**.
**Read the value back and print it after every set.** Recompile, capture, **re-read the slot array
per candidate** (not only at the end).

For each capture, run the existing estimator
(`_staging\build\park_ground_lattice_probe.py`, self-tested, all controls green) and record
**implied WORLD tile T** and **`max_sigma`**.

> ### Numeric criterion
>
> Let `T(k)` be the implied world tile, `T₀ = T(1.00)`, and `R(k) = T(k) / (10.000 / k)`.
>
> | reading | verdict |
> |---|---|
> | **`R(k) ≈ 1.0` for every k (within the control-derived tolerance `max(3.0 %, 1.5/period·100)`)** and **implied tile at k=0.25 falls outside the frame** | ✅ **H3 — the lattice IS the UV period.** `k=0.25` gives a 40 m tile over a 36 m frame ⇒ **zero tile boundaries in view**, so a structure that survives it cannot be the tile. |
> | **`T` flat across k** (ratios ≈ 1.0 *against each other*) | ⛔ **NOT H3.** Go to the H2 arm: `r.Shadow.Virtual.Enable 0`, then `r.Lumen.DynamicLighting.Enable 0`. |
> | **`max_sigma ≥ ~10` at baseline** | ⛔ **lines are screen-space**, not world-space (CONTROL A3: world lattices 2.1–2.9, screen artifacts 20–90, a ~7× gap). H2 — **without** the k-sweep at all. |
> | **no lines at any k** | *"no lattice measurable"* — **NEVER** *"the grid is fixed"*. Admissible only because CONTROL B proves the instrument on a flat frame first (`peaks=[] var=0.000`, luma mean exactly 100.0000). |

⛔ **Compare implied WORLD tile against `10.000/k`, never raw pixels** (§5.1 of the 10-04 doc): a raw
pixel ratio reads backwards, because foreshortening compresses successive intervals.

⛔ **Do NOT chase `k = 2.50`.** `park_geometry_gap_2026-10-04.md:478` ranks *"UV span 12 → 30
(4 m/tile)"* as *"Removes the single most visible artifact in the park. One number."* ⛔ **Measured:
a 4 m tile makes the lattice 2.5× DENSER.** That plan is backwards and should be struck.

### 4.4 The swap arm — only if the k-sweep says H3

`STEP 3` with `K` at baseline: swap `defaultMat` to the **textureless** material (§3), same camera,
same exposure, run the same estimator. **This is the only swap that answers the question.**

| reading | verdict |
|---|---|
| lattice gone | texture-period confirmed; §5 fix 1 or 2 |
| lattice unchanged | ⛔ **not the texture.** Look at the floor's actual material (an override, a decal, a BSP brush, or `Brush0` at byte 362 555), not at the mesh |

**Restore in `finally`**, with read-back. A restore failure must **return non-zero** — the earlier
version printed a warning and returned **0**, so a failed restore read as a pass.

### 4.5 Commit the evidence

`Saved\` is gitignored (AGENTS.md §4.1). ⛔ **A render nobody commits is a render that did not
happen.** Put the pair in `Research\evidence\` and commit both PNGs **and** the estimator's numbers.
Existing uncommitted predecessors — `Saved\shots\gridtest_asphalt_bright.png` (26.09 21:13:30),
`gridtest_metal_bright.png` (21:12:15), `gridtest_metal.png` (21:10:11), `gridfix_verdict.png`
(21:20:37), `final_gridfix.png` (21:49:48), `park_lattice_SELFTEST.txt` (04.10 23:15:53, and it is a
**base64 PNG**, not a log) — are **12 days stale, two asset generations old, and uncommitted.** Do not
quote them as current evidence; they predate the 07.10 re-import of both the mesh and the material.

---

## 5. Cheapest fix per cause, and its navmesh cost

⚠ **The navmesh receipt this project quotes is `441/441` on-mesh, `840/840` adjacency, `ISLANDS=1`**
(`_staging\nav_island_report.txt`, per AGENTS.md §2.4). ⛔ **Which fixes invalidate it is the point
of this table.** `bForceRebuildOnLoad=True` (`Config\DefaultEngine.ini:869`, per AGENTS.md §2.4)
forces a re-bake, so a stale navmesh is re-baked on load — but the *receipt* is then stale, not the
navmesh.

| cause | cheapest fix | what it invalidates | moves bounds? | navmesh receipt |
|---|---|---|---|---|
| **texture resolution** (⛔ already refuted, §2.2) | re-import at **2K** from `_staging\acg\Asphalt002_1K-JPG_pot/` | nothing — pixels only | ❌ **no** | ✅ **survives** |
| **UV layout / tiling period** (the live candidate) | edit the **`MaterialExpressionConstant`'s `R`** on `M_Asphalt002` — a single float, no re-import | nothing — shader-side only | ❌ **no** | ✅ **survives** |
| ⛔ …unless you instead re-author the UVs (`u = x/10` → `x/N`) | re-export the OBJ, re-import `SM_Ground_Park_Geo` | the asset; **§1.3's MD5 mismatch widens** | ⚠ **only if the mesh extent changes** | ⚠ **re-bake required; receipt void until re-measured** |
| **UV-wrap / sampler** (`TA_Wrap` is set, `CompressionSettings`/`Filter`/`MaxTextureSize` on the texture) | set the texture's `AddressX/Y = Clamp`, or drive the tile from a `TexCoord` with `SamplerType` | nothing | ❌ **no** | ✅ **survives** |
| **mesh normals / geometry** (⛔ already refuted, §2.4) | edit the mesh — but any edit that moves the surface **does** move bounds | **`PhysicsSize` 401378**, `Vertices` 4711, `Triangles` 8190, and the level bounds | ✅ **yes** | ⛔ **VOID — re-bake and re-measure 441/441, 840/840, ISLANDS** |
| **not the ground at all** (an override, a decal, `Brush0`) | find and clear the reference | whatever the reference is | depends | depends |

> ### ⭐ **The two leading fixes — the constant `R` and a re-import at 2K — cost nothing and leave
> the navmesh receipt intact.** Both are shader/asset-pixel changes. ⛔ **Only a mesh edit voids
> `441/441 / 840/840 / ISLANDS=1`**, and §2.4 says no mesh edit is warranted.

---

## 6. Retractions — instruments that failed in this session, and what they had already claimed

Recorded because the project's own rule is that a wrong pointer is worse than a wrong number: it
*looks* like evidence.

| instrument | what it claimed | why it was wrong |
|---|---|---|
| **FPropertyTag locator** (find `(nameIdx, 0)` then read the value inline) | `RelativeScale3D` serialised **5×**, `OverrideMaterials` **2×**, `RelativeLocation` **239×** in the level | **Semantic gate failed.** Decoding the Type index at those offsets gave `FogHeightFalloff` for a `RelativeScale3D` tag — incoherent. Cross-check: `StructProperty` (idx 172) occurs **2** times in 669 675 B, so no tagged property in this file pairs a name index with `(name, 0)`. **All those counts are coincidence matches in binary data. Retracted.** |
| **sort-based name-table locator** | `SM_Ground_Park_Geo: False`, `PlayerStart: False`, 186 entries | The table is not globally sorted (§1.1). Truncated at the `/Engine/…` block and reported a **false negative on a real reference**. Replaced by the printability-only parse (368 entries). |
| **header-layout assumption** (`FPackageFileSummary` field order) | `NameCount=371 / NameOffset=665` searched for and not found | The custom-version container does not serialise its count the way assumed; offset 24 reads `0xB2B92093`. **The summary was never parsed.** The name table was located structurally instead, with controls. |
| **`import`/`export` table scanner** | located `count=1` "tables" | Export/import tables carry **no on-disk self-count** (it lives only in the summary), so scanning for a count at the record start is invalid. Abandoned; the import list was obtained from name-table package paths instead (§1.4), which is sufficient for the "is it referenced?" question. |

ⓘ **Two `Get-Item` readings of the same file in one session disagreed** (670 033 B @ 05:30:17 vs
669 675 B @ 08:53:54, §0.2). Both are reported. Only the second was hashed.

---

## 7. `UNVERIFIED` — and exactly what closes each

| # | item | why it is open | closes by |
|---|---|---|---|
| **1** | ⛔ **H3 vs H2** — is the grid the UV period or a screen-space artifact? | §2 removes three causes; it does not choose between H3 and "the floor is not this mesh" | **one run of §4.3.** `park_lattice_findings_2026-10-04.md:474` |
| **2** | **`MaterialExpressionConstant`'s `R`** (the K of §2.6) | the value exists only in export data; the tag layout is not decoded (§6) | read it live at STEP 0 (§4.1) |
| **3** | **`PlayerStart_1` / `PlayerStart_PIEGate`'s exact transform** | §1.5 proves the actor and label exist; the float decode failed (§6). ⛔ **The documented `(−2500, 4400, 124)` reads 0 hits as a `float3` in the current `.umap`** — treat it as stale | one call: `unreal.EditorActorSubsystem.get_actor_label('PlayerStart_PIEGate')` → `get_actor_transform3d()`. Per §2.5, cross-check with a full census, not `find_actors(name=…)` |
| **4** | **`PZ_Open_Ground`'s transform** (esp. whether its scale is exactly 100) | §1.6 is consistent with 100 but `LevelBounds` includes `NavMeshBounds_Park`. `(100,100,100)` occurs **75×** in the level and `(1,1,1)` **0×**, but those are float3 pattern hits, not attributed to any actor (§6) | same call, label `PZ_Open_Ground` |
| **5** | ⛔ **which object references `WorldGridMaterial`** | §1.4: the level imports it, but `Brush0` (byte 362 555) explains that alone. **Not** evidence of a ground override | read `PZ_Open_Ground`'s component `OverrideMaterials` live |
| **6** | **whether the mesh geometry on disk is the OBJ analysed** | §1.3's MD5 mismatch | re-import from a known OBJ and compare `Vertices`/`Triangles` |
| **7** | **the editor viewport vFOV** | not measured; `park_lattice_findings_2026-10-04.md:302` shows ±10 % vFOV moves the absolute tile **2.4×** | measure 36.92 m of masonry against its screen width |
| **8** | **`PointLight_0..10`'s (x, y)** | not this lane's scope; 10-04 says it is closable today **without** the `Foliage` folder | run `ingest_gap_props.py`, read `:380-382` |
| **9** | **the 10 m period itself** | taken from the brief as the reported symptom; **this lane rendered nothing** | the capture in §4.3 prints the implied tile |
| **10** | whether `M_Asphalt002` **compiles** as its graph intends | the package lists `Multiply`+`Constant`; no render was taken | the capture in §4.3 |

---

## 8. Bottom line

1. **The ground's real slot is `defaultMat` → `/Game/Art/AC_Asphalt002/M_Asphalt002`**, read from the
   mesh's own LOD record (`SM_Ground_Park_Geo.uasset` byte 9 791/9 811/9 823). **The level has no
   override** — `M_Asphalt002` is absent from its name table. The three-way document disagreement is
   resolved: the binding lives in the mesh.
2. **Texture resolution ❌, texture seam ❌, mesh/normals ❌.** Each refuted with a measured number and
   a control. **The UV period is the only 10 m period in the pipeline** (`u = x/10 + 0.5`, exact to
   1e-9), at **0.9766 cm/texel**.
3. ⛔ **Do not run the test as briefed.** `M_MetalPlates006`'s normal map does not tile — it would
   manufacture the very grid being measured. **Swap to a textureless material**, or `M_Concrete002`.
4. **The decisive run has still never happened.** The probe exists, is self-tested, and has the
   numeric criterion (§4.3); what it lacks is this session's material slot, UV period and texel
   density — now supplied.
5. ⚠ **`L_ParkNight.umap` moved twice during this lane** (670 033 → 669 675 B). Hash the artifact
   before citing any offset in it.
6. ⛔ **Two of my own instruments produced confident false readings before failing their controls**
   (§6). Both retractions are recorded rather than quietly dropped.
