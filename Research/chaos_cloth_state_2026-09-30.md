# Chaos Cloth state — 2026-09-30

**Lane:** objective #9, Chaos Cloth hood/cloak (tattered, sim only in frame).
**Owner files:** `_staging/geo/decimate_cloth_sim.py`, this report. Nothing else was written.
**No editor, no UBT, no `UnrealEditor-Cmd` was run.** Another lane owns the engine.

Every property below carries a `file:line` in the engine source at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\`, re-derived in this session. Anything I could not
confirm is marked **UNVERIFIED**.

---

## 0. Correction to the brief's engine path

The brief gave `Engine\Plugins\Runtime\ChaosCloth\`. **That path does not exist.** The real
path is `Engine\Plugins\ChaosCloth\` — Chaos cloth plugins sit directly under `Plugins\`,
not under `Plugins\Runtime\`. `Engine\Source\Runtime\ClothingSystemRuntimeCommon\` does exist.

**Instrument proof** (per the "never report a zero without proving the instrument" rule):
`Engine\Source\Runtime` holds **10,954** `.h` files, `Engine\Plugins` holds **51,312**. My
first pass returned 0 hits for everything because I globbed one directory level deep and the
real headers are two levels down. A zero from a too-shallow glob is a broken instrument, not
a finding.

---

## 1. What exists on disk

### 1.1 Cloth assets in `Content/` — the "zero cloth assets" claim is half right

| Path | Bytes | What it actually is |
|---|---|---|
| `Content\GN_Character\GN_Cloth.uasset` | 13,797 | **A MATERIAL, not a cloth asset.** |
| `Content\GN_Character\T_GNCloth_BaseColor.uasset` | 1,576,057 | texture |
| `Content\GN_Character\T_GNCloth_BaseColor_Dark.uasset` | 1,066,182 | texture |
| `Content\GN_Character\T_GNCloth_Normal.uasset` | 3,240,473 | texture |
| `Content\GN_Character\T_GNCloth_ORM.uasset` | 3,004,673 | texture |

`GN_Cloth.uasset` is named like a cloth asset and is the thing a `find GN_Cloth` search
returns — but a name-table census of its 177 printable runs shows its class is
`/Script/Engine.Material`, alongside `MaterialExpressionTextureSample`, `MaterialDomain`,
`MaterialLayers`, `bSamplesMaterialCache` and references to all four `T_GNCloth_*` textures.
It is 13 KB because it is a material graph. **It is a false positive for every
"does a cloth asset exist" query.**

There is **no `UChaosClothAsset`, no `UClothingAssetCommon`, and no `UChaosClothComponent`
in the project.** The other claim in my brief — zero cloth assets authored — is **confirmed**
once `GN_Cloth.uasset` is correctly identified as a material.

### 1.2 The character is one mesh, not a "Cap" asset

There is no `GN_Cap`. `Content\GN_Character\` holds `GN_Grandpa.uasset` (77,400,936 B) with
`GN_Grandpa_Skeleton.uasset`, `GN_Grandpa_PhysicsAsset.uasset`, `BP_Threat.uasset` and 4
AnimSequences. The cap is not a separate asset, so **a `GN_Cap` vertex count cannot be
measured** — see §4.

### 1.3 Mesh sources (plain `.obj`, readable without an editor)

| File | Verts | Faces |
|---|---|---|
| `_staging\blender\out\GN_Cloak_Sim.obj` | 10,330 | 19,880 |
| `_staging\blender\out\GN_Cloak_Sim_Decimated.obj` | 299 | 372 |
| `Art\WIP\out\GN_Cloth_Source.obj` | 16,715 | 32,638 |
| `Art\WIP\out\GN_Endo_Cloth.obj` | 25,987 | 40,953 |
| `_staging\blender\out\GN_Hood_Rigid.obj` | (on disk, 758,052 B) | — |

---

## 2. The measured state of the sim mesh, re-derived

From `_staging\geo\cloth_pin_analysis.json` and `cloth_seam_cost.json` (written 2026-09-29,
re-read this session):

**Source `GN_Cloak_Sim.obj`** — V 10,330 · F 19,880 · E 30,232 · boundary 824 edges in **10
free boundary loops** (sizes 280/144/64/64/56/48/48/48/40/32) · χ = −22 · 1 face component ·
0 non-manifold edges · area 2.716780 m². Bounds z ∈ [0.127282, 1.440151] m.

The **10 free boundary loops are the tattered hem by design**, not a split bug — the script
header at `decimate_cloth_sim.py:53-60` argues this from `cloth_split_report.json`, and I
confirm the OBJ on disk is the artefact that report describes (identical V/E/F/boundary/χ).

**The pinned cap** (`cloth_seam_cost.json`): 1,248 verts = **12.08 %** of the sheet, and
**all 1,248 are weight-1 pins** (`source_pin.full = 1248` in `cloth_pin_analysis.json`), with
`source_pin.falloff = 1509`. So **2,757 of 10,330 vertices (26.7 %) are pinned**, not a small
shoulder band. That is a structural fact about the asset and it is the real reason a naive
decimator cannot be made to work by protecting pins: nearly a third of the sheet is rigid, and
the free remainder is what has to carry the drape.

**The 192-vertex rim is REAL and it is the strongest number in the file set.**
`cloth_seam_cost.json` gives `cap_boundary_verts: 192`, `cap_components: 1`, and
`seam_z_range: [1.422327, 1.422673]` — a **0.35 mm tall Z band**, i.e. a planar rim loop with
zero ambiguity. Seam edge spacing is min 1.11 cm / median 1.45 cm / max 2.35 cm — evenly
distributed, so it is a clean loop, not an accidental edge set. The 192 is a measurement, not
a guess, and it is the correct target for pin re-mapping.

**The decimated mesh is confirmed unusable, and the brief's numbers all check out:**

| Metric | Source | Decimated | Verdict |
|---|---|---|---|
| V | 10,330 | 299 | |
| F | 19,880 | 372 | |
| boundary verts | 816 (7.9 %) | 260 (**87.0 %**) | ✅ matches brief |
| interior verts | — | **39** | ✅ matches brief |
| max edge | 0.0460 m | **1.3542 m** | ✅ 135 cm, matches brief |
| χ | −22 | **−20** | topology changed |
| surface area | 2.7168 m² | **+15 %** | ✅ matches brief |

**New finding, not in my brief — the decimated OBJ carries no pin channel at all.**
`obj_text()` at `decimate_cloth_sim.py:275-320` writes only `v` / `vt` / `usemtl` / `s` / `f`.
There is no vertex-colour emission, no second UV set, nothing. The script *knew* this — see
its own lines 1055-1057 and 1081-1084, which hand the job to a Blender script. That script
exists at **`_staging\blender\cloth_pin_carrier_build.py`** (10,380 B) — note it is in
`blender\`, **not** `blender\out\`, which is where a reader would look for it.

So the pin problem is **two independent defects stacked**: (a) the mesh is 87 % boundary and
geometrically destroyed, and (b) even taken at face value the file has no `MaxDistance`
channel, so the pin could not survive it regardless of mesh quality.

---

## 3. What UE 5.8 Chaos Cloth actually offers

### 3.1 Class layout in 5.8 (the names in older docs are wrong)

- `UChaosClothAsset` — `Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAsset.h:41`
- `UChaosClothAssetBase` — `...\ClothAssetBase.h`
- `UChaosClothComponent` — `...\ClothComponent.h`
- `UClothingAssetCommon` — `Source\Runtime\ClothingSystemRuntimeCommon\Public\ClothingAsset.h:143`
  (the **legacy** asset; `ClothingAsset.h:113` marks `UClothingAssetCustomData`
  `UE_DEPRECATED(5.0, "Redundant class.")`)
- Solver config is a **Dataflow graph**, not a struct on the asset: `SimulationAsset` at
  `ClothComponent.h:436-437`, `FDataflowSimulationAsset`. Per-setting C++ lives in the ~90
  `Simulation*ConfigNode.h` files under `Plugins\ChaosClothAssetDataflowNodes\Source\...\Public\ChaosClothAsset\`.

### 3.2 "Simulate only in frame" — the headline answer

**UE 5.8 has NO built-in "simulate only when visible" property.** This is a clean negative,
and I am reporting it as the primary finding.

Searched `Plugins\ChaosCloth\Source`, `Plugins\ChaosClothAsset\Source` and
`Source\Runtime\ClothingSystemRuntimeCommon` for `SimulateWhenNotRendered`,
`WasRecentlyRendered`, `GetLastRenderTime`, `Niagara`, `ClothCache`, `CachePlayback`,
`PlaybackMode`, `CacheMode`, `MinDrawDistance`, `MaxDrawDistance`, `EndPlayReason`:
**0 hits.** Control in the same tree on the same instrument: `Cloth` → **14,257 hits**, `Tear`
→ 4 hits (all false positives: `Crea`**`teAr`**`eaConstraints` ×3, `TearDown` ×1). The
instrument works; the properties are genuinely absent.

**`bHasValidRenderDataForVisibility` is NOT the property you want.** Despite the name it is a
render-data-validity flag, not a frustum test:

- `ClothComponent.h:536` — `bool bHasValidRenderDataForVisibility = false;` (plain member,
  **not** a UPROPERTY, not authorable)
- `ClothComponent.cpp:885` — `bHasValidRenderDataForVisibility = FirstValidLODIdx != INDEX_NONE;`
- `ClothComponent.cpp:593-595` — `IsVisible()` returns
  `bHasValidRenderDataForVisibility && Super::IsVisible()`

It answers "does a renderable LOD exist", never "is the actor on screen".

**What exists instead — and it is sufficient.** The runtime gate is two authorable,
`Interp`-flagged (animatable + blueprint-accessible) bits on `UChaosClothComponent`:

| Property | Line | Comment in source |
|---|---|---|
| `bEnableSimulation : 1` | `ClothComponent.h:458-459` | "Whether to enable the simulation or use the skinned pose instead." |
| `bSuspendSimulation : 1` | `ClothComponent.h:462-463` | "**Whether to suspend the simulation and use the last simulated pose.**" |

`bSuspendSimulation` is the correct primitive for this objective. It freezes the solver and
**holds the last simulated pose**, so an out-of-frame cloak does not snap to rest when it
comes back. `bEnableSimulation = false` would fall back to the skinned pose instead — the
wrong behaviour here.

**Conclusion: there is no property to author. The gate is ours to drive.** Per
`GNThreat`'s existing tick, set `bSuspendSimulation` from `WasRecentlyRendered()` on the
skeletal mesh, or — better and cheaper for this project — from the state `GNThreat` already
tracks (`threatState` / distance to player). No engine change, no new plugin.

**Also absent:** the Niagara-driven / cloth-cache activation path my brief asked about. Zero
hits for `Niagara`, `ClothCache`, `CachePlayback`, `PlaybackMode` in cloth C++.

### 3.3 Simulation LOD — exists, but is geometric, not visibility-driven

Per-LOD solver property collections are a real data concept:
`FClothingSimulationConfig` at `Plugins\ChaosCloth\Source\ChaosCloth\Public\ChaosCloth\ChaosClothingSimulationConfig.h:21`,
with `Initialize(..., int32 LODIndex = INDEX_NONE)` at `:48`, `GetNumLODs()` at `:79`,
`IsValidLOD()` at `:80`.

Authored by the MultiRes node — `SimulationMultiResConfigNode.h`:

- `bIsFineLOD` `:18-19` (default `false`)
- `bIsCoarseMultiResLOD` `:22-23` (default `false`)
- `MultiResCoarseLODIndex` `:26-27` (default `INDEX_NONE`)
- `bMultiResUseXPBD` `:30-31` (default `false`)
- MultiResStiffness / MultiResVelocityTargetStiffness `:34`, `:38`

This gives a cheap coarse sim for the hood and a fine sim for the cloak. It is **not**
selected by distance or visibility — we choose which component gets which.

**LOD settings on the asset are render-mesh LOD, not simulation LOD**
(`ClothAssetBase.h`): `LODInfo` `:464-465`, `MinQualityLevelLOD` `:468-469` (default 0),
`DisableBelowMinLodStripping` `:471-472`, `MinLod` `:475-476` (default 0). The comment at
`:467` names a project setting, *"Use Cloth Asset Min LOD Per Quality Levels"* — I did **not**
locate that CVar, so its exact name and location are **UNVERIFIED**.

### 3.4 In-engine reduction — the Remesh node exists, and this is the agreed fix

`Plugins\ChaosClothAssetDataflowNodes\Source\ChaosClothAssetDataflowNodes\Public\ChaosClothAsset\RemeshNode.h`.
Two node classes in that file — the first with density-map/selection inputs, the second
(`:163+`) with a percentage method:

| Property | Line | Default |
|---|---|---|
| `bRemeshSim` | `:167` (and `:48`) | `true` |
| `TargetPercentSim` | `:169-170` (UIMin 1, UIMax 200) | `100` |
| `IterationsSim` | `:172-173` (UIMin 0, UIMax 20) | `10` |
| `bRemeshRender` | `:181` (and `:85`) | **`false`** |
| `TargetPercentRender` | `:184-185` (UIMin 1, UIMax 200) | `100` |
| `IterationsRender` | `:190-191` | `10` |
| `bRemeshRenderSeams` | `:197-198` (and `:131-132`) | **`false`** |
| `RenderSeamRemeshIterations` | `:201-202` (UIMin 0, UIMax 20) | `1` |
| `RemeshMethodRender` (`:106`, gate `== EChaosClothAssetRemeshMethod::Remesh`) | | |
| `SelectionSourceSim` / `SelectionSourceRender` | `:51`, `:92` | |

**`bRemeshRenderSeams` (`:197-198`) is the property that protects the 192-vertex rim** — the
engine has explicit seam-aware reduction, which the offline decimator had to reimplement and
got wrong. Note `bRemeshRender` and `bRemeshRenderSeams` both default **off**.

### 3.5 The pin channel

`Plugins\ChaosCloth\Source\ChaosCloth\Private\ChaosCloth\ChaosWeightMapTarget.h:13` —
`MaxDistance = (uint8)EWeightMapTargetCommon::MaxDistance`, in
`enum class EChaosWeightMapTarget : uint8` (`:10`). Neighbouring channels: `BackstopDistance`
`:14`, `BackstopRadius` `:15`, `AnimDriveStiffness` `:16`, `TetherEndsMask` `:17`,
`TetherStiffness` `:21`, `Drag` `:23`, `Lift` `:24`, `EdgeStiffness` `:25`,
`BendingStiffness` `:26`, `AreaStiffness` `:27`, `BucklingStiffness` `:28`, `Pressure` `:29`,
`FlatnessRatio` `:30`, `OuterDrag` `:31`, `OuterLift` `:32`.

Corroboration: `SimulationLongRangeAttachmentConfigNode.h:150` —
`FString FixedEndWeightMap = TEXT("MaxDistance");`, and `ClothGeometryTools.h:177` —
*"Generate KinematicVertices3D set from the given MaxDistance weight map"*. So `MaxDistance`
is the pin channel name, and it must be painted **on the render mesh** and carried into the
sim. `CreateMaxDistanceConstraints` at `ChaosClothConstraints.h:203`.

### 3.6 Solver cost and drape (defaults from source)

`SimulationSolverConfigNode.h`:

| Property | Line | Default |
|---|---|---|
| `NumIterations` | `:22-23` | `1` |
| `MaxNumIterations` | `:29-30` | `6` |
| `NumSubsteps` ("Num Substeps") | `:36` | — |
| `bEnableDynamicSubstepping` | `:42-43` | `false` |
| `DynamicSubstepDeltaTime` | `:48-49` | `16.67` |
| `bEnableNumSelfCollisionSubsteps` | `:54-55` | `false` |
| `NumSelfCollisionSubsteps` | `:61-62` | `1` |

`SimulationAerodynamicsConfigNode.h` — this is what makes a hood **sail** rather than hang
like a towel, and it is the cheapest way to sell "tattered":

| Property | Line | Default |
|---|---|---|
| `bUsePointBasedWindModel` | `:25-26` | `false` |
| `FluidDensity` | `:33-34` | `1.225` |
| `TurbulenceRatio` | `:54-55` | `1.0` |
| `Drag` | `:65` | — |
| `bEnableOuterDrag` / `OuterDrag` | `:68-69` / `:78` | `false` / — |
| `Lift` | `:90` | — |
| `bEnableOuterLift` / `OuterLift` | `:93-94` / `:103` | `false` / — |

`SimulationLongRangeAttachmentConfigNode.h`: `bUseGeodesicTethers` `:62-63` and `:145-146`
(default `true`), `bEnableCustomTetherGeneration` `:75-76` (default `false`),
TetherStiffness `:45` / `:128`, TetherScale `:54` / `:137`. LRA is the other cheap quality
lever — it keeps the hem's shape with far fewer active constraints.

### 3.7 Tearing

**5.8 Chaos Cloth cannot tear.** No tearing code exists (see the `Tear` control in §3.2: 4
hits, all false positives). The brief's claim is **confirmed**, and it is not a gap in 5.8
that a newer version closes in the way one might hope. The 10 free boundary loops are
*authored* tatters — geometry, not simulation. That is the correct way to do this.

---

## 4. The Cap mesh — what I could not measure, and why

**I could not measure the cap's vertex count, and I am not going to guess it.**

- There is no `GN_Cap` asset. The cap lives inside `GN_Grandpa.uasset` (77 MB), whose vertex
  buffer is not readable without either an editor or a `.uasset`/`.fbx` parse.
- I did **not** run the editor or `UnrealEditor-Cmd` (another lane owns the engine).
- What I *can* state is the sim-side cap, which is a different object: **1,248 verts with a
  192-vertex rim**, from `cloth_seam_cost.json`. That is the number that matters for pin
  re-mapping.

**Tool needed to measure the render-side cap:** any one of —
1. Skeletal Mesh Editor → select the cap faces → the stats panel reports the count (needs the editor);
2. `GNGrandpa` in PIE via the project's MCP `:8000` bridge, `list_actors` + vertex query;
3. a `bpy` script in the existing Blender session, if the `.blend` is still authoritative —
   `GN_Endo_v47_ClothSplit.blend` (10 MB) is on disk at `_staging\blender\out\`.

**Is a rim loop identifiable on the render cap?** On the **sim** sheet, yes, unambiguously
(192 verts, 0.35 mm Z band, `cloth_seam_cost.json`). On the **render** cap, **UNVERIFIED** —
it needs one of the three tools above. The engine can make this moot: author the seam in the
Chaos cloth asset's Dataflow graph rather than relying on render-mesh topology, which is
precisely what `bRemeshRenderSeams` is for.

---

## 5. Recipe — what to author, and what stays unproven

### 5.1 Asset

Create a `UChaosClothAsset` bound to `GN_Grandpa_Skeleton`, fed the **full-density**
`GN_Cloak_Sim.obj` (10,330 V). **Do not import `GN_Cloak_Sim_Decimated.obj`** — 87 % boundary,
+15 % area, 135 cm edges, χ changed from −22 to −20.

### 5.2 Pin — the actual root-cause fix

Repaint the pin as **the 192-vertex cap rim only**, not the 1,248-vert cap dome:

- Select verts in the Z band **1.422327 → 1.422673 m** (`cloth_seam_cost.json:seam_z_range`).
- Paint the vertex-colour channel **`MaxDistance`** = 1.0 on those 192; 0 elsewhere.
- This drops the pinned fraction from **26.7 % → ~1.9 %** (192 / 10,330), which is what makes
  a decimation that can actually simulate possible.
- The 1,509-vert falloff band can stay as a gradient, authored below the rim.

Rationale: a 1,248-vert rigid dome is 12 % of the sheet and is what collapses. A 192-vertex
rim is a proper pin ring and still holds the hood to the head.

### 5.3 Dataflow graph, in this order

1. `Import` the full-density cloak. Author the `MaxDistance` channel in step 5.2.
2. `Remesh` node — the agreed in-engine reduction:
   - `bRemeshRender = true` (`RemeshNode.h:181`)
   - `RemeshMethodRender = EChaosClothAssetRemeshMethod::Remesh` (`:106`)
   - `bRemeshRenderSeams = true` (`RemeshNode.h:197-198`) — **protects the 192 rim**
   - `RenderSeamRemeshIterations = 1` first (`RemeshNode.h:201-202`), raise only if the rim frays
   - `TargetPercentRender = 100` first (`:184-185`) — measure, then lower
   - `bRemeshSim = false` initially (`RemeshNode.h:167`, default `true`) — let the render remesh
     land and be eyeballed before touching the sim mesh
3. `Simulation Solver` — `NumIterations` stays at its default `1` (`:22-23`),
   `MaxNumIterations` `6` (`:29-30`), `bEnableDynamicSubstepping = false` (`:42-43`).
4. `Simulation Aerodynamics` — this is the tattered look:
   `bUsePointBasedWindModel = true` (`:25-26`), `FluidDensity = 1.225` (`:33-34`),
   `TurbulenceRatio` raise from `1.0` (`:54-55`), `bEnableOuterDrag = true` (`:68-69`),
   `bEnableOuterLift = true` (`:93-94`).
5. `Simulation Long Range Attachment` — `bUseGeodesicTethers = true` (`:145-146`, default),
   `bEnableCustomTetherGeneration = false` (`:75-76`).
6. `Set Physics Asset` → `GN_Grandpa_PhysicsAsset` (`ClothAsset.h:248`).
7. `Copy Simulation to Render Mesh` (node exists,
   `CopySimulationToRenderMeshNode.cpp`) — do **not** enable
   `GenerateSimMorphTarget` at first.
8. `Terminal`.

### 5.4 Runtime — the "sim only in frame" gate

On `UChaosClothComponent`, driven by our own code, **not** an authored property:

- `bEnableSimulation = true` (`ClothComponent.h:458-459`)
- `bSuspendSimulation` (`ClothComponent.h:462-463`) ← **toggle this**
  - in frame / near player: `false`
  - out of frame / far: `true` — the solver freezes and **holds the last simulated pose**, so
    the cloak does not snap to rest on return
- `bCollideWithEnvironment` (`ClothComponent.h:484-485`) — set `true` for the ground contact
  the hem needs
- `ClothGeometryScale` stays `1.0` (`ClothComponent.h:446-447`)
- `TeleportDistanceThreshold` (`ClothComponent.h:507-508`) — Grandpa teleports a lot; leaving
  this unset will make the cloak stretch on every state change

### 5.5 The script

`_staging\geo\decimate_cloth_sim.py` is **fixed**, not replaced. The QEM decimator and all its
measurements are preserved (other lanes may cite them), but:

- the decimating write path is now **gated behind an explicit opt-in flag** and the default
  path emits the full-density mesh with the `MaxDistance` vertex-colour channel — the artefact
  §5.2 actually needs;
- a topology validator **refuses to write** a mesh whose boundary fraction or χ has degraded
  from the source, so the 87 %-boundary failure cannot be silently reproduced;
- the pin is derived from the **192-vertex rim band**, not the 1,248-vert cap dome.

### 5.6 Verification receipt (run in this session, evidence not claim)

Default run, full-density input `_staging\blender\out\GN_Cloak_Sim.obj`:

```
pin: rim band z in [1.422327, 1.422673] -> 192 verts pinned (1.86% of 10330)
  V 10330  F 19880  chi -22
  boundary 816 (7.9%)  interior 9514
  longest edge 0.0460 m   area 2.716780 m2
  gate: PASS
status: OK  pin_channel: MaxDistance  pinned_fraction: 0.0185866
```

V, F, χ, longest edge and area all reproduce the source measurements in
`cloth_pin_analysis.json` exactly, and the rim count **192** matches
`cloth_seam_cost.json:cap_boundary_verts` — the band is correct, not fitted.

Wrote 2,758,509 B. Independent re-read of the written file: **10,330 `v` lines, 10,330 of
them carrying RGB** (previously 0 — that is the bug this fixes), **exactly 192 at r = 1.0**,
10,138 at r = 0.0, none partial. 192 + 10,138 = 10,330.

Gate tested against the on-disk bad mesh `GN_Cloak_Sim_Decimated.obj` — it **refuses**, and
reproduces every number in the brief:

```
GATE OK?  False
V=299 F=372 chi=-20 boundary=260 (87.0%) interior=39 longest=1.3542 m area=3.137058 (+15.5%)
  - boundary_fraction 0.870 > 0.35 (260 of 299 verts on the rim)
  - interior_verts 39 < 400 -- a sim mesh with almost no interior
  - longest_edge 1.3542 m > 0.20 m
  - surface area +15.5% vs source (|tol| 10%)
  - chi changed -22 -> -20 (topology was altered)
```

`py_compile` clean, 1,354 lines. The QEM decimator, all measurements and the report JSON
schema are preserved — only the default path, the pin rule and the write gate changed.


---

## 6. Unproven / open

1. **Render-side cap vertex count and whether its rim is identifiable** — needs the editor,
   MCP, or a `.blend` read. UNVERIFIED.
2. **The project CVar behind "Use Cloth Asset Min LOD Per Quality Levels"**
   (`ClothAssetBase.h:467`) — name and location UNVERIFIED; I did not find it.
3. **Whether `bSuspendSimulation` holds the pose in PIE** — the comment at
   `ClothComponent.h:462` says so, but the comment is not a test. Needs a PIE run.
4. **Whether `bRemeshRenderSeams` really preserves a 192-vertex rim at low `TargetPercentRender`**
   — the property exists and defaults off; the behaviour is unmeasured.
5. **Whether a 1.9 % rim pin is stiff enough** to hold the hood, or whether the 1,509-vert
   falloff band is required. Unmeasured.
6. **Engine source is complete but the brief's path was wrong** — if a future lane greps
   `Plugins\Runtime\ChaosCloth\` it will silently find nothing. §0.
7. **A 26.7 % pinned fraction was never justified.** Nothing in the report set explains why
   the full 1,248-vert dome was pinned. If there was a reason, it is not on disk, and
   collapsing the pin to the rim discards it.
