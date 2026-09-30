# Cloth pin verification — 2026-09-30

**Lane:** cloth-pin verification. **Files owned:** `_staging/geo/decimate_cloth_sim.py`,
`Research/cloth_pin_verify_2026-09-30.md`. **Engine touched:** none — no editor, no
`UnrealEditor-Cmd`, no build, nothing written to `Content/`.

**Headline: the defect the previous lane identified is real, but the fix built on top of
it is impossible. UE 5.8 cannot import OBJ vertex colours at all, so no OBJ convention —
3 floats, 4 floats, or anything else — can carry a `MaxDistance` pin into the engine.
The pin has to ride FBX, or be painted in the editor.**

---

## 1. The confirmed defect — and the correction to its cause

The previous lane's claim, verbatim from `decimate_cloth_sim.py:308` (before this lane):

> *"Before 2026-09-30 this function emitted v/vt/f only, so the pin could not survive
> export at all — the mesh carried no pin data in any form."*
> and `:1328`: *"This OBJ carries the `MaxDistance` pin as a vertex-colour channel."*

**The first half is confirmed. The second half is false, and it was the wrong fix for a
real symptom.**

### 1.1 The writer really did emit no vertex colours

`obj_text()` at `decimate_cloth_sim.py:297-357` took a `colors=None` parameter and used
it in exactly one branch. With `colors=None` the loop at `:319-321` emitted:

```
v %.7f %.7f %.7f
```

— three floats, no colour tail. Confirmed by reading the file, not by inference. So the
"no pin data in any form" statement was accurate for that code path.

### 1.2 But no OBJ could ever have carried it

The importer is **not** at `Engine/Source/Runtime/Engine/Private/`, which is where this
lane's brief pointed. There is no OBJ parser there at all. Two independent searches
establish what is actually on disk:

| Search | Scope | Result |
|---|---|---|
| `usemtl` | all of `Engine/Source` | **2 files** — `EditorExporters.cpp` (the **exporter**) and MaterialX's vendored `TinyObjLoader` (third-party, unused by the asset pipeline) |
| `usemtl` \| `ObjTranslator` \| `InterchangeObj` | all of `Engine/Plugins` | `Interchange/Runtime/Source/Import/{Private,Public}/Mesh/InterchangeOBJTranslator.{cpp,h}` |
| `UObjFactory` \| `LObj::Import` \| `ObjFactory` | all of `Engine/Source` | **0 files** |

The real importer is:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Interchange\Runtime\Source\Import\Private\Mesh\InterchangeOBJTranslator.cpp
```

The Interchange translator is the **only** OBJ importer in this build. There is no legacy
fallback. What it does with a `v` line:

- **`InterchangeOBJTranslator.cpp:612-618`** — `GetVector3()` reads exactly **three**
  floats and stops: `GetFloat(Line, X)`, `GetFloat(Line, Y)`, `GetFloat(Line, Z)`.
- **`InterchangeOBJTranslator.cpp:638-653`** — `ParseVertexPosition()` calls `GetVector3`,
  appends the position, then:
  ```cpp
  if (!Line.IsEmpty())
  {
      INTERCHANGE_OBJ_TRANSLATOR_LOG_ONCE(Warning, TEXT("Interchange Obj translator: "
          "Unexpected extra arguments on v keyword"));
  }
  ```
  The unconsumed tail is **discarded**. There is nowhere to store it.
- **`InterchangeOBJTranslator.cpp:1278-1288`** — the keyword map is
  `{ o, v, vt, vn, f, g, mtllib, usemtl }`. Eight keywords, **no vertex-colour keyword**.
- **`InterchangeOBJTranslator.cpp:1336`** — `MeshNode->SetCustomHasVertexColor(false);`
  **hard-coded and unconditional** for every mesh group. Not derived from the file. The
  importer *asserts* the mesh has no vertex colour regardless of contents.

A grep for `VertexColou?r` across the whole `Interchange/Runtime/Source` tree returns
`InterchangeOBJTranslator.cpp` with **1 hit** — that `:1336` `false`. Compare
`Parsers/Fbx/Private/FbxMesh.cpp` (**20 hits**), `Gltf/InterchangeGltfTranslator.cpp`
(**3**), `InterchangeSkeletalMeshFactory.cpp` (**24**). OBJ is the only mesh importer in
the plugin with no colour path at all.

### 1.3 So the answer to "3 for RGB, or 4 including alpha" is **neither**

It expects **zero**, because it does not read vertex colours. An `r g b` tail is a no-op
that costs one `LOG_ONCE` warning. A pin painted only in an OBJ arrives in the editor as
a mesh with **no colour channel** — indistinguishable from a mesh that was never painted.
That is a silent failure with a plausible-looking cause, which is the worst kind and the
one this project has already paid for twice.

### 1.4 The FBX path is real, and it is 4 floats

- **`Parsers/Fbx/Private/FbxMesh.cpp:1789-1790`**
  ```cpp
  const bool bMeshHasVertexColor = Mesh->GetElementVertexColorCount() > 0;
  MeshNode->SetCustomHasVertexColor(bMeshHasVertexColor);
  ```
  Conditional, read from the actual layer — the honest version of what the OBJ
  translator hard-codes to `false` at `:1336`.
- **`FbxMesh.cpp:1062-1077`** — reads **four** floats per colour vertex:
  `VertexColor.mRed, mGreen, mBlue, mAlpha` → `uint8(255.f * FMath::Clamp(...))`.
  **The FBX colour layer is RGBA, four floats, alpha included.**
- **`Pipelines/Private/InterchangeGenericStaticMeshPipeline.cpp:440-454`** — the pipeline
  exposes `VertexColorImportOption` as `IVCIO_Replace` / `IVCIO_Ignore` / `IVCIO_Override`.

The project already has the working carrier:
`_staging/blender/out/GN_Cloak_Sim_PinFix.fbx` (2 784 268 B, 28.09), built by
`cloth_pin_carrier_build.py:149-159` with a `FLOAT_COLOR` channel named `MaxDistance`.
**That FBX is the pin carrier. The OBJ never was.**

---

## 2. What changed in `decimate_cloth_sim.py`

| # | Change | Location |
|---|---|---|
| 1 | Replaced the false "THIS IS THE PIN … importer takes it from the render mesh's colour channel" docstring with the measured truth | `obj_text()` docstring, ~`:404-415` |
| 2 | Added a 90-line engine-source block: importer location, the three float counts, the two searches that prove there is no second importer, the FBX contrast, and the MaxDistance threshold semantics | between `rim_mask()` and `obj_text()` |
| 3 | Added `pin_csv()` — writes `<obj>.pin.csv`, the exact pinned vertex set | after `rim_pin_colors()` |
| 4 | Added `KINEMATIC_DISTANCE_THRESHOLD = 0.1` with its citation, so the console and the report agree | with `pin_csv()` |
| 5 | Deleted the false claim at `:1328` and replaced the whole tail with an explicit **"the OBJ does not carry the pin — here is what does"** block naming all three real carriers in preference order | `_pin_export()` |
| 6 | Report JSON now records `pin_csv`, `kinematic_distance_threshold`, `obj_vertex_colours_imported_by_ue: false`, and `obj_vertex_colour_defect` (the citations, inline) | `_pin_export()` |
| 7 | Fixed the header block that called the OBJ "the artefact the Dataflow graph actually needs to import" | `main()`, STEP 5 comment |
| 8 | `rim_pin_colors()` docstring no longer asserts "~1.9%"; it points at the measured print | `rim_pin_colors()` |

**Not changed:** the decimator, the topology gate, the pin-census cross-check against
`cloth_pin_carrier.json`, and the `GATE_FAIL` paths all behave identically. No file outside
the two owned ones was written.

---

## 3. MEASURED results

Run: `python _staging\geo\decimate_cloth_sim.py --out E:\GNight\Saved\cloth_pin_verify\GN_Cloak_Sim_Render.obj --report E:\GNight\Saved\cloth_pin_verify\pin_report.json`
→ `EXITCODE=0`, log at `Saved\cloth_pin_verify\run.log`.

### 3.1 Source, as re-read by the script (not inherited)

`V=10330  F=19880 (all tris)  vt=11018`, `E=30232`, `boundary_edges=824`, `loops=10`,
`components=1`, `nonmanifold=0`, `chi=-22`, `genus_from_loops=7.0`, `area=2.716780 m²`,
`bounds min [-0.343508, -0.219269, 0.127282]` / `max [0.368992, 0.252996, 1.440151]`.

Pin provenance, re-derived and cross-checked: `1.0=1248  falloff=1509  free=7573
PINNED=2757` → matches `cloth_pin_carrier.json` `pinned=2757`.

### 3.2 The measured pinned fraction — the number the brief asked for

| | verts | fraction | how obtained |
|---|---|---|---|
| Authored sheet (before) | 2757 | **26.689255 %** | 2757/10330, re-derived from the mesh this run |
| After the rim re-target | **192** | **1.858664 %** | counted in the emitted OBJ, independently (§3.4) |

**The brief's 1.86 % is now a measurement, not an estimate.** 192/10330 = 1.858664 %;
the script printed `1.8587%`. Reduction: **14.36×**, freeing 2565 vertices.

The 192 count is not a claim — `rim_mask()` selected the band
`z ∈ [1.422327, 1.422673]` and `RIM_EXPECTED = 192` matched, so the script printed **no**
"source mesh has changed" warning.

### 3.3 OBJ section line counts, as emitted

`Saved\cloth_pin_verify\GN_Cloak_Sim_Render.obj`, 2 758 509 B, 89 853 non-comment lines:

| section | lines | note |
|---|---|---|
| `v` | **10330** | every one has **6 floats** (`x y z r g b`); 0 with 3, 0 with any other arity |
| `vt` | **59640** | = 19880 faces × 3 corners, per-face planar UV, `f a/b` indexed |
| `vn` | **0** | |
| `f` | **19880** | |
| `o` | 1 | `GN_Cloak_Sim_Render` |
| `usemtl` | 1 | |
| `s` | 1 | `s 1` |

Sample: `v 0.2425620 -0.0080590 1.4225960 1.000000 1.000000 1.000000`

**This `v` line is still discarded by the engine** (§1.2). It is written because the
extension is standard and it makes the mask inspectable and diffable — not because UE
reads it.

### 3.4 Independent verification of pin confinement

Re-read the emitted OBJ with a separate script (not the script's own prints):

```
verts with r=g=b=1        : 192
verts with ANY non-zero   : 192
all 3 channels equal      : True
pinned z: min 1.422327  max 1.422673  span 0.000346 m
verts inside the band             : 192
pinned AND inside band            : 192
pinned BUT outside band           : 0      <-- confinement
in band BUT not painted           : 0      <-- completeness
unpinned z range: 0.127282 .. 1.440151
```

The pin is **exactly** the 0.35 mm rim band and nothing else. The 1 248-vertex cap dome
above it is *not* painted — unpinned z runs all the way to 1.440151, the dome top. That
inverts the old `weight = 1.0 for z >= 1.410151` rule (`decimate_cloth_sim.py:109-113`),
which is what put 26.7 % of the sheet under the pin.

### 3.5 The pin sidecar

`GN_Cloak_Sim_Render.pin.csv`, 1984 B, 199 lines: 7 header lines, then `vertex_index,weight`
+ **192 data rows**, indices `5582..9887`, 192 unique, all weights `1.0`. Header records
`total_vertices,10330`, `pinned_vertices,192`, `pinned_fraction,0.018587`.

### 3.6 Report JSON

`rim_pinned_verts 192`, `pinned_fraction 0.018586640851887704`,
`rim_band_z [1.422327, 1.422673]`, `pin_channel "MaxDistance"`,
`kinematic_distance_threshold 0.1`, `obj_vertex_colours_imported_by_ue False`,
`status OK`, topology gate **PASS** (`boundary 816 (7.9%)`, `interior 9514`,
`longest_edge 0.0460 m`, `chi -22`).

---

## 4. A second, quieter trap: `MaxDistance` is a distance, not a weight

"Paint `MaxDistance = 1`" reads like a weight and is not one. The pin is a threshold test
on a **distance in cm**:

- **`ChaosClothAsset/.../ClothGeometryTools.h:177-179`** —
  `GenerateKinematicVertices3D(..., const FVector2f& MaxDistanceValues, ..., float KinematicDistanceThreshold = 0.1f);`
- **`ChaosClothAsset/.../ClothGeometryTools.cpp:1820-1829`** —
  ```cpp
  const FVector2f MaxDistanceOffsetRange(MaxDistanceValue[0], MaxDistanceValue[1] - MaxDistanceValue[0]);
  if (MaxDistanceOffsetRange[0] + MaxDistanceMap[Index] * MaxDistanceOffsetRange[1] < KinematicDistanceThreshold)
      -> NOT kinematic (free)
  else if (MaxDistanceValue[0] < KinematicDistanceThreshold)
      -> kinematic, i.e. fully pinned to the animated pose
  ```
- **`ChaosClothAsset/.../ClothEngineTools.cpp:198-211`** — `MaxDistanceOffset = property
  Low`, `MaxDistanceScale = High - Low`.
- **Channel name:** `ChaosCloth/Source/ChaosCloth/Private/ChaosCloth/ChaosWeightMapTarget.h:13`
  — `MaxDistance` (verified; the citation already in this script at `:282` is correct).

So painted `1.0` means "allowed travel = the property's **High** value", and that vertex
pins iff `High >= 0.1`. Painted `0.0` means travel = **Low**, free iff `Low < 0.1`.

**The 0/1 mask is correct — but only because `1.0 > 0.1` and `0.0 < 0.1`, not because
"1 means pinned".** If the MaxDistance property's `Low` is ever authored `>= 0.1`, the
**entire sheet** silently becomes kinematic and the sim dies exactly the way 26.7 %
pinning killed it. The measured 1.858664 % is necessary but **not sufficient**; the
`Low`/`High` pair must be read in the editor. *(The stock `Low`/`High` defaults are
`UNVERIFIED` in this environment — the property is created by the softs collection
property facade, not by the ChaosCloth or ChaosClothAsset plugin, and I did not locate
its default. Read it in the editor; do not inherit a number.)*

**Third trap, same family:** **`ChaosClothAsset/.../ClothComponent.h:443`** —
*"This scale is applied to all cloth geometry … in order to simulate in a different scale
space than world. This scale is not applied to distance-based simulation parameters such
as MaxDistance."* The sim mesh is authored in **metres** while UE units are cm, so a
`Scale` on the cloth component is the natural fix for the unit mismatch — and it will
**not** rescale the 0.1 threshold. Set it, then read MaxDistance against real centimetres.

---

## 5. The in-engine recipe

### 5.1 Pin the import

1. **Import `_staging/blender/out/GN_Cloak_Sim_PinFix.fbx`**, not the OBJ. It carries a
   `FLOAT_COLOR` layer named `MaxDistance`; `FbxMesh.cpp:1789-1790` will set
   `bHasVertexColor` from it and `:1062-1077` will read its RGBA. Keep
   `VertexColorImportOption` at `IVCIO_Replace`
   (`InterchangeGenericStaticMeshPipeline.cpp:440-454`) — `IVCIO_Ignore` silently
   discards the pin and produces the unpinned-mesh failure this lane exists to close.
2. **Or** paint the rim in the editor from `Saved\cloth_pin_verify\GN_Cloak_Sim_Render.pin.csv`:
   192 vertices, indices 5582–9887, band `z ∈ [1.422327, 1.422673]` m.
3. **Verify before anything else:** the MaxDistance property's **High ≥ 0.1 cm** and
   **Low < 0.1 cm** (§4). With the rim at weight 1 and everything else at 0 you should see
   **192** kinematic vertices and 10 138 free ones. If the cloth hangs like a board, `Low`
   is too high.

### 5.2 Author the cloth asset

| Property | Value | Where |
|---|---|---|
| MaxDistance weight map, target | `MaxDistance` | `ChaosWeightMapTarget.h:13` |
| MaxDistance `Low` / `High` | `Low < 0.1`, `High >= 0.1` (cm) | `ClothEngineTools.cpp:198-211`, test at `ClothGeometryTools.cpp:1820-1829`, threshold `0.1f` at `ClothGeometryTools.h:179` |
| Pin stiffness | **not a property** — pinning is binary kinematic, decided by the threshold. There is no "pin stiffness" knob in 5.8; the knob is the `Low`/`High` pair. | `ClothGeometryTools.cpp:1820-1829` |
| Component `Scale` | set for the metre→cm mismatch, knowing it does **not** rescale MaxDistance | `ClothComponent.h:443` |

### 5.3 Reduce in-engine, never offline

Add the **Remesh** node to the cloth asset's Dataflow graph:

| Property | Value | Where |
|---|---|---|
| `bRemeshRender` | `true` | `RemeshNode.h:182` (second class) / `:85` (first) |
| **`bRemeshRenderSeams`** | **`true`** — this is what protects the 192-vertex rim | **`RemeshNode.h:197-198`** (second class; the first class declares it at `:132`) |
| `TargetPercentRender` | start at 100, reduce | `RemeshNode.h:184-185` |

⚠ The brief cited `RemeshNode.h:197-198` and that is correct, but **`RemeshNode.h`
declares two classes with two `bRemeshRenderSeams`** (`:132` and `:198`). Name the
property, not the line, and confirm which class the Dataflow node actually instantiates.

**Do not decimate offline.** Measured 2026-09-29 and recorded in the script at
`main()` STEP 5: 299 verts, **87.0 %** on the boundary, **39 interior verts**, longest
edge 1.354 m, +15 % area, chi −20 vs −22. A mesh with 39 interior vertices has no
interior to simulate.

### 5.4 Aerodynamics for the sail

`ChaosCloth/Source/ChaosCloth/Public/ChaosCloth/ChaosClothConfig.h`, all under
**Environmental Properties**:

| Property | Default | Where |
|---|---|---|
| `bUsePointBasedWindModel` | `false` — **leave it false**; the legacy point-based model "disables the aerodynamically accurate wind model, and prevents the cloth to interact with the surrounding environment … even when there is no wind" | `:305-306` (rationale `:300-304`) |
| `Drag` | `{ Low 0.035, High 1 }` | `:317-318` |
| `bEnableOuterDrag` / `OuterDrag` | `false` / `{ 0.035, 1 }` | `:320-321` / `:331-332` |
| `Lift` | `{ Low 0.035, High 1 }` | `:343-344` |
| `bEnableOuterLift` / `OuterLift` | `false` / `{ 0.035, 1 }` | `:346-347` / `:357-358` |

Runtime equivalent, if driving from code:
**`ChaosCloth/Source/ChaosCloth/Public/ChaosCloth/ChaosClothingSimulationInteractor.h:66`** —
`SetAerodynamics(float DragCoefficient = 0.07f, float LiftCoefficient = 0.035f, FVector WindVelocity = FVector(0,0,0))`.
⛔ Note the discrepancy: the config default is **0.035** and the function default is
**0.07** for drag. Author explicitly; do not rely on either default.

A `Drag` / `Lift` **weight map** overrides `High` with the per-particle value
(`ChaosClothConfig.h:312-315`, `:338-341`). For a cloak that is a second vertex-colour
channel on the same FBX — and only reachable if §5.1 step 1 actually kept colours.

### 5.5 Drive `bSuspendSimulation` from `GNThreat`

The lever is real and it is on the **component**, in the **`ChaosClothAsset`** plugin —
not in `ChaosCloth` (a search for `bSuspendSimulation` across all of `ChaosCloth`
returns **0** hits):

| Property / function | Where |
|---|---|
| `bSuspendSimulation : 1` — *"Whether to suspend the simulation and use the last simulated pose."* `UPROPERTY(Interp, Category = ClothComponent)` | **`ChaosClothAsset/Source/ChaosClothAssetEngine/Public/ChaosClothAsset/ClothComponent.h:461-463`** |
| `SuspendSimulation()` — `UFUNCTION(CallInEditor, BlueprintCallable)` | `ClothComponent.h:147-149` |
| `ResumeSimulation()` | `ClothComponent.h:151-153` |
| The actual gate: `return bSuspendSimulation \|\| !IsSimulationEnabled();` | `ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothComponent.cpp:112` |
| `bEnableSimulation` — *"Whether to enable the simulation or use the skinned pose instead."* | `ClothComponent.h:457-459` |

⛔ Confirms the brief: `bEnableSimulation = false` falls back to the **skinned pose**, not
to a held sim pose. `bSuspendSimulation` holds the **last simulated** pose. Different
things, and only the second is "sim only when it matters".

**Where to hook it in `GNThreat`** (read-only this lane; I did not edit it):

- **`Source/GrandpaNight/GNThreat.cpp:998`** — `void AGNThreat::SetState(EGNThreatState NewState)`,
  documented at `:1011` as *"the single funnel for every transition, so one line here is
  the complete record of which states were ever entered"*. **Put the suspend/resume here
  and nowhere else.** One call site, no drift.
- **`GNThreat.cpp:877`** — `SetState(EGNThreatState::Wander);` is the initial state, so a
  single line after it covers the "spawned, not yet hunting" case.
- State weights for the rule, from the same file: `Wander`/`Stalk`/`Charge`/`Retreat`
  (`:1042`, `:1046`, `:1050`, `:1054`). Suggested: suspend on `Wander`, resume on
  `Stalk`/`Charge`/`Attack`/`Retreat` — the cloak should not be paying solver time while
  he wanders 40 m away.
- **`GNThreat.cpp:732-740`** already carries an open `UNVERIFIED (cloth, todo #9)` note
  asking whether Chaos Cloth consults this component's `PhysicsBody → IGNORE` response
  table. **That question is still open and this lane did not settle it.** It needs an
  actual cloth asset in PIE: if the cloak rests on the trunk capsule and drapes over an
  upper arm, the table is not in cloth's way; if it collapses inward, cloth *does*
  consult it. Do not cite that comment as evidence either way.

---

## 6. What is still not verified

| Item | Status |
|---|---|
| MaxDistance property `Low`/`High` stock defaults | **UNVERIFIED** — the property is created by the softs collection property facade, outside the ChaosCloth and ChaosClothAsset plugins. Read in the editor. |
| Whether the FBX pin actually pins 192 verts in PIE | **UNVERIFIED** — no editor this lane. Needs a cloth asset built from `GN_Cloak_Sim_PinFix.fbx` and a kinematic-vertex count. |
| Whether cloth consults the `PhysicsBody → IGNORE` table | **UNVERIFIED** — pre-existing, `GNThreat.cpp:732-740`. |
| Which `RemeshNode.h` class the Dataflow node instantiates | **UNVERIFIED** — two classes, two `bRemeshRenderSeams` (`:132`, `:198`). |
| Aerial drag/lift split per trim-sheet | Not authored. Defaults above only. |

## 7. Artefacts (all under `Saved\`, gitignored, none in `Content\`)

```
Saved\cloth_pin_verify\GN_Cloak_Sim_Render.obj        2 758 509 B   v=10330 vt=59640 f=19880
Saved\cloth_pin_verify\GN_Cloak_Sim_Render.pin.csv          1 984 B   192 rows, idx 5582..9887
Saved\cloth_pin_verify\pin_report.json                       3 786 B   status OK, gate PASS
Saved\cloth_pin_verify\run.log                                         full stdout, EXITCODE=0
```
