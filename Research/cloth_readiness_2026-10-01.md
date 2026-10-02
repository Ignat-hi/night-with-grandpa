# Cloth readiness — Objective #9 (Chaos Cloth hood/cloak)

**Date:** 2026-10-01 · **Lane:** READ-ONLY readiness audit · **Editor:** not launched · **UBT:** not run · **Files modified:** none

---

## 0. Scope, method, and the instruments used

The question asked was *"what is the exact readiness picture so the next step is mechanical rather
than exploratory."* This document answers it by reading every prepared artefact and **verifying each
of its engine assumptions against the headers on this box**, because a prepared script that has never
run is a proposal.

**Every line-number citation below was re-read in this session** from
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\...`. Nothing is inherited from the staged files' own comments.

### 0.1 ⛔ The engine paths in the task brief are wrong — corrected here

The brief states the headers live at
`Engine\Plugins\Runtime\ChaosCloth` and `Engine\Plugins\Experimental\ChaosClothAsset`.
**Both return `False`:**

| Path given in the brief | `Test-Path` | Actual path |
|---|---|---|
| `Engine\Plugins\Runtime\ChaosCloth` | **`False`** | `Engine\Plugins\ChaosCloth\` |
| `Engine\Plugins\Experimental\ChaosClothAsset` | **`False`** | `Engine\Plugins\ChaosClothAsset\` |

Neither is under `Runtime` or `Experimental` — both sit directly under `Engine\Plugins`. The plugins
themselves **do** exist, so the brief's conclusion survives, but the paths must be corrected before
anyone greps for them. Note this also means the *staged* files are right about where they read from
(`GNClothCollectionAuthor.cpp:5-7` correctly says `Engine\Plugins\ChaosClothAsset\Source`).

### 0.2 Instrument honesty — every zero in this document has a positive control

| Claim | Positive control that proves the instrument works |
|---|---|
| `Chaos/ManagedArrayCollection.h` does not exist | 276 of 276 engine includes of that file use `GeometryCollection/…` — the search finds real hits, it just finds none under `Chaos/` |
| `SimBone*` absent from the staged code | the same grep finds 2 real hits (both comments) and 0 symbols; and it finds the attribute names correctly in the engine header |
| no cloth asset under `Content\` | `GN_Cloth.uasset` **is** found and byte-scanned: **31** occurrences of `Material`, **0** of `ClothAsset` |
| sidecar path in Test 6 is wrong | both candidate paths were `Test-Path`'d: `E:\GNight\geo\…` → `False`, `E:\GNight\_staging\geo\…` → `True` |
| JSON substring assertions | 3 of 4 needles found (`fully_pinned`, `AUTHORED IN-PROJECT`, `"nonmanifold_edges": 0`), 1 correctly absent (`is_chaos_cloth_asset`) |

---

## 1. What each staged artefact does, writes, and whether it touches `BP_Threat.uasset`

Five files, all staged, none compiled, none tracked by any build.

| File | Bytes | What it actually is |
|---|---|---|
| `_staging\build\GNClothCollectionAuthor.h` | 10 692 | `UBlueprintFunctionLibrary` (`UGNClothAuthorLibrary`) + `FGNClothSimSheet` + 2 `USTRUCT` receipts. Long evidence header. |
| `_staging\build\GNClothCollectionAuthor.cpp` | 24 259 | 2 of 3 `UFUNCTION`s: `CensusClothAsset` (complete) and `AuthorClothAsset` (complete up to the sim sheet). |
| `_staging\build\GNClothAssetTests.cpp` | 24 996 | 6 automation tests. **All edition-data tests over on-disk assets.** |
| `_staging\build\run_cloth_collection_author.py` | 7 579 | Thin editor-Python driver, `MODE = "DRY"` hard-coded. |
| `_staging\build\GNClothGateTick.cpp` | 10 158 | Not a file — a **comment block of copy-paste instructions** for `GNThreat.h/.cpp`. No compilable body. |

### 1.1 `BP_Threat.uasset` is safe — verified, not assumed

```
path   = E:\GNight\Content\GN_Character\BP_Threat.uasset
bytes  = 77735
sha256 = 109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D
MATCH against the protected value = True
```

A grep for `BP_Threat` across all five staged files returns **2 hits, both comments**, both of which
are *disclaimers* ("it does not touch BP_Threat.uasset"). **No staged artefact reads or writes it.**

`GNClothGateTick.cpp:189-194` additionally offers a Blueprint equivalent route and correctly notes it
would require a SHA-verified before/after, and names the C++ path as the recommended one. That
judgement is sound — **take the C++ route.**

### 1.2 What each artefact would write

| Artefact | Writes | Never writes |
|---|---|---|
| `GNClothCollectionAuthor.cpp` | `UPackage::SavePackage` → **one** new file: `/Game/GN_Character/CA_GN_Cloak` | `BP_Threat.uasset`, any `.umap`, `Config\`, `GN_Grandpa.uasset`, `GN_Cloth.uasset` |
| `GNClothAssetTests.cpp` | nothing (reads only) | anything |
| `run_cloth_collection_author.py` | `_staging/build/cloth_collection_receipt.json` (in `REAL` mode only) | as above |
| `GNClothGateTick.cpp` | nothing on its own — it is instructions for `GNThreat.h` / `GNThreat.cpp` | — |

**The write surface is genuinely one new asset.** That is the strongest thing about this groundwork.

---

## 2. Exact minimum change list

### 2.1 ✅ Already done — one presumed blocker does not exist

`NightWithGrandpa.uproject` **already enables the plugin**:

```json
{ "Name": "ChaosClothAsset",              "Enabled": true },
{ "Name": "ChaosClothAssetDataflowNodes", "Enabled": true },
{ "Name": "ChaosClothAssetEditorCore",    "Enabled": true }
```

This matters because `ChaosClothAsset.uplugin` ships `"EnabledByDefault": false` — had the project not
enabled it, that would have been step one. It is step zero. **`GrandpaNight.Build.cs` carries no cloth
module today**, which is correct as-is.

### 2.2 The minimum set, in order

**Step 1 — `Source\GrandpaNight\GrandpaNight.Build.cs`, `PrivateDependencyModuleNames`:**

```csharp
"ChaosClothAsset",        // CollectionClothFacade / Fabric / SimPattern facades (Public/ChaosClothAsset/*)
"ChaosClothAssetEngine",  // ClothAsset.h, ClothComponent.h
"Chaos",                  // FManagedArrayCollection
```

**Corrections to the staged hunk** (it proposes `ChaosClothAsset`, `ChaosClothAssetEngine`, `UnrealEd`):

- ⛔ **`UnrealEd` is not needed.** Grep for `AssetTools|FAssetToolsModule` in the staged `.cpp` and
  tests: **zero hits**. `UPackage::SavePackage` is `CoreUObject`, not `UnrealEd`. Dropping `UnrealEd`
  also keeps the module out of editor-only linking.
- ⚠️ The header's comment *"Chaos arrives transitively as a PUBLIC dep of ChaosClothAsset"* is **wrong.**
  `ChaosClothAsset.Build.cs` lists only `Core, CoreUObject, GeometryCore, MeshConversion,
  ClothingSystemRuntimeCommon, RenderCore` **as private deps**; private deps do not propagate. `Chaos`
  reaches you only transitively as a *private* dep of `ChaosClothAssetEngine`. Name it explicitly —
  which the staged comment already hedges correctly.

**Step 2 — move two files into `Source\GrandpaNight\`:**
`GNClothCollectionAuthor.h` + `.cpp`. (`GNClothGateTick.cpp` is **not** a file to move — see 2.4.)

**Step 3 — `Source\GrandpaNight\Tests\GNClothAssetTests.cpp`.**

**Step 4 — fix the five defects in §5 before the first compile.** Three of them are hard blockers.

**Step 5 — rebuild.** Per `AGENTS.md` §2.3: kill → build → relaunch, via
`_staging\rebuild_and_launch.ps1`. Do not hand-roll UBT.

**Step 6 — restart the editor.** New module = new load order; `run_cloth_collection_author.py:30`
says so and it is correct.

### 2.3 Assets that must exist first

| Asset | On disk? | Note |
|---|---|---|
| `GN_Grandpa.uasset` (skeletal mesh) | ✅ 77 400 936 B | target |
| `GN_Grandpa_Skeleton.uasset` | ✅ 6 794 B | |
| `GN_Grandpa_PhysicsAsset.uasset` | ✅ **5 248 B** | ⚠ **see below** |
| `/Game/GN_Character/CA_GN_Cloak` | ❌ **absent** | to be created |
| Physics bodies ≥ 5 | ❌ **not satisfied** | ⚠ **this is the next hard gate** |

⛔ **`GN_Grandpa_PhysicsAsset.uasset` is 5 248 B and `AGENTS.md` records "2 bodies on 24 bones."**
`run_cloth_collection_author.py:53` sets `PHYSICS_MIN_BODIES = 5` and stage `[1]` hard-fails below it.
**So even a perfect build of the staged code stops at the driver, not at the asset.** The cloak has
nothing to drape over: with pelvis + spine only it falls through him. Adding head, upperarm L/R and
torso bodies is a **separate prerequisite**, and it means editing `GN_Grandpa_PhysicsAsset.uasset`
(not `BP_Threat.uasset`, so the protection holds — but it is its own work item).

### 2.4 What `GNClothGateTick.cpp` actually requires

It is a **comment block, not compilable source** — the real function is written as prose instructions
for four edit sites in `GNThreat.h` (private members) and `GNThreat.cpp` (`BeginPlay`, `Tick`, `EndPlay`).
It requires **no new file**, only a `ChaosClothAssetEngine` dependency.

Its ordering argument is **correct and verified against source**:

```
GNThreat.cpp:1336   void AGNThreat::Tick(float DeltaSeconds)
GNThreat.cpp:1338     Super::Tick(DeltaSeconds);
GNThreat.cpp:1340     if (!bEnabled)
GNThreat.cpp:1341     {
GNThreat.cpp:1342       return;
GNThreat.cpp:1343     }
GNThreat.cpp:580    PrimaryActorTick.bCanEverTick = true;
```

The gate must go between `:1337` and `:1338` — before the `bEnabled` early-out. Placed after it, a
disabled threat stops gating and the cloak simulates off-screen through most of the night. Correct.

---

## 3. Is the FBX a garment, and is it suitable?

### 3.1 ✅ It is a **garment** — a tattered full-body cloak. ❌ It is **not a hood.**

From `GN_CloakCloth_sim.pin.json` (606 737 B) and the generator's profile table
(`gen_cloak_cloth_sim_2026.py:81-94`):

```
rings = 72        seg = 64        verts_authored = 4608    verts_used = 4586    tris = 9000
fully_pinned = 128        boundary_edges = 172        nonmanifold_edges = 0
tatter: hem_swing_m = 0.085   scallops = 7   notch_segments = 6   notch_depth_rings = 3
pin band: z_weight0_below = 1.2951513 m ... z_weight1_above = 1.4101513 m   hem_max_distance_cm = 60
```

Geometry is a **surface of revolution with a closed 360° circumference**:

| | z (m) | radius (m) | comment in source |
|---|---|---|---|
| hem | 0.127 | 0.468 | `# hem` |
| waist | — | pinches | "the waist pinches" |
| collar | **1.440** | **0.0885** | `# neck opening` |

Predicted UE bounds (`bounds_cm_predicted`): **x ±46.8, y ±38.9, z 3.22 → 144.02 cm.**

**Verdict: a cloak.** Closed cylindrical shell, tattered hem (7 scallops, 6 segments notched up 3
rings deep into a real free boundary), pinned across an 11.5 cm collar band, long-range tether ramping
to 60 cm at the hem, non-manifold count 0. That is a garment, not a generic plane or a debug cloth.

⛔ **There is no hood.** The top of the mesh is a *neck opening* at 8.85 cm radius — a collar aperture.
Nothing covers the head. **Objective #9's "hood/cloak" is delivered as the cloak half only**, and the
hood is unstarted geometry.

### 3.2 Suitability against the staged code's own gates

| Gate | Required | Actual | Verdict |
|---|---|---|---|
| `SimVertMin/Max` (`.cpp:31-32`) | 4 000 – 6 000 | **4 586** | ✅ inside |
| pin mask round-trips (`.cpp:415`) | > 0 fully pinned | **128** | ✅ |
| tethers ≥ 8 (`.cpp:473`) | ≥ 8 | 128 available | ✅ |
| non-manifold | 0 | **0** | ✅ |
| `MaxDistance` map length | = `NumSimVertices3D` | 4 586 available | ✅ (if the reader is correct) |

**So the geometry clears every authored budget.** The suitability problem is not the mesh — it is the
reader that does not exist (§5.1) and the skinning that is missing (§5.2).

### 3.3 ⚠ Two contract mismatches between the JSON and the staged reader

- **Units.** The sidecar stores positions as **`p_m` — metres** (`[0.468, 0.0, 0.127]`). The staged
  struct declares `Vertices` as *"Rest-shape positions, UE units (cm)"*. A `×100` belongs in the
  reader, and the generator's own `verify` stage asserts `bounds_cm_predicted`, so the constant exists —
  it just is not in the C++.
- **Colours.** The sidecar stores `{v, p_m, r, g, b}` — **scalars per vertex**, 4 586 entries.
  `GNClothCollectionAuthor.cpp:399-401` reads `Colours[Src*4 + 0..2]`, i.e. **interleaved RGBA floats**
  from the FBX's `LayerElementColor`. Both sources are legitimate; the reader must pick one and the
  two paths must be reconciled. The `ColourVertexIndex` indirection exists precisely because
  *"the two orders are NOT the same"*, which cannot be verified until the FBX is actually imported.

---

## 4. The acceptance test

### 4.1 ⛔ The prepared tests do **not** satisfy this requirement

All six in `GNClothAssetTests.cpp` are **edition-data assertions over on-disk assets**:

1. asset is a `UChaosClothAsset`, not a material
2. `GetNumClothSimulationModels() != 0`, collections valid, vertex budget, tethers ≥ 8
3. pin mask / `MaxDistance` map **sizes**
4. `SuspendSimulation()`/`ResumeSimulation()` round-trip on a transient component
5. the census fails loudly on a material
6. provenance substrings in the sidecar

Not one of them observes a **particle moving**. By this project's own rule — *"an asset existing is not
evidence it works"* — **these six would all go green on a cloth asset that never simulates**, which is
precisely the empty-shell failure the file itself is written against (`ClothAsset.h:169-172`:
`return ClothSimulationModel.IsValid() ? 1 : 0;`). They close the *empty shell* hole. They do not
close the *frozen cloth* hole.

### 4.2 The acceptance test that would actually prove simulation

Three gates. **A and B are both required; C is what makes them worth having.**

#### Gate A — log / sim-state probe (cheap, per-frame)

Observable handles, all verified in this session:

```
ClothComponent.h:263        GetClothSimulationProxy() -> const FClothSimulationProxy*
ClothSimulationProxy.h:103  GetCurrentSimulationData_AnyThread() -> const TMap<int32, FClothSimulData>&
ChaosClothingSimulation.h   AppendSimulationData(TMap<int32, FClothSimulData>&, const USkeletalMeshComponent*, const USkinnedMeshComponent*) const
```

Emit one line per frame from the existing `AGNThreat::Tick` (the same clock the gate uses):

```
cloth sim proxy=1 data_entries=<n> settled=<bool>
```

**Pass:** the map is non-empty and its contents **change across frames** while the character moves.
**Fail (and this is the defect it catches):** `proxy=0`, or the map is empty, or **byte-identical
values on consecutive frames** — which is what a proxy-less or never-`FillSimulationContext` component
looks like. `LogChaosCloth` is a real non-static `DEFINE_LOG_CATEGORY` (`ChaosClothAsset` sibling
categories confirmed), so it is available as a fallback verbosity surface.

#### Gate B — render delta with convergence (the decisive one, and it uses the project's own render gate)

This is the strongest available signal because **convergence proves the pin and the tether at the same
time.**

Setup: PIE on `L_ParkNight`, camera fixed, character **standing still, animation paused** (so the only
thing that can move is cloth).

| Capture | When | Expected |
|---|---|---|
| `t0` | immediately after the mesh settles | baseline |
| `t1` | **+0.5 s** | hem-region pixel delta **> threshold** — the cloak is still falling |
| `t2` | **+6.0 s** | hem-region pixel delta **≈ 0** — it has come to rest |

Read both with the `read` tool and judge with eyes (`AGENTS.md` §4.1 — the render gate; `FWidgetRenderer`
is known to return byte-identical captures either way, so do **not** try to do this with a render-target
readback). Threshold: count differing pixels in the lower third of the frame.

**Why both a non-zero and a zero are required:**
- delta 0 at `t1` → cloth is static or dead. Fails.
- delta large at `t2` → cloth never settles: the pin mask or `MaxDistance` is not doing its job.
  **This is the failure the whole staged file is aimed at, and only Gate B catches it.**
- Both correct → the cloak simulates *and* the tethers hold.

#### Gate C — the mandatory negative control (this is the project's rule, applied)

Re-run Gate B against an **ablated** asset, and require it to **FAIL**:

| Ablation | Gate B must fail because |
|---|---|
| `MaxDistance` map cleared to length 0, or entries zeroed | long-range tether gone → never settles → delta stays large at `t2` |
| pin mask all-zero | no collar attachment → collapses / diverges |
| `GetNumClothSimulationModels()` forced to 0 (empty shell) | nothing simulates → delta 0 at `t1` |

**Without Gate C, Gates A and B cannot distinguish "simulating" from "statically posed correctly."**
That distinction is the entire point of this exercise, and the six staged tests omit it.

**Suggested bar:** accept objective #9 only when **A passes in PIE, B passes on a committed PNG, and C
fails on the ablated build.** The two B captures go in `Research\evidence\` and are committed — a render
nobody committed is a render that did not happen.

---

## 5. UE 5.8 staleness and defect register

### 5.1 ⛔ HARD BLOCKERS — the code as staged will not build

| # | Defect | Evidence |
|---|---|---|
| **D1** | `#include "Chaos/ManagedArrayCollection.h"` — **this path does not exist.** The only such file in the entire engine is `…\Chaos\Public\GeometryCollection\ManagedArrayCollection.h`. `Public\Chaos\` exists as a directory but does not contain it. **276 of 276** engine includes use the `GeometryCollection/` form; **zero** use `Chaos/`. | `GNClothCollectionAuthor.cpp:11`, `GNClothAssetTests.cpp:42` → change both to `"GeometryCollection/ManagedArrayCollection.h"` |
| **D2** | **`GClothSimSheetCache` is declared `extern` and never defined.** Read at `.cpp:342,351,352,356,363-365,398-401,472`; `extern` at `.h:115`; **no definition anywhere in the module** (grep for a defining initialiser returns nothing). | unresolved external symbol at **link** |
| **D3** | **`ImportClothSimSheet` is declared (`h:212`) with no body.** It is a `UFUNCTION`, so UHT generates a thunk that calls it. | unresolved external at **link**; and `AuthorClothAsset` hard-fails at the `pattern` stage anyway (`.cpp:342-350`) |

### 5.2 ⚠ STRUCTURAL GAP — the cloth will not follow the skeleton

**No skinning is written anywhere in the staged code.** A grep for `SimBone|SimVertexBone|BoneWeight|Skin|BoneIndex`
across all four C++/Python files returns **2 hits, both comments**.

This directly contradicts the generator's own design, `gen_cloak_cloth_sim_2026.py:21-30`:

> *"In 5.8 the skinned binding does not come from the FBX. The cloth collection carries its own skin
> as two attributes — `ClothCollectionAttribute.h:74 SimBoneIndices`, `:75 SimBoneWeights`"*

Both attribute names **verify exactly** at `ClothCollectionAttribute.h:74` and `:75`. The generator
deliberately emits *no* FBX skin clusters on the grounds that the collection supplies the skin —
and the collection builder never supplies it. **The cloak would hang at the origin, unattached to the
skeleton.** This is the largest single piece of missing work, and it is invisible to all six staged
tests.

### 5.3 ⚠ WARNINGS — build-risk, not necessarily failure

| # | Defect | Evidence |
|---|---|---|
| **D4** | `GetClothCollections()` **non-const** overload is `UE_DEPRECATED(5.7, "Use SetClothCollections() or GetClothCollectionsInternal() instead.")`. Called on a non-const `Asset` in three places: `.cpp:514` (as the `Build` argument), `.cpp:159` (census), `GNClothAssetTests.cpp:172,265`. Under warnings-as-errors this fails the build. | `ClothAsset.h:83-84` deprecated; `:221 GetClothCollectionsInternal()` is the replacement, its own TODO saying it can be renamed only "once the current public method is removed in **5.9**" |
| **D5** | Test 6's sidecar path is **wrong**. `ProjectContentDir()/../geo/` resolves to `E:\GNight\geo\` — **`Test-Path` = `False`**. The file is at `E:\GNight\_staging\geo\`. | `GNClothAssetTests.cpp:525-526`; verified both paths |
| **D6** | Test 6's bounds loop **cannot fail**. It builds `Needle`, calls `AddInfo`, and **never asserts**. This is precisely the "a test that pins a constant is a test that will point at nothing" defect already recorded for `Menu.Widget.RendersPixels`. | `GNClothAssetTests.cpp:538-547` |
| **D7** | Duplicate flag `EAutomationTestFlags::EditorContext \| EAutomationTestFlags::EditorContext`. Legal C++ (idempotent), so not a blocker — but it is a typo that signals the flags were not checked. | `GNClothAssetTests.cpp:361-362` |
| **D8** | `IConsoleManager::Get()` used at `GNClothAssetTests.cpp:407` with no `#include "HAL/IConsoleManager.h"`. | likely resolved transitively; not verified |

### 5.4 ⛔ A CITATION CORRECTION — the staged file's "most important gate" is misread

`GNClothCollectionAuthor.h:162-165` and `.cpp:56-66` both assert that `ChaosClothConstraints.cpp:998-1002`
is *"the single most important gate in this file: it is the engine's own no-op"* — a silent early return
when the `MaxDistance` map is missing or mis-sized.

**The actual source, `ChaosClothConstraints.cpp:994-1003`:**

```cpp
if (ConfigProperties.GetValue(FClothingSimulationConfig::UseLegacyConfigName, false))
{
    FString MaxDistanceString = TEXT("MaxDistance");
    MaxDistanceString = Softs::FPBDSphericalConstraint::GetMaxDistanceString(ConfigProperties, MaxDistanceString);
    const TConstArrayView<FRealSingle> MaxDistances = WeightMaps.FindRef(MaxDistanceString);
    if (MaxDistances.Num() != NumParticles)
    {
        return;  // Legacy configs disable the constraint when the weight map is missing
    }
}
```

**The early return is inside `if (UseLegacyConfigName)`** — and the engine's own comment says
*"**Legacy** configs"*. It is not the unconditional no-op the staged file claims.

**This does not mean the map is unnecessary** — a missing `MaxDistance` in the modern path still leaves
the long-range constraint without its data. But the load-bearing justification is wrong, and Gate C in
§4.2 is what will actually catch it. Correct the comment; do not delete the check.

### 5.5 ✅ CITATIONS VERIFIED CORRECT — the groundwork is better than average

Re-read this session, exact:

**Facade** (`CollectionClothFacade.h`, 517 lines) — `SetSolverGravity :318` · `SetSolverAirDamping :320` ·
`SetSkeletalMeshSoftObjectPathName :306` · `SetPhysicsAssetSoftObjectPathName :304` ·
`SetReferenceBoneName :312` · `SetSolverTimeStep :322` · `SetSolverSubSteps :324` · `SetNumFabrics :443` ·
`AddFabric :445` · `GetFabric :447` · `SetNumSimPatterns :357` · `GetSimPattern :361` · `AddWeightMap :482` ·
`GetWeightMap :485` · `DefineSchema :285` · `GetWeightMapNames :237` · `HasValidSimulationData :58` ·
`HasValidRenderData :61` · `GetTetherReferenceLength :338` · `GetTetherKinematicIndex :337`.
`FDefaultSolver.Gravity = -980.665f` / `.AirDamping = 0.035f` at `:29-30` — exact, and the staged
comment's warning against authoring `9.81` is a real one.

**Sim pattern** — `FCollectionClothSimPatternFacade :79`, `Initialize :97` — both exact. The 5-argument
call at `.cpp:363-365` is correct, and the `FIntVector3` overload **is** explicitly instantiated and
exported (`CollectionClothSimPatternFacade.cpp:203`, `template CHAOSCLOTHASSET_API void …`) with
`TIsIndexType<FIntVector3>` specialised at header `:15`. **No template-instantiation hazard.**

**Fabric** — `FDefaultFabric` spans `:11-26` — exact. `Initialize` `:127-129`: the 10-argument order
and types match `.cpp:303-313` exactly, including the detail that `BucklingRatio` is a plain `float`
while its three neighbours are `FAnisotropicData`. **This is a precise match.**

**Asset** — `ClothAsset.h`: `Build(...)` 4-arg at `:112-116` — matches `.cpp:518` exactly ·
`GetNumClothSimulationModels` `:169-172` — exact, body `ClothSimulationModel.IsValid() ? 1 : 0` ·
`SetClothCollections :103` · `SetPhysicsAsset :130`.

**Attributes** — `ClothCollectionAttribute.h`: `PhysicsAssetSoftObjectPathName :15` ·
`SkeletalMeshSoftObjectPathName :16` · `ReferenceBoneName :17` · `TetherKinematicIndex :76` ·
`TetherReferenceLength :77` — all five exact. `ClothCollection.h:23 MaxNumTetherAttachments = 4` — exact,
and it **is** in `Private\`, confirming the staged comment that it cannot be named from a game module.

**Factory** — `ClothAssetFactory.cpp:41-52` opens `SetDataflowFromTemplatePicker` at `:51` — exact, and
the modal-dialog avoidance is **more necessary than stated**: the non-interactive branch at `:31`
tests `GIsAutomationTesting || FApp::IsUnattended() || IsRunningCommandlet() || GIsRunningUnattendedScript`.
**`-ExecutePythonScript` is none of those**, so the dialog *would* fire. Sidestepping the factory is right.

**`AddWeightMapNode.cpp:281`** — `ClothFacade.AddWeightMap(InName); // Does nothing if weight map already
exists` — exact.

**Gate tick** — *every* citation checks out: `ClothComponent.h:149 SuspendSimulation` · `:153
ResumeSimulation` · `:160 IsSimulationSuspended` · `:164 SetEnableSimulation` · `:459 bEnableSimulation` ·
`:463 bSuspendSimulation`; `ClothComponent.cpp:112 return bSuspendSimulation || !IsSimulationEnabled();` ·
`:115-120 IsSimulationEnabled` with `p.ClothPhysics` at `:117` · `:312`, `:361`, `:399` all three
`!IsSimulationSuspended()` end-tick registrations — exact. `PrimitiveComponent.h:998-999
WasRecentlyRendered(float Tolerance = 0.2f)` — exact.
`GNThreat.cpp:580 / :1336 / :1340-1343 / :1347-1348` — all exact.

**`GNClothGateTick.cpp` is the single highest-quality artefact in the set.** Its ordering analysis
(the gate must precede the `bEnabled` early-out), its suspend-vs-`SetEnableSimulation` reasoning
(suspend *holds the last pose*; disabling snaps to the skinned pose and pops), and its
tolerance-ordering argument (0.25 s tolerance > 0.20 s tick, so the sim resumes *before* the character
is on screen) are all correct and all engine-verified.

### 5.6 ⚠ Minor citation drift — off-by-N, not wrong symbols

| Claim | Cited | Actual |
|---|---|---|
| `FCollectionClothFacade` | `CollectionClothFacade.h:39` | **:270** (:39 is inside `FDefaultSolver`) |
| `ClothAsset.h` Skeleton / PhysicsAsset UPROPERTYs | `:245` / `:249` | **:244** / **:248** |
| `EClothCollectionExtendedSchemas` Fabrics / Solvers | `:12` / `:13` | **:16** / **:15** |
| `FManagedArrayCollection` default ctor | `ManagedArrayCollection.h:55` (in `.h`) | **:63** (correct in `.cpp`) |

---

## 6. Bottom line

**Groundwork quality: high.** The engine archaeology is unusually good — ~40 line citations, the great
majority exact, and the hardest parts (surface-of-revolution reading, the factory modal-dialog trap,
the `bEnabled` ordering bug, the suspend-vs-disable distinction) are all correct. The geometry is a
genuine garment and clears every authored budget.

**But it is a proposal, and it is not ready to compile.** Three hard blockers (one wrong include
repeated twice, one undefined extern, one declared-but-unimplemented `UFUNCTION`), one structural gap
that would leave the cloak unattached to the skeleton, six physics bodies that do not exist, and a
sim-sheet reader that was never written. **The six prepared tests would go green on a cloak that never
simulates.**

**The next step is mechanical, and it is shorter than it looks:**
1. fix D1–D3 (three one-to-three-line edits) and write `SimBoneIndices`/`SimBoneWeights` (§5.2)
2. add three modules to `Build.cs` — **not `UnrealEd`**
3. build → restart → run the driver, where **stage `[1]` will stop you on physics bodies**, which is
   the true next work item
4. accept on **Gate A + Gate B + Gate C**, not on the six edition tests

**And the scope is half what the objective says:** the FBX is a cloak with a collar aperture, not a
hood. Nothing on disk or in any staged file covers the head.

---

### Appendix — files read this session

`_staging\build\GNClothCollectionAuthor.{h,cpp}` · `_staging\build\GNClothAssetTests.cpp` ·
`_staging\build\GNClothGateTick.cpp` · `_staging\build\run_cloth_collection_author.py` ·
`_staging\geo\gen_cloak_cloth_sim_2026.py` (699 lines) · `_staging\geo\GN_CloakCloth_sim.pin.json` ·
`Source\GrandpaNight\GrandpaNight.Build.cs` · `NightWithGrandpa.uproject` · `Source\GrandpaNight\GNThreat.cpp` (cited lines)
Engine: `ChaosCloth.uplugin` · `ChaosClothAsset.uplugin` · all three `ChaosClothAsset\*.Build.cs` ·
`CollectionClothFacade.h` · `CollectionClothSimPatternFacade.{h,cpp}` · `CollectionClothFabricFacade.h` ·
`ClothCollectionExtendedSchemas.h` · `ClothCollectionAttribute.h` · `ClothCollection.h` ·
`ClothAsset.h` · `ClothComponent.{h,cpp}` · `ClothSimulationProxy.h` · `ChaosClothingSimulation.h` ·
`ClothAssetFactory.cpp` · `AddWeightMapNode.cpp` · `ChaosClothConstraints.cpp` ·
`GeometryCollection\ManagedArrayCollection.h` · `Chaos.Build.cs` · `PrimitiveComponent.h` ·
`Engine\Source\Runtime\ClothingSystemRuntimeInterface\ClothingSimulationInstance.h`

⚠ **No image has been re-rendered since the `T_GNCloth_ORM` mirror fix.** The cloak has therefore
**never been seen on screen**, and how dark it actually renders is `UNVERIFIED` — as is every pixel-level
claim about it. Gate B is what converts that from unknown to measured.