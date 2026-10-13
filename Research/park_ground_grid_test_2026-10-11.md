# Park ground grid — the definitive offline read, and the executable decisive test

**Session: 2026-10-12 (measurement window; artifacts carry 2026-10-11 mtimes).**
**Lane: READ-ONLY.** No editor, no build, no MCP, no `Content/**` write. Exactly one file
written (this one). Every number below is from a command run **in this session** against a named
artifact, or is marked `UNVERIFIED`.

This document supersedes the *inputs* to `Research\park_ground_grid_test_2026-10-07.md` (575
lines), which specified the test correctly but whose run never happened. It does **not** resolve
H3-vs-H2 — no render was taken, by rule. What it does: name the material from a
**tier-3 (exporter-written) record** with a proved instrument, refute three of the four causes
with arithmetic measured this session, disqualify the briefed swap target, and hand the run a
numeric criterion.

---

## 0. Artifact ledger — every number is tagged with the artifact it came from

| artifact | size (B) | mtime | sha256 (this session) | git state |
|---|---|---|---|---|
| `Content\GrandpaNight\Maps\L_ParkNight.umap` | **669 675** | 11.10.2026 **13:51:24** | `9e3c59680eb61f7599f44c27a1aa29663d3fa8fe2a8bb0eed96376edce2384b1` | **clean** at HEAD `de1ae58`; last commit to touch it `bd0f3e7` (2026-10-11 16:36:40), blob 669 675 B |
| `Content\Art\Park\SM_Ground_Park_Geo.uasset` | **188 044** | 11.10.2026 **13:51:22** | `629e572474ab2d40138d2a08cbfd2a22920d59679cbe2e97ee34c55960a01e2f` | ⛔ **DIRTY** (unstaged). Index blob `f448a651…` = **188 317 B**, sha256 `0a95cc4f…` — that is **HEAD's** copy |
| `Content\Art\AC_Asphalt002\M_Asphalt002.uasset` | **16 911** | 11.10.2026 13:51:20 | — | clean |
| `Content\Art\AC_MetalPlates006\M_MetalPlates006.uasset` | **17 403** | 11.10.2026 13:51:20 | — | clean |
| `_staging\geo\SM_Ground_Park_Geo.obj` | **689 351** | 26.09.2026 21:39:19 | — | untracked |
| `_staging\nav_island_report.txt` | 10 602 | 11.10.2026 13:51:29 | — | untracked |
| `_staging\build\park_ground_lattice_probe_analyse.txt` | 659 | 11.10.2026 13:51:28 | — | untracked |

⛔ **`L_ParkNight.umap` moved during the 10-08 lane** (`Research\park_ground_grid_test_2026-10-07.md:37-55`:
670 033 B @ 05:30:17 → 669 675 B @ 08:53:54). It has **not** moved again: this session's size and
sha256 reproduce that second artifact exactly. Re-hash before citing any offset in it.

⚠ **The mesh is dirty.** The 10-07 lane measured the same 188 044 B working tree, so its mesh
numbers stand; but the *committed* ground is a different 188 317 B blob. Both were opened this
session and the binding is identical in both (§2.3).

---

## 1. The instrument, and the controls it passed before any zero

Three tiers are kept apart, as the project's own trap demands:

| tier | what it is | strength |
|---|---|---|
| **name-table entry** | a string in `FPackageFileSummary`'s name map | **upper bound only** |
| **raw byte hit** | the ASCII string anywhere in the package | **weaker** — can hit data, not names |
| **exporter-written binding** | the `StaticMaterials` LOD record the *editor* wrote with the live object graph | **authoritative** |

### 1.1 The name-table parser (this session's)

Header field order was taken from the engine on this machine,
`…\UE_5.8\Engine\Source\Runtime\CoreUObject\Public\UObject\PackageFileSummary.h:61-318` and its
serializer `…\Private\UObject\PackageFileSummary.cpp:53-318`. **The summary is byte-unaligned after
the `PackageName` FString** (`PackageFileSummary.cpp:258`) — that is why every aligned scan for
`NameCount`/`NameOffset` in this project has failed. The parser was therefore made
**structural**: a contiguous run of `[int32 hash][int32 len][len bytes]`, gated on ASCII
printability and `0 < len ≤ 4096`, seeded from every 4-aligned offset in the first 2 600 B, best
run wins.

**Controls — all run, all passed, before any counting:**

| control | expected | measured |
|---|---|---|
| `L_ParkNight.umap` parse | clean run | **363 names, byte 776 → 10 536**, first three `/Script/NavigationSystem`, `/Script/PhysicsCore`, `AAA_park` |
| `M_Asphalt002.uasset` parse (a package that *must* import its own texture names) | clean run | **126 names, byte 704 → 4 113**; last six `…, T_Asphalt002_Color, T_Asphalt002_Normal, T_Asphalt002_Rough, Texture, TextureCollectionValues, TextureName` |
| **known-present asset in the map** | present | `SM_Ground_Park_Geo` → **name idx 314** (+ package path idx 191); `PlayerStart` → **293**; `Level` → **279**; `PersistentLevel` → **291**; `StaticMeshActor` → **356** |
| seed 665 (the 10-07 lane's offset) | a clean run | ⛔ **0 names** — their looser parse reported 368 entries from an offset that yields nothing under a printability gate. This session's 363 is the defensible count |

### 1.2 The trap, demonstrated and explained

`AGENTS.md` §2.5 records *"`AAA_Chain_01..06` reads 6 hits with no `.uasset` on the tree."* Measured
this session on `L_ParkNight.umap`:

| | count |
|---|---|
| raw ASCII bytes `AAA_Chain_01` … `AAA_Chain_06` | **1 each ⇒ 6 total** |
| **name-table entries matching `/AAA_Chain_0/`** | **0** |

⇒ **The six were a raw byte scan, not a name-table read.** Their instrument counted bytes that
never enter the name map and therefore cannot form an import. This is the trap operating, measured
in this session, on a claim inherited by this project.

---

## 2. THE ANSWER — the ground's real current material slot

### 2.1 The level does not, and cannot, override it

Raw-ASCII counts over the whole 669 675 B `.umap` (parser-independent):

| string | hits in `.umap` | hits in the mesh `.uasset` |
|---|---|---|
| `M_Asphalt002` | **0** | **4** @ 4370, 4587, **9847**, **9860** |
| `AC_Asphalt002` | **0** | **2** |
| `M_MetalPlates006` | **2** (name idx 184 path + 282 object) | **0** |
| `SM_Ground_Park_Geo` | **2** (name idx 191 path + 314 object) | **0** |
| `AAA_Chain_01..06` | 6 raw | 0 |

> An `FObjectImport` can only reference a name that exists in the importing package's name table.
> `M_Asphalt002` and `AC_Asphalt002` have **zero raw byte occurrences** in the level, therefore
> zero name entries, therefore **no import, therefore no override on the ground**.

The 10-07 brief's blocker — *"`M_Asphalt002` reads 0 hits in the current `.umap`"* — is the
correct reading of the wrong artifact. **The level never references the material, because the mesh
binds it internally.**

`M_MetalPlates006` **is** imported by the level, and the reason is measured, not guessed:
`Content\Art\Park\SM_Carousel.uasset` contains the ASCII `M_MetalPlates006` (**raw scan, this
session**) — it is the carousel's slot material. `M_Concrete002` likewise belongs to
`SM_Gazebo.uasset` and `SM_ParkWall.uasset`. `OverrideMaterials` exists as level name idx **133**,
so at least one actor overrides materials; which actor is **not** attributable from bytes (§7).

### 2.2 The authoritative binding — `SM_Ground_Park_Geo.uasset` byte 9791

Printable runs at those byte offsets, read this session:

| byte | text |
|---|---|
| **9 791** | `StaticMaterials` |
| **9 811** | `defaultMat,'/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002'>` |
| 9 879 | `Triangles` → 9 893 `8190` |
| 9 902 | `UVChannels` |
| 9 923 | `Vertices` → 9 936 `4711` |

> ### ⇒ **`SM_Ground_Park_Geo` has exactly one material slot, named `defaultMat`, bound to `/Game/Art/AC_Asphalt002/M_Asphalt002`.**

That record was written by the exporter while the object graph existed — **tier 3**. It cannot be
a stale name. The mesh's name table (148 entries, byte 860 → 4 708) contains exactly **four**
`M_`-matching strings: the asphalt package path, the mesh's own path, `M_Asphalt002`, and
`SM_Ground_Park_Geo`. **`M_MetalPlates006` occurs 0 times.**

### 2.3 The slot is the same in HEAD — so the dirty diff is not a material change

| | on disk (dirty) | HEAD blob (188 317 B) |
|---|---|---|
| `StaticMaterials` | 9 791 | 10 064 |
| `defaultMat` | 9 811 | 10 084 |
| `M_Asphalt002` (LOD record) | 9 847 / 9 860 | 10 120 / 10 133 |
| name tables | **identical, 148 entries, 0 diffs** | identical |
| the 273-byte difference | 273 bytes removed from somewhere **before** byte 11 266 — every later offset shifted by exactly 273 | — |

> The mesh is dirty, but **the material slot is unchanged**. Do not "fix" the diff before the swap
> run; do not assume the dirty state is the defect either.

### 2.4 `actor scale 100` — measured, not inherited

- `BuildScale3D` is present (name-table entry 25). Three consecutive `float32 = 1.875` (each
  `0x3FF00000`) sit at byte **11 396** on disk (HEAD: 11 669) ⇒
  **`BuildScale3D = (1.875, 1.875, 1.875)`**.
- `_staging\nav_island_report.txt:36` — `island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]`
  on a 21×21 grid at step 600 cm (`:32-33`), i.e. the navigable ground is a square about
  **±6 000 cm**. The lattice below measures ±60 m (§3.1), and 60 m × 100 (actor scale) = 6 000 cm.
  ✔ Consistent with **actor scale 100**, corroborated by an independent measurement.

---

## 3. CAUSE VERDICT — measured this session on `_staging\geo\SM_Ground_Park_Geo.obj`

4 225 vertices / 4 225 UVs / 4 225 normals / 8 192 faces. ⚠ The mesh asset's recorded source
`FileMD5` does not match this OBJ (`park_ground_grid_test_2026-10-07.md:125-138`), so every
geometry number is an **upper bound on a near neighbour** — still decisive, because a 10 m
periodicity in the height field would have to be invented, and §3.3 shows it is not.

### 3.1 The lattice and the UV

| quantity | measured |
|---|---|
| unique X / unique Y | **65 / 65** ⇒ 65×65 lattice, 4 225 = 65·65 ✔ |
| X step / Y step | **{1.875}** (a single value) ⇒ **187.5 cm cells**, not 100 cm ✔ |
| X range / Y range | **−60.000000 … +60.000000** ⇒ **120 m** |
| unique Z | **1 501** ⇒ a displaced surface, not a plane |
| Z range | −0.151100 … +0.071300 ⇒ **22.24 cm** peak-to-trough |
| UV range | u ∈ [−5.5, +6.5], v ∈ [−5.5, +6.5] ⇒ **span exactly 12.000000** |
| **UV fit** | **`u = 0.100000000·x + 0.500000000`**, **`v = 0.100000000·y + 0.500000000`**, **max residual 0.000000000000 over all 4 225 verts** |

> ### ⇒ **One UV tile = exactly 10.000 m of mesh; 12 tiles across the 120 m ground.**

### 3.2 Texel density

All seven textures under both materials read `SizeX = SizeY = 1024` from the `T_*_*.uasset`
interchange data (offsets: asphalt Color 26 479, Normal 16 398, Rough 19 282; metal-plates Color
14 001, Normal 14 591, Rough 21 128, Metalness 16 040).

```
one UV tile   = 10.000 m = 1000 cm, carrying 1024 texels
texel density = 1000 / 1024 = 0.9766 cm/texel
whole ground  = 12000 cm = 12 x 1024 = 12288 texels  ->  same 0.9766 cm/texel
```

> ### ⇒ **≈1 texel per centimetre. Texture resolution is NOT the cause.** A resolution defect
> produces blur and mip mush, never a hard periodic lattice. At 0.9766 cm/texel the texture is
> *over*-dense: at a 10 m ground distance with ~60° vFOV and 1920 px, one screen pixel covers
> ≈6 mm, i.e. **1 texel ≈ 0.16 px** — the texture is always in its **mip chain**, never at native
> resolution. That is a fact the cause list must carry into the test (§4.3).

`T_Asphalt002_Disp` (632 682 B) exists on disk and is **not** bound by `M_Asphalt002` — no
parallax-artifact arm.

### 3.3 Mesh / normals — refuted twice

**Commensurability.** The lattice is 1.875 m; **10 ÷ 1.875 = 5.333…, not an integer.** A
lattice-aligned artifact *cannot* produce a 10 m grid — it would have to appear at 1.875 m,
3.75 m, 5.625 m… or smear.

**Height-field spectrum.** `rfft2` of the mean-removed 65×65 Z grid; mean |F| over non-DC bins =
**0.4420**.

| period | bin | \|F\| |
|---|---|---|
| 30.5 m / 1.9 m | r=64,c=2 | 47.70 |
| 30.5 m | r=1,c=2 | 47.68 |
| **10.156 m / 20.31 m** | r=6,c=6 | 25.73 |
| **the 10 m bin** | **k=12** | **0.0416** — **9.4 % of the mean bin, 0.1 % of peak** |

> **The height field carries no 10 m component.** A normals/geometry artifact at the observed
> period would require one.

### 3.4 What is visible in an actual ground render — measured

`Saved\shots\gm_asphalt.png` (26.09.2026 23:41:21, 753×544), ground band rows 326–533, cols
135–617. 1-D row/column-mean autocorrelation returns **r = 0.000** — the seams are **diagonal in
screen space**, so a 1-D estimator is blind to them (this is why the probe's own CONTROL C exists).
A **2-D autocorrelation** on the same band returns its strongest local maxima as **negative**:

```
r = 25.0 px  dy=  0 dx=-25   peak = -0.278
r = 26.1 px  dy= -2 dx=-26   peak = -0.279
r = 27.0 px  dy=  0 dx=+27   peak = -0.278
r = 28.1 px  dy= +2 dx=+28   peak = -0.279
```

⇒ **an anti-correlated (chess) structure with a ~26–28 px square spacing in the near band.** Two
facts follow: (a) adjacent tiles are *opposite* in brightness, which a tileable texture with a
correct UV transform should not produce; (b) the estimator for the decisive run must be **2-D /
directional, not a 1-D profile**.

### 3.5 The verdict

| candidate cause | verdict | evidence |
|---|---|---|
| texture **resolution** | ❌ **REFUTED** | 0.9766 cm/texel; ~1 texel per cm, always minified (§3.2) |
| **UV-wrap / tiling period** | ✅ **the only surviving 10 m period in the pipeline** | `u = 0.1x + 0.5` exact (§3.1) |
| **mesh / normals / geometry** | ❌ **REFUTED** | 10/1.875 = 5.3333 non-integer; 10 m FFT bin at 9.4 % of mean (§3.3) |
| ⛔ **`M_MetalPlates006` as the swap target** | ❌ **DISQUALIFIED** | it is `SM_Carousel`'s slot material, 0 hits in the ground mesh (§2.1) |

> ### VERDICT: the grid is a **UV-tiling-period artifact**. Texture resolution and mesh/normals
> are refuted with measured numbers and controls.
>
> ⛔ **Two riders, stated because a verdict that claims more than it measured is this project's
> recurring failure:**
> 1. The 26–28 px near-band spacing is a **pixel** period on a **26.09 render with no pinned
>    camera**. It corroborates "a ground lattice is visible"; it does **not** establish 10 m.
> 2. ⛔ **H3 (the period is the UV tile) vs "the visible floor is not this mesh's material at all"
>    remains OPEN.** The asphalt textures are verifiably tileable (`park_ground_grid_test_2026-10-07.md:272-289`,
>    seam_ratio 0.864–0.968 against a 1.346 positive control), so a *correctly rendered* 10 m
>    tiling of them should show **no** chess pattern. The observed chess pattern's contrast must
>    come from something the seam test cannot see — **mip transition, anisotropic filtering, the
>    material graph**, or **a screen-space/TAA construct** — and §4 is the only thing that
>    separates them.

### 3.6 The material multiplies the UVs, and `UTiling` is not the number

`M_Asphalt002.uasset` (16 911 B) name-table raw counts, this session:

| string | hits |
|---|---|
| `MaterialExpressionConstant` / `MaterialExpressionMultiply` / `MaterialExpressionTextureCoordinate` / `MaterialExpressionTextureSample` | **1 each** |
| `UTiling` / `VTiling` / `Tiling` / `AddressX` / `TextureSampleParameter2D` | **0** |

⇒ the graph is a `TextureCoordinate` fed through a multiply into the sampler. **The tiling factor
`K` rides on the `MaterialExpressionConstant` node, not on a `UTiling`/`VTiling` property.** Its
value is **`UNVERIFIED`** from bytes (§7.2). The effective tile is therefore **10.000 ÷ K metres**
and the texel density is **100·(10/K)/1024 cm/texel**. **Do not assume K = 1** in the arithmetic.

---

## 4. THE TEST — executable spec, numeric criterion

Preconditions (§4.0), read verbatim from `Research\park_ground_grid_test_2026-10-07.md:400-408`:
build green via `_staging\rebuild_and_launch.ps1` (never a hand-rolled UBT call); **re-hash
`L_ParkNight.umap` before and after** (it moved once mid-lane on 10-08); editor lane single-owner.

### 4.1 STEP 0 — read before you mutate (the abort gate)

1. Read `PZ_Open_Ground`'s `StaticMeshComponent` slot array **verbatim**. Expected, per §2.2:
   `defaultMat → /Game/Art/AC_Asphalt002/M_Asphalt002`. **Anything else ⇒ STOP**, void every
   conclusion below.
2. Read the `MaterialExpressionConstant` **`R` value** = K (§3.6). The 10-07 probe's abort gate
   looks for a reachable `UTiling` float and will **fail** — §3.6 proves that property does not
   exist. Read `R` instead.
3. Read which `TextureSample` feeds `BaseColor` / `Normal` / `Roughness`.
4. Read back **every** cvar to be pinned, printing `NO-OP`/`NOT-FOUND` for misses:
   `r.AntiAliasingMethod`, `r.EyeAdaptation`, `r.DefaultFeature.AutoExposure`,
   `r.Shadow.Virtual.Enable`, `r.Lumen.DynamicLighting.Enable`, `r.DLSS.Enabled`,
   `r.Streaming.PoolSize`. ⛔ `r.DefaultFeature.AntiAliasing` is **not a console variable on this
   build** — do not chase it.

### 4.2 Pin the camera — to the labelled actor, read live

- Actor **`PlayerStart_1`**, label **`PlayerStart_PIEGate`**. Both verified present this session:
  `PersistentLevel.PlayerStart_0` @ byte **99 242** and `PersistentLevel.PlayerStart_1` @ byte
  **345 051** (soft-path strings), and the `ActorLabel` FString `PlayerStart_PIEGate` @ byte
  **383 830**, length field `20` = 19 chars + NUL, preceded by the adjacent label `PS_Ignat`
  @ 383 565. ⚠ Which path belongs to which label is **file-order inference, not proof** —
  obtain it live (§7.3).
- ⛔ **Never inherit a transform.** The documented `(−2500, 4400, 124)` is not a float-triple in
  the current `.umap`. One call closes it:
  `unreal.EditorActorSubsystem.get_all_level_actors()` → filter on the label →
  `get_actor_transform3d()`. Per AGENTS.md §2.5, **never** use `find_actors(name=…)`, which filters
  on label and has already failed toward manufacturing work.
- Camera offset, then fixed for every capture: eye height **164 cm**, pitch **−25°**, yaw fixed.
- ⛔ **Exposure.** `Research\CAPTURE_EXPOSURE_ARTIFACT.md`: `CaptureViewport` renders one frame
  before the eye adapts, so brightness from it is meaningless. Pin `r.EyeAdaptation` **off** *or*
  `AutoExposureMinBrightness == AutoExposureMaxBrightness`, *and* `r.DefaultFeature.AutoExposure=False`,
  then confirm the frame is not the probe's `NEAR_BLACK_MEAN = 8.0` gate.
- Anti-aliasing pinned identically for all captures — an AA/TAA difference **can create** a
  periodic pattern. That is the H2 arm.
- Record vFOV. The probe flags it as an ASSUMPTION and ±10 % moves the implied absolute tile
  **2.4×** (`park_ground_grid_test_2026-10-07.md:549`).

### 4.3 The sweep and the numeric criterion

Instrument: `_staging\build\park_ground_lattice_probe.py` (204 639 B). ⛔ **Read this first:**
`_staging\build\park_ground_lattice_probe_analyse.txt:1` — **"captures found: 0 (SELFTEST
artefacts excluded)"**, and the file refuses a verdict from an empty array. The probe is
**self-tested and has never been given a capture**; that is the whole reason this test keeps being
re-specified. Its controls, all PASS: A, A2 (recovers a known chirp to 2.91 %), A3 (world lattices
≤ 2.9 max_sigma vs screen artifacts 20–90), B, C, D, L.

Set `K := K₀ · k`, **k ∈ {0.25, 0.50, 1.00, 2.50}**, reading the value back after every set.
Capture, run the estimator, record **implied WORLD tile T** and **max_sigma**.

> ### Numeric criterion
>
> Let `T(k)` be the implied world tile, `T₀ = T(1.00)`, `R(k) = T(k) / (10.000 / k)`.
>
> | reading | verdict |
> |---|---|
> | **`R(k) ≈ 1.0` for every k** (within the control-derived tolerance `max(3.0 %, 1.5/period·100)`) and the implied tile at `k=0.25` falls **outside the frame** | ✅ **H3 — the lattice IS the UV period.** k=0.25 gives a 40 m tile over a ~36 m frame ⇒ **zero boundaries in view**; anything surviving it cannot be the tile. |
> | `T` **flat across k** (ratios ≈ 1.0 against each other) | ⛔ **not H3.** H2 arm: `r.Shadow.Virtual.Enable 0`, then `r.Lumen.DynamicLighting.Enable 0`. |
> | `max_sigma ≳ 10` at baseline | ⛔ **screen-space**, without the sweep at all (CONTROL A3: ≤ 2.9 world, 20–90 screen). |
> | no lines at any k | *"no lattice measurable"* — **never** *"the grid is fixed"*. Admissible only because CONTROL B proves the instrument on a flat frame first. |

⛔ **Two instrument notes that will otherwise cost the run:**
- The seed interval is a **nearest-pair** estimate, but the tile must come from
  **`fit_depth_family()`**. The probe's own CONTROL A2 states the intervals are a **decaying
  chirp**, so autocorrelation cannot find a period; its self-test fixture at tile 10 m gives
  nearest pair 85.1 px predicted / **86.0 px measured**, intervals `[86, 28, 14, 9, 7]`. Compare
  the implied **WORLD** tile against `10.000/k`, never raw pixels.
- §3.4 shows the real seams are **diagonal**; a 1-D column/row mean returns r = 0.000 on a frame
  that has an unmistakable chess structure. Use a 2-D / directional estimator.

⛔ **Do not chase k = 2.50.** `Research\park_geometry_gap_2026-10-04.md` ranks *"UV span 12 → 30
(4 m/tile)"* as removing the most visible artifact. **Measured: it makes the lattice 2.5×
DENSER.** That plan is backwards and should be struck.

### 4.4 The swap arm — only if §4.3 says H3, and never with `M_MetalPlates006`

`M_MetalPlates006` is **not** the ground's material and is not a valid target: its Normal map has a
4.25× wrap discontinuity (`park_ground_grid_test_2026-10-07.md:366-381`), so swapping to it would
**manufacture** the very grid being measured and read as a false *"grid persists"*.

⭐ **Swap to a textureless constant-colour material.** It has no period, so it cannot confound the
result; a surviving grid is then decisive in the opposite direction. If a texture swap is wanted
for confirmation, `M_Concrete002` is the in-tree choice (already imported by the level, so zero new
dependencies). Restore in `finally` **with read-back**, and return **non-zero** on restore failure
— an earlier version returned 0 after a failed restore, so a failed restore read as a pass.

### 4.5 Commit the evidence

`Saved\` is gitignored; a render nobody commits did not happen. Put the pair plus the estimator's
numbers in `Research\evidence\`. The four predecessors `Saved\shots\{gridtest_metal,
gridtest_metal_bright, gridtest_asphalt_bright, gm_asphalt}.png` and
`final_gridfix.png` are **12–15 days stale, two asset generations old, and uncommitted** — this
session read them as *corroboration that a chess structure exists*, **not** as current evidence.
`gridfix_verdict.png` (26.09 21:20:37) is visually identical to `gm_asphalt.png` (23:41:21), so no
fix landed that day.

---

## 5. Cheapest fix per cause, and its navmesh cost

The receipt quoted across the project is `_staging\nav_island_report.txt:32-36`:

```
GRID 21x21 step=600cm on-mesh=441/441 (100%)
GRID adjacency: 840 tried, 840 linked (100%)
ISLANDS=1 sizes=[441]
threat 0cm from grid sample; its island holds 441 samples
  island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]  <== CONTAINS THREAT
```

⛔ **The 21×21 grid method in that file is the receipt. The pathfinder is not:** AGENTS.md §2.5
records `find_path_to_location_synchronously` linking **0/840** grid-adjacent pairs *in the park*,
so any island count derived from it is an artefact. Re-measure with §32-36 after any geometry
change.

| cause | cheapest fix | what it invalidates | moves bounds? | navmesh receipt |
|---|---|---|---|---|
| **texture resolution** (⛔ refuted, §3.2) | re-import at 2K from `_staging\acg\Asphalt002_1K-JPG_pot\` | nothing — pixels only | ❌ no | ✅ **survives** |
| **UV tiling period / K** (the live candidate) | edit the **`MaterialExpressionConstant`'s `R`** on `M_Asphalt002` — one float, no re-import | nothing — shader-side only | ❌ no | ✅ **survives** |
| UV-wrap / sampler | set `AddressX/Y = Clamp`, or drive the tile from a `TexCoord` node | nothing | ❌ no | ✅ **survives** |
| ⛔ **re-author the UVs** (`u = x/10` → `x/N`) | re-export the OBJ, re-import `SM_Ground_Park_Geo` | the asset; §1.3's MD5 mismatch widens | ⚠ only if the extent changes | ⚠ **re-bake; receipt void until re-measured by §32-36** |
| **mesh normals / geometry** (⛔ refuted, §3.3) | edit the mesh — any edit that moves the surface moves bounds | `Vertices` 4711, `Triangles` 8190, `PhysicsSize`, the level bounds | ✅ **yes** | ⛔ **VOID — re-bake and re-measure 441/441, 840/840, ISLANDS** |
| not the ground at all | find and clear the reference (override, decal, BSP `Brush0` @ byte 362 555) | whatever the reference is | depends | depends |

> ### ⭐ **The two leading fixes — the constant `R`, and a 2K re-import — cost nothing and leave
> the navmesh receipt intact.** Both are shader/asset-pixel changes. **Only a mesh edit voids
> `441/441 / 840/840 / ISLANDS=1`**, and §3.3 says no mesh edit is warranted.

---

## 6. Instruments that failed in this session, and what they claimed

Recorded per the project's rule: a wrong pointer is worse than a wrong number, because it reads
as evidence.

| instrument | claim | why it was wrong |
|---|---|---|
| **aligned 4-byte header scan** for `NameCount`/`NameOffset` | `NameCount=129 / NameOffset=554` parsed and would have reported a wrong table | The `FPackageFileSummary` is **byte-unaligned after `PackageName`** (`PackageFileSummary.cpp:258`). 4-aligned offsets land inside FString bodies. Replaced by the structural, printability-gated parse (§1.1) |
| **`FObjectExport`/`FObjectImport` stride-16 scanner** | 28-entry "import table" @ 4230 in `M_Asphalt002.uasset` | Spurious: the same byte pattern is produced by *tagged-property* `(nameIdx, instanceNum)` pairs in export data. False matches resolved to incoherent class/object pairs. **Abandoned**; the binding was obtained from the tier-3 LOD record instead |
| **1-D row/column autocorrelation** on the ground render | `r = 0.000`, i.e. "no lattice" on a frame with an unmistakable chess structure | The seams are diagonal in screen space. Replaced by 2-D autocorrelation, which found the anti-correlation at 25–28 px (§3.4) |
| **fixed-step float scan** on the mesh `.uasset` | no arithmetic runs ⇒ "no geometry readable" | Correct but too weak: vertex data in this package is not stored as plain float32 or half-float arrays at constant stride; 74 degenerate (all-zero) runs and 11 half-float artefacts were all that matched. Recorded as an **instrument limit**, not a claim about the geometry |

---

## 7. `UNVERIFIED` — and exactly what closes each

| # | item | why open | closes by |
|---|---|---|---|
| **1** | ⛔ **H3 vs H2** — is the grid the UV tile, mip/aniso contrast, or screen-space? | §3 refutes 3 causes, does not choose | **one run of §4.3** |
| **2** | **`MaterialExpressionConstant`'s `R`** (= K) | value lives only in export data; no tagged-property decode | read live at STEP 0 (§4.1) |
| **3** | **which `PlayerStart` owns the label `PlayerStart_PIEGate`**; both actors' transforms | byte file-order inference only (§4.2). ⛔ The documented `(−2500, 4400, 124)` is not a float triple in the current `.umap` | one `EditorActorSubsystem` call + transform read-back |
| **4** | **which actor's `OverrideMaterials` holds `M_MetalPlates006`** | the level name table has `OverrideMaterials` (idx 133) and the material, but attribution needs the object graph. `SM_Carousel` having it as its slot material is strong, not decisive | read the component arrays live |
| **5** | **`PZ_Open_Ground`'s actor scale is exactly 100** | §2.4 corroborates (BuildScale3D 1.875 × 100 = 6000 cm vs island ±5928 cm) but the navmesh island is an AABB of a baked grid, not the actor | live transform read-back |
| **6** | **whether the OBJ analysed is the shipped mesh** | the asset's recorded `FileMD5` ≠ the OBJ's MD5 | re-import from a known OBJ and compare `Vertices`/`Triangles` |
| **7** | **the editor viewport vFOV** | the probe flags it as an ASSUMPTION; ±10 % moves the absolute tile **2.4×** | measure 36.92 m of masonry against screen width |
| **8** | **the 10 m period itself** | taken from the UV fit (§3.1) and the prior symptom; **this lane rendered nothing** | §4.3's capture prints the implied tile |
| **9** | **whether `M_Asphalt002`'s graph compiles as intended** | package lists `Multiply` + `Constant`; no render | §4.3's capture |
| **10** | **`L_ParkNight.umap`'s current ground actor roster** | 10-08's census (314 actors) predates the 10-11 re-save | one `list_actors` census, with the label trap excluded |

---

## 8. Bottom line

1. **The ground's real slot is `defaultMat` → `/Game/Art/AC_Asphalt002/M_Asphalt002`**, read from
   the mesh's own exporter-written LOD record (`SM_Ground_Park_Geo.uasset` bytes **9791 / 9811 /
   9847**). **The level cannot override it** — `M_Asphalt002` and `AC_Asphalt002` have **zero raw
   byte occurrences** in `L_ParkNight.umap`. The three-way document disagreement is resolved: the
   binding lives in the mesh.
2. **`M_MetalPlates006` is disqualified twice**: 0 occurrences in the ground mesh (it is
   `SM_Carousel`'s slot material), and its Normal map does not tile — swapping to it would
   **manufacture** the grid being measured.
3. **Texel density 0.9766 cm/texel** (10.000 m tile ÷ 1024 texels). **Texture resolution ❌.**
   **Mesh/normals ❌** (10 ÷ 1.875 = 5.3333 non-integer; the 10 m FFT bin is 9.4 % of the mean).
   **The UV tiling period is the only surviving 10 m period in the pipeline.**
4. ⛔ **The briefed test is right in shape, wrong in target and wrong in estimator**: swap to a
   **textureless** material, not `M_MetalPlates006`; and the tile must come from
   `fit_depth_family()` on the chirp, not from nearest-pair autocorrelation, and not from a 1-D
   profile (§6).
5. ⛔ **The run has never happened, and the instrument says so itself**
   (`park_ground_lattice_probe_analyse.txt:1`: *captures found: 0*). Its controls pass; it has never
   been given a capture. §4 is what it needs.
6. **`SM_Ground_Park_Geo.uasset` is dirty** (188 044 B on disk vs 188 317 B at HEAD). The material
   slot is **identical in both** — the 273-byte diff removes bytes from before byte 11 266 and
   changes nothing about the binding.
7. ⚠ **`L_ParkNight.umap` is 669 675 B, sha256 `9e3c5968…`, clean at `de1ae58`.** It moved once on
   10-08 and has not moved again. **Re-hash before citing any offset in it.**
