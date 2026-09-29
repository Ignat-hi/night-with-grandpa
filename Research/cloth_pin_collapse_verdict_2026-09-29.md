# Cloth pin-collapse verdict, hood decision, and performance position

**Date:** 2026-09-29
**Lane:** write + diagnostic. **Read-only** on the project; wrote only under `_staging/` and `Research/`.
**Status of the artefact under discussion:** `_staging/build/setup_cloak_cloth.py` — **written, dry-run clean, never executed.**
**Status of the plugin:** the three `ChaosClothAsset*` entries are in the `.uproject` as of this session's read
(`Get-Content NightWithGrandpa.uproject` → `ChaosClothAsset = True`, `ChaosClothAssetDataflowNodes = True`,
`ChaosClothAssetEditorCore = True`), but **the editor has not been restarted since they were added, so the
cloth classes have never been loaded and nothing in this document has been executed against a live class table.**

> **Citation rule honoured below.** Every `file:line` is from a command I ran in this session, or a file I read
> in this session. Anything I could not check is marked `UNVERIFIED`. Engine root is
> `C:\Users\Ignat\UE5.8\UE_5.8\Engine`, `Build/Build.version` = 5.8.3, CL 58210709, `++UE5+Release-5.8`
> (read this session).

---

## 0. Corrections to the brief, before anything else

Six figures in the brief do not survive measurement. Two of them are the numbers a reader would most
naturally trust, so they go first.

| Brief says | I measured | Where |
|---|---|---|
| "True point-to-surface deviation is **8.51 cm**, not the 7.67 the script reported" | **7.66 cm**, and it is the *same* for vertex-to-vertex and vertex-to-triangle | `_staging/geo/cloth_pin_analysis.json` → `deviation_m` |
| pin gaps "spaced 8.9 / 32.8 / **48.0** cm apart" | max ring gap **23.9 cm** (median 20.7, min 8.9) | same JSON → `pin_full.consecutive_gap_m` |
| "a ~**0.5 m** shoulder circumference" | collar region mean radius **20.2 cm** → ≈127 cm circumference | `_staging/geo/cloth_seam_cost.json`; inline band measurement |
| "**18** interactor properties" | `SOLVER_BUDGET` has **20** rows | `setup_cloak_cloth.py:339-414`, counted by regex |
| "1,926 lines" | **2,100** lines | `(Get-Content setup_cloak_cloth.py).Count` |
| "**stat cloth**" | **does not exist in 5.8.3.** The group is `ChaosClothAsset` | `ClothAssetPrivate.h:9` |

**On the 8.51 cm.** This is the one I most expected to reproduce and did not. I computed point-to-triangle
distance exactly (`point_tri_dist`, Ericson region tests) against all 19,880 source triangles, chunked.
Both measures come out 7.66 cm because the single worst decimated vertex is far from *everything* — its
nearest source vertex and its nearest source triangle are the same point. So the script's `max_vert_deviation
= 0.076676` (`decimate_cloth_sim_report.json:230`) is not "the wrong measure"; it is the right number for a
quantity that happens to coincide. **The deviation figure was never the real problem.** The real geometric
damage is elsewhere and is larger: surface area rose **15.4%** (2.7168 → 3.1371 m²,
`decimate_cloth_sim_report.json:75` and `:192`) and the hem sits **6.08 cm** lower (0.1273 → 0.0664). A
cloth sheet that has gained an eighth of its area and dropped its hem is not a coarse version of the
authored cloak; it is a different object.

---

## 1. The pin collapse: verdict

### 1.1 What actually happened

The pin did not collapse in the pin carrier. It collapsed in the decimator, and the carrier faithfully
carried the wreckage.

- The decimator ran with `pin_mode: "region"` (`decimate_cloth_sim_report.json:5`). Its only pin guard is
  gated on rigid mode: `if self.pin_mode == "rigid"` (`decimate_cloth_sim.py:767-771`). In `region` mode
  **pinned vertices have no protection whatsoever** and are collapsed like any other.
- Pin weight is carried on collapse as a max (`self.w[a] = max(self.w[a], self.w[b])`,
  `decimate_cloth_sim.py:796`), so a collapsed pin vertex donates its weight — but the *count* is whatever
  survives the heap.
- The guard set that actually shaped the result is rim protection. `_rim_protected` returns True for
  **any** boundary vertex when `rim_policy="protect"` (`decimate_cloth_sim.py:521-526`, policy recorded at
  `decimate_cloth_sim_report.json:220`), and `rim_interior` is the second-largest rejection bucket at
  **16,371** against **10,031** accepted collapses (`:208-218`).

So the decimator could only decimate by eating the interior. It left every rim intact and reduced
10,330 → 299 by destroying the middle. The result, measured by me:

| | source | decimated | ratio |
|---|---|---|---|
| boundary verts | 816 (7.9%) | **260 (87.0%)** | — |
| interior verts | 9,514 | **39** | 0.4% |
| edge length, median | 2.34 cm | 6.01 cm | ×2.6 |
| edge length, max | 4.60 cm | **135.42 cm** | ×29 |
| area | 2.7168 m² | 3.1371 m² | **+15.4%** |
| fully-pinned verts | 1,248 | **7** | 0.56% |
| pinned spacing | 0.10–2.35 cm (median 0.50) | 8.9–23.9 cm (median 20.7) | — |

**87% of the "sim mesh" is boundary. There are 39 interior vertices.** A cloth sheet is its interior; the
interior is what carries the stretch and bend constraints, the drape, and the collision response. A sheet
with 39 interior vertices and a 135 cm longest edge is not a simulation mesh. The 7-pin problem is a
*symptom* of this. Even a perfect 40-vertex collar bolted onto 39 interior verts would hang off a web with
no area to hang from.

The top of the sheet makes the same point geometrically. The seven fully-pinned vertices all sit within a
**0.28 cm** z band (1.4371–1.4399) and the gap between the two highest vertices in the whole mesh is
**0.02 cm** (`cloth_pin_analysis.json` → `top_of_sheet`). The 1,248-vertex shoulder yoke was crushed into a
flat 7-point cap. The top-10 z-gaps are 0.00016, 0.0002, 0.00056, 0.00027, 0.00157, 0.00004 m — six vertices
effectively coincident in z, then a jump to 0.0347 m.

### 1.2 The pin cannot be remapped onto this mesh

The brief offers "remap the pin band so it is a continuous collar rather than sparse points". I checked
whether that is even available, and it is not: **the decimated sheet has only 11 vertices above `W0`.** You
can pin at most 11. A continuous collar needs 44–75 (§1.3). On a 299-vertex mesh the two goals are not in
tension — they are arithmetically exclusive, and the pin always loses.

### 1.3 What a continuous collar actually costs — and a correction to my own first reading

The authored pin is not a collar. `z >= 1.4102` selects **1,248 of 10,330 vertices — 12.1% of the sheet in
1.4% of its height** (`decimate_cloth_sim_report.json:117-124`; measured independently) because the top of a
cloak is a broad horizontal shoulder dome, and a z-threshold captures the whole dome, interior included.

**I first wrote that no seam could be derived from this cap, and that was wrong.** My first pass computed
the cap "boundary" as all 1,248 vertices and concluded the cap is a surface layer with no rim, so a seam
would have to be authored from scratch. The defect was in my own comprehension, which added the *outside*
endpoint of each leaving edge as well as the inside one. Corrected
(`_staging/geo/analyse_pin_seam_cost_2026-09-29.py`):

| | verts | note |
|---|---|---|
| pinned cap (z ≥ 1.4102) | 1,248 | the whole shoulder dome |
| **cap rim — the usable collar** | **192** | **spacing 1.11 / 1.45 / 2.35 cm (median 1.45)** |
| cap interior | 1,056 | a dome lying on the shoulders; does not need to be kinematic |
| the rim's z band | 1.422327 – 1.422673 | 0.35 mm — a genuine closed horizontal ring |

**So a continuous collar ring already exists in the authored data**: 192 vertices at 1.45 cm median
spacing, on a single connected piece (`cap_components: 1`). Around a ≈127 cm collar perimeter (§0) that is
one anchor every 0.66 cm of fabric. It will not scallop, and it is **6.5× cheaper than the filled cap.**

Measured collar perimeter, for the spacing arithmetic: the 2.4 cm band straddling the falloff base `W0`
holds 126 vertices over an angular-ordered perimeter of 175.4 cm at mean radius 20.2 cm (min 9.5, max
27.9) — i.e. a ≈127 cm circumference. A seam at authored 2.34 cm spacing needs ≈75 vertices on that
perimeter; at 4.0 cm, ≈44. **The existing 192-vertex rim is already finer than either target**, so no
Blender re-author of the band is required at all.

The re-map is a selection change, not a modelling change: keep the 192 rim vertices at weight 1.0, drop
the 1,056 cap-interior vertices to 0.0, keep the existing falloff. The dome then follows the shoulders
instead of being welded to them, and the cloak hangs from a continuous line.

### 1.4 Recommendation — re-map the pin onto the existing rim, and reduce in-engine

**Do not try to repair the 299-vertex mesh. Discard it, and stop decimating the sim mesh in Blender.**

The engine has a purpose-built reduction with an explicit protect-the-region control that the Python
decimator does not have:

- `FChaosClothAssetRemeshNode_v2`, Dataflow node `"Remesh"` in category `"Cloth"`
  (`RemeshNode.h:34`), with `bRemeshSim = true` (`:48`) and `bRemeshRender = false` (`:85`).
- `DensityMapThresholdSim = 1.0` (`:73`) and the selection rule at `RemeshNode.cpp:2206-2215`: a triangle
  is **selected for remeshing iff all three of its vertices are below the threshold**. A density map of
  1.0 on the pin band and 0.0 on the body therefore leaves the band **untouched** and remeshes only the
  body. The header states it plainly: "the one not in the selection will remain unchanged" (`:55-58`).
- Resolution is a **fraction of input**, not a hard vertex target: `DensityMapSim` is a percentage
  (`:62-66`) and is divided by 100 at `RemeshNode.cpp:2342`
  (`DensityLowHigh = FVector2f(Low/100, High/100)`). So the free body can be taken to any density while
  the collar keeps full authored resolution. **The 299-vertex target and the continuous collar stop
  conflicting, because the target was never the constraint the engine imposes.**
- Weight maps survive: they are copied to the output collection with a hard `checkf`
  (`RemeshNode.cpp:1188-1191`), and the kinematic vertex set is reconstructed (`:1204`).

The plan this implies:

1. **Re-map the pin in Blender** — keep the **192 cap-rim vertices** at weight 1.0, drop the **1,056
   cap-interior** vertices to 0.0, leave the falloff alone. This is a selection change against existing
   data, not a re-model: no new geometry, no new FBX channel convention. Write it on the same
   `MaxDistance` FLOAT_COLOR/POINT channel the existing carrier already writes
   (`cloth_pin_carrier_decimated.py:267-275`).
2. Import the **full 10,330-vertex authored** cloak as the UE mesh — `SkeletalMeshImport` with
   `bImportSimMesh = true`, `bImportRenderMesh = true` (`SkeletalMeshImportNode.h:26,34,38`).
3. In Dataflow: `Remesh` with `bRemeshSim = true`, `bRemeshRender = false`, a density map of 1.0 on the
   192-vertex rim, low value on the body and on the released cap interior.
4. `ProxyDeformer` **after** `Remesh` — the node warns that it strips deformer bindings and says so
   explicitly (`RemeshNode.cpp:2288-2293`).

**Cost, in numbers.** The sim mesh lands at roughly **1,000–1,500 vertices**, not 299: the protected rim
(192) plus a body reduced to a chosen fraction of 9,082. That is 3.3–5× the "< 300" range the ≤0.5 ms
heuristic covers (§4). It is also **not a visual cost**, because the render mesh is untouched
(`bRemeshRender = false`) and the proxy deformer maps the coarse sim onto the full-resolution authored
render mesh. The player still sees all 10,330 vertices of cloak. The extra vertices are a *physics* cost
only.

**What it costs that matters:** a Blender pin re-map pass (a selection change, not a re-model), a Dataflow graph, and a measured performance
budget that is several times the heuristic. It buys the elimination of a visible artefact.

### 1.5 Which goal wins

**The continuous collar wins, and it is not close.**

- 7 anchors at 8.9–23.9 cm spacing is a provable artefact: fabric spanning 24 cm between kinematic points
  sags as a catenary, and the whole cloak can rotate about the ring. On a hooded antagonist in the dark at
  3 m, five scallops across the shoulders read immediately and break the silhouette.
- The ≤0.5 ms figure is an **unmeasured blog heuristic** in this project. The plugin has never loaded; no
  cloth has ever been solved here. It is not evidence, and it should not be allowed to outrank a visible
  defect.
- The architecture does not force the trade, because sim and render vertex counts are independent here.

If measurement later shows the physics is too expensive, the correct response is to **drop the sim mesh
count by widening the low-density region away from the collar** — Remesh's density map is a weighted
Low/High pair and can be non-uniform — or to suspend the solve when not rendered (§4). Not to thin the
collar again.

---

## 2. Hood: do not simulate it

**Decision: the hood stays RIGID (`GN_Hood_Rigid`). Closed. Do not re-open without new evidence.**

The reasoning, so it does not need re-deriving:

- The hood is a **closed shell**: `boundary: 0`, `chi: 0`, `genus: 1.0`, `loops: 0`, and the splitter's own
  verdict is `NOT simulable: no free rim` (`cloth_split_report.json:74-87`; source side `:27-41`).
- `boundary = 0` means there is no free rim, so there is nothing for gravity or the MaxDistance mask to act
  on. The MaxDistance mechanism is a per-vertex leash from the animated position, weighted by a map
  (`ClothEngineTools.cpp:205-206`: `MaxDistanceOffset = Low`, `MaxDistanceScale = High - Low`). On a closed
  shell that is pinned at its base and free nowhere, the mask can only shrink the dome uniformly. It cannot
  produce drape, and it cannot produce the one thing a hood needs — movement at the opening.
- It would cost a second asset, a second solve, and a collar seam at the join with the cloak, on a cloak
  that is already over the heuristic budget.
- And the payoff is a face that **the hood shadows itself**. The antagonist's face is read at close range;
  a simulated hood opening would mostly read as clipping through the head collider, which is a worse
  artefact than a static hood.

If a future art pass wants hood motion, the correct vehicle is a bone-driven or morph shape key on the
existing rigid hood, not a second cloth solve. That keeps the seam problem out of scope.

---

## 3. Corrections the editor lane must know (all verified this session)

These are engine facts that change how `setup_cloak_cloth.py` should be run. The runbook is
`_staging/build/VERIFY_cloth_readiness_2026-09-29.md`.

1. **`stat cloth` does not exist.** The stat group is `ChaosClothAsset`
   (`ClothAssetPrivate.h:9`); the legacy plugin's is `ChaosCloth` (`ChaosClothPrivate.h:9`). The counters
   are `ClothSimulationProxy.cpp:29-33`: *Tick Game*, *Tick Physics*, *Write Simulation Data*,
   *Calculate Bounds*, *End Parallel Cloth Task*. **Read "Tick Physics" for the solve cost.**
2. **There is no "import vertex colours" boolean in 5.8.** `bImportVertexColors` has **zero** matches
   anywhere in `Source/` and `Plugins/`. The option is the enum `EVertexColorImportOption::Type { Replace,
   Ignore, Override }` at `FbxMeshImportData.h:31-43`, surfaced as `VertexColorImportOption` on
   `FbxSkeletalMeshImportData.h:61` and `FbxStaticMeshImportData.h:27`. It must be **`Replace`**.
3. **A weight-map length mismatch is silent.** `ClothEngineTools.cpp:207-211`: if
   `MaxDistanceWeightMap.Num() != NumLodSimVertices`, the code returns a **uniform** `FPointWeightMap` with
   no warning. A MaxDistance map painted on the wrong mesh — or on the render mesh rather than the sim mesh
   — is discarded and the cloak floats, with nothing in the log. This is the single most likely invisible
   failure in the whole build.
4. **The silent no-op is proven, not inherited.** The full chain, read this session: `SafeSet`
   (`CollectionPropertyFacade.h:656-664`) looks the key up via `GetKeyNameIndex` (`:71`, which returns
   `INDEX_NONE` when absent), **never invokes the callable**, and returns `INDEX_NONE` with no log, no
   warning and no `check()`; `SetValue(const FName&, ...)` (`:455`) routes through it; and
   `UChaosClothAssetInteractor::SetFloatPropertyValue` (`ClothAssetInteractor.cpp:439`) is `void` and
   discards the index. **A typo and a success are indistinguishable from the return value alone.** Only
   `GetAllPropertyNames` before the write and a read-back after it can tell them apart. The same chain
   explains the weighted-pair hazard: `SetValue(int32, T)` (`:412-413`) is literally
   `SetWeightedValue(KeyIndex, Value, Value)`, so a plain float write of a weighted pair **silently
   collapses Low to High**. `MaxDistance` and `BackstopDistance` must go through
   `set_weighted_float_property_value`, which reaches `SetWeightedFloatValue(int32, const FVector2f&)` (`:410`).
5. **The three solver cvars the script uses all exist** — `p.ChaosClothAsset.SimulationDataCheckFinite`,
   `SimulationDataResetOnNonFinite`, `EnableAsyncClothInitialization` (plus `DeltaTimeDecay`,
   `WaitForAsyncClothInitialization`, `TransformClothSimulData`, `Thumbnail`).
6. **"Cannot tear" holds.** 85 case-insensitive `Tear` matches across the cloth and solver trees are all
   `CreateAreaConstraints` (cre-ate-A-rea) or `TearDown`/`Teardown`; a case-sensitive search for
   `bTear`, `TearEnabled`, `TearStiffness`, `OnTear`, `TearConstraint`, `TearVertex`, `TearThreshold` returns
   **2** hits, both `OnTearDownInternal` (Chaos Visual Debugger bridge teardown). **Zero cloth tearing.**
6. `SOLVER_BUDGET` has **20** rows, not 18.

---

## 4. Performance: the honest position

**The ≤0.5 ms figure does not apply to this cloak, and the "299 vertices is in range" reading is a
category error.**

The figure is a heuristic for a sim mesh under 300 vertices. Three things break it here:

1. **The mesh on disk was 10,330** — 34× over. The figure never described it as built.
2. The 299-vertex mesh is in range for *count* but not for *quality*: a 135 cm longest edge and 39 interior
   vertices (§1.1) mean the constraint graph is a shell of hem loops, not a cloth. A cheap solve of the
   wrong mesh is not a performance win.
3. The mesh that §1.4 actually recommends is ~1,000–1,500 vertices — **3.3–5× the range the heuristic
   covers.** So the recommendation *raises* the physics cost relative to the 299 plan, and that cost is
   unmeasured.

**What must be measured in PIE, not quoted:**

- `stat ChaosClothAsset` → **ClothSimulationProxy Tick Physics** is the per-frame solve. **Write Simulation
  Data** and **Calculate Bounds** are separate costs and are not free on a 1,300-vertex sheet; budget all
  three, not just the first.
- `stat ChaosSolver` (`ChaosSolverEnginePluginPrivate.h:12`) and `stat Chaos` (`ChaosStats.h:8`) for the
  solver thread and iteration cost.
- Read the numbers with **at least one other AI active**, because the night has multiple threats and the
  budget is per-frame, per-cloak, not per-cloak-in-isolation.
- Both the cloak visible and the cloak suspended, so the `WasRecentlyRendered` gate's saving is measured
  rather than assumed.

**The gate is not an optimisation — it is the only gate that exists.** I confirmed
`FClothSimulationProxy::ShouldEnableSolver` at `ClothSimulationProxy.cpp:1092-1108`: it switches only on
`SolverMode` and `CacheData.HasData()`, then returns `bSolverCurrentlyEnabled`. **No visibility, no
distance, no frustum branch exists in 5.8.3.** So an off-screen cloak costs full price every frame unless it
is suspended by hand, via `bSuspendSimulation` (`ClothComponent.h:463`, setters `:149`/`:153`).

And the reason `bEnableSimulation = false` is the wrong lever is worth keeping on the record: it is a
different flag (`ClothComponent.h:459`, setter `:164`) and turning simulation off reverts the mesh to the
skinned pose, so the cloak **pops** the moment it is re-enabled. `bSuspendSimulation` is the correct lever.

**The budget statement to carry forward:** *one antagonist cloak, ~1,000–1,500 sim vertices, self-collision
off, suspended when not rendered. Cost is `UNMEASURED` and must be read from `stat ChaosClothAsset` in PIE
with the rest of the night load running. The ≤0.5 ms heuristic does not apply and must not be quoted as if
it did.*

---

## 5. What is still unbuilt

- `setup_cloak_cloth.py` has **never been executed** (2,100 lines, 20 solver rows, dry-run clean only).
- The `ChaosClothAsset*` plugins are declared in the `.uproject` but the editor has not restarted since, so
  **the cloth classes have never been loaded into a live class table**. Every class-existence assertion in
  the script remains unproven at runtime.
- The decimated sim mesh is **not imported into the project** and the pin's survival through the UE FBX
  round-trip is **still `UNVERIFIED`** — the carrier proved it survives *Blender's* FBX reader
  (`cloth_pin_carrier_decimated.json:39-57`, `verified: true`, `lost: 0`), and its own handoff note says so
  (`cloth_pin_carrier_decimated.py:386-390`). It says nothing about UE.
- The hood decision in §2 removes one asset from scope; the cloak decision in §1.4 adds a Blender pin
  re-map (a selection change, not a re-model) and a Dataflow graph that do not exist yet.
- **Overall outcome: unbuilt.** Nothing in this document has been executed, and the measurements here are
  measurements of files on disk and of engine source — not of a cloth that has ever solved a frame.

## 6. Scripts I added (both read-only, both re-runnable)

- `_staging/geo/analyse_cloth_pin_2026-09-29.py` → `_staging/geo/cloth_pin_analysis.json`
  Independent re-measurement of both sheets: topology, boundary/interior split, edge-length distribution,
  vertex-to-vertex **and exact vertex-to-triangle** deviation, pin census, ring gaps, hem drop. Trusts no
  prior report.
- `_staging/geo/analyse_pin_seam_cost_2026-09-29.py` → `_staging/geo/cloth_seam_cost.json`
  What a continuous collar seam would cost on the authored sheet, and the test of whether the existing
  pinned cap contains one.
