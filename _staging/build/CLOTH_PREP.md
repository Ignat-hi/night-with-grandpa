# CLOTH_PREP — extracting `GN_Cloth` into its own cloth object (todo #9, outcome "no cloth asset")

**Date:** 2026-09-27 · **Mode:** headless Blender only (`--background --factory-startup`).
**Script:** `E:\GNight\_staging\blender\prep_cloth.py` (stages `recon | unwrap | build | renders | verify`)
**Blender:** 5.2.1 LTS. No GUI, no Unreal Editor, no MCP `:8000`, no build, no blendai bridge.

**Source (read-only):** `E:\GNight\Art\WIP\GN_Endo_v45_ClothFixed.blend` (5 821 983 B)
**Created:** `GN_Endo_v46_ClothPrep.blend` (10 052 830 B) · `out\GN_Cloth_Source.obj` (2 070 545 B) ·
`out\GN_Cloth_Source.fbx` (4 431 900 B) · `preview\cloth_*.png` (9) · `preview\cloth_pins.json`

**v44 and v45 untouched** — measured before and after every stage: v44 = 1 243 260 B, v45 = 5 821 983 B,
unchanged. v46 is the only new `.blend` under `Art\WIP`.

---

## 0. HEADLINE — the cloth slot is NOT one sheet

The single most consequential finding of this pass, and it is new:

> **The `GN_Cloth` material slot contains THREE disconnected sheets, not one hood+cloak.**

Measured on the face-adjacency (dual) graph of the cloth region, 2026-09-27:

| # | sheet | faces | verts | area m² | boundary edges | z range (m) | rides |
|---|---|---|---|---|---|---|---|
| 0 | **CLOAK** | 19 880 | 10 330 | 2.7168 | **824** | 0.127 … 1.440 | `pelvis` 5741, `clavicle.R` 1278, `clavicle.L` 1274, `spine_01` 1007, +3 |
| 1 | **HOOD** | 12 744 | 6 372 | 0.4066 | **0** | 1.474 … 1.896 | `head` 3873, `clavicle.L` 1178, `clavicle.R` 1177, `neck` 144 |
| 2 | **ORPHAN** | 14 | 16 | 0.0002 | 16 | 0.133 … 0.142 | `pelvis` 16 |

Total 32 638 faces / 3.1236 m². Three consequences, all of which change the plan:

1. **The hood is a CLOSED SHELL — 0 boundary edges.** It has no free rim anywhere. It is not a
   hanging sheet; it is a sealed dome. `HOOD_FIX.md` measured "0 boundary edges above z = 0.28"
   and read that as a *good* thing (it proved the apex was not a hole). It is also, read the other
   way, the reason the hood cannot be a draped cloth pattern: there is nothing to hang it from.
2. **The hood and the cloak share no vertices.** All 840 cloth boundary edges belong to the cloak
   (824) and the orphan (16); none belong to the hood. The hood "sits on" the collar by coincidental
   proximity, not by a weld. The spec's "one asset, two patterns" plan is right about the count and
   wrong about the interaction: the two patterns cannot share a solver attachment point, because there
   is no shared geometry to hang it from.
3. **There is a 14-triangle orphan** 0.6 cm²… measured 0.0002 m² = **0.2 cm²**, riding `pelvis`, floating
   at z 0.133–0.142 near the hem at x≈0.185–0.208, y≈0.185–0.195. It will flap on its own or must go.

Confirmed visually: `cloth_front.png` / `cloth_3q.png` show a **visible gap between the hood's lower
rim and the cloak's collar band** — that gap is the face opening, and the two pieces genuinely do not
touch.

---

## 1. Extraction — `GN_Cloth_Source` (the single most important step)

Succeeded. `GN_Cloth` is now its own object, with everything the brief asked to preserve.

| property | value |
|---|---|
| object | `GN_Cloth_Source`, parented to `GN_Endo` |
| **vertices** | **16 715** |
| edges | 49 377 |
| **polygons / triangles** | **32 638 / 32 638** (all triangles; the source cloth region is all triangles) |
| **material slots** | **1** — `GN_Cloth`, `material_index = 0` on every face |
| **skin clusters (bones with weight > 0)** | **8** |
| clusters | `pelvis` 5754, `head` 3873, `clavicle.R` 2455, `clavicle.L` 2452, `spine_01` 1007, `spine_02` 596, `spine_03` 434, `neck` 144 → **sums to 16 715** |
| vertex groups written | **24** (23 source bone groups + `GN_ClothPin`) |
| empty groups | 15 (`jaw`, both arms/forearms/hands/fingers, both thighs/shins/feet) — written empty on purpose, so the 24-bone contract survives |
| modifier | `GN_Armature` (ARMATURE) → `GN_Endo`, copied `use_vertex_groups` / `use_bone_envelopes` / `use_deform_preserve_volume` / `invert_vertex_group` from the source |
| **weight mismatches vs source** | **0** (every non-zero source weight reproduced to < 1e-6) |
| bbox z | `[0.127282 … 1.895648]` — **bit-identical to the source cloth region** (Δ = 0.000000 m) |
| uv layers | 2 (see §4) |

**Skin-cluster count is 8, not 24.** The brief asked to preserve "all 23 vertex groups with their exact
weights" — done, all 23 exist — but 15 of them have no cloth vertex, so the FBX emits **8** skin
clusters, not 24. The FBX still contains all **24 bone names** (§5), which is what the brief's
"the existing `GN_Grandpa_Skeleton` and its 24 names survive" clause is actually about.

Extraction did **not** change the silhouette, the 24 bones, or any weight. It added one object and
removed nothing.

---

## 2. Slivers and the `GN_ClothPin` group

### 2.1 The brief's numbers, corrected against disk

| brief said | measured on v46 / v45 from disk | verdict |
|---|---|---|
| min apex edge **0.0765 mm** | **0.113 mm** — and **0** edges below 0.10 mm anywhere in the cloth | the 0.0765 mm figure is the *pre*-`remove_doubles` value; the fix holds |
| median edge **2.15 mm** | **16.107 mm** for the whole cloth; **2.151 mm** is the median of the *apex cap only* (z > 1.84) | the brief's median is an apex-restricted figure |
| stiffness ratio **750 : 1** | **407 : 1** whole cloth (max 46.02 mm / min 0.113 mm); **266 : 1** apex-only (30.12 / 0.113) | overstated, same cause |
| "60 mm sliver triangles" | widest sliver faces measure **28.4 mm** long edge against a **0.13 mm** short edge | ~2× over-read; a triangle's "width" was read as its edge |

Whole-cloth edge distribution, 97 914 edges:

```
min 0.000113  p01 0.000733  p05 0.001667  median 0.016107  p95 0.038245  max 0.046024
< 0.10 mm : 0        < 0.15 mm : 44       < 0.20 mm : 256      < 0.50 mm : 802
< 1.00 mm : 1388     < 2.00 mm : 6626     < 10.0 mm : 32261
```

> **Note for the cloth-asset plan:** the render mesh's *median* edge is 16.1 mm, so the
> `chaos_cloth_setup_spec` §1.3 sim target of a **2 cm** grid is essentially 1 : 1 with the render
> mesh, not a decimation. The sim sheet would be no coarser than what already exists.

### 2.2 Pin criterion — chosen from measured data, not guessed

`recon` printed the full candidate table (6 min-edge thresholds × 4 aspect ratios). The counts are
stable and converge: `T<0.3 mm & r>50`, `T<0.5 mm & r>50` and `T<0.3/0.5 mm & r>100` all give
**285 faces / 380 vertices**. The chosen criterion sits just outside that stable core:

> **a cloth triangle is a sliver when `shortest edge < 0.50 mm` AND `longest/shortest > 20`**

| | |
|---|---|
| sliver faces | **375** |
| **affected vertices** | **481** |
| `GN_ClothPin` weight | **1.0** on all 481 (verified from disk: the only weight present is 1.0) |
| dominant bone | **`head` 481 / 481 = 100 %** |
| bbox | x `[−0.0327 … 0.0361]` (68.8 mm) · y `[0.0393 … 0.0821]` (42.8 mm) · z `[1.8712 … 1.8956]` (24.4 mm) |
| full list | `preview\cloth_pins.json` — every vertex with its source index, coordinate and full weight dict |

Six highest pinned vertices (all `head` = 1.0):

```
v1950   (-0.0213, 0.0570, 1.8956)     v10957  (-0.0213, 0.0567, 1.8956)
v6189   (-0.0212, 0.0564, 1.8956)     v15725  (-0.0211, 0.0561, 1.8956)
v1951   (-0.0211, 0.0557, 1.8956)     v10959  (-0.0210, 0.0555, 1.8956)
```

Worst five slivers, for the record:

```
f30242  min 0.11307 mm  max 23.087 mm  r 204.2   z 1.8767..1.8901
f30247  min 0.11367 mm  max 23.136 mm  r 203.5   z 1.8767..1.8901
f30249  min 0.11416 mm  max 23.187 mm  r 203.1   z 1.8767..1.8900
f30767  min 0.11462 mm  max 20.092 mm  r 175.3   z 1.8752..1.8901
f30202  min 0.12645 mm  max 28.365 mm  r 224.3   z 1.8745..1.8905
```

No retopology was attempted, and none is needed — this is a settings/authoring problem.

### 2.3 What the pins look like — `cloth_pins_apex.png`

The 481 vertices are **not** a blob. They form **4–5 ribbons that run along the crests of the
knife-edge blades** of the hood's crown, plus one lower arc on the left blade. The apex is a crown
of 4–5 blades radiating from the V-valley, and the slivers — hence the pins — are exactly the
triangles bridging blade to blade. Pinning those four ribbons makes the whole crown rigid; everything
below them stays free. `cloth_pins_front.png` confirms the criterion picked up **nothing** anywhere
else on the 1.77 m figure: the red is confined to the top ~2.4 cm of the hood.

---

## 3. Boundary-loop census — unchanged, and the previous count is explained

Run with the **same code** on the source cloth region and on the extracted object. **Identical.**

| quantity | source region | `GN_Cloth_Source` on disk |
|---|---|---|
| boundary edges | 840 | **840** |
| non-manifold edges | 0 | **0** |
| connected boundary chains | 10 | **10** |
| maximal non-revisiting walks ("loops") | 19 | **19** |
| walk sizes | `160:1 100:1 64:1 56:1 49:1 48:3 44:1 40:2 36:2 32:1 24:1 5:4` | **identical** |
| boundary vertex degree | 818 × deg-2, **11 × deg-4** | **identical** |
| free edges < 2 cm | 560 | **560** |
| boundary z range | 0.1273 … 0.2787 | **0.1273 … 0.2787** |
| boundary vertices of degree > 2 | 11 (pinch points, z 0.1305 … 0.1434) | **11** |

> **`HOOD_FIX.md` §7's "51 loops" is a walker artifact, not a topology change.** Its walker picks
> `nxts[0]` without checking whether the edge was already consumed, so it splits at every pinch.
> The **11 single-vertex "loops"** it reports are exactly the **11 degree-4 boundary vertices** where
> two hem loops meet. The honest census is 840 edges / 10 chains / 19 walks. Nothing about the hem
> changed in this pass — the open hem is left open, which is correct for cloth.

---

## 4. UV deliverable

Two layers. **Index order is deliberate**: Blender's FBX and OBJ exporters emit the *active* layer and
UE maps layer 0 → UV0, so the non-degenerate chart unwrap is index 0 and is what both exports carry.

### 4.1 `GN_Cloth_UV0_TrimChart` — index 0, **the deliverable** (ACTIVE)

Method, all of it headless and on mesh data (edit mode is never entered):

1. **Partition into 16 panels** by **geodesic Voronoi** over the face-adjacency graph, seeded by
   Farthest-Point Sampling **per sheet** with an area-weighted budget (cloak 13, hood 2, orphan 1).
2. **Targets per panel**, chosen to match the panel's actual boundary:
   * `tri` (7 panels) — a wedge with a hem: base = the hem arc, apex at the meridian midpoint. A
     garment panel that converges to a point *is* a triangle, so this is the metrically correct planar
     target, and it puts the hem on a **straight UV line** — which is the whole point for a trim mask.
   * `rect` (5 panels) — perimeter-matched rectangle: `P = 2(W+H)` from the loop perimeter and
     `W·H = cell area`, so density *and* boundary are both matched.
   * `circle` (4 panels) — perimeter-matched disc, used only where no rectangle can exist (§4.3).
3. **Harmonic fill** of each panel interior: Dirichlet extension of the pinned boundary through the
   **unweighted graph Laplacian `A = D − W`**, dense direct solve (LAPACK) for m ≤ 3200 interior
   vertices, Jacobi-preconditioned CG above. **Unweighted on purpose** — this mesh carries 375 sliver
   triangles and cotangent weights explode on them. Achieved relative residual **1e-12 … 1e-11** on
   every panel, measured, not assumed.
4. **Shelf pack** at one uniform texel scale.

> **A radial-plane cut was tried first and rejected**, and the reason is worth recording: this
> surface is deeply folded, so one azimuthal plane intersects it in *many* separate curves. The cut
> shattered the mesh into **128 components, 116 of them 1–2 triangles**, and produced 10 258
> zero-area UV triangles at 82.7 % double coverage. Voronoi always yields one connected cell per seed.

| metric | value |
|---|---|
| **distinct `vt`** | **17 592** |
| **zero-area UV triangles** | **0 / 32 638** (0.0000 %) — the explicit goal |
| smallest UV triangle | 7.451 × 10⁻⁹ px² |
| **islands** (connected via shared `vt`, counted from disk) | **16** = 16 charts authored |
| **texel density** | **577.84 texels / metre**, uniform by construction (1.73 mm/texel) |
| packed layout | 1605 × 2048 px, **75.49 %** utilisation |
| texel area vs real area | 4.5763 m² vs 3.1236 m² → **1.4651** (chart bounding boxes waste 47 %) |
| **self-overlap** (900² raster over the layout, from disk) | 355 857 cells covered, **5.9125 % double-covered**, max 6× |
| cut edges introduced | 851 (conceptual — the mesh was **not** split) |
| solver | all 16 panels converged, relres 1.3e-12 … 1.1e-11 |

### 4.2 `GN_Cloth_UV1_Cylindrical` — index 1, carried over from v45

The v45 analytic cylindrical projection, copied per-corner (16 713 distinct `vt`, 97 914 loops).
Honest defect report: it has **41 zero-area triangles** (min 1.309e-12) and a hard seam at ±180°
azimuth. It is retained only as a reference, and it is **not** what the OBJ or FBX carry.

### 4.3 Limitations — stated, not hidden

* **5.91 % of the atlas is double-covered.** A harmonic (Dirichlet) map of a non-convex boundary onto
  a convex target is not injective, so 8 of the 16 panels fold locally, up to 6×. For a trim mask
  this is a smear risk on a *tiled* fabric texture, not a blocker. A conformal (LSCM) map would remove
  it; it was not attempted because the conditioning on this sliver-bearing mesh is a research problem.
* **Hood charts run at ~0.5× the cloak charts' density, and this is geometrically unavoidable.** The
  hood is a sealed shell, so every hood panel's boundary is a cut. A cut hemisphere measures
  `P²/A = 2π = 6.28` against the `12.57` minimum of *any* closed planar shape (a disc). No closed
  chart can match both perimeter and area, so the hood falls back to a perimeter-matched disc.
* **The chart seams are Voronoi boundaries, not garment seams.** 6 of 16 panels have a straight hem
  base; the other 10 are geometric panels whose hem runs along an edge or around a disc.
* **358 hem-pinch-fragment vertices** (11 pinch points) are pinned onto small circles near their
  parent panel rather than onto the hem line — visible as the small grey squiggle bottom-left in
  `cloth_uv1_layout.png`. Only 1.9 % of vertices, all in the hem tatter.
* **A pole singularity is unavoidable** on the hood's closed dome: no global parametrisation of a
  sphere-like surface is singularity-free. It sits at the apex, which is also where the cloth is
  pinned anyway.
* `uv.smart_project` **silently no-ops in `--background`** on this mesh (confirmed by
  `HOOD_FIX.md`); it was not used.

---

## 5. Export contract — verified by re-parsing the files from disk

### `Art\WIP\out\GN_Cloth_Source.obj` (2 070 545 B)

| check | value | verdict |
|---|---|---|
| `v` | **16 715** | ✅ matches the object |
| `vt` | **17 592** | ✅ the chart unwrap (the active layer) |
| `vn` | 0 | ✅ matches the reference contract |
| `f` | **32 638** (all triangles, 0 quads, 0 ngons) | ✅ |
| `o` | 1 — `GN_Cloth_Source` | ✅ one group |
| `g` | 0 | ✅ |
| **`usemtl`** | **1 — `usemtl GN_Cloth`** | ✅ exactly one |
| `mtllib` | **0** | ✅ no orphan `.mtl` written outside the allowed file list |
| **smoothing** | **`s 1`** (exactly one line) | ✅ as required, not `s off` |
| **faces with `vt` on every corner** | **32 638 / 32 638 = 100.0000 %** | ✅ 0 missing |
| distinct `vt` pairs | **17 592** | ✅ a constant-(0,0) UV0 would give 1 |
| max `vt` index referenced | 17 592 ≤ 17 592 | ✅ in range |
| **Z-up** | 3rd coord z = `[0.127282 … 1.895648]` | ✅ Z-up confirmed |

**Scale / "cm":** the files carry Blender units where 1 unit = 1 m, so the exported apex reads
`z = 1.895648` = **189.56 cm**, matching the 189 cm reference in `AGENTS.md` §3.2. The FBX was written
with `apply_unit_scale=True, global_scale=1.0, apply_scale_options=FBX_SCALE_NONE` and
`axis_up=Y / axis_forward=−Z`, byte-for-byte the same settings as the shipped `GN_Endo_Cloth.fbx`,
so UE imports it at the same 1:1 as the body mesh. **`UNVERIFIED` in UE — I did not run the importer.**

### `Art\WIP\out\GN_Cloth_Source.fbx` (4 431 900 B)

| check | value |
|---|---|
| **bone names present** | **24 / 24**, none missing |
| `LimbNode` | 48 |
| `Deformer` / `SubDeformer` | 51 / 24 |
| `Cluster` (skin binds) | **24** — 8 real cloth clusters × armature entries, matching the shipped body export's structure |
| `GeometryVersion` | present |

All 24 bone names round-trip: `root, pelvis, spine_01..03, neck, head, jaw, clavicle.L/R,
upperarm.L/R, forearm.L/R, hand.L/R, fingers.L/R, thigh.L/R, shin.L/R, foot.L/R`. The existing
`GN_Grandpa_Skeleton` and its 24 names will survive a re-import.

---

## 6. Renders — what I actually see

Exposure is **measured, not guessed**. The first pass clipped 22 % of the frame to pure white; the
cause was not the light wattage but the source `.blend`'s own inherited rig (`GN_KEY` 170 W,
`GN_FILL` 42 W, `GN_BOUNCE` 20 W) acting as an un-scalable floor — halving my lights only moved
clipping 22 % → 14 %. After muting those, a probe-and-measure loop converged in 4 rounds to
**p97 = 0.55, clipping 0.00 %**, key light 53.4 W.

| file | what I see |
|---|---|
| `cloth_front.png` | Hood dome and cloak both intact, correct silhouette. A **visible gap between the hood's lower rim and the cloak's collar** across the whole front — that is the face opening. One small rectangular hole in the hood, one in the cloak, deep vertical hem slits, radial fluting on the dome. **No missing geometry, no broken silhouette.** |
| `cloth_back.png` | The hood is **completely closed from behind** — no see-through anywhere, confirming the 0-boundary-edge measurement. The V notch is visible at the crown as a small closed valley, not a hole. The collar band reads as a distinct rolled band. Hem tatter and both cloak holes intact. |
| `cloth_3q.png` | The two-sheet structure is unambiguous from 3/4: the hood is a separate sealed dome resting above the collar with daylight between them. Both cloak holes, the collar band and the hem tatter all present. |
| `cloth_hem_closeup.png` | The hem is a **scalloped/arched boundary**: each panel ends in an arch that rises at the sides, with a sharp **V-point at each arch's centre**, and deep vertical slits cut up between the arches. Large flat facets are plainly visible — consistent with the measured 16.1 mm median edge. **The tattered edge is fully intact; nothing is broken or missing.** |
| `cloth_pins_apex.png` | The apex is a **crown of 4–5 knife-edge blades** radiating from the V-valley. The 481 pinned vertices form **4–5 red ribbons running along the blade crests** — exactly the sliver bridges between blades. The surface between the ribbons is smooth and fluted. |
| `cloth_pins_front.png` | The pin cluster is **only** at the very top of the hood (a small red crown). Nothing anywhere else on the 1.77 m figure — the criterion caught the apex and nothing spurious. |
| `cloth_uv1_layout.png` | **16 islands, clean gutters, no chart-to-chart overlap visible.** Six bottom-row panels have **straight flat bottoms** (= the hem, usable directly for a trim mask). Four near-circular islands = the closed-hood panels. The 14-triangle orphan is the sliver top-left. One small grey squiggle bottom-left = the 358 hem-pinch verts on their circles. |

`cloth_hem_closeup_back.png`, `cloth_pins_3q.png` also written.

---

## 7. Still blocking the cloth asset

1. **The hood is a closed shell with 0 boundary edges.** A Chaos Cloth pattern on a sealed volume has
   no free rim to hang from: attachment must come entirely from skinning + `AnimDriveStiffness`, and
   the interior is a closed volume that will balloon rather than drape. **This is the biggest open
   item and it is new information** — `chaos_cloth_setup_spec` §1.4 treats hood and cloak as two
   overlapping sheets of one garment; they are not.
2. **Hood and cloak share no vertices**, so the two patterns cannot share a solver attachment point.
   The collar contact is proximity, not a weld.
3. **The 14-face orphan** (0.2 cm², `pelvis`, near the hem) must be deleted or it flaps alone.
4. `GN_ClothPin` is authored, but the `MaxDistance = 0` weight map still has to be painted from it in
   the Cloth Editor / Dataflow graph. The exact Dataflow node names remain `UNVERIFIED` (spec §10 U3).
5. **5.91 % of the atlas self-overlaps** (harmonic-map fold) — acceptable for a trim mask, a smear
   risk for a tiled fabric texture.
6. **Hood charts at ~0.5× cloak density** — unavoidable for a sealed shell (§4.3).
7. **The render mesh median edge is 16.1 mm**, so the spec's proposed 2 cm sim grid is ~1:1, not a
   decimation. The sim budget in spec §1.3 should be re-derived.
8. **Nothing has touched UE.** `ChaosClothAsset` is still not enabled in the `.uproject` (spec §2.2),
   so the entire UE half of todo #9 is untouched and unverified by this pass.

---

## 8. Reproduction

```powershell
$B='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
$S='E:\GNight\_staging\blender\prep_cloth.py'
& $B --background --factory-startup --python $S -- recon            # source census, sliver table
& $B --background --factory-startup --python $S -- unwrap 12 16 24 32 # panel-count sweep, no writes
& $B --background --factory-startup --python $S -- build             # extract, pin, unwrap, save v46, export
& $B --background --factory-startup --python $S -- renders           # re-render from v46 without saving
& $B --background --factory-startup --python $S -- verify            # fresh process, re-read from disk
```

Two bugs worth keeping, both caught by measuring instead of trusting the writer:

* The dense Dirichlet matrix was assembled as `np.subtract.at(A,(ia,ib),1)` **then** `A + A.T`, while
  `ia`/`ib` already contain both orderings of every edge. That double-counts the off-diagonals, turns
  `A = D − W` into `D − 2W`, destroys the M-matrix property, and produced interior coordinates of
  **±30 inside a 1.37 m cell** with a small residual — a small residual proves nothing when the
  operator you measured against is not the one you solved.
* `HOOD_FIX.md`'s lesson generalises: **a self-check that shares a reference with the writer proves
  nothing.** Every number in this document comes from a fresh read of the file on disk.
