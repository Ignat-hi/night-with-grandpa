# What the park is beyond the wall ring — lane W14-7, 2026-10-06

**Lane:** W14-7 · READ-ONLY, one new file · **No editor, no build, no `.umap` touched.**
**Question:** the wall ring's inner faces land on `PARK_X0/X1/Y0/Y1`; a sibling lane measured the
ground at ±6000 cm. Is the ring the park, or is it a garden inside a park?

**Answer: the ring is a 35 × 26 m walled garden occupying 6.3 % of the ground. 92.8 % of the
ground is an uncovered annulus, and 65.2 % of it — everything past 3 540 cm — has no actor on it
at all.** And the finding that matters more than the geometry: **all three gameplay anchors
(the two `PlayerStart`s and the `TargetPoint`) are OUTSIDE the ring**, and the only full-night PIE
receipt in the project shows Grandpa pathing from outside the ring into it in 7 of 23 move
requests. The park is not the ring. Nobody has been designing the ring.

---

## 0. Artifact provenance — read this before quoting any number below

Three artifacts describe `L_ParkNight`, and they do **not** agree. This table is the whole
staleness question, settled.

| Artifact | Bytes / rows | When | Verdict for this lane |
|---|---|---|---|
| `Content\GrandpaNight\Maps\L_ParkNight.umap` | **666 675 B**, mtime **01.10.2026 08:15:18** | on disk now | **the file of record.** `git status --porcelain` on it is **empty** (clean); `git log` → `d0fe322` |
| `_staging\w13_park_census.json` (171 644 B) | 314 actors, **289 `StaticMeshActor` with a resolved mesh name, 0 unknowns** | written **06.10.2026 11:08:09** | ✅ **VALID and CURRENT.** Read *after* the last save, and it carries non-empty `loc`/`aabb` for every mesh actor |
| `_staging\park_census.json` (23 617 B) | 314 actors, 153 vegetation + 11 lamps | written 01.10.2026 18:08 | ⛔ **VOID FOR COORDINATES.** `property_read_errors: 339`; all **164/164** entries carry `"loc": []` and `"scale": []`. Its **counts** are still usable — `actor_count 314` and `by_class.StaticMeshActor 289` both agree with w13 — but nothing positional in it is evidence |
| `_staging\phaseb\v_park.json` (5 595 B) | `bytes: 603021` | 01.10.2026 04:44 | ⛔ **STALE — a different file.** It verified a 603 021 B `.umap`; disk holds 666 675 B. Its `verdict: PASS`, `inline_label_count_AAA: 257`, `plan_rows 188` describe a build that no longer exists |
| `_staging\phaseb\cvv_park.json` (695 B) | `bytes: 603021`, `mtime 2026-10-01T04:44:35` | 01.10.2026 04:46 | ⛔ same staleness; `labels_in_map: 223` is a 603 kB-file number |

**Every position, every AABB and every actor count in §2–§4 comes from
`_staging\w13_park_census.json`, produced by `_staging\w13_park_census.py` reading the current
666 675 B `.umap`.** The script records its own provenance in three independent assertions and
they agree (`assert_1_loaded_world_name: L_ParkNight`, `assert_2_editor_world_name: L_ParkNight`,
`assert_3_loaded_path_name: /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`, `errors: []`).

⛔ **The script's own comment (`:100-105`) records the trap that produced the 01.10 void file:**
in UE 5.8 Python `AStaticMeshActor` has no `.static_mesh` and `get_editor_property('static_mesh')`
raises *"Failed to find property"*. **`a.static_mesh` returns `None` silently** — a zero that looks
exactly like a measurement. The w13 script reads `a.static_mesh_component.static_mesh`. That one
change is the difference between this lane's numbers and `park_census.json`'s.

**Nothing in this file is inherited.** Every ring coordinate, ground extent, radial figure and
actor position below was re-derived in this session from the census JSON, the `.obj` in
`_staging\geo\`, or a byte scan of the current `.umap` / `.uasset`.

---

## 1. The ground's CURRENT material slot — read, not guessed

The brief's warning was right: three documents named three different materials, and
`M_Asphalt002` read 0 hits in the `.umap`. **Both halves of that are true and together they give
the answer.**

### 1.1 The `.umap` name table — 5 materials, and the ground is not among them

Byte scan of `L_ParkNight.umap` (666 675 B), regex `(?<![A-Za-z0-9_/])M_[A-Za-z0-9_]{2,60}`,
`Sort-Object -Unique`. **Instrument proved on known positives first**: `SM_ParkWall` → 2 hits,
`SM_Ground_Park_Geo` → 2, `ParkWall_N0` → 1, `PlayerStart_0` → 1, `/Game/Art/AC_MetalPlates006/`
→ 1, `/Game/Art/Park/M_Park_Bark` → 1. The instrument is live.

```
M_Concrete002      M_MetalPlates006      M_Park_Bark      M_Park_Conifer      M_Park_Shrub
```

`M_Asphalt002` → **0 hits**. `AC_Asphalt002` → **0**. `T_Asphalt002` → **0**. All three asset
paths for the asphalt set are absent from the level.

### 1.2 The mesh asset — exactly one slot, and it is the asphalt

`Content\Art\Park\SM_Ground_Park_Geo.uasset` (188 044 B, mtime 06.10.2026 9:53:00). The
serialized array, quoted verbatim from the file:

```
StaticMaterials.@...defaultMat,'/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002'>
```

and the LOD block, `Materials.....1`, `SectionsWithCollision.....1`, `Triangles.....8190`,
`UVChannels.....2`. The asset's full path list is exactly two entries: `SM_Ground_Park_Geo`
(×2) and `/Game/Art/AC_Asphalt002/M_Asphalt002` (×1).

> **The ground's current material slot is `M_Asphalt002`, and the reason the `.umap` reads 0 hits
> is that the level does not override it.** The slot is authored on the *mesh*, not on the actor.
> A `.umap` byte scan for `M_Asphalt002` is looking in the wrong file for this fact — and it
> returns zero, which is exactly the shape a phantom looks like. It is not a phantom.

**This is the opposite conclusion from "the material slot is unknown, do not swap what you have
not read."** The slot *is* read, it is `M_Asphalt002`, and the lattice-probe swap specified in the
brief is well-founded.

### 1.3 The swap target already exists in this level

`M_MetalPlates006` → **2 hits** in the `.umap` (name table + import table), 17403 B on disk at
`Content\Art\AC_MetalPlates006\`, textures `T_MetalPlates006_{Color,Normal,Rough,Metalness}`.
It is the **authored slot of `SM_Carousel`** (that asset's own `M_` list is exactly
`M_MetalPlates006`). So the probe's replacement material is not merely importable — it is already
in the level's dependency set and already compiles on an actor in this map.

Both materials share the same expression shape: `MaterialExpressionTextureCoordinate` →
`MaterialExpressionMultiply` → `MaterialExpressionTextureSample`, one `SamplerType`. Swapping one
for the other is a **one-slot edit with a like-for-like graph**, which is what makes the pinned
A/B render a valid control.

⚠ `OverrideMaterials` → **1 hit** in the `.umap`, in the alphabetical name-table run beside
`Perception` / `PointLightComponent` / `PostProcessSettings`. That is the **property name**, not a
populated array. No actor-level override is claimed here.

---

## 2. The gap, quantified

### 2.1 The ring — measured from the 17 wall AABBs

`w13_park_census.json` → `walls[]`, 17 entries, all mesh `SM_ParkWall`, all
`bounds_extent (406, 40, 110)` → **80 cm thick, 220 cm tall.**

| Face | measured inner face | plan constant |
|---|---|---|
| N (`ParkWall_N0..N4`) | `aabb_min[1]` = **1460** | `PARK_Y1 = +1460` |
| S (`ParkWall_S0..S3`) | `aabb_max[1]` = **−1110** | `PARK_Y0 = −1110` |
| W (`ParkWall_W0..W3`) | `aabb_max[0]` = **−1760** | `PARK_X0 = −1760` |
| E (`ParkWall_E0..E3`) | `aabb_min[0]` = **+1760** | `PARK_X1 = +1760` |

✅ **The four constants in `GameplayParkTests.cpp:37-39` are exact against the current `.umap`.**
They were re-derived here from `art_pass_park_v2.py:257-260` and confirmed against live AABBs.

- ring **inner rect**: 3 520 × 2 570 cm = **904.6 m²**
- ring **outer AABB**: X[−1846 .. 1846] Y[−1224.7 .. 1574.7] = **1 033.5 m²** (walls are 128.9 m² of solid)

The south face has the one deliberate opening: `ParkWall_S1` ends at x = −164 and `ParkWall_S2`
starts at x = +164, a **328 cm** gap. `ParkGate` (`SM_large_iron_gate`) spans x[−147.5 .. 147.5] —
**295 cm** — leaving **16.5 cm** of residual gap each side. Effectively closed, not a hole.

### 2.2 The ground

`w13_park_census.json` → `largest_slab`: label `SM_Ground_Park`, mesh `SM_Ground_Park_Geo`,
loc (0,0,0), `aabb_min [−6000, −6000, −15.1]`, `aabb_max [6000, 6000, 7.1]`.

**120 m × 120 m = 14 400 m².** ✅ corroborated three ways: `art_pass_park_v2_plan.txt:117`
("ground mesh X[−6000..6000] Y[−6000..6000] cm (120 m)"), `art_pass_park_v2_result.txt:10`
(`local 120.0 x 120.0 x 0.2 cm × 100.0 = 12000 x 12000 x 20 cm`), and the census AABB.

### 2.3 The gap

| | |
|---|---|
| ground | 12 000 × 12 000 cm = **14 400 m²** |
| ring, outer footprint | 3 692 × 2 799 cm = **1 033.5 m²** |
| **uncovered annulus** | **13 366.5 m² = 92.8 % of the ground** |
| linear ratio ground / ring-inner | **3.41 × in X, 4.67 × in Y** |

The brief's "4× smaller" is the right order of magnitude and slightly understated in Y. **Either
way the ring is a garden, not the park.** Note the consequence for §2.2 of the brief: the ring's
inner rect is what `GameplayParkTests.cpp` treats as the playable envelope, and that assumption
is 7 % of the floor.

### 2.4 What occupies the annulus — nothing, in radial bands

288 mesh actors excluding the ground. Radial = max(|x|,|y|) over the world AABB.

| radial band | actors | what is in it |
|---|---|---|
| ≤ 1 760 cm | **206** | the walled garden: gazebo, carousel, statue, monument, benches, picnic tables, planters, lamps, shrubs, groundcover, kerbs, all 17 walls, the gate, the 6 chain segments |
| 1 760 – 2 500 | **52** | `AAA_Lamp_05/06/07/08/09`, `AAA_Lamp_10/11` on the wall corners, `AAA_Kerb_02..11` running SW, `AAA_Chain_01..06` at y = −2350, 6 `SM_ParkTree_Broad`, 6 `SM_ParkShrub`, `Foliage_*`, `AAA_Planter_02/03`, `AAA_Manhole_02` |
| 2 500 – 3 500 | **25** | 23 `AAA_Treeline_*` at exactly \|x\| or \|y\| = 2 500, plus `AAA_ApronTree_03/08` |
| 3 500 – 4 500 | **1** | one broken-AABB dead trunk |
| 4 500 – 6 000 | **0** | **empty ground** |
| > 6 000 | 4 | `AAA_DeadTrunk_01..04`, whose AABBs are 56–164 m wide and are a **scale defect, not scenery** (§4.5) |

Two more cuts on the same data:
- by world AABB containment against the ring inner rect: **175 fully inside · 85 fully outside · 28 straddling the edge.**
- **beyond 3 540 cm: 4 actors, and all 4 are the broken trunks. Beyond 4 500 cm: zero.**
- the band from 3 540 to 6 000 cm is **9 387.4 m² = 65.2 % of the ground with nothing standing on it.**

⛔ **A census cannot see a lattice, and it did not.** See §3 — but note what it *can* say here:
**the annulus is empty of actors.** That is a census-grade fact, not a render-grade one.

### 2.5 What a player standing outside the ring sees and can walk into

- **Can walk into it.** The ground is 14 400 m² of unbroken collision; `w13`'s
  `west_corridor_edge` samples the floor west from x = −2 000 outward at 250 cm steps and finds
  `n=1, z_top=7.1` at **every** step through x = −6 000, then `n=0` from −6 250 on. The park's
  nav volume is X ±6 000 / Y ±6 000. There is no fence at the ground's edge.
- **Sees: nothing, in every direction, out to about 25 m.** A 220 cm wall hides a 164 cm eye
  only for the first few metres behind it. Beyond the wall the treeline at 2 500 cm is the only
  vertical element — 23 trees, canopy 365–1 430 cm wide, tops 715–1 430 cm.
- **The treeline is a broken ring.** It is 6 trees per side at a 833 cm pitch, but the **west
  side (`x = −2500`) has 5** — the slot at y = +1 250 is empty, leaving a **1 667 cm** gap on the
  west edge. That is a 17 m hole in the only thing on the horizon.
- **Past it, 65 % of the floor is bare.** No props, no kerbs, no lamps, no cover.

**And the gameplay is already out there.** All three anchors, measured:

| actor | position | vs ring inner rect |
|---|---|---|
| `PlayerStart_0` (`PS_Ignat`) | (2 100, −2 100, 200) | **outside** by 340 cm X, 990 cm Y |
| `PlayerStart_1` (`PlayerStart_PIEGate`) | (−2 500, 4 400, 124) | **outside** by 740 cm X, **2 940 cm Y** |
| `TargetPoint_0` (`TP_GrandpaSpawn`) | (−2 100, −2 100, 200) | **outside** by 340 cm X, 990 cm Y |

`_staging\H_runH_allgn.log` (4 638 187 B, 01.10.2026 07:22, 28 278 lines) is the project's only
full-night PIE receipt with a real pawn, and it logs `player=(-2500,4400,100)` — **44 m from the
origin, in the empty annulus.** Its `floor_under` for that start reads `n=1, z_top=7.1`: bare
ground.

Of its **23** `threat move request` lines, parsed in this session:
- **23 / 23** have Grandpa's own position **outside** the ring rect.
- **7 / 23** have a destination **inside** the ring rect — e.g. `dest=(-969,716,210)`,
  `dest=(-798,1235,210)`, `dest=(-780,1091,...)`, `dest=(-1543,114,...)`.
- his furthest logged position is `actor=(-4257,2790)`.

> **So the night is played across the whole 120 m ground, and the ring is a lit gazebo garden the
> antagonist repeatedly walks into from the dark.** Nobody has been designing the ring as the
> playfield, because it has never been the playfield.

---

## 3. The 10 m lattice — hypothesis resolved from the source file, no render needed

The brief flagged that swapping the ground's slot and re-rendering was the decisive test, and
`_staging\build\park_ground_lattice_probe_analyse.txt` refuses to report a verdict because it found
**0 captures** (`Saved\shots\park_lattice_*.txt` → 1 file, `park_lattice_SELFTEST.txt`, 38 032 B,
the fixture, excluded by its own rule). **Correct refusal: that is no measurement, not a negative
measurement.**

But the lattice is a property of the **authored source**, and the source is on disk.

### 3.1 `_staging\geo\SM_Ground_Park_Geo.obj` — 4 225 verts, read directly

| | |
|---|---|
| `v` records | **4 225** = 65 × 65 |
| distinct `x` | **65**, step **1.8750** (`−58.125 → −56.25 → −54.375 → …`) |
| distinct `y` | **65**, step **1.8750** |
| extent | x, y ∈ **[−60, +60]** metres; z ∈ **[−0.1511, +0.0713]** m |
| `vt` records | **4 225**; distinct u = **65**, distinct v = **65** |
| u,v range | **[−5.5, +6.5]**, step **0.1875**, span **12.0** |

### 3.2 Two lattices, and the 10 m one is UV, not geometry

- **Geometry lattice: 1.875 m** (187.5 cm) cell pitch. **12 000 cm / 187.5 cm = 64 cells.**
  That is a normal 120 m terrain grid. Not a defect.
- **UV lattice: `12.0 / 0.1875 = 64` repeats, and `120 m / 12.0 = 10.0 m` per UV unit.**

> **The "10 m lattice" is the asphalt texture tiling every 10 m, authored on purpose.** The
> hypothetical is confirmed, and it is a **texture-repeat artifact, not geometry**. That is why
> swapping the slot to `M_MetalPlates006` is the right probe: a different plate texture at a
> different feature size makes the 10 m repeat either vanish or become obvious. **If the 10 m
> repeat is visible in the render, the UVs and the material are the finding — not the mesh.**

⚠ The mesh is a **heightfield with 1 501 distinct z values**, mean −0.0303 m, sd **0.0397 m**.
So there is 4 cm of authored undulation across the ground. **That undulation is invisible from a
standing eye at 22° pitch and can masquerade as, or mask, a repeating pattern.** The probe's
pinned camera (`eye=164 cm, pitch=22°, vFOV=58.7°`, per the self-test header) is the right
instrument; the self-test's four fixtures recovered 4.0 m at 0.01 % and 10.0 m at 1.07 % error, so
**the estimator is proven on known positives and the instrument is sound.**

### 3.3 The render, if anyone runs it

Not this lane's to run (read-only, no editor). For whoever does:
1. camera pinned, exposure pinned, single-frame capture;
2. **ground slot 0 is `M_Asphalt002`** — read in §1.2, swap *that*, not a guessed slot;
3. swap to `M_MetalPlates006` (§1.3: already in this level, one-slot edit, like-for-like graph);
4. measure with `park_ground_lattice_probe.py`'s nearest-pair estimator;
5. **negative control required**: capture a `M_Asphalt002` frame with no swap. Without it, "no
   lattice" is indistinguishable from "the probe ran on the wrong file".

⛔ Do **not** pair a render with `_staging\phaseb\v_park.json`. It describes a 603 021 B file.

---

## 4. What the census already proves, and what it cannot settle

### 4.1 Proven, from the current `.umap` via `w13_park_census.json`

| Claim | Value | Source |
|---|---|---|
| actor count | **314** | census `actor_count`; independently `park_census.json` `actor_count` |
| `StaticMeshActor` | **289**, **all with a resolved mesh name** | census `mesh_actors`, `meshes[289]`, unique actor names = 289 |
| distinct meshes in use | **47** | `meshes` grouped by `mesh` |
| `ParkWall_*` segments | **17**, all `SM_ParkWall`, 80 cm × 220 cm | census `walls[]`, 17 entries with AABBs |
| `AAA_Chain_01..06` | **6 actors, mesh `SM_Park_Chain`**, all at y = −2350, x = −2000…2000 step 800 | census `fences[]`, 6 entries |
| `SM_large_iron_gate` | 1, `ParkGate` at (0, −1150, 0), aabb x[−147.5..147.5] z[−0.8..292.1] | census `gates[]` |
| `SM_Park_Lamp` | **11** actors `AAA_Lamp_01..11`, tops z = 6…700 cm | census mesh histogram |
| `SM_ParkShrub` | **34** actors `AAA_Shrub_01..30` (+4 label collisions) | census mesh histogram |
| `PlayerStart` | **2**, `TargetPoint` **1** | census `starts[2]`, `targets[1]` |
| `AAA_Treeline_*` | **23**, all at \|x\|=2500 or \|y\|=2500, on a 833 cm pitch; **west side missing 1** | census, 23 entries, all with `loc` |

### 4.2 Three claims in the brief that are WRONG — corrected from source

**⛔ `AAA_Chain_01..06` is NOT a phantom.** The brief says *"6 name-table hits, no `.uasset`
anywhere on the tree — a phantom."* Half of that is right and the conclusion is wrong.
`Content\Art\Park\SM_Park_Chain.uasset` **exists, 565 218 B.** The census reads all six actors'
meshes as **`SM_Park_Chain`**, at `loc` (−2000, −2350, 0) … (2000, −2350, 0).
`AAA_Chain_NN` is the **actor label**, not the asset name. **6 name-table hits is exactly what 6
live actors look like.** The mesh is the modular chainlink fence (`SM_Park_Chain__modular_chainlink_fence*`,
56 sub-assets on disk). Nothing to fix.

**⛔ "125 `StaticMeshActor`s have unknown meshes" is REFUTED.** The figure comes from
`Research\park_geometry_census_2026-10-06.md:613`, which says so explicitly — *"The remaining 125
actors' meshes are unknown to me"* — i.e. it was a hole in **that lane's** method, produced by
`park_census.json`'s silent-`None` read. w13 resolved **289 / 289, zero unknowns**, and
`w13_park_census.py:100-112` documents the exact cause and the fix. **The 125 is a measurement
artifact, not a hole in the level.**

**⛔ "289 `StaticMeshActor`s" is right; the count is not the problem.** §4.1.

### 4.3 Two phantoms that ARE phantoms — confirmed here, not inherited

**⛔ `ParkWallLamp` — confirmed absent.** Byte scan across all four `.umap`s:
`L_ParkNight` **0**, `L_FactoryNight` **0**, `L_TowerNight` **0**, `L_HomeDawn` **0**.
And **no `ParkWallLamp.uasset` anywhere on the tree.** Zero from both ends — the strongest form
of this absence.

**⚠ `SM_industrial_wall_lamp` — the brief's "unreferenced" is wrong at project scope.** The asset
exists (`Content\Art\`, **191 938 B**, 06.10.2026 9:53:10). Byte scan of the four `.umap`s:

| map | hits |
|---|---|
| `L_ParkNight` | **0** |
| `L_FactoryNight` | **2** |
| `L_TowerNight` | **2** |
| `L_HomeDawn` | **0** |

⛔ Byte scan is an **UPPER BOUND** (a name table keeps every name ever referenced), so this proves
*presence* in Factory and Tower and *absence* in Park and Home. **It is unreferenced in the park
and live in two other maps.** The 43 cm height is inherited and **not re-measured here.**

**⛔ `SM_IndCatwalk` — confirmed absent, and the brief is right to warn.** Declared by
`gen_factory_props.py`, **never imported**: no `SM_IndCatwalk.uasset` on the tree, **0 hits** in all
four `.umap`s. Any plan that places a catwalk is placing something that does not exist.

### 4.4 What the census still cannot settle

1. **Whether the 211 `AAA_*` name-table tokens are live actors or stale residue.** `.umap` holds
   **223** distinct `AAA_*` tokens across **56** prefixes; the census resolved **259 unique labels
   across 289 actors** (30 labels collide — `AAA_Shrub_01..30` each name **two** actors, one
   `SM_ParkShrub` and one `SM_Park_ShrubB`). Reconciling 223 vs 289 needs a live export.
2. **Whether `AAA_Lamp_01..11` and `StaticMeshActor_107..117` are 11 actors or 22.** The census
   reads all 11 `SM_Park_Lamp` actors by their `AAA_Lamp_*` labels, so this session's answer is
   **11, not 22** — but `park_census.json`'s `lamps[].label` field says `StaticMeshActor_107…117`,
   which is a different label source. The instrument disagreement is unresolved; the actor count
   is not.
3. **Anything about the 10 m lattice from a census.** §3 resolves the *authored* tiling; whether
   it is *visible* is a render question. **Not answered here.**
4. **Whether `PointLight_4..10` sit inside wall solids or the walls lack blocking collision.**
   `line_trace_single` returns `null` 0/5 in this park, so no trace was attempted.
5. **`nav` and `cloth` in the w13 census are both error strings**, not verdicts —
   `get_editor_subsystem` cannot nativize `NavigationSystemV1`, and `Blueprint` cannot be
   nativized as `Class`. **Neither is evidence of anything.**
6. **Anything positional from `park_census.json` or `v_park.json`.** §0.

### 4.5 A separate scale defect, found while measuring the far field

The 4 actors past 6 000 cm are `AAA_DeadTrunk_01..04`, mesh `PH_dead_tree_trunk`, with
`bounds_extent`:

```
AAA_DeadTrunk_01  extent=(15255, 1388,  1452) cm
AAA_DeadTrunk_02  extent=(13057, 1388, 10340) cm
AAA_DeadTrunk_03  extent=( 5601, 1388, 15064) cm
AAA_DeadTrunk_04  extent=( 6823, 1388, 14762) cm
```

A 152 m-wide dead log. `art_pass_park_v2_result.txt:22` sets `dead_tree_trunk` to a **380 cm**
target and `:23` `dead_tree_trunk_02` to **520 cm**; the census reads a **15 255 cm** extent on
the first. **This is a ~40× scale error on 4 actors, not scenery, and it is what makes the
`mesh_union_footprint` X span read −16 411 … +14 099** (`x_min: -16411.0` is `AAA_DeadTrunk_01`
alone). Not this lane's file to fix — but **it must not be read as "the park extends 164 m."**
The correct far-field bound is the ground's ±6 000.

`PH_dead_tree_trunk.uasset` also byte-scans **0 real material names** (its `M_` hits are
`M_31`, `M_7H`, `M_gz3`, `M_M_`, `M_nz`… — random noise, not materials) and carries
`/Game/Art/Park/dead_tree_trunk` plus a `_tmp_PH_dead_tree_trunk_1790746955` reference. It is a raw
import artefact. The four **properly scaled** actors use `SM_Park_DeadLog` (4 actors) and
`SM_Park_DeadTrunk2` (4 actors) instead.

### 4.6 A large free inventory already on disk

315 `.uasset` in `Content\Art\Park` + `Content\Art\PH_Props`; **268 not referenced by any park
actor.** Most are sub-parts, but these are **complete, imported, and unreferenced**:
`SM_Park_Bench` (79 189 B), `SM_Park_Bin` (193 387 B), `SM_Park_LampB` (740 118 B),
`SM_Park_Boulder` (1 606 138 B), `SM_Park_RockA` (168 438 B), `SM_Park_RockB` (207 278 B),
`SM_Park_GrassA` (88 963 B), `PH_street_lamp_01` (1 125 063 B), `PH_street_seating` (79 463 B),
`PH_shrub_01` (1 657 696 B), and the whole `SM_FacAAA_*` factory set (53 assets, including
`SM_FacAAA_modular_chainlink_fence` 1 871 708 B, `SM_FacAAA_security_camera_01`,
`SM_FacAAA_security_light`, `SM_FacAAA_mounted_fluorescent_lights`,
`SM_FacAAA_rollershutter_window_01`). **Filling the annulus does not require a single new asset.**

---

## 5. What the park should be — and what is geometry versus repositioning

### 5.1 The proposal, one paragraph

A Soviet district park in 1979, in the rain, at night, is not a walled garden — it is a **walled
garden inside a much larger public ground**, and the whole design tension of the level is that
Grandpa uses the dark park to come at you and the lamp-lit garden is the only place you can see
him coming. So the 120 m ground should read as: **a 35 × 26 m formal garden at the centre**
(gazebo, carousel, bust, monument, gravel paths, kerbed beds, benches) **surrounded by a continuous
treeline that is dense enough to read as the park's edge**, and beyond that treeline, **a Soviet
park's real outer fabric** — asphalt service paths looping the perimeter, a chainlink fence with
concrete posts following the park boundary, functional street lighting rather than decorative
glamour lamps, and, past the fence, the **empty wet dark of the surrounding district** with a
distant lit façade so the ground reads as *somewhere* rather than as *the edge of the world*. The
gate on the south face becomes the only entrance, the treeline becomes the sight-line limiter that
makes 25 m of darkness feel like 60, and the 65 % of floor that currently has nothing on it
becomes the space Grandpa actually hunts in. That is the park LO's bar needs: **not more detail,
but an edge you can believe, and darkness that has a shape.**

### 5.2 Repositioning — actors that already exist, zero new assets

| What | From | To |
|---|---|---|
| 23 `AAA_Treeline_*` | a broken ring at \|x\|/\|y\| = 2 500, west side missing 1 slot | two staggered rings at ~4 800 and ~5 600, west slot filled, pitch 400–500 cm so the canopy closes |
| `AAA_Chain_01..06` (`SM_Park_Chain`) | a 6-segment line at y = −2350 | a continuous perimeter fence at ≈ ±5 800, re-pitched to close the run |
| `SM_Park_LampB` (740 118 B, imported, unreferenced) | unused | perimeter street lighting on the service path — functional, not the 11 decorative `SM_Park_Lamp` |
| `SM_Park_Kerb` (9 actors) | one SW diagonal | path edging on the perimeter loop |
| `SM_Park_Bench`, `SM_Park_Bin`, `SM_Park_RockA/B`, `SM_Park_Boulder`, `SM_Park_GrassA`, `PH_street_seating`, `PH_street_lamp_01` | imported, unreferenced | the outer fabric — benches on the loop, bins at the corners, rock outcrops breaking the horizon |
| `AAA_DeadTrunk_01..04` (`PH_dead_tree_trunk`) | 40× over-scaled | **fix the scale** to the authored 380 cm (§4.5), then use as deadfall against the fence line |
| 34 `SM_ParkShrub` + 24 `SM_Park_Moss` + 16 `SM_Park_Groundcover` + 6 `SM_Park_Weeds` + `SM_Park_ShrubA..D` (30) | crowded inside 904 m² | thin the garden, redistribute outward as undergrowth against the fence |
| `PlayerStart_0`, `PlayerStart_1`, `TargetPoint_0` | all three outside the ring already | **keep them outside.** They are the only anchors that make the annulus playable, and §2.5 shows the AI already treats it as home ground |
| `SM_FacAAA_security_camera_01`, `SM_FacAAA_security_light`, `SM_FacAAA_mounted_fluorescent_lights` | factory set, imported | on the perimeter — a 1979 park *would* have a lit service edge and a camera |

### 5.3 NEW GEOMETRY — required, and not authorable from a `.umap` edit

1. **A perimeter boundary at ≈ ±6 000** — the park's outer edge. `SM_Park_Chain` modular pieces can
   cover part of it, but the **corner assemblies and any structure taller than the 220 cm
   `SM_ParkWall`** need authoring. A `.umap` edit can place actors; it cannot create a mesh.
2. **A second wall/fence family taller than 220 cm**, or the ring's own wall raised. The current
   `SM_ParkWall` is one mesh at one height; the outer edge needs a different silhouette.
3. **The service path surface** — a distinct asphalt/dirt material band 3–4 m wide on a loop.
   A **material and UV authoring job on the ground mesh** (whose UVs are already a uniform 10 m
   tile, §3.2 — the path has to break that tiling deliberately), not a placement.
4. **A pond or basin**, if the "puddle/rain-soaked" reading is wanted at scale. No pond mesh is
   in `Content\Art\Park` — `SM_Park_Manhole` ×3 and kerbs are all the drainage that exists.
5. **A distant lit façade** beyond ±6 000 so the ground reads as a place. `SM_FacAAA_rollershutter_window_01`
   exists and could serve at close range; a true skyline is new geometry.

⛔ **None of §5.3 can be authored from a `.umap` edit, and none of it can be authored by declaring
a name in a Python script.** `SM_IndCatwalk` is the standing example: declared by
`gen_factory_props.py`, **0 hits in all four `.umap`s, no `.uasset` on the tree.** A prior lane
treated it as existing. **Nothing in §5.3 may be planned on a mesh that is not on disk.**

---

## 6. The next measurement, if the lane continues

Unblocked, no build, no editor, no config:

1. **Run the lattice probe properly** — the ground slot is now read (`M_Asphalt002`, §1.2) and the
   swap target is proven in-level (`M_MetalPlates006`, §1.3). Include the negative control (§3.3).
2. **Fix the 4 dead-trunk scales first.** They corrupt `mesh_union_footprint` and will corrupt any
   footprint statistic taken before the fix.
3. **Fill the west treeline gap** (one actor, y = +1 250 at x = −2 500) — the cheapest visible
   improvement in the park and a pure placement edit.
4. **Open a `Research/` receipt for the 6 000 → ±6 000 boundary decision** — whether the park's
   edge is a fence, a treeline, or fog, is a design call for LO, and §5.1/§5.3 are the input.

---

### One-line summary

> The wall ring is a **904.6 m² walled garden inside a 14 400 m² ground** — 92.8 % of the floor is
> an uncovered annulus and **65.2 % of it has no actor on it at all**; the ring's four constants in
> `GameplayParkTests.cpp:37-39` are **exact**, and the real gameplay is already happening 44 m
> outside them. The ground's material slot **is** `M_Asphalt002` (read from the *mesh*, §1.2 — the
> `.umap`'s 0 hits are the absence of an override, not a phantom), the 10 m "lattice" is a **UV
> texture repeat** proven from the `.obj` rather than an unmeasured guess, `AAA_Chain_01..06` and
> the "125 unknown meshes" are **both refuted**, and `ParkWallLamp` / `SM_IndCatwalk` are the only
> real phantoms.
