# Chaos Cloth Setup Spec — GN_Hood + GN_Cloak (todo #9 / LO rule N16)

> **Written 2026-09-27. READ-ONLY research. No project file was modified. No editor was touched.**
> Engine: **UE 5.8.3** at `C:\Users\Ignat\UE5.8\UE_5.8`.
> Every claim below carries a `file:line` citation from disk. Anything I could not confirm is
> marked `UNVERIFIED` with the exact command that would confirm it.
> Source scene (newest, verified by directory scan): **`E:\GNight\Art\WIP\GN_Endo_v44.blend`**
> (26.09.2026 01:04:10) — *not* the v40 that `AGENTS.md` §3.2/§3.4 still names.

---

## 0. TL;DR — the recommended configuration

1. **Enable the `ChaosClothAsset` plugin first.** It is absent from `NightWithGrandpa.uproject:16-77`. Without it there is no cloth at all.
2. **One `UChaosClothAsset` (`CL_GN_HoodCloak`), two patterns** (hood, cloak) — not two assets, not the joined body mesh.
3. Bind to **`GN_Grandpa.uasset` + `GN_Grandpa_PhysicsAsset.uasset`**. `GN_Grandpa_v43.uasset` has **no** PhysicsAsset and cannot do cloth collision.
4. Sim mesh target **~4,700 verts / ~9,200 tris**; render mesh stays at the existing **17,034 cloth verts**.
5. Dense at the collar, sparse at the hem: **Edge 40/10, Bend 0.15/0.02, Damping 0.06, Density 0.55 (heavy wool)**.
6. Drive attachment with **`MaxDistance` weight map + Tethers + `ReferenceBoneIndex`**. There are **no Kinematic Targets in 5.8.**
7. Off-frame pause = **`SuspendSimulation()`** called from a `WasRecentlyRendered` check. **No automatic frustum gate exists.**
8. Tatter = **geometry already baked** (101 hem faces deleted) + the `MATERIAL_SPEC.md` §4.5 masked-alpha rim fray. No new bake-time cuts.
9. `GN_Cloth` must go **`BLEND_Masked` + `Two Sided`** before cloth works, and it is currently `BLEND_Opaque`.
10. Cloth AnimNotifies `Pause/Resume/Reset Clothing Simulation` exist and are the cleanest reset hook.
11. `PhysicsAsset` is the *only* collision source in 5.8 — `ClothLODData.h:40-42` deprecates `CollisionData` outright.
12. **Verification gate: `stat ChaosClothAsset` must read ~0.00 ms with the threat off-screen, non-zero in frame.**

---

## 1. Cloth asset plan

### 1.1 How many objects? — One asset, two patterns

| Option | Perf | Fidelity | Verdict |
|---|---|---|---|
| **A. One `UChaosClothAsset`, 2 patterns** | **1 proxy, 1 solver substep, 1 suspend call** | Hood↔cloak interact (hood tucks under the collar — see §1.4) | **✅ RECOMMENDED** |
| B. Two `UChaosClothAsset`s | 2 proxies, 2 substeps, 2 gates | Hood and cloak cannot collide with each other; a visible gap opens at the collar | ✗ |
| C. Cloth on the joined 271k-vert mesh | Catastrophic — you would sim all 32k+ cloth tris *and* fight the 200k metal tris | n/a | ✗ |
| D. Legacy inline `UClothingAssetCommon` on the SkeletalMesh section | Works, still supported | No Dataflow, no proxy deformer, editor is legacy | Fallback only |

**Why A, structurally:** in UE 5.8 `UChaosClothAssetBase` **is a `USkinnedAsset`**
(`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAssetBase.h:47-50`).
The cloth asset carries **its own mesh** — it is not a section flag on the parent SkeletalMesh. So "use the
joined mesh" is not offered by the engine any more; you must extract the cloth region into a new skinned
asset either way. Patterns then let one asset hold hood + cloak as separate simulated sheets that still
share a solver. `FClothPatternToDynamicMesh::Convert` takes an explicit `PatternIndex`
(`ClothPatternToDynamicMesh.h:31-39`) and `UChaosClothAsset::GetNumClothSimulationModels()` returns `1`
(`ClothAsset.h:169-172`) — one model, N patterns. That is exactly option A's shape.

**Legacy path, for the record:** the old inline route still exists — `UClothingAssetCommon` carries
`PhysicsAsset` (`Engine\Source\Runtime\ClothingSystemRuntimeCommon\Public\ClothingAsset.h:292`),
`ClothConfigs` (`:297`), `LodData` (`:325`), `LodMap` (`:329`), `UsedBoneNames` (`:333`),
`UsedBoneIndices` (`:337`), `ReferenceBoneIndex` (`:341`).

### 1.2 Names and folders

| Asset | Path |
|---|---|
| Cloth asset | `/Game/GN_Character/Cloth/CL_GN_HoodCloak` |
| Hood pattern (sim sheet) | pattern 0, internal name `GN_Hood` |
| Cloak pattern (sim sheet) | pattern 1, internal name `GN_Cloak` |
| Sim mesh (skinned, extracted) | `/Game/GN_Character/Cloth/SM_GN_HoodCloak` |
| Render mesh (skinned, extracted) | `/Game/GN_Character/Cloth/RM_GN_HoodCloak` |
| Torn variant | `/Game/GN_Character/Cloth/CL_GN_HoodCloak_Torn` |
| PhysicsAsset (existing, reuse) | `/Game/GN_Character/GN_Grandpa_PhysicsAsset` |

### 1.3 Triangle budget — measured, not guessed

| Quantity | Value | Source |
|---|---|---|
| Whole character, UE import | 271,127 verts / 241,654 tris | task brief — `UNVERIFIED` by me (binary mesh tables not decoded) |
| **Cloth slot, Blender lane** | **17,034 verts**, **32,662 of 40,977 tris** | `Research\MATERIAL_SPEC.md:717-719` `[VERIFIED by that lane]` |
| Cloth slot as % of scene tris | **79.7 %** | 32,662 / 40,977 — the cloth *is* the mesh |

> ⚠ **Two irreconcilable totals exist on disk.** `MATERIAL_SPEC.md:719` says the Blender scene is
> 40,977 tris total; the brief says the UE import is 241,654. These are different pipelines
> (pre/post join, pre/post subdivision) and nothing in `Research\` reconciles them.
> `UNVERIFIED` — confirm with:
> ```powershell
> # authoritative UE-side counts, all sections, all LODs:
> Select-String -Path E:\GNight\Research\CLAIMS_LEDGER.md -Pattern 'vert|tri|section' -CaseSensitive:$false | Select-Object -First 20
> ```
> **This does not block the spec** — the sim-mesh budget below is driven by the *cloth* figure (17,034),
> not the total.

**Sim-mesh budget (what actually matters for cost).** Target **2 cm average edge** on the sim sheet:

| Piece | Rough extent | Rows × Cols | Verts | Tris |
|---|---|---|---|---|
| Hood | 0.50 m tall, 0.85 m circ. | 25 × 42 | ~1,050 | ~2,100 |
| Cloak | 0.90 m drop, 1.65 m circ. hem | 45 × 82 | ~3,690 | ~7,380 |
| **Total sim** | | | **~4,740** | **~9,480** |

**Render mesh:** keep the existing **17,034 cloth verts**. Render:sim ratio ≈ **3.6 : 1**, which is inside
the normal band — the render sheet carries the 10–14 mm fold field
(`MATERIAL_SPEC.md:718`, amplitudes 10.2/10.8/14.0 mm) that the 2 cm sim sheet is far too coarse to
represent, and `SkinningKernelRadius` / `bSmoothTransition` weld sim→render
(`ClothLODData.h:33`, `:37`).

**Do NOT add a fold normal map** — `MATERIAL_SPEC.md:726-741` computes the fold slopes as
6.5° / 8.2° / 14.3°, all well under the ~15° where a normal map starts carrying real information.
A fold normal on top of folded geometry double-counts the same shape.

### 1.4 What the eyes say about the actual geometry

From `E:\GNight\Art\WIP\v44_shot5_material_pass.png` and `v44_shot3_full_body.png` (26.09 01:08-01:09,
the newest render family — `AGENTS.md` §3.3's `viewport_v7` is from **14.09** and is stale):

- **The hood and cloak are visually two pieces that overlap**, not one sheet. The cloak has a thick
  **rolled collar band**; the hood's lower rim tucks *behind* it. They touch and must not interpenetrate.
- **The hood apex has a visible split/notch** (upper-right of the hood in `v44_shot5`). An open
  boundary at a cone apex is the single worst case for a cloth solver — see Risk R1.
- **The hood front is a hard-cut face opening** that passes close to the metal face frame. See Risk R3.
- **The hem tatter is already real geometry** — hard rectangular notches, not alpha. 101 deleted faces
  per `MATERIAL_SPEC.md:718`. Do **not** re-cut in Blender; do **not** alpha-cut the hem (Risk R5).
- **Tessellation is low-frequency** — broad smooth panels, few fold lines, visible flat facets on the
  hood. The 2 cm sim grid will be *denser* than the current cloth in places. This is fine and expected.
- The Blender renders are **untextured grey clay** — `GN_Cloth` is not assigned in the Blender lane.
  Irrelevant to cloth sim, but do not judge cloth material work from these PNGs.

---

## 2. Chaos Cloth asset creation — every field that must be set

### 2.1 The class and where it actually lives

⚠ **The path in the task brief is wrong.** `Engine\Source\Runtime\Engine\Classes\PhysicsEngine\ChaosClothAsset.h`
**does not exist** in this install (verified by `Test-Path` — MISS). In UE 5.8 `UChaosClothAsset` is a
**plugin** class:

- `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAsset.h:41` — `class UChaosClothAsset : public UChaosClothAssetBase`
- `…\ClothAssetBase.h:47-50` — `UChaosClothAssetBase : public USkinnedAsset, IDataflowContentOwner, IDataflowInstanceInterface`

### 2.2 Prerequisite — the plugin is not enabled

`E:\GNight\NightWithGrandpa.uproject:16-77` lists 10 plugins: `ModelContextProtocol`, `AllToolsets`,
`NVDECElectra`, `NVCodecs`, `RivermaxMedia`, `OptiXDenoise`, `RivermaxSync`, `DLSS`, `Streamline`,
`DLSSMoviePipelineSupport`, `ExternalGPUStatistics`.
**Neither `ChaosClothAsset` nor `ChaosCloth` is present.**

Dependency chain (read from the `.uplugin` files):

- `Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin` → modules `ChaosClothAsset`,
  `ChaosClothAssetEngine`, `ChaosClothAssetTools`; requires `ChaosCloth=True`, `GeometryCache=True`, `Dataflow=True`
- `Engine\Plugins\ChaosCloth\ChaosCloth.uplugin` → modules `ChaosCloth`, `ChaosClothEditor`; requires `ChaosCaching`, `Buoyancy`, `Water`

Enabling the parent pulls the children, so **one** entry suffices:

```json
{ "Name": "ChaosClothAsset", "Enabled": true }
```

> **This edits `NightWithGrandpa.uproject`. The task forbids modifying files, so this is a
> hand-off step for LO, not something this spec performed.** It also requires an editor restart.
> After restart, confirm by boot-log line (not by a `deferred - dummy variable created` line —
> see `AGENTS.md` §2.6 for why that distinction matters):
> ```
> Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'ChaosCloth|Dataflow'
> ```
> `UNVERIFIED` — the plugin is not enabled, so no boot log proves it loads.

### 2.3 `UChaosClothAsset` properties (the asset's own UPROPERTYs)

| Field | `file:line` | Set to | Note |
|---|---|---|---|
| `Skeleton` | `ClothAsset.h:244-245` | `GN_Grandpa_Skeleton` | `EditCondition = "!HasDataflow()"` |
| `PhysicsAsset` | `ClothAsset.h:248-249` | `GN_Grandpa_PhysicsAsset` | **Category = Collision.** The only collision source — see §6 |
| `ClothSimulationModelId` | `ClothAssetSKMClothingAsset.h:96-97` | `INDEX_NONE` for a plain Cloth Asset | Only meaningful for Outfit Assets |
| `Asset` (on the SKM clothing binding) | `ClothAssetSKMClothingAsset.h:88-89` | `CL_GN_HoodCloak` | This is the object that goes on the SkeletalMesh section |
| Build | `ClothAsset.h:112-116` | — | `Build(ClothCollections, …)` — Dataflow-driven, not hand-authored |

Setter API: `SetPhysicsAsset` (`ClothAsset.h:130`), `SetClothCollections` (`ClothAsset.h:103`),
`SetAsset` (`ClothAssetSKMClothingAsset.h:30`), `BuildLODModel` (`ClothAsset.h:65`).

### 2.4 ⚠ `ClothingGeometry` does not exist — here is what replaced it

The brief asks for "ClothingGeometry (mesh, collision data, simulated)". **There is no such struct in 5.8.**
It was a UE4 `UClothingAsset::ClothingGeometry` array. In 5.8 the equivalent data lives in
`FClothLODDataCommon`:

| 5.8 field | `file:line` | Replaces |
|---|---|---|
| `PhysicalMeshData` | `ClothLODData.h:25` | the old `ClothingGeometry` mesh+sim arrays |
| `PointWeightMaps` | `ClothLODData.h:50` | the old `ParameterMasks` |
| `CollisionData` | `ClothLODData.h:40-42` | **⚠ `UE_DEPRECATED(all, "This property is no longer supported. Use a Physics Asset instead.")`** |
| `ParameterMasks_DEPRECATED` | `ClothLODData.h:44-46` | `UE_DEPRECATED(5.5, "…Use PointWeightMaps instead.")` |
| `bUseMultipleInfluences` | `ClothLODData.h:29` | multi-triangle sim→render interpolation |
| `SkinningKernelRadius` | `ClothLODData.h:33` (default `100.0f`) | influence search radius |
| `bSmoothTransition` | `ClothLODData.h:37` | skinned↔sim blend on LOD change |

**`FClothPhysicalMeshData`** (`Engine\Source\Runtime\ClothingSystemRuntimeCommon\Public\ClothPhysicalMeshData.h`):

| Field | line | Set |
|---|---|---|
| `Vertices` | `:91` | sim positions (auto from pattern) |
| `Normals` | `:95` | auto |
| `Indices` | `:105` | auto |
| `WeightMaps` | `:109` | **the masks** — §2.6 |
| `InverseMasses` | `:113` | from `Density`, `CalculateInverseMasses()` `:53` |
| `BoneData` | `:117` | skin weights of the sim mesh |
| `SelfCollisionVertexSet` | `:121` | `BuildSelfCollisionData(radius)` `:50` |
| `EuclideanTethers` / `GeodesicTethers` | `:125` / `:129` | `CalculateTethers()` `:59` |
| `NumFixedVerts` | `:137` | pinned verts (the collar) |
| `MaxDistances_DEPRECATED` | `:139-145` | `UE_DEPRECATED(5.4, "Use WeightMaps instead.")` |
| `BackstopDistances_DEPRECATED` / `BackstopRadiuses_DEPRECATED` / `AnimDriveMultipliers_DEPRECATED` | `:146-151` | all superseded by `WeightMaps` |

### 2.5 Simulation parameters — `UChaosClothConfig`, with starting values for a **heavy wet Soviet cloak**

`Engine\Plugins\ChaosCloth\Source\ChaosCloth\Public\ChaosCloth\ChaosClothConfig.h:56` —
`class UChaosClothConfig : public UClothConfigCommon`. All stiffness/wind values are
`FChaosClothWeightedValue` (`:12-35`): `Low` (`:24`) / `High` (`:34`), weight-map-interpolated per particle.
**A single number below = the `Low` value; the parenthetical is the `High`.**

| Parameter | `file:line` | Engine default | **GN start** | Why |
|---|---|---|---|---|
| `Density` | `:120` | `0.35` | **0.55** | Table at `:110-117`: Melton Wool 0.7, **Heavy leather 0.6**, Cotton 0.2. A soaked 1979 wool cloak sits between wool and leather. This is the single most important number — it is what makes it *heavy*. |
| `MassMode` | `:89-97` | — | **`Density`** | `:96`: "Density is usually the preferred way of setting mass since it allows matching real life materials' density values" |
| `MinPerParticleMass` | `:124` | `0.0001f` | `0.0001f` | keep |
| `EdgeStiffnessWeighted` | `:133` | `{1,1}` | **{40, 10}** | High at collar, low at hem. 40 is stiff-but-not-rigid; a cloak that cannot wrinkle at the shoulder reads as sheet metal. |
| `BendingStiffnessWeighted` | `:142` | `{1,1}` | **{0.15, 0.02}** | Very low. Wet wool has almost no bend memory. This is what makes it drape instead of stand. |
| `AreaStiffnessWeighted` | `:183` | `{1,1}` | **{10, 1}** | Area preservation is what stops the sheet thinning out when it folds. |
| `bUseBendingElements` | `:146` | `false` | `true` | `:144` "more accurate bending element constraints". Accurate, not fast. Enable — 9.5k tris is small. |
| `BucklingRatio` | `:153` | `0.f` | **0.6** | `:150` — after folding past this ratio, switch to `BucklingStiffnessWeighted`. Wet cloth buckles. |
| `BucklingStiffnessWeighted` | `:163` | `{1,1}` | **{0.02, 0.005}** | much softer than bend, per `:157` |
| `FlatnessRatio` | `:174` | `{0,1}` | **{0, 0.15}** | slightly flattens the baked fold rest-angles so the sim does not fight the 10-14 mm fold field |
| `TetherStiffness` | `:201` | `{1,1}` | **{0.8, 0.2}** | Long-range attachment. `:191-193` warns it "can lead to an unnatural pull string puppet like behavior" — hence low at the hem |
| `TetherScale` | `:211` | `{1,1}` | **{1.0, 1.05}** | slightly loose at the hem so it can swing |
| `bUseGeodesicDistance` | `:219` | `true` | `true` | `:215-217` slower setup, "less prone to artifacts". Keep. |
| `DampingCoefficient` | `:289` | `0.01f` | **0.06** | `:285-287` global point damping. 6× default — wet cloth is damped. Do **not** exceed ~0.12 or it reads as slow-motion (§8 R2). |
| `LocalDampingCoefficient` | `:298` | `0.f` | **0.015** | `:292-294` damps only *deviation* from global motion — kills jitter without slowing the swing. More expensive (`:295`). |
| `GravityScale` | `:366` | `1.f` | `1.f` | |
| `bUseGravityOverride` | `:362` | `false` | `false` | keep project gravity; `Gravity` at `:370` is `{0,0,-980.665}` |
| `Drag` | `:318` | `{0.035,1}` | **{0.12, 0.04}** | Wet cloth catches air. |
| `Lift` | `:344` | `{0.035,1}` | **{0.09, 0.03}** | Lift slightly under drag — a heavy sheet. |
| `bEnableOuterDrag` / `bEnableOuterLift` | `:321` / `:347` | `false` | **`true`** | gives the separate backface values (`OuterDrag` `:332`, `OuterLift` `:358`) |
| `bUsePointBasedWindModel` | `:306` | `false` | `false` | `:302-303` — "prevents the cloth to interact with the surrounding environment … even when there is no wind". Keep the accurate model. |
| `LinearVelocityScale` | `:413` | `{0.75,0.75,0.75}` | **{0.85,0.85,0.85}** | how much of the bone's motion enters the sim. 0.75 under-drives a walking cloak. |
| `AngularVelocityScale` | `:446` | `0.75f` | `0.85f` | |
| `VelocityScaleSpace` | `:407` | `ReferenceBoneSpace` | keep | `:409-410` — "the closest bone to the root on which the cloth section has been skinned" |
| `bEnableLinearVelocityClamping` | `:419` | `false` | **`true`** | |
| `MaxLinearVelocity` | `:426` | `{1000,1000,1000}` | **`{600,600,600}``** | **This is the Charge-explosion guard** (§8 R2). Default is ~22 m/s per axis; a Charge sprint is ~6 m/s, so 600 is generous but finite. |
| `bEnableLinearAccelerationClamping` | `:432` | `false` | **`true`** | |
| `MaxLinearAcceleration` | `:439` | `{60000,60000,60000}` | **{20000,20000,20000}** | |
| `bEnableAngularVelocityClamping` | `:452` | `false` | `true` | |
| `MaxAngularVelocity` | `:459` | `200.f` | `180.f` | |
| `CollisionThickness` | `:227` | `1.0f` | `1.0f` | scaled by `ClothGeometryScale` = 1.0 |
| `FrictionCoefficient` | `:231` | `0.8f` | **1.0** | wet cloth grips |
| `bUseCCD` | `:238` | `false` | **`true`** | `:234-236` "prevent any missed collisions between fast moving particles and colliders". Costs perf; at 9.5k tris it is cheap insurance for Charge. |
| `bUseSelfCollisions` | `:242` | `false` | **`true`** | mandatory — see §8 R1 |
| `SelfCollisionThickness` | `:246` | `2.0f` | **1.4** | `:244` "total thickness of cloth is 2x this value" → 2.8 cm. Thicker than the 2 cm sim grid ⇒ the cloak cannot pass through itself at the collar. |
| `SelfCollisionFriction` | `:250` | `0.f` | `0.2` | |
| `bUseSelfIntersections` | `:254` | `false` | **`true`** | `:252` "try to fix any cloth intersections that are not handled by collision repulsions" — the backstop for the apex split |
| `bUseSelfCollisionSpheres` | `:258` | `false` | `true` | |
| `SelfCollisionSphereRadius` | `:262` | `0.5f` | `0.4f` | |
| `SelfCollisionSphereStiffness` | `:266` | `1.f` | `0.6f` | softer spheres = less jitter |
| `bUseLegacyBackstop` | `:282` | `false` | `false` | `:277-279` — keep the non-legacy authoring |
| `AnimDriveStiffness` | `:390` | `{0,1}` | **{0, 0.5}** | pulls cloth toward the skinned pose. Use **only** on the collar, via weight map. |
| `AnimDriveDamping` | `:400` | `{0,1}` | **{0, 0.3}** | |
| `Pressure` | `:380` | `{0,1}` | **{0, 0}** | off — a cloak is not an airfoil |
| `VolumeStiffness` | `:187` | `0.f` | `0.f` | off |
| `ShapeTargetStiffness` | `:223` | `0.f` | `0.f` | unused |
| `bUseTetrahedralConstraints` | `:496` | `false` | `false` | |
| `bUseThinShellVolumeConstraints` | `:500` | `false` | `false` | |
| `bUseXPBDConstraints` | `:627` | `false` | **`true`** | XPBD is iteration-count-independent; the reliable way to get stiff edges at 8 iterations |
| `bUseLocalSpaceSimulation` | `:622` | `true` | `true` | |
| `FictitiousAngularScale` | `:492` | `1.f` | `1.f` | |
| `SelfCollisionSphereRadiusCullMultiplier` | `:273` | `1.f` | `1.f` | |

**Solver iterations** — `UChaosClothSharedSimConfig` (same file): `IterationCount` `:573` (default `1`),
`MaxIterationCount` `:580` (default `10`), `SubdivisionCount` `:587` (default `1`).

> **GN start: `IterationCount = 8`, `MaxIterationCount = 12`, `SubdivisionCount = 0`.**
> 8 is a large jump over the default 1, and it is the correct trade at 9.5k tris with `bUseXPBDConstraints=true`:
> XPBD makes stiffness converge with iteration count, so 8 iterations of XPBD beats 1 iteration of PBD.
> Runtime setters exist if you need to tune live:
> `SetNumIterations` / `SetMaxNumIterations` / `SetNumSubsteps`
> (`ChaosClothingSimulationInteractor.h:114-116`, also
> `ClothAssetSKMClothingSimulation.h:71-73`). ⚠ These are **not** `UFUNCTION`s — Blueprint cannot call them.
> Blueprint-only tuning is via `UChaosClothingInteractor` (`:41-93`), which **is** `BlueprintCallable`.

**Blueprint-callable live tuning** — `Engine\Plugins\ChaosCloth\Source\ChaosCloth\Public\ChaosCloth\ChaosClothingSimulationInteractor.h`,
`UChaosClothingInteractor : UClothingInteractor` (`:33`):

| Node | line |
|---|---|
| `SetMaterialLinear(Edge, Bending, Area)` | `:41` |
| `SetMaterial(EdgeStiff, BendingStiff, AreaStiff)` (all `FVector2D`) | `:44` |
| `SetMaterialBuckling(BucklingRatio, BucklingStiffness)` | `:47` |
| `SetLongRangeAttachment(TetherStiffness, TetherScale)` | `:50` / `:53` |
| `SetCollision(CollisionThickness, Friction, bUseCCD, SelfCollisionThickness)` | `:56` |
| `SetBackstop(bEnabled)` | `:59` |
| `SetDamping(Damping, LocalDamping)` | `:62` |
| `SetAerodynamics(Drag, Lift, WindVelocity)` — **deprecated** (`:64`) | `:66` |
| `SetWind(Drag, Lift, AirDensity, WindVelocity, OuterDrag, OuterLift)` | `:69` |
| `SetPressure` | `:72` |
| `SetGravity(GravityScale, bIsGravityOverridden, GravityOverride)` | `:75` |
| `SetAnimDriveLinear` / `SetAnimDrive(Stiffness, Damping)` | `:78` / `:81` |
| `SetVelocityScale(Linear, Angular, FictitiousAngular)` | `:84` |
| `SetVelocityClamps(...)` | `:87-90` |
| `ResetAndTeleport(bReset, bTeleport)` | `:93` |

### 2.6 The masks (this is the actual 5.8 replacement for "cloth paint")

`FClothLODDataCommon::PointWeightMaps` (`ClothLODData.h:50`) is a
`TMap<uint32, FPointWeightMap>` (`ClothPhysicalMeshData.h:109`). `FPointWeightMap`
(`Engine\Source\Runtime\ClothingSystemRuntimeCommon\Public\PointWeightMap.h`): `Values` `:172-173`,
`Name` `:178`, `CurrentTarget` `:182`, `bEnabled` `:186`.

Valid targets — `EWeightMapTargetCommon`, `PointWeightMap.h:11-24`:

| Target | line | Use for GN |
|---|---|---|
| `None` | `:13` | — |
| **`MaxDistance`** | `:14` | **PRIMARY.** "The distance that each vertex can move away from its reference (skinned) position" |
| `BackstopDistance` | `:15` | keep 0 — the cloak should not self-limit against the anim mesh |
| `BackstopRadius` | `:16` | keep 0 |
| **`AnimDriveStiffness`** | `:17` | collar only |
| `AnimDriveDamping_DEPRECATED` | `:18` | hidden/deprecated — do not use |
| `FirstUserTarget`…`LastUserTarget = 200` | `:19-21` | reserved for solver-specific targets |
| **`TetherEndsMask`** | `:23` | which verts act as tether anchors |

**The 4 masks to paint on the sim mesh:**

| # | `CurrentTarget` | Paint |
|---|---|---|
| M1 | `MaxDistance` (`:14`) | **0.0 at the collar/shoulder line → 0.28 m at the hem**, gradient over the upper 25 % of the cloak. Hood: 0.0 at the collar ring → 0.06 m at the apex/face rim (the hood must barely move — it is a stiff cone in the art). |
| M2 | `AnimDriveStiffness` (`:17`) | 1.0 in a 3 cm band at the collar only, 0 elsewhere |
| M3 | `TetherEndsMask` (`:23`) | 1.0 on the collar band only |
| M4 | *(solver-specific ≥ `FirstUserTarget`)* | 1.0 across the hood apex split, to pin the two lips together — see Risk R1 |

> The legacy `ClothPainter` exposes only three paintable properties —
> `EPaintableClothProperty { MaxDistances, BackstopDistances, BackstopRadius }`
> (`Engine\Source\Editor\ClothPainter\Private\ClothPaintSettings.h:16-24`) — and it targets
> `UClothingAssetCommon` (`ClothPaintSettings.h:87`), i.e. the **legacy** path. For the 5.8 Dataflow
> cloth asset, paint the masks in the **Cloth Editor / Dataflow** node graph instead. `UNVERIFIED`:
> the exact Dataflow node names for mask painting were not enumerated in this pass.

### 2.7 Legacy collision-trace and cloth LOD — what actually exists

⚠ **The brief's `CLO_LOD*` enum does not exist in UE 5.8.** Verified: a recursive regex search for
`CLO_LOD` across `Engine\Source\**\*.h` returns **zero hits**. `CLO_LOD` was the UE3/UE4 PhysX cloth
collision-trace LOD. The 5.8 equivalents are:

| Concern | 5.8 mechanism | `file:line` |
|---|---|---|
| Which colliders cloth uses | `PhysicsAsset` on the cloth asset | `ClothAsset.h:248-249`; legacy `ClothingAsset.h:292` |
| Cloth LOD ↔ mesh LOD mapping | `LodMap` | `ClothingAsset.h:329` |
| Extra collision sources (world, other actors) | `AddCollisionSource` / `AddClothCollisionSource` | `ClothComponent.h:200`; `SkeletalMeshComponent.h:2599` |
| Environment collision on/off | `SetCollideWithEnvironment` | `ClothComponent.h:222`; flag at `:485` |
| SkeletalMesh-side cloth collision trace | `SetCollisionTraceChannel` (inherited from `UPrimitiveComponent`) | — |
| Sim LODs themselves | cloth asset LODs + `BuildLODModel` | `ClothAsset.h:65` |

---

## 3. Bone-driven vs distance-field-driven attachment

### 3.1 ⚠ Kinematic Targets do not exist in UE 5.8

The brief asks to compare "Chaos Cloth's Kinematic Targets (KineTarget)" and to cite the `KineTarget`
struct fields. **There is no `KineTarget` / `FClothKinematicTargetData` in this install.** Verified by
recursive search across `Engine\Source\**\*.{h,cpp}`: every `KinematicTarget` hit belongs to the
**rigid-body / PhysicsAsset** path, not cloth:

- `Engine\Source\Runtime\AnimGraphRuntime\Private\BoneControllers\AnimNode_RigidBody.cpp:795,1747,1867` — `Bodies[…]->SetKinematicTarget(BodyTM)`
- `Engine\Source\Runtime\Engine\Classes\PhysicsEngine\BodyInstance.h:1193,1196` — `GetKinematicTarget()`
- `Engine\Source\Runtime\Core\Public\UObject\PhysicsObjectVersion.h:57-58` — `ChaosKinematicTargetRemoveScale` (a *version* entry)
- `Engine\Source\Runtime\Core\Public\UObject\ExternalPhysicsCustomObjectVersion.h:40` — `KinematicTargets` (a *version* entry)

The cloth equivalent of KineTargets is the **WeightMap + Tether** system:
`EWeightMapTargetCommon::AnimDriveStiffness` (`PointWeightMap.h:17`) and `::MaxDistance` (`:14`), plus
`EuclideanTethers` / `GeodesicTethers` (`ClothPhysicalMeshData.h:125`, `:129`) and
`ReferenceBoneIndex` (`ClothingAsset.h:341`).

### 3.2 The real comparison

| | **A. Bone-driven** (skin weights + tethers + MaxDistance) | **B. Distance-field / world-space socket** |
|---|---|---|
| Mechanism | Sim mesh is skinned to `GN_Grandpa_Skeleton`; `ReferenceBoneIndex` picks the sim root; tethers pull each particle to its nearest fixed point | Sim in world space, attached to a socket by transform |
| Cites | `ClothingAsset.h:333` `UsedBoneNames`, `:337` `UsedBoneIndices`, `:341` `ReferenceBoneIndex`; `ClothPhysicalMeshData.h:117` `BoneData`, `:125/:129` tethers | `ClothComponent.h:271-272` `Get/SetClothGeometryScale`; `ClothAsset.h:244-245` `Skeleton` |
| Needs a bone per piece? | Only a *reference* bone — **not** a hood bone | No |
| Survives re-import? | **No** — weights are destroyed by re-import (`ARCHITECTURE.md:567-589`) | n/a |
| Hood clips the face mask? | Controlled by `MaxDistance` on the face rim | Uncontrolled — world space has no notion of "close to the jaw" |
| Fits this character? | ✅ | ✗ |

### 3.3 Recommendation — **A, bone-driven**, with these numbers

**There is no hood bone and no cloak bone.** Verified from the skeleton's name table (see §3.4) — 24 bones,
none named hood/cloak/cape. This is the constraint `CAP_HOOD_RULING.md:93-96` and `LORE.md:249` both
flagged, now confirmed against the binary rather than inherited from a doc.

So attachment must ride on bones that already exist:

| Parameter | Value | Rationale |
|---|---|---|
| `ReferenceBoneIndex` | → **`spine_02`** | The waist. The sim origin should be at the character's centre of mass, not at the head — a hood sim rooted at `head` swings wildly when the head turns. `ClothingAsset.h:341`; the doc at `:228-229` calls it "the preferred root bone for the simulation". |
| `UsedBoneNames` | `spine_01`, `spine_02`, `spine_03`, `neck`, `head`, `clavicle_L/R` | the 7 bones the cloth actually follows. `ClothingAsset.h:333` |
| Hood sim weights | hood shell → `head` 1.0, with a 15 % blend to `neck` at the collar | the hood is a hat; it should ride the skull |
| Cloak sim weights | cloak top row → `spine_03` + `clavicle_L/R`; everything below → `pelvis` | the cloak hangs from the shoulders, not the spine |
| `MaxDistance` collar | **0.0 m** (fully pinned) | `PointWeightMap.h:14` — 0 = never leaves the skinned position |
| `MaxDistance` mid-cloak | 0.14 m | |
| `MaxDistance` hem | **0.28 m** | ~15 % of the 1.82 m body height. Enough to swing on a Charge, small enough that the figure still reads as a rigid silhouette at 8 m |
| `MaxDistance` hood face-rim | **0.02 m** | the hood must not touch the mask — see Risk R3 |
| `MaxDistance` hood apex | 0.06 m | |
| `TetherStiffness` / `TetherScale` | **{0.8, 0.2}** / **{1.0, 1.05}** | the hem gets weak tethers so it can swing without puppet-stringing (`ChaosClothConfig.h:191-193` warns about this) |
| `AnimDriveStiffness` | collar band only | `PointWeightMap.h:17` |
| `TetherEndsMask` | collar band only | `PointWeightMap.h:23` |
| `LinearVelocityScale` | **{0.85, 0.85, 0.85}** | `ChaosClothConfig.h:413`; `:409-410` says it is "the amount of linear velocities sent to the local cloth space from the reference bone" |
| `VelocityScaleSpace` | `ReferenceBoneSpace` | `:407` |
| `ClothGeometryScale` | `1.0` | `ClothComponent.h:447`. `ClothComponent.h:265-268` notes it is **not** applied to distance params like MaxDistance |
| `ClothVelocityScale` (mesh side) | `1.0` | `SkeletalMeshComponent.h:826`. `:822`: at 0.0 it "provides a way to force the clothing to simulate in local space" |
| Teleport distance threshold | **45 cm** | `ClothComponent.h:508`. Below this, no teleport — so normal walking never resets the sim |
| Teleport rotation threshold | **35°** | `ClothComponent.h:516` |

> **The `0.0` global answer the brief asked for is `0.28 m` at the hem**, not zero. A hard `0` gives a
> rigid cape; the whole point of N16 (`LO_INTENT_SUMMARY.md:289` — «i want all cloth to be riddled with
> some holes, heavy worn, detailed-ish, and animated in UE, physically simulated when in vision») is
> that it *moves*. `MaxDistance` is the dial that decides how much.

### 3.4 Bone names — VERIFIED from the binary, not from a doc

Extracted from the FName table of `E:\GNight\Content\GN_Character\GN_Grandpa_Skeleton.uasset`
(6.6 KB, 14.09 23:04:56). The name table is contiguous at offset ~4053:

```
jaw, clavicle_L, upperarm_L, forearm_L, hand_L, fingers_L,
clavicle_R, upperarm_R, forearm_R, hand_R, fingers_R, …
```

**Exactly 24 bones:**

```
root, pelvis, spine_01, spine_02, spine_03, neck, head, jaw
clavicle_L, clavicle_R, upperarm_L, upperarm_R, forearm_L, forearm_R
hand_L, hand_R, fingers_L, fingers_R
thigh_L, thigh_R, shin_L, shin_R, foot_L, foot_R
```

- **The task brief's "25 bones" is wrong. It is 24.** This matches `AGENTS.md` §3.2 (8 + 16 = 24),
  `aaa_model_detail.md:8`, `CAP_HOOD_RULING.md:94` (which does the arithmetic explicitly: 8 + 16 = 24 ✓),
  and `LORE.md:249`.
- **No hood bone. No cloak bone. No cape bone. No strap bone.** Confirmed against the binary.
- Re-confirm command:
  ```powershell
  $b=[IO.File]::ReadAllBytes("E:\GNight\Content\GN_Character\GN_Grandpa_Skeleton.uasset")
  $s=[Text.Encoding]::ASCII.GetString($b)
  [regex]::Matches($s,'[A-Za-z_][A-Za-z0-9_]{2,28}(?:\.[LR][0-9]?)?') | ForEach-Object{$_.Value} |
    Sort-Object -Unique | Where-Object { $_ -match '^(root|pelvis|spine|neck|head|jaw|clavicle|upperarm|forearm|hand|finger|thigh|shin|foot|toe|hood|cloak|cape)' }
  ```

---

## 4. "Sim only in frame" — the exact mechanisms

This is LO's rule N16, `LO_INTENT_SUMMARY.md:289`: «physically simulated **when in vision**».
`LORE.md:1044` records rule N16 as **still unmet** (`Chaos Cloth = todo #15, not started`).

### 4.1 ⚠ There is NO automatic frustum / visibility pause in 5.8

This is the most important negative finding in the spec. Three independent gates exist, and **none of
them is the camera frustum**:

1. `UChaosClothComponent::IsSimulationSuspended()` — `ClothComponent.cpp:112`:
   `return bSuspendSimulation || !IsSimulationEnabled();`
2. `UChaosClothComponent::IsSimulationEnabled()` — `ClothComponent.cpp:119`:
   `return bEnableSimulation && ClothSimulationProxy.IsValid() && (!CVarClothPhysics || CVarClothPhysics->GetBool());`
3. `UChaosClothComponent::IsComponentTickEnabled()` — `ClothComponent.cpp:352`:
   `return (bEnableSimulation || bLeaderClothComponentTickEnabled) && Super::IsComponentTickEnabled();`

And visibility is explicitly **not** one of them. `UpdateVisibility()`
(`ClothComponent.cpp:879-891`) only computes `bHasValidRenderDataForVisibility` from the LOD and calls
`SetVisibility()` — it **does not** touch `bSuspendSimulation` or `bEnableSimulation`.
`IsVisible()` (`ClothComponent.cpp:593-595`) likewise only gates rendering.

**Consequence: the "sim only in frame" behaviour must be written by hand.** `aaa_model_detail.md:38`
said "disable simulation when actor not in frustum (LO rule from #15)" and `GRANDPA_VISUAL_QA.md` /
`aaa_detail_execution_plan.md:348` repeated it as if it were a built-in switch. It is not.

### 4.2 The three real gates, ranked

| # | Mechanism | API | `file:line` | Cost | Use for |
|---|---|---|---|---|---|
| **G1** ⭐ | **Suspend, keep last pose** | `SuspendSimulation()` / `ResumeSimulation()` / `IsSimulationSuspended()` | `ClothComponent.h:149` / `:153` / `:160` | Cheapest. Sets one bit; sim stops, pose frozen, no hitch on resume. | **Primary gate.** Flag `bSuspendSimulation` (`:463`) is `Interp` |
| **G2** | **Disable entirely** | `SetEnableSimulation(bool)` / `IsSimulationEnabled()` | `ClothComponent.h:164` / `:171` | Drops the sim to skinned pose — **visible pop**. Flag `bEnableSimulation` (`:459`) is `Interp`, so animate `BlendWeight` (`:441`, `Interp`) alongside to cross-fade | Only for LOD-level "don't simulate this at all" |
| **G3** | **Kill the component tick** | `SetComponentTickEnabled(bool)` | `ClothComponent.h:315` (impl `ClothComponent.cpp:315-317`, `:352`) | Stops the whole tick incl. collision update | Global, e.g. on unpossessed/inactive actors |

**Plus two global/debug levers:**

| Lever | `file:line` | Note |
|---|---|---|
| `p.ClothPhysics` (CVar, 0/1) | `ClothComponent.cpp:117-119` | **Global kill switch.** Read live by `IsSimulationEnabled()`. Free to test with — perfect for the §9 verification |
| `p.Cloth.MaxDeltaTimeTeleportMultiplier` (default `1.5f`) | `ClothingSimulation.cpp:17-21` | auto-teleport on a physics hitch |
| `p.Cloth.MaxVelocityScale` | — | clamps sim speed |

And the SkeletalMeshComponent-side equivalents, if you end up on the **legacy inline** path instead:
`bAllowClothActors` (`SkeletalMeshComponent.h:762`), `bDisableClothSimulation` (`:766`),
`bClothingSimulationSuspended` (`:930`), `SuspendClothingSimulation()` (`:1403`),
`ResumeClothingSimulation()` (`:1407`), `IsClothingSimulationSuspended()` (`:1411`),
`RecreateClothingActors()` (`:2557`), `SetAllowClothActors(bool)` (`:1375`),
`bPauseAnims` (`:849` — `:854`: "disabling animation will also cause cloth simulation not to run").
Internal gates worth knowing: `CanSimulateClothing()` (`:2726`), `ShouldRunClothTick()` (`:2740`).

### 4.3 ⚠ Cloth Cache Manager does not exist in 5.8

The brief asks about `UClothCacheManager` / `FD cloth cache` and where the cache file is written.
**Neither exists.** Verified: recursive search for `ClothCacheManager|FDClothCache|FClothCachePath|RecordingCache`
across `Engine\Source\**\*.h` returns **zero hits**, and
`Engine\Source\Runtime\Engine\Classes\PhysicsEngine\ClothCacheManager.h` does not exist
(`Test-Path` → MISS). PhysX cloth recording was removed; Chaos Cloth has no equivalent
bake-and-replay cache in 5.8.

**Therefore:** cloth for this character is **always live-simulated or not-simulated**. There is no
pre-baked cache file, and nothing is written to disk at runtime. The only derived-data artefacts are
DDC keys from `CacheDerivedData` (`ClothAsset.h:187`) with prefix `CHAOSCLOTH`
(`ClothAsset.h:67-70`).

**Is caching even worth wanting?** For 25 bones / 2 patterns — **no.**
- The bake is per-animation-sequence, and this character has 4 (`GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}`).
- A cached `Charge` replay is worthless the moment the cloak's damping is retuned.
- The whole point of the N16 rule is that the sim reacts to *this* frame's motion.
- Live sim at ~9.5k tris / 8 iterations is affordable on the RTX 3070 reference tier (`AGENTS.md` §2.5).
**Verdict: skip caching entirely. It does not exist and would not help.**

### 4.4 The gate implementation

Put this on `GNThreat` (the C++ class behind `BP_Threat`), ticking at 5 Hz, not per-frame:

```
On Tick (0.2 s interval):
  bInFrame = Mesh->WasRecentlyRendered(Tolerance = 0.25)
             // UPrimitiveComponent::WasRecentlyRendered(float Tolerance = 0.2f)
             //   -> Engine\Source\Runtime\Engine\Classes\Components\PrimitiveComponent.h:999
  if (bInFrame and ClothComponent->IsSimulationSuspended()):
      ClothComponent->ResumeSimulation()
  if (not bInFrame and not ClothComponent->IsSimulationSuspended()):
      ClothComponent->SuspendSimulation()
```

Three refinements that matter:

1. **Asymmetric tolerance.** `WasRecentlyRendered(0.25)` means "rendered within the last 0.25 s". A
   generous tolerance is deliberate: a 0.2 s gate period plus a 0.25 s render tolerance means the sim
   resumes *before* the character is on screen, so the first visible frame is never a frozen pose.
   Set tolerance **> gate period** or you will see a visible snap.
2. **Hysteresis via the interval, not the tolerance.** `WasRecentlyRendered` is already hysteretic
   (it latches on any recent render). Do not add a second manual threshold on top.
3. **Never call G2 (`SetEnableSimulation(false)`) from this gate.** It snaps the cloak to the skinned
   pose (`ClothComponent.h:457-459`) and the pop is visible in a horror game where the player is
   staring straight at it. G1 keeps the last pose, which is invisible.

---

## 5. Tattered edge

### 5.1 The tears are already geometry — do not re-cut

`MATERIAL_SPEC.md:718` and `:834`: **101 hem faces deleted**; `aaa_model_detail.md:35` and
`aaa_detail_execution_plan.md:155` also say the cloth sheets carry **14 geometric holes**.
My eyes on `v44_shot3_full_body.png` confirm hard rectangular notches along the hem.

**Verdict: geometry cuts at bake time are DONE and are the right call.** Alpha-only tatter would
(a) not cast correct shadows, (b) not self-collide, (c) not appear in the depth prepass, and (d) look
wrong on a *simulating* mesh, because the sim would still be carrying invisible cloth where the pixels
are cut. Geometry tatter + alpha *fray* on the rims is the correct split.

### 5.2 ⚠ The "Mask parameter" the brief asks for does not exist

The brief asks for "the exact Mask parameter name used by Chaos Cloth (ChaosClothMaterial / cloth mask
channel)". Verified against the stock engine cloth materials:

- `Engine\Content\EngineDebugMaterials\ClothMaterial.uasset` (19.4 KB) contains
  **`ClothOpacity`** and `Opacity`. **No `Mask` parameter.**
- `Engine\Content\EngineDebugMaterials\ClothOpaqueMaterial.uasset` (16.4 KB) contains
  `OpacityMask`, `Metallic`, `Normal`, `Roughness`, `Specular`, `Tangent`. **No `Mask` parameter.**

There is also no `ChaosClothMaterial` class anywhere in the source tree.
**`Mask` is a UE4-era name. In 5.8 the sim mask is painted per-vertex into `FPointWeightMap::Values`
(`PointWeightMap.h:172-173`) targeting `EWeightMapTargetCommon::MaxDistance` (`:14`) — see §2.6.**
`UNVERIFIED`: the exact shading-model expression that reads the sim mask into the material was not
located in source; verify at runtime by opening the cloth material and inspecting the cloth vertex
stream in the Cloth Editor preview.

### 5.3 The material graph — reuse `MATERIAL_SPEC.md` §4.5 verbatim

`GN_Cloth.uasset` is **13,503 B**, 26.09 19:26:31, shading model **`MSM_Cloth`**, blend mode
**`BLEND_Opaque`**, sampling `T_GNCloth_BaseColor_Dark`, `T_GNCloth_Normal`, `T_GNCloth_ORM`.
It has **no** `Opacity`, **no** `OpacityMask`, and **no** scalar parameters at all.

Required changes, all from `MATERIAL_SPEC.md`:

| # | Change | Cite |
|---|---|---|
| M1 | `BLEND_Opaque` → **`BLEND_Masked`** | `MATERIAL_SPEC.md:764` — "as the plan specifies — required for the tatter alpha" |
| M2 | `Two Sided = true` | `MATERIAL_SPEC.md:1164` — "A cape with `Two Sided = false` has a hole in its silhouette. Mandatory." Confirmed by my eyes: the cloak is an open A-line sheet |
| M3 | Opacity Mask clip **0.33** | `MATERIAL_SPEC.md:765` |
| M4 | Build `T_Cloth_Tatter` 2048² RGBA: **R** = hole interior mask, **G** = 20 mm rim ring around every hole and along the hem, **B** = baked fibre noise scale ~60 | `MATERIAL_SPEC.md:837-843` |
| M5 | `T_Cloth_AO` 1024² R8 — fold cavity | `MATERIAL_SPEC.md:843`, rationale `:743-753` |
| M6 | Opacity mask expression | `MATERIAL_SPEC.md:845-850` |

```
OpacityMask = Max( T_Cloth_Tatter.R ,                            // real geometric holes
                   T_Cloth_Tatter.G * Step(0.15, T_Cloth_Tatter.B) )   // frayed rim
Roughness   = Lerp( 0.62, 0.90, T_Cloth_Tatter.G )               // frayed fibres are matte
```
> **Absolute rule, repeated because it is invisible until it is wrong:**
> **UV-space or object-space noise only. Never `AbsoluteWorldPosition` noise on a skeletal mesh.**
> World-space noise slides across the surface every time a bone moves — on a 24-bone character that is
> a permanent shimmer artefact. `MATERIAL_SPEC.md:852-855` (correctness note, not style).
> **With cloth sim this gets worse, not better:** the sim moves vertices every frame *independently of
> bones*, so any mask not locked to cloth UVs will swim across the fabric continuously.
> Gate C4-8 (`MATERIAL_SPEC.md:878`) exists exactly for this.

### 5.4 Two Masked-material costs (already flagged, restated because they now bite harder)

1. `r.EarlyZPass=3` (`DefaultEngine.ini:149`) and `r.EarlyZPassOnlyMaterialMasking=True` (`:150`)
   permit masked materials in the early-Z pass — **verify at runtime**, because a moving masked cloak
   on a moving skinned mesh is the worst case for overdraw. `MATERIAL_SPEC.md:859-862`
2. Masked + `r.Substrate=True` + `ProjectGBufferFormat=1` maps to `MD_Surface` masked, **not** translucent
   — so the §2.8 face problem does not apply. `MATERIAL_SPEC.md:863-865`

---

## 6. Collision

### 6.1 The only source is the PhysicsAsset

`ClothLODData.h:40-42` is unambiguous:
```
UE_DEPRECATED(all, "This property is no longer supported. Use a Physics Asset instead.")
FClothCollisionData CollisionData_DEPRECATED;
```

So the cloth collides against **`/Game/GN_Character/GN_Grandpa_PhysicsAsset`** (5.1 KB, 14.09 23:04:56),
assigned at `ClothAsset.h:248-249` (legacy: `ClothingAsset.h:292`).

⚠ **`GN_Grandpa_v43.uasset` (6.11 MB, 26.09 01:27) does NOT reference `GN_Grandpa_PhysicsAsset`** — I
scanned its FName table and the string is absent, while `GN_Grandpa.uasset` (73.82 MB) contains both
`GN_Grandpa_PhysicsAsset` and the `GN_Grandpa.fbx` re-import source. **`GN_Grandpa_v43` cannot do
cloth.** Target `GN_Grandpa`. `UNVERIFIED`: *why* v43 exists and is unassigned — no doc on disk
explains it; it post-dates every `Research\` doc (26.09 01:27 vs the newest doc 26.09 20:31 for an
unrelated file). Ask LO before touching it.

### 6.2 Which bodies, and which channel

| Setting | Value | Cite |
|---|---|---|
| Collision source | `GN_Grandpa_PhysicsAsset` | `ClothAsset.h:248-249` |
| `bCollideWithEnvironment` | **`false`** initially | `ClothComponent.h:485`, setter `:222` |
| `bUseSphylsOnly` (external sources) | `true` if you add any | `ClothComponent.h:200` — "which is faster and matches the legacy behavior" |
| Collision channel | cloth-vs-world uses the mesh's collision profile | `SetCollisionTraceChannel` (inherited `UPrimitiveComponent`) |
| `CollisionThickness` | 1.0 | `ChaosClothConfig.h:227` |
| `SelfCollisionThickness` | 1.4 (→ 2.8 cm total) | `ChaosClothConfig.h:246` |
| `FrictionCoefficient` | 1.0 | `:231` |
| `bUseCCD` | `true` | `:238` |

**Do the PhysicsAsset bodies actually cover the right volume?** `UNVERIFIED` — I did not open the
PhysicsAsset's body list. The collision shapes that matter for a cloak are the **pelvis/spine capsule,
the two upper-arm capsules, and the head**. If the cloak's collar (at ~1.45 m) sits above the spine
capsule's top, the upper cloak will have nothing to rest on and will collapse inward.
Verify in the PhysicsAsset editor before tuning anything else, or:
```powershell
# body names inside the PhysicsAsset (FName table scan)
$b=[IO.File]::ReadAllBytes("E:\GNight\Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset")
[regex]::Matches([Text.Encoding]::ASCII.GetString($b),'[A-Za-z_][A-Za-z0-9_]{2,32}') |
  ForEach-Object{$_.Value} | Sort-Object -Unique
```

**Environment collision: start OFF.** The antagonist spawns in a park with a checkerboard ground
(`Research\ground_checkerboard_root_cause.md`, `Research\park_art_pass_2026-09-26.md`) and
`AGENTS.md` §3.1 proves the level is still a greybox. Cloth-vs-environment with a greybox floor is
noise, not signal. Turn it on only when the art pass lands.

---

## 7. Blueprint wiring

### 7.1 Components to add to the character BP

| Component | Class | Header | Notes |
|---|---|---|---|
| Existing | `USkeletalMeshComponent` | — | `BP_Threat.uasset` already has one (FName table confirms `SkeletalMeshComponent` + `SkeletalMesh`) |
| **NEW** ⭐ | **`UChaosClothComponent`** | `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothComponent.h:86-90` | `ClassGroup = Physics`, `BlueprintSpawnableComponent` (`:83`), `DisplayName = "Chaos Cloth Component"` (`:84`). `HideCategories` at `:85` hides Collision from the details panel |
| Optional | `UChaosClothAssetSKMClothingAsset` | `ClothAssetSKMClothingAsset.h:18-19` | the object that binds the cloth asset to the SkeletalMesh section |
| Optional | `UChaosClothingInteractor` | `ChaosClothingSimulationInteractor.h:33` | `BlueprintType` — for live tuning nodes |

Attach the `UChaosClothComponent` **to the SkeletalMesh** and set
`bUseAttachedParentAsPoseComponent = true` (`ClothComponent.h:451`) so it takes the mesh's pose
instead of simulating a second copy of the skeleton.

### 7.2 (a) Enable / disable the cloth

| Goal | Node | `file:line` |
|---|---|---|
| **Pause, keep last pose** ⭐ | `ChaosClothComponent → Suspend Simulation` | `ClothComponent.h:149` |
| Resume | `ChaosClothComponent → Resume Simulation` | `:153` |
| Query | `Is Simulation Suspended` | `:160` |
| Disable entirely (snaps to skinned pose) | `Set Enable Simulation` | `:164` |
| Query | `Is Simulation Enabled` | `:171` |
| Stop the tick | `Set Component Tick Enabled` | `:315` |
| Editor-preview toggle | `Set Simulate In Editor` | `:233` |

Graph (called from the §4.4 gate):
```
Event Tick (0.2s)
  → WasRecentlyRendered (Tolerance 0.25)        [PrimitiveComponent.h:999]
  → Branch
     true  → IsSimulationSuspended? → true → Resume Simulation     [ClothComponent.h:153]
     false → IsSimulationSuspended? → false → Suspend Simulation   [ClothComponent.h:149]
```

### 7.3 (b) Force a sim reset

Four tools, escalating. **Pick by how violent the discontinuity is.**

| # | Tool | `file:line` | Behaviour |
|---|---|---|---|
| 1 | `Reset Config Properties` | `ClothComponent.h:175` | "Reset all cloth simulation config properties to the values stored in the original cloth asset" |
| 2 | `Force Next Update Teleport` | `:121` | "Teleport the cloth particles to the new reference bone location **keeping pose and velocities**" |
| 3 | `Force Next Update Teleport And Reset` | `:125` | "…**while reseting the pose and velocities**" — the real reset |
| 4 ⭐ | `Hard Reset Simulation` (`RecreateClothSimulationProxy`) | `:179` | "Hard reset the cloth simulation by **recreating the proxy**" — nuclear, allocates. Use on teleport/teleport-out-of-view only |

Also: `ResetTeleportMode()` (`:117`) clears the teleport flag, and the automatic thresholds are
`TeleportDistanceThreshold` (`:508`) / `TeleportRotationThreshold` (`:516`) — at 45 cm / 35° they will
already fire a teleport-and-reset on a big cut, so you rarely need #4 by hand.

**Cleanest reset of all — an AnimNotify.** Three exist, all `UAnimNotify` subclasses taking
`USkeletalMeshComponent*`:
- `AnimNotify_PauseClothingSimulation.h:9-10` — DisplayName `"Pause Clothing Simulation"`
- `AnimNotify_ResetClothingSimulation.h:9-10` — DisplayName `"Reset Clothing Simulation"`
- `AnimNotify_ResumeClothingSimulation.h:9-10` — DisplayName `"Resume Clothing Simulation"`

Put `Reset Clothing Simulation` at the head of `GN_Charge` and at frame 0 of `GN_Grab`. This is the
right answer for the Charge-explosion risk (R2) because it fires deterministically with the animation
rather than on a distance threshold.

### 7.4 (c) Switch to the "torn" variant

| Node | `file:line` | Note |
|---|---|---|
| `Set Asset` (`UChaosClothAssetBase*`) | `ClothComponent.h:99` | Swap `CL_GN_HoodCloak` ⇄ `CL_GN_HoodCloak_Torn` |
| `Get Asset` | `:103` | |
| `Set Cloth Asset` / `Get Cloth Asset` | `:108` / `:113` | `UE_DEPRECATED(5.6, "Use SetAsset instead.")` |

> ⚠ **`SetAsset` is `WITH_EDITORONLY_DATA`-gated on the property** — the `Asset` UPROPERTY sits inside
> `#if WITH_EDITORONLY_DATA` (`ClothComponent.h:492-496`), but the **getter/setter functions are not**
> (`:99`, `:103`). So the *swap is available at runtime*; the *property is not serialized into a cooked
> build in that form*. `UNVERIFIED` — whether a runtime cloth-asset swap survives cooking was not
> tested. **If it does not, the torn variant must be a second `UChaosClothComponent` whose visibility
> you toggle** — which also gives you independent suspend control. Budget for that; it is safer.

Also note `bSmoothTransition` / `SkinningKernelRadius` / `bUseMultipleInfluences`
(`ClothLODData.h:37` / `:33` / `:29`) control the skinned↔sim blend, and
`ClothComponent.h:441` `BlendWeight` is an `Interp` float that cross-fades between them — animate it
0→1 over ~0.3 s on a variant swap so the change is not a hard cut.

### 7.5 Live tuning from BP (optional, dev only)

`UChaosClothingInteractor` (`ChaosClothingSimulationInteractor.h:33`, `BlueprintType`) gives you
`SetMaterial` / `SetDamping` / `SetWind` / `SetCollision` / `SetVelocityClamps` / `SetGravity` at
runtime (`:41-93`). Bind one to the existing dev console and you can tune the cloak live in PIE instead
of re-uploading a cloth asset. **Iterations are the exception** — `SetNumIterations` /
`SetMaxNumIterations` / `SetNumSubsteps` (`:114-116`) are **plain C++, not `UFUNCTION`s**, so BP
cannot reach them. `UNVERIFIED`: no Blueprint wrapper found in this pass.

---

## 8. Risk list

| # | Risk | Severity | Mechanism | Mitigation |
|---|---|---|---|---|
| **R1** | **Hood apex split blows up.** My eyes on `v44_shot5_material_pass.png`: the hood apex has a **visible open notch** — two peaks with a gap. A cone apex is a triangle-fan singularity; a free boundary there has no well-defined tangent frame, and solvers diverge. | **CRITICAL — sim will explode** | XPBD + vertex fan | **Before first sim:** close the apex in Blender OR pin the two lips with a weight map (mask M4, §2.6) and set `MaxDistance = 0` there. Also enable `bUseSelfIntersections` (`ChaosClothConfig.h:254`) as a backstop. **A hood that is pinned at the apex and free at the rim is 90 % of the look anyway** — a wizard hood does not flop. |
| **R2** | **Cloth explodes on `GN_Charge`.** 45-frame lunge. | **HIGH** | Velocity explosion | (1) `MaxLinearVelocity` = 600 (`ChaosClothConfig.h:426`), down from 1000. (2) `MaxLinearAcceleration` = 20000 (`:439`). (3) `bUseSelfCollisionSpheres` = true (`:258`) — sphere repulsion is far more stable than point-face. (4) **`Reset Clothing Simulation` AnimNotify at the head of `GN_Charge`** (`AnimNotify_ResetClothingSimulation.h:9-10`). (5) `LinearVelocityScale` 0.85 not 1.0 (`:413`). (6) `TeleportDistanceThreshold` 45 cm (`ClothComponent.h:508`) catches the worst frames automatically. |
| **R3** | **Cloth clips the jaw / face mask.** The hood's front opening passes within ~2 cm of the metal face frame (`v44_shot5`). | **HIGH — breaks the horror** | The mask is the payload of the whole character (`aaa_model_detail.md:10`) | (1) `MaxDistance` on the face-rim vertices = **0.02 m** — the hood physically cannot reach the mask. (2) `MaxDistance` on the whole hood ≤ 0.06 m; the hood barely moves. (3) Verify the head body exists in the PhysicsAsset (§6.2) — if not, add a head sphere. (4) **Gate it in the eyes review**: hood must never cross the face silhouette. |
| **R4** | **Self-intersection at the shoulders.** The cloak's top edge is a hard horizontal cut against a flat shoulder plate (`v44_shot3`), and the hood tucks under the collar (`v44_shot5`). Two sheets in the same 5 cm. | **MEDIUM** | `bUseSelfCollisions` | (1) `SelfCollisionThickness` 1.4 → 2.8 cm total (`ChaosClothConfig.h:246`) — thicker than the 2 cm sim grid, so the sheets cannot swap. (2) `bUseSelfIntersections` = true (`:254`). (3) **`MaxDistance` = 0 on the collar band** (mask M2/M3) so the top is rigid and the two sheets cannot enter each other. (4) `bUseSelfCollisionSpheres` = true (`:258`). |
| **R5** | **Double tatter.** Geometry notches + alpha mask on the same hem → shredded, not tattered. | **MEDIUM** | Double-dipping | Geometry = the tears. Alpha = **rims only** (`MATERIAL_SPEC.md:845-850`, `G` channel = 20 mm ring). Do **not** extend the `R` (hole interior) mask beyond the real holes. Gate C4-4 (`MATERIAL_SPEC.md:874`, ≥14 holes) catches over-masking — the note at `:198` warns explicitly: "accidentally masked away by Opacity Mask logic — check `Max()` polarity". |
| **R6** | **Wet-look specular.** The character is soaked in a rainstorm. `MSM_Cloth` + a wet cloak can read as plastic or, worse, as a black mirror that swallows the face. | **MEDIUM** | Material | Roughness base **0.62 ± 0.08** (`aaa_detail_execution_plan.md:173`), not the 0.85 that `GRANDPA_VISUAL_QA.md:352` records as "declared, not verified in any frame". Frayed rims to 0.90 (`MATERIAL_SPEC.md:779`). Clamp Specular; do **not** add clearcoat to the cloak. Fold valleys need baked AO (`MATERIAL_SPEC.md:843`) or it reads as smooth vinyl — which is exactly what `MATERIAL_SPEC.md:136` observed. |
| **R7** | **Re-import destroys the cloth weights.** | **MEDIUM — schedule risk** | Import-bound | `ARCHITECTURE.md:567-589` and `aaa_detail_execution_plan.md:103,323-325` are explicit: cloth paint binds to the current SkeletalMesh import; a re-import invalidates it. **Freeze `GN_Grandpa` before painting.** Note `GN_Grandpa_v43.uasset` (26.09 01:27) suggests someone *is* still iterating on the mesh — resolve the v43 question **before** painting, not after. |
| **R8** | **Masked + early-Z overdraw.** A moving masked cloak on a moving skinned mesh, with `r.EarlyZPass=3` (`DefaultEngine.ini:149`). | **LOW-MEDIUM** | Fill rate | Verify the cloak is in the early-Z pass at runtime (`MATERIAL_SPEC.md:859-862`). Only matters with several Grandpas on screen; N16 is a single antagonist. |
| **R9** | **Sim never turns off** (the default!) because there is no frustum gate (§4.1). | **HIGH — silently ships** | Missing feature | The §4.4 gate is **mandatory work, not a config toggle.** Budget it. Acceptance test V4 in §9 exists solely to catch this. |
| **R10** | **Apex/collar constraint density.** A 2 cm grid over a 1.8 m figure = ~90 rows of constraints. If the sim sheet is coarser than ~3 cm, the 10–14 mm folds (`MATERIAL_SPEC.md:718`) will be lost and the cloak will read as a smooth bag. | **LOW-MEDIUM** | Tessellation | If the sim cannot resolve the folds, that is fine — the **render** mesh carries them (`SkinningKernelRadius` 100 default, `ClothLODData.h:33`). Do not raise sim density to chase folds. |

---

## 9. Verification checklist

Nothing below may be marked done without the stated evidence.

### V0 — Plugin (gate for everything)

```powershell
# (a) plugin enabled in the project?
Select-String -Path E:\GNight\NightWithGrandpa.uproject -Pattern 'ChaosClothAsset'
# (b) plugin actually LOADED (not a deferred dummy)?
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'ChaosCloth|Dataflow'
```
**Pass:** (a) returns a hit; (b) returns a hit that is *not* `deferred - dummy variable created`
(the distinction `AGENTS.md` §2.6 insists on).

### V1 — Cloth asset builds

- [ ] Cloth Editor opens `CL_GN_HoodCloak`; sim preview shows the hood and cloak as **two patterns**
- [ ] Sim mesh vertex count is in the **4,000–6,000** band (§1.3). Log it.
- [ ] Render mesh is **17,034** verts (`MATERIAL_SPEC.md:717`)
- [ ] `PhysicsAsset` field is set and **not** empty (`ClothAsset.h:248-249`)
- [ ] `ReferenceBoneIndex` → `spine_02` (§3.3)
- [ ] **Screenshot:** Cloth Editor, sim preview, front view, `v0_cloth_sim_preview.png`

### V2 — Sim runs in PIE

- [ ] PIE, `GNThreat` spawned, `GN_Walk` playing
- [ ] `stat ChaosClothAsset` → non-zero, and `STAT_ClothTotalTime` present
- [ ] **Screenshot:** `v1_pie_walk_t0.png`, `v1_pie_walk_t2.png` — the hem must be in a **different**
      position in the two frames. Two identical frames = not simulating.
- [ ] **Screenshot:** `v1_pie_charge_t0.png` / `v1_pie_charge_t1.png` across the lunge — cloth trails, does not explode
- [ ] **Screenshot:** `v1_pie_grab.png` — cloth does not pass through the hand

**Exact console/stat commands** (the stat group names are real, from
`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothAssetPrivate.h:9`):

```
stat ChaosClothAsset      → group "ChaosClothAsset", STATCAT_Advanced
stat ChaosCloth           → group "ChaosCloth",         STATCAT_Advanced
stat Cloth                → STAT_ClothComponentTick      (ClothComponent.cpp:358)
stat Cloth                → STAT_ClothTotalTime         (ClothSimulationProxy.cpp:106)
stat Cloth                → STAT_ClothSimulationProxy_TickGame   (ClothSimulationProxy.cpp:29)
stat Cloth                → STAT_ClothSimulationProxy_TickPhysics(:30)
stat Cloth                → STAT_ClothSimulationProxy_WriteSimulationData (:31)
stat Cloth                → STAT_ClothSimulationProxy_CalculateBounds (:32)
stat Cloth                → STAT_ClothSimulationProxy_EndParallelClothTask (:33)
stat Cloth                → STAT_ClothInternalSolve     (ChaosClothingSimulationSolver.cpp:2206)
stat Cloth                → STAT_ClothComputeNormals    (:2276)
stat Cloth                → STAT_ClothUpdateCollisions  (ChaosClothingSimulationCloth.cpp:978, 1010)
stat Cloth                → STAT_ClothSkinPhysMesh      (ChaosClothingSimulationAccessoryMesh.cpp:92)
```
Source: `ClothAssetPrivate.h:9`, `ChaosClothPrivate.h:9`, `ClothSimulationProxy.cpp:29-33,106`,
`ClothingSimulation.cpp:11-15`.

### V3 — "Sim only in frame" works ⭐ (the N16 gate)

- [ ] `p.ClothPhysics 0` → `STAT_ClothTotalTime` drops to **0.00 ms**, cloth freezes in place (not snaps)
      — proves the stat is measuring the right thing (`ClothComponent.cpp:117-119`)
- [ ] `p.ClothPhysics 1` → sim resumes
- [ ] Character visible, then rotate the camera 180°:
      - `stat ChaosClothAsset` falls to **0.00 ms** within ~0.5 s
      - **Screenshot:** `v3_offframe_0.5s.png` — the cloak is in the **same** pose as the last on-screen
        frame (proves `SuspendSimulation`, not `SetEnableSimulation(false)`)
- [ ] Rotate back → sim resumes **before** the character is on screen, no visible snap
- [ ] **Log line:** add a temporary `UE_LOG` in the gate; the log must show
      `SuspendSimulation` / `ResumeSimulation` alternating, never both in one frame
- [ ] Assert `IsSimulationSuspended()` (`ClothComponent.h:160`) is `true` when off-frame

> **V3 is the test that fails if §4.4 was skipped.** With no gate wired, the stat stays non-zero
> off-screen and V3 fails. That is the point.

### V4 — Material

- [ ] `GN_Cloth` is `BLEND_Masked` (`MATERIAL_SPEC.md:764`) and `Two Sided = true` (`:1164`)
- [ ] C4-1 weave `transitions63` ≥ 8 · C4-2 hood patch stdev 0.008–0.05 · C4-3 fray jaggedness ≥ 4
      · C4-4 holes ≥ 14 · C4-5 silhouette at 2.5 m · C4-6 fold valleys darker · C4-7 no back-face hole ·
      **C4-8 no world-space noise crawl during Walk/Charge/Grab** (`:871-878`)
- [ ] C4-8 is the one that **fails if you used `AbsoluteWorldPosition` noise** (`:852-855`)

### V5 — Collision

- [ ] Open the PhysicsAsset; confirm a body covers the collar height (~1.45 m) and the head
- [ ] Cloak does not pass through the arms during `GN_Walk`
- [ ] Cloak does not intersect the hood at the collar (R4)
- [ ] `bCollideWithEnvironment` = `false` (`ClothComponent.h:485`) — no greybox-floor artefacts

### V6 — Perf

- [ ] `stat unit` on the RTX 3070 reference tier (`AGENTS.md` §2.5), 5 min soak, no hitch at Charge
- [ ] `stat ChaosClothAsset` under budget with the threat on screen
- [ ] Cloth cost at 0 with the threat off screen (V3)

### V7 — Regression guard

- [ ] The 4 existing AnimSequences still play (`GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}`)
- [ ] `GN_Grandpa_PhysicsAsset` unchanged
- [ ] `GN_Face` / `GN_Metal` unchanged
- [ ] `BP_Threat` still spawns and paths
- [ ] `GN_Grandpa.uasset` **not re-imported** (R7)

---

## 10. `UNVERIFIED` register

| # | Claim I could not confirm | How to confirm |
|---|---|---|
| U1 | `GN_Grandpa.uasset` is 271,127 verts / 241,654 tris (from the task brief). `MATERIAL_SPEC.md:719` says the Blender scene is 40,977 tris. Irreconcilable. | Open the mesh in Skeletal Mesh Editor; read the LOD0 section table |
| U2 | Existence/meaning of `GN_Grandpa_v43.uasset` (6.11 MB, 26.09 01:27, no PhysicsAsset). No doc on disk. | Ask LO |
| U3 | Exact Dataflow node names for painting `FPointWeightMap` masks in the 5.8 Cloth Editor | Open the Cloth Editor; the legacy ClothPainter only exposes `MaxDistances`/`BackstopDistances`/`BackstopRadius` (`ClothPaintSettings.h:16-24`) |
| U4 | The material expression that consumes the cloth sim mask (no `Mask` parameter exists; no `ChaosClothMaterial` class exists) | Inspect the cloth vertex stream in the Cloth Editor preview |
| U5 | Whether a runtime `SetAsset` swap survives cooking (`ClothComponent.h:99`, property is `WITH_EDITORONLY_DATA` at `:492-496`) | Cook a build; or plan the two-component fallback (§7.4) |
| U6 | Blueprint access to `SetNumIterations` / `SetMaxNumIterations` / `SetNumSubsteps` (plain C++ at `ChaosClothingSimulationInteractor.h:114-116`, not `UFUNCTION`) | Search for a BP wrapper in the ChaosClothAsset plugin |
| U7 | `GN_Grandpa_PhysicsAsset` body list — is there a head body, does a body cover 1.45 m? | Scan the uasset FName table (§6.2 command) |
| U8 | `ChaosClothAsset` plugin is not enabled, so nothing about its runtime load is proven | Enable it, restart, check the boot log (V0) |
| U9 | `AGENTS.md` §3.2/§3.4 name `GN_Endo_v40.blend` as current; the newest on disk is **`GN_Endo_v44.blend`** (26.09 01:04). `AGENTS.md` is stale. Also `GN_Grandpa_v43.uasset` post-dates every Research doc. | `Get-ChildItem E:\GNight\Art -Recurse -Filter *.blend \| Sort LastWriteTime -Desc` |
| U10 | `AGENTS.md` §2.6 says the DLSS plugin is not installed, but `NightWithGrandpa.uproject:58-64` lists `"DLSS": true` and `"Streamline": true`. | Check `Engine\Plugins\` for a DLSS folder. **Not cloth-related — flagged because it is a second instance of the same doc-vs-disk drift, and this spec's whole method is doc-vs-disk.** |

---

## 11. Correction log — brief assumptions vs disk

| Brief said | Disk says | Consequence |
|---|---|---|
| `Engine\Source\Runtime\Engine\Classes\PhysicsEngine\ChaosClothAsset.h` | **Does not exist.** Class is in `Engine\Plugins\ChaosClothAsset\…\ClothAsset.h:41` | Every path in the brief is wrong; the plugin must be enabled |
| `ClothingGeometry` (mesh / collision data / simulated) | **Does not exist in 5.8.** Replaced by `FClothLODDataCommon::PhysicalMeshData` (`ClothLODData.h:25`) | Use `PointWeightMaps` + `PhysicsAsset` |
| `CLO_LOD*` enum / collision trace | **Zero hits** in the entire source tree | §2.7 substitutes the real mechanisms |
| `UClothCacheManager` / `FD cloth cache` | **Zero hits.** PhysX recording removed | No cache. Nothing written to disk. §4.3 |
| `KineTarget` struct fields | **Zero hits.** Only rigid-body `SetKinematicTarget` | §3.3 substitutes `MaxDistance` + tethers |
| "25 bones" | **24 bones**, verified from the skeleton's FName table | §3.4 |
| Source scene = `GN_Endo_v44.blend` (verify) | ✅ confirmed, 26.09 01:04:10 | — |
| Collision via a `ClothCollisionData` asset | `ClothLODData.h:40-42` deprecates it outright | `PhysicsAsset` only |

---

*End of spec. READ-ONLY pass: no project file modified, no editor touched, no MCP port 8000 contacted,
no build run. The only file created is this one.*
