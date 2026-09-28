# CLOTH_SETUP.md — GN_Hood + GN_Cloak (outcome #9, LO rule N16)

> **Written 2026-09-27.** Offline deliverable. No editor was touched, no build was run,
> no `.uasset` / `.uproject` / `Config/` / `Source/` file was modified. The only files
> this pass created are the three in `E:\GNight\_staging\build\`.
>
> Engine: **UE 5.8.3** CL 58210709, `C:\Users\Ignat\UE5.8\UE_5.8`.
> Research: `E:\GNight\Research\chaos_cloth_setup_spec_2026-09-27.md`.
> Companion files: `setup_cloth.py`, `uproject_cloth_diff.md`.

---

## 0. TL;DR for the main thread

1. **The `.uproject` needs TWO plugin entries, not one.** The spec says one. It takes two.
   See `uproject_cloth_diff.md` §2. Applying only `ChaosClothAsset` gives you the asset
   class and no Cloth Editor.
2. **Editor restart is mandatory** after the edit, and MCP:8000 + DLSS + Reflex must be
   re-verified afterwards — plugin changes shift module load order.
3. **The hood apex is genuinely split.** I looked at
   `E:\GNight\Art\WIP\v44_shot5_material_pass.png` myself. Two peaks, an open V-gap
   running down the centre line. Close it in Blender or pin it before the first sim.
4. **`GN_Grandpa_PhysicsAsset` has only TWO bodies: `pelvis` and `spine_03`.** No head,
   no arms, no torso above the pelvis. This was the spec's open question U7; it is now
   answered, and the answer blocks V5. Add bodies before authoring cloth. The script
   gates on the body **count**, because `USkeletalBodySetup` exposes no bone name in 5.8.
5. **The spec's `UChaosClothConfig` table (§2.5) is the legacy path.** The 5.8 Dataflow
   path does not read it. The numbers are still right; the file:line citations are not.
   Corrected table in §4.
6. **The script refuses on four conditions** and prints exactly how to fix each.
7. **The "sim only in frame" gate must be hand-written.** There is no frustum gate in
   5.8. It is the acceptance test that fails if you skip it.

---

## 1. Run order

Each step is a gate. Do not start step *n+1* until step *n* passes.

| # | Step | Who | Gate |
|---|---|---|---|
| 1 | Apply the `.uproject` diff — **two** plugin entries | main thread | V0a |
| 2 | **Fully restart the editor** | main thread | — |
| 3 | Confirm both plugins loaded | main thread | V0b/V0c |
| 4 | **Re-verify MCP:8000, DLSS SR/RR, Reflex, both levels, the menu** | main thread | V0d |
| 5 | Add a `head` body, `upperarm_L/R` bodies, and a torso body covering ~1.45 m to `GN_Grandpa_PhysicsAsset` (minimum 5 bodies total) | main thread | V5a |
| 6 | Close or pin the hood apex in `GN_Endo_v44.blend`; re-export + re-import if geometry changed | main thread / Blender | P3 |
| 7 | Run `setup_cloth.py` — creates the asset, writes what it can, refuses the rest | main thread | P0-P3 pass |
| 8 | Build the Dataflow graph: SkeletalMeshImport → SetPhysicsAsset → BindToRootBone → config nodes | main thread (Cloth Editor) | V1 |
| 9 | Author 2 patterns (hood, cloak), selections, weight maps | main thread (Cloth Editor) | V1b |
| 10 | Add the `SuspendSimulation` gate to `GNThreat` (code in §6) | main thread (C++) | V3 |
| 11 | Add `Reset Clothing Simulation` notifies to `GN_Charge` / `GN_Grab` | main thread | V2c |
| 12 | Author the tatter `OpacityMask` expression (§7) | main thread (material editor) | V4 |
| 13 | PIE verification sweep | main thread | V1-V7 |

**Steps 6 and 5 are independent of each other and of 7-12, but both are hard blockers
on "cloth looks correct".** Doing the script first is fine — it will not simulate
anything without a graph — but do not ship cloth before both are done.

⚠ **Re-import ordering (spec R7).** Cloth paint binds to the current SkeletalMesh
import; a re-import invalidates it (`ARCHITECTURE.md:567-589`). So: **resolve the
`GN_Grandpa_v43` question and freeze the mesh BEFORE step 9.** `GN_Grandpa_v43.uasset`
(6,410,524 B, 26.09 01:27) post-dates every `Research\` document and no doc on disk
explains it. Ask LO before touching it.

---

## 2. Preconditions — what makes `setup_cloth.py` refuse

The script checks all of these before it mutates anything, and exits with code `2`.

| Code | Condition | Why it is fatal | Exit |
|---|---|---|---|
| **P0-CLASS** | `unreal.ChaosClothAsset` / `ChaosClothAssetFactory` / `ChaosClothComponent` / `DataflowBlueprintLibrary` not reflected | Python reflects a class only after UHT generated it **and** the module loaded. Missing class == plugin absent or failed to load. `ClothAsset.h:40` `UCLASS(MinimalAPI, hidecategories=Object, BlueprintType, …)` is what makes it reflectable. | 2 |
| **P0-PLUGIN** | `ChaosClothAsset` or `ChaosClothAssetDataflowNodes` missing from the `.uproject` `Plugins` array | The Dataflow-nodes plugin owns every `FChaosClothAsset*` node type. Without it there is no Cloth Editor and the engine's own `DF_SkeletalMeshClothTemplate` cannot be instantiated. | 2 |
| **P1-NOPHYS** | `GN_Grandpa_PhysicsAsset` missing or not a `UPhysicsAsset` | `ClothLODData.h:40-42` deprecates `CollisionData` outright — *"This property is no longer supported. Use a Physics Asset instead."* The PhysicsAsset is the **only** collision source in 5.8. | 2 |
| **P1-THINCOLLISION** | `GN_Grandpa_PhysicsAsset` has fewer than **5** collision bodies | See §3. This gate **currently fires** (the asset has 2). | 2 |
| **P2-NOMESH** | `GN_Grandpa` missing or not a `USkeletalMesh` | It is the only mesh with a PhysicsAsset. | 2 |
| **P3-NOATTEST** | No Dataflow variable named `GN_ApexClosed` on the graph | The script cannot detect an open mesh boundary from Python, and will not guess about a solver-divergence risk. It demands an operator attestation it cannot forge. See §5 R1. | 2 |
| **P3-UNPINNED** | `GN_ApexClosed` exists but is `false` | The operator has declared the apex open. | 2 |
| **3.x-NOCOMP / -NOMAT / -NOBP** | Sub-object add, `GN_Cloth`, or `BP_Threat` unavailable | Named refusal with the manual fallback. | 2 |

Exit codes: `0` clean · `1` required settings unreachable · `2` refused · `3` crash.

---

## 3. Content inventory — verified on disk 2026-09-27

`E:\GNight\Content\GN_Character\`, 20 files, no subfolders:

| File | Bytes | Modified | Cloth relevance |
|---|---|---|---|
| `GN_Grandpa.uasset` | 77,400,936 | 14.09 23:04:55 | **BIND TARGET.** 271,127 verts / 241,654 tris / 24 bones. FName table **contains** `GN_Grandpa_PhysicsAsset` and `GN_Grandpa.fbx`. |
| `GN_Grandpa_PhysicsAsset.uasset` | 5,248 | 14.09 23:04:56 | **COLLISION SOURCE.** Bodies: `pelvis`, `spine_03` — both `KSphylElem`. **That is all.** |
| `GN_Grandpa_Skeleton.uasset` | 6,794 | 14.09 23:04:56 | 24 bones, no hood/cloak bone. |
| `GN_Grandpa_v43.uasset` | 6,410,524 | 26.09 01:27:17 | **REJECTED.** FName table does **not** contain `GN_Grandpa_PhysicsAsset`. Cannot do cloth. Unexplained — ask LO. |
| `GN_Cloth.uasset` | 13,797 | 26.09 19:26:31 | `MSM_Cloth`, `BLEND_Opaque`, `T_GNCloth_BaseColor_Dark` + `_Normal` + `_ORM`. **No** `Opacity`, **no** `OpacityMask`, **no** `TwoSided` token. |
| `T_GNCloth_BaseColor.uasset` | 1,576,057 | 26.09 18:54:13 | not sampled by `GN_Cloth` — a lighter variant, currently unused |
| `T_GNCloth_BaseColor_Dark.uasset` | 1,066,182 | 26.09 19:05:09 | sampled |
| `T_GNCloth_Normal.uasset` | 3,240,473 | 26.09 18:21:54 | sampled |
| `T_GNCloth_ORM.uasset` | 3,004,673 | 26.09 18:21:54 | sampled (R=AO, G=Roughness, B=Metallic by convention — *UNVERIFIED*, not decoded) |
| `GN_Face.uasset` | 19,824 | 26.09 18:01:21 | the payload the hood must not touch |
| `GN_Metal.uasset` | 16,164 | 26.09 19:26:34 | — |
| `T_GNMetal_BaseColor/Normal/ORM.uasset` | 2,161,513 / 1,423,165 / 6,459,861 | 26.09 | — |
| `antag_face_4k.uasset` | 12,448,667 | 14.09 23:04:56 | — |
| `antag_eye_mask_4k.uasset` | 31,375 | 15.09 09:40:07 | — |
| `BP_Threat.uasset` | 77,735 | 26.09 00:38:51 | gets the `UChaosClothComponent` |
| `GN_Grandpa_Anim_GN_Endo_GN_Idle/Walk/Charge/Grab.uasset` | 47,113 / 49,734 / 58,788 / 46,518 | 14.09 23:04:56 | the 4 sequences; `Charge` and `Grab` get the reset notify |

**No `T_Cloth_Tatter.uasset` and no `T_Cloth_AO.uasset` exist.** The tatter material
work in §7 starts from zero — author the textures first.

### ⚠ The PhysicsAsset finding, in detail

I decoded the FName table of `GN_Grandpa_PhysicsAsset.uasset`. `SkeletalBodySetups`
contains exactly two entries, `pelvis` and `spine_03`, both `KSphylElem` (sphere or
capsule). There is no `head` body, no arm bodies, no clavicle bodies.

> **Why `setup_cloth.py` gates on a body COUNT, not on bone names.** In UE 5.8
> `USkeletalBodySetup` declares **no `BoneName` property** — `BodySetup.h` and
> `SkeletalBodySetup.h` were both read in full and neither contains an `FName BoneName`
> member. A body's bone is resolved by its **index** into
> `UPhysicsAsset::SkeletalBodySetups` (`PhysicsAsset.h:213`); the name lookup is a
> transient cache, `BodySetupIndexMap` (`PhysicsAsset.h:255`), populated by
> `UpdateBodySetupIndexMap` (`PhysicsAsset.h:362`) from a non-reflected `BodyName`.
> So a Python script has nothing to read, and a `get_editor_property("bone_name")`
> would raise. A count gate is both sound (head + two arms + torso = 5 minimum) and
> crash-proof. The *count* is the gate; *which* bones those 5 are is an editor task,
> and the log line tells you the count on every run.

Consequences, all of them hard:

- **Cloth-vs-head collision is impossible.** The hood cannot be pushed off the skull
  by the solver. The *only* defence against the hood crossing the face silhouette is
  `MaxDistance` on the face-rim vertices, set to **0.02 m**. That is no longer a
  "verify this" item — it is load-bearing.
- **Cloth-vs-arm collision is impossible.** The cloak will pass through both arms
  during `GN_Walk` regardless of tuning. Spec gate V5 ("cloak does not pass through
  the arms") **cannot pass** until bodies are added.
- **The upper cloak has nothing to rest on.** If the `spine_03` capsule top sits below
  the collar (~1.45 m), everything above it collapses inward. *UNVERIFIED — open the
  PhysicsAsset editor and read the capsule extents.*
- Skeletal body constraints exist (`ConeConstraint`, `Swing1Motion`, `TwistLimit`)
  but constrain bodies to each other; with two bodies there is nothing meaningful to
  constrain.

Reproduce:
```powershell
$b=[IO.File]::ReadAllBytes("E:\GNight\Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset")
[regex]::Matches([Text.Encoding]::ASCII.GetString($b),'[A-Za-z_][A-Za-z0-9_]{2,32}') |
  ForEach-Object{$_.Value} | Sort-Object -Unique
```

---

## 4. Per-setting table — corrected citations

> **Read this before using the spec's §2.5 table.** That table cites
> `UChaosClothConfig` properties in `ChaosClothConfig.h`. `UChaosClothConfig` derives
> from `UClothConfigCommon` → `UClothConfigBase` → **plain `UObject`**
> (`ClothConfigBase.h:17-18`), *not* `UDataAsset`. It is therefore never a standalone
> content asset, and the 5.8 pattern/Dataflow path never reads it. The Dataflow path
> reads named float arrays out of a `TManagedArrayCollection` (`ClothCollection.h:272-288`)
> and per-node `FChaosClothAssetWeightedValue` structs
> (`ChaosClothAssetDataflowNodes\Public\ChaosClothAsset\`).
>
> **The numeric values in the spec are good and are preserved here. The file:line
> citations are not.** Low = value at weight 0, High = value at weight 1
> (`WeightedValue.h:110-121`).

### 4.1 Mass

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| **Density** | **0.55** | 0.55 | `DensityWeighted` | `SimulationMassConfigNode.h:45` |
| `MinPerParticleMass` | 0.0001 | — | `MinPerParticleMass` | `SimulationMassConfigNode.h:49` |

Density 0.55 is the single most important number — it is what makes the cloak *heavy*.
Engine default is 0.35 (`SimulationMassConfigNode.h:45`, and
`CollectionClothFabricFacade.h:17`). For reference the legacy table
(`ChaosClothConfig.h:110-117`) reads Melton wool 0.7, heavy leather 0.6, cotton 0.2; a
soaked 1979 wool cloak between wool and leather. `MassMode = Density` is the mode
whose whole purpose is matching real material density.

### 4.2 Stretch / area

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| **Stretch (Edge) stiffness** | **40** | 10 | `StretchStiffness` | `SimulationStretchConfigNode.h:78` |
| **Area stiffness** | 10 | 1 | `AreaStiffness` | `SimulationStretchConfigNode.h:123` |
| `bAddAreaConstraint` | true | — | `bAddAreaConstraint` | `SimulationStretchConfigNode.h:32` |

Stiff at the collar, soft at the hem. 40 is stiff-but-not-rigid — a cloak that cannot
wrinkle at the shoulder reads as sheet metal. Area preservation is what stops the
sheet thinning as it folds. If you switch to the anisotropic XPBD path instead, the
stiffness splits into `StretchStiffnessWarp` / `_Weft` / `_Bias`
(`SimulationStretchConfigNode.h:41,:50,:59`) — isotropic is simpler, start there.

### 4.3 Bending / buckling

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| **Bending stiffness** | **0.15** | 0.02 | `BendingStiffness` | `SimulationBendingConfigNode.h:161` |
| `FlatnessRatio` | 0 | 0.15 | `FlatnessRatio` | `SimulationBendingConfigNode.h:49` |
| `BucklingRatio` | 0.6 | 0.6 | `BucklingRatioWeighted` | `SimulationBendingConfigNode.h:190` |
| `BucklingStiffness` | 0.02 | 0.005 | `BucklingStiffness` | `SimulationBendingConfigNode.h:183` |
| `BendingDamping` | 1.0 | 1.0 | `BendingDamping` | `SimulationBendingConfigNode.h:170` |

Very low bending: wet wool has almost no bend memory, and that is what makes it drape
instead of stand. `FlatnessRatio` slightly flattens the baked fold rest-angles so the
sim does not fight the 10-14 mm fold field already in the render mesh. Aniso variants
exist at `:81,:90,:99` (warp/weft/bias) and `:115,:127,:139,:151` (buckling).

### 4.4 Damping

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| **Damping coefficient** | **0.06** | 0.06 | `DampingCoefficientWeighted` | `SimulationDampingConfigNode.h:22` |
| `LocalDampingLinearCoefficient` | 0.015 | — | `LocalDampingLinearCoefficient` | `SimulationDampingConfigNode.h:37` |
| `LocalDampingAngularCoefficient` | 0 | — | `LocalDampingAngularCoefficient` | `SimulationDampingConfigNode.h:46` |
| `LocalDampingSpace` | `CenterOfMass` | — | `LocalDampingSpace` | `SimulationDampingConfigNode.h:28` |

6× the engine default of 0.01. Wet cloth is damped. **Do not exceed ~0.12** or the
cloak reads as slow motion. Local damping only damps *deviation* from global motion —
it kills jitter without slowing the swing, at a cost.

> ⚠ **`bEnableLocalDampingAngular` does not exist as a property.** It is named in the
> `EditCondition` at `SimulationDampingConfigNode.h:45` but is never declared in the
> header — a dangling condition, so the details panel will not gate it. Set
> `LocalDampingAngularCoefficient` (`:46`) directly; `0` is the right value for a hood
> and cloak, which should not wobble angularly.

### 4.5 Long-range attachment (tethers)

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| `TetherStiffness` | 0.8 | 0.2 | `TetherStiffness` | `SimulationLongRangeAttachmentConfigNode.h:129` |
| `TetherScale` | 1.0 | 1.05 | `TetherScale` | `SimulationLongRangeAttachmentConfigNode.h:138` |
| `bUseGeodesicTethers` | true | — | `bUseGeodesicTethers` | `SimulationLongRangeAttachmentConfigNode.h:146` |

Weak and slightly loose at the hem so it can swing without puppet-stringing.

> **⚠ `FixedEndWeightMap = TEXT("MaxDistance")` is the default**
> (`SimulationLongRangeAttachmentConfigNode.h:150`). **Every vertex where the
> `MaxDistance` map is 0 is already a tether anchor.** The spec's mask M3
> (`TetherEndsMask`) is a legacy-path concept and is **redundant** on the Dataflow
> path — do not go looking for a Dataflow node that sets it, because there isn't one.
> The v2 node (`:83`) exposes `FixedEndSet` as a connectable string instead, defaulting
> to `TEXT("KinematicVertices3D")`.

### 4.6 Attachment distance (the mask)

| Where | Value | Cite |
|---|---|---|
| Collar ring | **0.0 m** — fully pinned | `SimulationMaxDistanceConfigNode.h:25` |
| Mid-cloak | 0.14 m | same |
| Hem | **0.28 m** | same |
| Hood face-rim | **0.02 m** | same |
| Hood apex | 0.06 m | same |
| `AnimDriveStiffness` (collar band only) | 1.0 | `SimulationAnimDriveConfigNode.h:24` |
| `AnimDriveDamping` (collar band only) | 0.3 | `SimulationAnimDriveConfigNode.h:33` |

The property is a single weighted value `{ Low, High, WeightMap }`; the map itself is
painted. `MaxDistance = { true, 0.f, 100.f, TEXT("MaxDistance") }` by default — so the
**map is white (1.0) by default**, meaning "may travel 100 m". A cloth shipped without
painting this map is a cape that flies away. **This is the setting people forget.**

0.28 m at the hem ≈ 15 % of the 1.82 m body height: enough to swing on a `Charge`,
small enough that the figure still reads as a rigid silhouette at 8 m. **A global 0.0
gives a rigid cape** — the whole point of N16 is that it moves.

### 4.7 Solver

| Setting | Value | Cite |
|---|---|---|
| **`NumIterations`** | **8** | `SimulationSolverConfigNode.h:23` |
| **`MaxNumIterations`** | **12** | `SimulationSolverConfigNode.h:30` |
| `NumSubsteps` | 0 | `SimulationSolverConfigNode.h:37` |
| `bEnableDynamicSubstepping` | false | `SimulationSolverConfigNode.h:43` |
| `DynamicSubstepDeltaTime` | 16.67 | `SimulationSolverConfigNode.h:49` |
| `bEnableNumSelfCollisionSubsteps` | false | `SimulationSolverConfigNode.h:55` |

Engine defaults are 1 and 6. 8 is a large jump, and it is the right trade at ~9.5 k
tris: XPBD makes stiffness converge with iteration count, so 8 iterations of XPBD beats
1 iteration of PBD. If you want XPBD, add an
`FChaosClothAssetSimulationXPBDEdgeSpringConfigNode` / `…XPBDBendingElementConfigNode`
(`SimulationXPBDEdgeSpringConfigNode.h`, `SimulationXPBDBendingElementConfigNode.h`)
rather than flipping a flag on the PBD node — the Dataflow path models XPBD as
*different node types*, not as a boolean.

### 4.8 Aerodynamics

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| `Drag` | 0.12 | 0.04 | `Drag` | `SimulationAerodynamicsConfigNode.h:66` |
| `Lift` | 0.09 | 0.03 | `Lift` | `SimulationAerodynamicsConfigNode.h:91` |
| `bEnableOuterDrag` | true | — | `bEnableOuterDrag` | `SimulationAerodynamicsConfigNode.h:69` |
| `OuterDrag` | 0.04 | 0.04 | `OuterDrag` | `SimulationAerodynamicsConfigNode.h:79` |
| `bEnableOuterLift` | true | — | `bEnableOuterLift` | `SimulationAerodynamicsConfigNode.h:94` |
| `OuterLift` | 0.03 | 0.03 | `OuterLift` | `SimulationAerodynamicsConfigNode.h:104` |
| `FluidDensity` | 1.225 | — | `FluidDensity` | `SimulationAerodynamicsConfigNode.h:34` |
| `bUsePointBasedWindModel` | false | — | `bUsePointBasedWindModel` | `SimulationAerodynamicsConfigNode.h:26` |
| `WindVelocity` | 0,0,0 | — | `WindVelocity` | `SimulationAerodynamicsConfigNode.h:47` |

Wet cloth catches air. Lift stays under drag — a heavy sheet. Keep the accurate point
based wind model **off**: the comment at `SimulationAerodynamicsConfigNode.h:25`
explains the fast model prevents the cloth interacting with the environment *even when
there is no wind*.

### 4.9 Velocity scale and clamps

| Setting | Value | Cite |
|---|---|---|
| `VelocityScaleSpace` | `ReferenceBoneSpace` | `SimulationVelocityScaleConfigNode.h:24` |
| **`LinearVelocityScale`** | **0.85, 0.85, 0.85** | `SimulationVelocityScaleConfigNode.h:33` |
| **`AngularVelocityScale`** | **0.85** | `SimulationVelocityScaleConfigNode.h:67` |
| `bEnableLinearVelocityClamping` | true | `SimulationVelocityScaleConfigNode.h:39` |
| **`MaxLinearVelocity`** | **600, 600, 600** | `SimulationVelocityScaleConfigNode.h:46` |
| `bEnableLinearAccelerationClamping` | true | `SimulationVelocityScaleConfigNode.h:52` |
| **`MaxLinearAcceleration`** | **20000, 20000, 20000** | `SimulationVelocityScaleConfigNode.h:59` |
| `bEnableAngularVelocityClamping` | true | `SimulationVelocityScaleConfigNode.h:73` |
| `MaxAngularVelocity` | 180 | `SimulationVelocityScaleConfigNode.h:80` |
| `FictitiousAngularScale` | 1.0 | `SimulationVelocityScaleConfigNode.h:119` |
| `MaxVelocityScale` | 1.0 | `SimulationVelocityScaleConfigNode.h:99` |

The velocity clamps are the **Charge-explosion guard**. The engine default
`MaxLinearVelocity` is 1000/axis with the source comment *"Approx 22mph or 36kph per
direction"* (`:46`); a `Charge` sprint is ~6 m/s, so 600 is generous but finite.
`LinearVelocityScale` 0.85 rather than 1.0 because 0.75 under-drives a walking cloak.

### 4.10 Collision

| Setting | Low | High | Property | Cite |
|---|---|---|---|---|
| Collision source | `GN_Grandpa_PhysicsAsset` | — | `PhysicsAssetSoftObjectPathName` | `ClothCollection.h:263` |
| Skeletal mesh | `GN_Grandpa` | — | `SkeletalMeshSoftObjectPathName` | `ClothCollection.h:264` |
| `CollisionThickness` | 1.0 | — | `CollisionThickness` | `SimulationCollisionConfigNode.h:20` |
| `FrictionCoefficient` | 1.0 | 1.0 | `FrictionCoefficientWeighted` | `SimulationCollisionConfigNode.h:24` |
| **`bUseCCD`** | **true** | — | `bUseCCD` | `SimulationCollisionConfigNode.h:66` |
| `bEnableSimpleColliders` | true | — | `bEnableSimpleColliders` | `SimulationCollisionConfigNode.h:29` |
| `bEnableComplexColliders` | true | — | `bEnableComplexColliders` | `SimulationCollisionConfigNode.h:37` |
| `bCollideWithEnvironment` | **false** | — | `bCollideWithEnvironment` | `ClothComponent.h:485` |
| `ClothCollisionThickness` | 0 | 0 | `ClothCollisionThickness` | `SimulationCollisionConfigNode.h:53` |

Wet cloth grips, so friction 1.0. CCD is cheap insurance at 9.5 k tris and directly
addresses missed collisions between fast particles and colliders during `Charge`.
**Environment collision starts OFF** — the antagonist spawns in a park whose ground is
still the UE checkerboard template (`AGENTS.md` §3.1), so cloth-vs-environment is noise,
not signal. Turn it on when the art pass lands.

### 4.11 Self-collision

| Setting | Value | Cite |
|---|---|---|
| `bUseSelfCollisions` | true (default) | `SimulationSelfCollisionConfigNode.h:26` |
| `SelfCollisionThickness` | **1.4** → 2.8 cm total | `SimulationSelfCollisionConfigNode.h:94` |
| `SelfCollisionStiffness` | 0.5 | `SimulationSelfCollisionConfigNode.h:99` |
| `SelfCollisionFriction` | 0.2 | `SimulationSelfCollisionConfigNode.h:103` |
| `SelfCollisionDisableNeighborDistance` | 5 | `SimulationSelfCollisionConfigNode.h:107` |
| **`bUseSelfIntersections`** | **true** | `SimulationSelfCollisionConfigNode.h:146` |
| `bUseGlobalIntersectionAnalysis` | true | `SimulationSelfCollisionConfigNode.h:150` |
| `bUseContourMinimization` | true | `SimulationSelfCollisionConfigNode.h:154` |
| `SelfCollisionSphereRadius` | 0.4 | `SimulationSelfCollisionSpheresConfigNode.h:18` |
| `SelfCollisionSphereStiffness` | 0.6 | `SimulationSelfCollisionSpheresConfigNode.h:22` |
| `SelfCollisionSphereRadiusCullMultiplier` | 1.0 | `SimulationSelfCollisionSpheresConfigNode.h:29` |

2.8 cm total thickness is **thicker than the 2 cm sim grid**, so the two sheets cannot
swap places at the collar. `bUseSelfIntersections` is the backstop for the apex split
(§5 R1). Softer self-collision spheres (0.6) jitter less than the default 1.0.

### 4.12 Gravity and pressure

| Setting | Value | Cite |
|---|---|---|
| `SolverGravity` | project gravity | `ClothCollection.h:273` |
| `SimulationPressureConfigNode` | omit the node | `SimulationPressureConfigNode.h` |
| `FluidDensity` / `WaterDensity` / `bUseWithWaterBodies` | false | `SimulationAerodynamicsConfigNode.h:110,:127` |

A cloak is not an airfoil. Omit the pressure node.

### 4.13 Skeleton / reference bone / teleport

| Setting | Value | Cite |
|---|---|---|
| Reference bone | **`spine_02`** (the waist) | `ReferenceBoneName`, `ClothCollection.h:269` |
| `TeleportDistanceThreshold` | 45 cm | `ClothComponent.h:507` (setter `:288`) |
| `TeleportRotationThreshold` | 35° | `ClothComponent.h:515` (setter `:314`) |
| `ClothGeometryScale` | 1.0 | `ClothComponent.h:447` |
| `BlendWeight` | 1.0 | `ClothComponent.h:441` |

The sim origin belongs at the character's centre of mass, not the head — a hood sim
rooted at `head` swings wildly when the head turns. Note this is a `FName`
(`ReferenceBoneName`), not a `ReferenceBoneIndex`; the index form
(`ClothingAsset.h:341`) is the legacy path. There is **no hood bone and no cloak bone**
— 24 bones, verified from the skeleton FName table: `root, pelvis, spine_01,
spine_02, spine_03, neck, head, jaw, clavicle_L/R, upperarm_L/R, forearm_L/R, hand_L/R,
fingers_L/R, thigh_L/R, shin_L/R, foot_L/R`. Skin weights carry the rest: hood shell →
`head` 1.0 with a 15 % blend to `neck` at the collar; cloak top row → `spine_03` +
`clavicle_L/R`, everything below → `pelvis`.

45 cm / 35° mean normal walking never triggers a teleport, while a big cut already
fires teleport-and-reset automatically — so you rarely need a manual hard reset.

### 4.14 Sim mesh budget

Target **2 cm average edge** on the sim sheet; the render mesh stays at the existing
**17,034 cloth verts** (`MATERIAL_SPEC.md:717`). Split roughly hood 25×42 (~1,050 v /
~2,100 t) and cloak 45×82 (~3,690 v / ~7,380 t) → **~4,740 v / ~9,480 t**, a 3.6 : 1
render-to-sim ratio, inside the normal band. Do **not** add a fold normal map: the fold
slopes compute to 6.5° / 8.2° / 14.3° (`MATERIAL_SPEC.md:726-741`), all under the ~15°
where a normal map starts carrying information, and a normal on top of folded geometry
double-counts the same shape.

> **UNVERIFIED:** the spec's U1 — 271,127 verts / 241,654 tris for the UE import versus
> 40,977 tris for the Blender scene. Different pipelines (pre/post join, pre/post
> subdivision) and nothing in `Research\` reconciles them. Settle it by opening the Skeletal
> Mesh Editor and reading the LOD0 section table. It does not block the budget above,
> which is driven by the cloth figure, not the total.

---

## 5. Risk list

| # | Risk | Sev | Mechanism | Mitigation |
|---|---|---|---|---|
| **R1** | **Hood apex split diverges the solver.** I looked at `v44_shot5_material_pass.png` (2,088,666 B, 26.09 01:09). The apex is a split cone: two distinct peaks with an open V-gap between them running down the centre line. A cone apex is a triangle-fan singularity; a free boundary there has no well-defined tangent frame. | **CRITICAL — sim explodes** | XPBD + vertex fan | **Before the first sim:** merge the two lips in Blender (preferred — zero risk, permanent) **or** paint `MaxDistance = 0.0` across both lips in the Cloth Editor and set the `GN_ApexClosed` Dataflow variable to `True`. `bUseSelfIntersections` = true as backstop. A hood pinned at the apex and free at the rim is ~90 % of the intended look; a wizard hood does not flop. |
| **R2** | **Cloth explodes on `GN_Charge`.** 45-frame lunge. | HIGH | Velocity explosion | (1) `MaxLinearVelocity` 600, down from 1000. (2) `MaxLinearAcceleration` 20000. (3) `SelfCollisionSphereRadius` 0.4 / stiffness 0.6 — sphere repulsion is far more stable than point-face. (4) `Reset Clothing Simulation` AnimNotify at the head of `GN_Charge` (`AnimNotify_ResetClothingSimulation.h:9-10`) — fires deterministically with the animation, not on a distance threshold. (5) `LinearVelocityScale` 0.85. (6) `TeleportDistanceThreshold` 45 cm catches the worst frames automatically. |
| **R3** | **Cloth clips the jaw / face mask.** The hood's front opening passes within ~2 cm of the metal face frame in `v44_shot5`. | **HIGH — breaks the horror** | `MaxDistance` only | **The PhysicsAsset has no `head` body (§3), so the solver cannot help here.** `MaxDistance` on the face-rim = **0.02 m** and ≤ 0.06 m over the whole hood is the *only* defence. Gate it in the eyes review: the hood must never cross the face silhouette. |
| **R4** | **Self-intersection at the shoulders.** The cloak's top edge is a hard horizontal cut against a flat shoulder plate, and the hood tucks under the rolled collar. Two sheets in the same 5 cm. | MEDIUM | Self-collision | (1) `SelfCollisionThickness` 1.4 → 2.8 cm total, thicker than the 2 cm sim grid. (2) `bUseSelfIntersections` true. (3) `MaxDistance` = 0 on the collar band, so the top is rigid and the sheets cannot enter each other. (4) self-collision spheres on. |
| **R5** | **Double tatter.** Geometry notches + alpha mask on the same hem → shredded, not tattered. | MEDIUM | Double-dipping | Geometry is the tears (101 hem faces already deleted, `MATERIAL_SPEC.md:718`) — **do not re-cut in Blender and do not alpha-cut the hem.** Alpha is **rims only**: `G` channel = 20 mm ring, per `MATERIAL_SPEC.md:845-850`. Gate C4-4 (≥14 holes, `:874`) catches over-masking, and `:198` warns explicitly to check `Max()` polarity. |
| **R6** | **Wet-look specular.** Soaked in a rainstorm; `MSM_Cloth` can read as plastic or as a black mirror that swallows the face. | MEDIUM | Material | Roughness base **0.62**, not the 0.85 that `GRANDPA_VISUAL_QA.md:352` records as "declared, never verified in a frame". Frayed rims lerp to 0.90 (`MATERIAL_SPEC.md:779`). Clamp specular, no clearcoat. Fold valleys need baked AO (`MATERIAL_SPEC.md:843`) or the cloth reads as smooth vinyl — exactly what `MATERIAL_SPEC.md:136` observed. |
| **R7** | **Re-import destroys the cloth weights.** | MEDIUM — schedule | Import-bound | `ARCHITECTURE.md:567-589`: cloth paint binds to the current SkeletalMesh import. **Freeze `GN_Grandpa` before painting.** `GN_Grandpa_v43.uasset` (26.09 01:27) suggests someone is still iterating — resolve that question first. |
| **R8** | **Masked + early-Z overdraw.** A moving masked cloak on a moving skinned mesh with `r.EarlyZPass=3` (`DefaultEngine.ini:149`). | LOW-MED | Fill rate | Verify the cloak is in the early-Z pass at runtime (`MATERIAL_SPEC.md:859-862`). Only matters with several Grandpas on screen; N16 is a single antagonist. |
| **R9** | **Sim never turns off** — the default — because there is no frustum gate (§6). | **HIGH — silently ships** | Missing feature | The gate in §6 is **mandatory work, not a config toggle.** Gate V3 exists solely to catch this. |
| **R10** | **Constraint density.** A 2 cm grid over a 1.8 m figure is ~90 rows. If the sim sheet is coarser than ~3 cm the 10-14 mm folds are lost and the cloak reads as a smooth bag. | LOW-MED | Tessellation | Fine — the **render** mesh carries the folds, welded sim→render by `SkinningKernelRadius` (default 100) and `bSmoothTransition`. Do not raise sim density to chase folds. |
| **R11** | **The PhysicsAsset has no head or arm bodies** (§3). New, not in the spec's list. | **HIGH** | Collision coverage | Add a sphere on `head`, capsules on `upperarm_L/R`, and a torso body covering ~1.45 m — minimum 5 bodies. Until then R3 has no solver backstop and V5's arm test cannot pass. `setup_cloth.py` refuses on the body count. |

---

## 6. "Sim only in frame" — the gate

### 6.1 There is no automatic frustum pause in 5.8

This is the most important negative finding, and three separate doc-vs-disk claims
("disable simulation when actor not in frustum", repeated in
`aaa_model_detail.md:38`, `GRANDPA_VISUAL_QA.md` and
`aaa_detail_execution_plan.md:348` as if it were a built-in switch) are all wrong.

Read the actual code:

```cpp
// ClothComponent.cpp:110-113
bool UChaosClothComponent::IsSimulationSuspended() const
{
    return bSuspendSimulation || !IsSimulationEnabled();
}

// ClothComponent.cpp:115-120
bool UChaosClothComponent::IsSimulationEnabled() const
{
    static IConsoleVariable* const CVarClothPhysics =
        IConsoleManager::Get().FindConsoleVariable(TEXT("p.ClothPhysics"));
    return bEnableSimulation && ClothSimulationProxy.IsValid()
        && (!CVarClothPhysics || CVarClothPhysics->GetBool());
}

// ClothComponent.cpp:879-891 — visibility only, never simulation
void UChaosClothComponent::UpdateVisibility()
{
    if (GetAsset() && GetAsset()->GetResourceForRendering()) { /* ...LOD check...*/ }
    bHasValidRenderDataForVisibility = /* ... */;
    SetVisibility(bHasValidRenderDataForVisibility);
}
```

`UpdateVisibility` sets `bHasValidRenderDataForVisibility` from the LOD and calls
`SetVisibility`. It never touches `bSuspendSimulation` (`ClothComponent.h:463`) or
`bEnableSimulation` (`:459`). `IsVisible()` likewise only gates rendering.
`p.ClothPhysics` is a **global** kill switch, free to test with.

### 6.2 The three real gates

| | Mechanism | API | Cite | Cost |
|---|---|---|---|---|
| **G1** ⭐ | Suspend, keep last pose | `SuspendSimulation()` / `ResumeSimulation()` / `IsSimulationSuspended()` | `ClothComponent.h:149` / `:153` / `:160` | Cheapest. One bit. Sim stops, pose frozen, no hitch on resume. **Use this.** |
| G2 | Disable entirely | `SetEnableSimulation(bool)` / `IsSimulationEnabled()` | `ClothComponent.h:164` / `:171` | Snaps the cloak to the skinned pose — a **visible pop**, unacceptable in a horror game where the player is staring straight at it. |
| G3 | Kill the component tick | `SetComponentTickEnabled(bool)` | `ClothComponent.h:315` (impl `.cpp:315-317`, `:352`) | Global. ⚠ **not a `UFUNCTION`** — plain `ENGINE_API virtual` on `UActorComponent`, so it is not Python-callable. |

### 6.3 The code

Put this on `GNThreat` (the C++ class behind `BP_Threat`), ticking at **5 Hz**.

```cpp
// GNThreat.h — private
    void UpdateClothVisibilityGate();
    FTimerHandle ClothGateTimerHandle;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Cloth",
              meta = (AllowPrivateAccess = "true"))
    TObjectPtr<UChaosClothComponent> ClothComponent;

// GNThreat.cpp
#include "ChaosClothAsset/ClothComponent.h"   // Plugins/ChaosClothAsset/.../ClothComponent.h

void AGNThreat::BeginPlay()
{
    Super::BeginPlay();

    ClothComponent = FindComponentByClass<UChaosClothComponent>();
    if (!ClothComponent)
    {
        UE_LOG(LogTemp, Error, TEXT("GNThreat: no UChaosClothComponent — sim will never gate."));
        return;
    }

    // 5 Hz. Tolerance (0.25 s) is deliberately GREATER than the gate period (0.2 s)
    // so the sim resumes *before* the character is on screen and the first visible
    // frame is never a frozen pose. Get this backwards and you see a visible snap.
    ClothGateTimerHandle = GetWorldTimerManager().SetTimer(
        ClothGateTimerHandle, this, &AGNThreat::UpdateClothVisibilityGate,
        0.2f, /*bLoop=*/true);
}

void AGNThreat::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (ClothGateTimerHandle.IsValid())
    {
        GetWorldTimerManager().ClearTimer(ClothGateTimerHandle);
    }
    Super::EndPlay(EndPlayReason);
}

void AGNThreat::UpdateClothVisibilityGate()
{
    if (!ClothComponent) { return; }

    // UPrimitiveComponent::WasRecentlyRendered(float Tolerance = 0.2f)  — PrimitiveComponent.h:999
    // Already hysteretic: it latches on any recent render. Do NOT add a second
    // manual threshold on top of it.
    const bool bInFrame = GetMesh()->WasRecentlyRendered(0.25f);

    if (bInFrame)
    {
        if (ClothComponent->IsSimulationSuspended())
        {
            ClothComponent->ResumeSimulation();     // ClothComponent.h:153
        }
    }
    else
    {
        if (!ClothComponent->IsSimulationSuspended())
        {
            ClothComponent->SuspendSimulation();    // ClothComponent.h:149
            // G1, never G2: this keeps the last pose. SetEnableSimulation(false)
            // would snap to the skinned pose and the pop is visible.
        }
    }
}
```

Equivalent Blueprint graph on `BP_Threat` (all nodes exist — `WasRecentlyRendered` is
`UFUNCTION(Category="Rendering", BlueprintCallable, DisplayName="Was Component Recently
Rendered")` at `PrimitiveComponent.h:998-999`; `SuspendSimulation` is
`UFUNCTION(CallInEditor, BlueprintCallable)` at `ClothComponent.h:149`):

```
Event Tick (Interval 0.2, Loop On, Start With Tick Enabled OFF)
  → Was Component Recently Rendered (Tolerance 0.25)
  → Branch
     True  → Is Simulation Suspended? → True → Resume Simulation
     False → Is Simulation Suspended? → False → Suspend Simulation
```

### 6.4 Reset hooks, escalating

| # | Tool | Cite | Behaviour |
|---|---|---|---|
| 1 | `Reset Config Properties` | `ClothComponent.h:175` | "Reset all cloth simulation config properties to the values stored in the original cloth asset" |
| 2 | `Force Next Update Teleport` | `:121` | Teleport to the new reference bone **keeping pose and velocities** |
| 3 | `Force Next Update Teleport And Reset` | `:125` | …**while resetting pose and velocities** — the real reset |
| 4 | `Hard Reset Simulation` | `:179` | Recreates the proxy. Nuclear, allocates. |
| ⭐ | `Reset Clothing Simulation` AnimNotify | `AnimNotify_ResetClothingSimulation.h:9-10` | Fires deterministically with the animation. **Use this on `GN_Charge` and `GN_Grab`.** |

---

## 7. The material — `GN_Cloth`

### 7.1 What the script does, and what it refuses

Scripted (real `UMaterial` UPROPERTYs): `blend_mode → BLEND_Masked`, `two_sided → True`,
`opacity_mask_clip_value → 0.33`. **Verified on disk:** the `GN_Cloth.uasset` FName
table contains `BLEND_Opaque`, `MSM_Cloth`, the three `T_GNCloth_*` textures, and
**no `Opacity`, no `OpacityMask`, no `TwoSided` token at all.**

**Not scripted, on purpose:** the `OpacityMask` *expression*. It needs
`T_Cloth_Tatter`, which does not exist. Setting a clip value with no mask expression
masks nothing, and building half a material graph from Python is worse than building
none. The recipe:

1. **Author `T_Cloth_Tatter`, 2048², RGBA** (`MATERIAL_SPEC.md:837-843`):
   - **R** = hole interior mask, 1 inside a real geometric hole
   - **G** = 20 mm rim ring around every hole and along the hem
   - **B** = baked fibre noise, scale ≈ 60
2. **Author `T_Cloth_AO`, 1024², R8** — fold cavity. Without it the fold valleys read
   as smooth vinyl (`MATERIAL_SPEC.md:136`, `:743-753`).
3. In the `GN_Cloth` graph:
   ```
   OpacityMask = Max( T_Cloth_Tatter.R ,                            // real geometric holes
                      T_Cloth_Tatter.G * Step(0.15, T_Cloth_Tatter.B) )   // frayed rim
   Roughness   = Lerp( 0.62, 0.90, T_Cloth_Tatter.G )               // frayed fibres are matte
   ```
   (`MATERIAL_SPEC.md:848-849`, `:779`)

> **Absolute rule: UV-space or object-space noise only. Never `AbsoluteWorldPosition`
> noise on a skeletal mesh** (`MATERIAL_SPEC.md:852-855`). World-space noise slides
> across the surface every time a bone moves — a permanent shimmer on a 24-bone
> character. **With cloth sim this gets worse, not better:** the sim moves vertices
> every frame *independently of bones*, so any mask not locked to cloth UVs swims
> across the fabric continuously. Gate C4-8 (`:878`) exists exactly for this.

### 7.2 Two masked-material costs

1. `r.EarlyZPass=3` (`DefaultEngine.ini:149`) and
   `r.EarlyZPassOnlyMaterialMasking=True` (`:150`) permit masked materials in the
   early-Z pass — **verify at runtime**, a moving masked cloak on a moving skinned mesh
   is the worst case for overdraw (`MATERIAL_SPEC.md:859-862`).
2. Masked + `r.Substrate=True` + `ProjectGBufferFormat=1` maps to `MD_Surface` masked,
   not translucent (`MATERIAL_SPEC.md:863-865`).

---

## 8. Verification gates

Nothing here may be marked done without the stated evidence.

### V0 — Plugin

```powershell
# (a) declared — must return 2 hits
Select-String -Path E:\GNight\NightWithGrandpa.uproject -Pattern 'ChaosClothAsset'
# (b) loaded
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'ChaosClothAssetDataflowNodes|ChaosClothAssetEngine'
```
**Pass:** 2 hits in (a); a module line in (b) that is **not**
`deferred - dummy variable created` (`AGENTS.md` §2.6 — that phrase means "deferred",
not "dead", and it is worthless as a load proof). The decisive test is
`hasattr(unreal,'ChaosClothAsset')` → `True`.

### V1 — Cloth asset builds

- [ ] Cloth Editor opens `CL_GN_HoodCloak`; sim preview shows hood **and** cloak as **two patterns**
- [ ] Sim mesh vertex count in the **4,000-6,000** band. Log it.
- [ ] Render mesh **17,034** verts (`MATERIAL_SPEC.md:717`)
- [ ] `PhysicsAsset` field non-empty (`ClothAsset.h:248`)
- [ ] Reference bone → **`spine_02`** (`ClothCollection.h:269`)
- [ ] `MaxDistance` map painted — **not left at its default 100 m**
- [ ] Screenshot `v0_cloth_sim_preview.png`

### V2 — Sim runs in PIE

- [ ] PIE, `GNThreat` spawned, `GN_Walk` playing
- [ ] `stat ChaosClothAsset` → non-zero
- [ ] Screenshots `v1_pie_walk_t0.png` / `v1_pie_walk_t2.png` — the hem must be in a
      **different** position. Two identical frames = not simulating.
- [ ] Screenshots across the `GN_Charge` lunge — cloth trails, does not explode
- [ ] `GN_Grab` — cloth does not pass through the hand

Stat group names are real, from `ClothAssetPrivate.h:9`:

```
stat ChaosClothAsset   -> STATGROUP_ChaosClothAsset, STATCAT_Advanced   (ClothAssetPrivate.h:9)
stat ChaosCloth        -> STATGROUP_ChaosCloth,      STATCAT_Advanced
stat Cloth             -> STAT_ClothComponentTick                        (ClothComponent.cpp:358)
stat Cloth             -> STAT_ClothTotalTime                           (ClothSimulationProxy.cpp:106)
stat Cloth             -> STAT_ClothSimulationProxy_TickGame            (ClothSimulationProxy.cpp:29)
stat Cloth             -> STAT_ClothSimulationProxy_TickPhysics         (:30)
stat Cloth             -> STAT_ClothSimulationProxy_WriteSimulationData (:31)
stat Cloth             -> STAT_ClothSimulationProxy_CalculateBounds     (:32)
stat Cloth             -> STAT_ClothSimulationProxy_EndParallelClothTask (:33)
```

### V3 — "Sim only in frame" ⭐ the N16 gate

- [ ] `p.ClothPhysics 0` → `STAT_ClothTotalTime` drops to **0.00 ms** and the cloth
      **freezes in place rather than snapping** — proves the stat measures the right
      thing (`ClothComponent.cpp:117-119` reads the CVar live)
- [ ] `p.ClothPhysics 1` → sim resumes
- [ ] Character on screen, then rotate the camera 180°:
  - `stat ChaosClothAsset` falls to **0.00 ms** within ~0.5 s
  - Screenshot `v3_offframe_0.5s.png` — the cloak is in the **same pose** as the last
    on-screen frame (proves `SuspendSimulation`, not `SetEnableSimulation(false)`)
- [ ] Rotate back → sim resumes **before** the character is on screen, no visible snap
- [ ] `IsSimulationSuspended()` is `true` when off-frame
- [ ] Temporary `UE_LOG` in the gate shows Suspend/Resume alternating, never both in
      one frame

> **V3 is the test that fails if §6 was skipped.** With no gate wired, the stat stays
> non-zero off-screen. That is the point.

### V4 — Material

- [ ] `GN_Cloth` is `BLEND_Masked` (`MATERIAL_SPEC.md:764`) and `Two Sided = true` (`:767`, `:1164`)
- [ ] C4-1 weave `transitions63` ≥ 8 · C4-2 hood patch stdev 0.008-0.05 ·
      C4-3 fray jaggedness ≥ 4 · C4-4 holes ≥ 14 · C4-5 silhouette at 2.5 m ·
      C4-6 fold valleys darker · C4-7 no back-face hole ·
      **C4-8 no world-space noise crawl during Walk/Charge/Grab** (`:871-878`)
- [ ] C4-8 is the one that fails if you used `AbsoluteWorldPosition` noise

### V5 — Collision

- [ ] **PhysicsAsset has ≥ 5 bodies: one on `head`, one on each upper arm, and a torso body covering the collar at ~1.45 m** (§3) — *currently fails, 2 bodies*
- [ ] A body covers the collar height (~1.45 m) — *read the capsule extents*
- [ ] Cloak does not pass through the arms during `GN_Walk`
- [ ] Cloak does not intersect the hood at the collar (R4)
- [ ] `bCollideWithEnvironment` = **false** (`ClothComponent.h:485`)

### V6 — Perf

- [ ] `stat unit` on the RTX 3070 reference tier (`AGENTS.md` §2.5), 5 min soak, no hitch at `Charge`
- [ ] Cloth cost at 0 with the threat off screen (V3)

### V7 — Regression guard

- [ ] The 4 AnimSequences still play (`Idle` / `Walk` / `Charge` / `Grab`)
- [ ] `GN_Grandpa_PhysicsAsset` changed **only** by the added bodies in §3
- [ ] `GN_Face` / `GN_Metal` unchanged
- [ ] `BP_Threat` still spawns and paths
- [ ] `GN_Grandpa.uasset` **not** re-imported (R7)
- [ ] MCP:8000, DLSS SR/RR, Reflex still live after the plugin restart
      (`uproject_cloth_diff.md` §5)

---

## 9. What the script did and did not do — summary

**Scripted (verified against the 5.8 reflection system):**

| Action | Mechanism |
|---|---|
| Precondition gates P0-P3 | `hasattr(unreal, …)` + `.uproject` parse + `load_asset` + `get_editor_property("skeletal_body_setups")` |
| Create `CL_GN_HoodCloak` | `AssetToolsHelpers.get_asset_tools().create_asset(…, unreal.ChaosClothAsset, unreal.ChaosClothAssetFactory())` — unattended branch clones `DF_EmptyClothAssetTemplate` (`ClothAssetFactory.cpp:31-39`) |
| Write sim settings | `unreal.DataflowBlueprintLibrary.override_dataflow_variable_{float,int,bool}` (`DataflowBlueprintLibrary.h:97,:83,:69`) against names discovered by `get_dataflow_variable_list` (`:121`) |
| Add `UChaosClothComponent` to `BP_Threat` | Subobject Data API — **UNVERIFIED** call shape; refusal path prints the manual fallback |
| Set component properties | `set_editor_property` on `ClothComponent.h:447,:451,:485,:441,:459,:463` + the two teleport setters `:288,:314` |
| Fix `GN_Cloth` | `set_editor_property("blend_mode"/"two_sided"/"opacity_mask_clip_value")` |

**NOT scriptable — refused with a numbered manual step:**

| Refused | Why, mechanically |
|---|---|
| Build the Dataflow graph | `FDataflowNode` construction is C++-only; `UDataflowBlueprintLibrary` can *evaluate* and *override variables* but never *adds nodes* |
| `Skeleton` / `PhysicsAsset` on the asset | `Meta = (EditCondition = "!HasDataflow()")` (`ClothAsset.h:244,:248`) disables them, and `SetPhysicsAsset` (`ClothAsset.h:130`) is not a `UFUNCTION`. Use the `SetPhysicsAsset` Dataflow node. |
| 2 cloth patterns | 2D pattern-view authoring; `FClothPatternToDynamicMesh::Convert` (`ClothPatternToDynamicMesh.h:31-39`) only *reads* patterns |
| Weight-map paint | A Dataflow `Selection` is a viewport marquee; `FChaosClothAssetSelectionToWeightMapNode` (`SelectionToWeightMapNode.h:13-41`) consumes a selection, cannot create one |
| The Suspend/Resume gate graph | No Python API adds Blueprint event-graph nodes. C++ in §6, or hand-wire the 6-node graph. |
| The `OpacityMask` expression | Needs `T_Cloth_Tatter`, which does not exist. See §7. |
| `SetComponentTickEnabled` (G3) | Plain `ENGINE_API virtual` on `UActorComponent`, not a `UFUNCTION` — not Python-callable. G1 avoids needing it. |
| `SetNumIterations` live | Legacy `ChaosClothingSimulationInteractor.h:114-116` are plain C++, not `UFUNCTION`s. On the Dataflow path, iteration count is a node property baked into the graph. |

---

## 10. `UNVERIFIED` register

| # | Claim | How to settle it |
|---|---|---|
| U1 | 271,127 verts / 241,654 tris (brief) vs 40,977 tris (`MATERIAL_SPEC.md:719`) — irreconcilable | Open the Skeletal Mesh Editor, read the LOD0 section table |
| U2 | Existence and meaning of `GN_Grandpa_v43.uasset` (6.11 MB, 26.09 01:27, no PhysicsAsset) | Ask LO |
| U3 | Exact Dataflow node names for mask painting | Read the headers in `ChaosClothAssetDataflowNodes\Public\ChaosClothAsset\` — this doc already did: `SelectionNode.h`, `SelectionToWeightMapNode.h`, `ProceduralSelectionNode.h`, `AttributeNode.h` |
| U4 | The material expression that consumes the sim mask. No `Mask` parameter exists, no `ChaosClothMaterial` class exists. On the Dataflow path the sim mask is a *named user-defined attribute* (`ClothCollection.h:119-127`) | Inspect the cloth vertex stream in the Cloth Editor preview |
| U5 | Whether a runtime `SetAsset` swap survives cooking — the `Asset` UPROPERTY is inside `#if WITH_EDITORONLY_DATA` (`ClothComponent.h:492-496`) while the setter is not (`:99`) | Cook a build, or use the two-component fallback (§1 step 8) |
| U6 | Blueprint access to `SetNumIterations` / `SetMaxNumIterations` / `SetNumSubsteps` (plain C++, `ChaosClothingSimulationInteractor.h:114-116`) | Search for a BP wrapper in `ChaosClothAsset`; the Dataflow path does not need one |
| U7 | ~~PhysicsAsset body list~~ — **ANSWERED 27.09: `pelvis` and `spine_03` only, both capsules.** See §3 | — |
| U8 | Capsule extents of `pelvis` / `spine_03` — does anything cover the collar at ~1.45 m? | Open the PhysicsAsset editor and read both capsules. `setup_cloth.py` cannot: `USkeletalBodySetup` exposes no bone name in 5.8. |
| U9 | Channel packing of `T_GNCloth_ORM` (assumed R=AO, G=Roughness, B=Metallic) | Open `GN_Cloth` in the material editor |
| U10 | `unreal.SubobjectDataSubsystem.add_subobject` call shape in 5.8 | `[print(x) for x in dir(unreal.SubobjectDataBlueprintFunctionLibrary)]` |
| U11 | The `GN_ApexClosed` Dataflow variable name is a convention I invented, not an engine name | Whatever name is used must match `setup_cloth.py:APEX_ATTEST_VARIABLE` |

---

## 11. Corrections to the research spec

| Spec said | Disk says | Consequence |
|---|---|---|
| §2.2 "one entry suffices" | `ChaosClothAsset.uplugin` does **not** list `ChaosClothAssetDataflowNodes` | **Two** `.uproject` entries |
| §2.5 sim table = `UChaosClothConfig` properties | `UClothConfigBase : UObject` (`ClothConfigBase.h:17-18`); the Dataflow path reads `TManagedArray` groups (`ClothCollection.h:272-288`) + per-node `FChaosClothAssetWeightedValue` | §4 table re-cited against the Dataflow nodes |
| §2.6 mask = `FPointWeightMap` / `EWeightMapTargetCommon::MaxDistance` | Also legacy. On the Dataflow path a map is a named user-defined attribute (`ClothCollection.h:119-127`); the name is a string inside `FChaosClothAssetWeightedValue::WeightMap` (`WeightedValue.h:124-125`) | §4.6 |
| §2.6 mask M3 `TetherEndsMask` | `FixedEndWeightMap` already defaults to `TEXT("MaxDistance")` (`SimulationLongRangeAttachmentConfigNode.h:150`) | M3 is **redundant** — do not hunt for a node |
| §3.3 `ReferenceBoneIndex` → `spine_02` | The Dataflow path stores `ReferenceBoneName`, an `FName` (`ClothCollection.h:269`) | §4.13 |
| §6.2 "does a body cover 1.45 m? UNVERIFIED" | Answered: **`pelvis` + `spine_03` only.** No head, no arms. Also: `USkeletalBodySetup` has no `BoneName` in 5.8, so a script cannot read the mapping | New risk **R11**; V5 cannot pass; the script's P1 gate is count-based for that reason |
| §2.2 "GN_Grandpa_v43 has no PhysicsAsset" | **Confirmed** — the FName `GN_Grandpa_PhysicsAsset` is absent from `GN_Grandpa_v43.uasset`, present in `GN_Grandpa.uasset` | Keep rejecting v43 |
| §5.3 `GN_Cloth` is `BLEND_Opaque` with no opacity inputs | **Confirmed** — FName table has `BLEND_Opaque`, no `Opacity`/`OpacityMask`/`TwoSided` token | §7.1 |
| §1.4 "hood apex has a visible open notch" | **Confirmed by eye** — two peaks, open V-gap down the centre line | R1 stands |

Everything else in the spec — one asset two patterns, PhysicsAsset-only collision, no
frustum gate, tatter is baked geometry plus masked rim, no `ClothingGeometry`, no
`CLO_LOD`, no `UClothCacheManager`, no `KineTarget`, 24 bones — survived checking
against disk and is carried forward here.

---

*End. Offline pass: no editor touched, no MCP:8000 contacted, no build run. Files
created: `setup_cloth.py`, `uproject_cloth_diff.md`, `CLOTH_SETUP.md`, all under
`E:\GNight\_staging\build\`.*
