# Chaos Cloth hood/cloak (outcome #9) — Phase A authoring pass, 2026-10-01

> **Mode:** Phase A. **No editor was opened. No UBT was run. No `.uasset` or `.umap` was
> written.** Verified: `Content/GN_Character/BP_Threat.uasset` SHA256
> `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, **77,735 B** —
> byte-identical to HEAD, measured after every write in this pass.
>
> **Engine source is on this machine.** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`
> (`Test-Path` → `True`, verified this session). ⛔ **`docs/topic/ai-and-npc.md`'s claim
> that it is absent is FALSE**, and it has been costing this project its ability to cite
> `file:line` for engine behaviour. Every engine citation below was read from
> `Engine/Plugins/ChaosClothAsset/Source` or `Engine/Source/Runtime/...` in this session.
>
> **Files I own and created** (nothing else was touched; `AGENTS.md`, `AUDIO_SOURCES.md`,
> `BUILD_REPORT.md`, `GDD.md`, `docs/topic/known-false-claims.md`, `_staging/readlog.ps1`,
> `Content/GrandpaNight/Maps/L_HomeDawn.umap` and `Source/GrandpaNight/GNMenuSystem.cpp`
> were already modified by other lanes when I started and I left them alone):
>
> | Path | Bytes | What |
> |---|---|---|
> | `_staging/geo/gen_cloak_cloth_sim_2026.py` | 34,862 | FBX generator — **ran, exit 0** |
> | `_staging/geo/GN_CloakCloth_sim.fbx` | 667,143 | the authored sim sheet |
> | `_staging/geo/GN_CloakCloth_sim.pin.json` | 606,737 | sidecar, every vertex's colour |
> | `_staging/build/GNClothCollectionAuthor.h` | 10,692 | staged C++ header |
> | `_staging/build/GNClothCollectionAuthor.cpp` | 24,259 | staged C++ — **never built** |
> | `_staging/build/GNClothGateTick.cpp` | 10,158 | staged tick wiring — **never applied** |
> | `_staging/build/GNClothAssetTests.cpp` | 24,996 | staged tests — **never compiled** |
> | `_staging/build/run_cloth_collection_author.py` | 7,579 | Phase-B driver |
> | `Research/chaos_cloth_2026-10-01.md` | 32,501 | this file |
>
> ⓘ **The byte counts above were measured with `Get-Item` after the last write.** The first
> draft of this table carried numbers typed from memory and five of nine were wrong — which
> is the brief's own lesson ("a claim is `file:line` **you produced this session**") applied
> to my own table, so it is left visible rather than quietly corrected.

---

## 0. Six things the brief assumed that are not true

Recorded because finding them is a win, and because each one changed what I built.

| # | Brief said | Measured | Where |
|---|---|---|---|
| **1** | "this part has never been built, design it rather than sketch it" | **The per-frame `bSuspendSimulation` driver is the one thing genuinely UNBUILT, and a prior lane already said so in writing.** Everything else — asset creation, solver property writes, the whole budget table — is authored at `_staging/build/setup_cloak_cloth.py` (1,928 lines) and `_staging/build/setup_cloth.py`. | `_staging/build/setup_cloak_cloth.py:1756` `{"part": "per_frame_driver", "state": "UNBUILT", …}`; `:1769` `"cloak simulates unconditionally until the Blueprint gate exists."` |
| **2** | "the `.uproject` needs plugin entries, apply the diff" | **The gate is already open.** Three entries present. `CLOTH_SETUP.md` §1 step 1 and `uproject_cloth_diff.md` are stale. | `NightWithGrandpa.uproject:78` `"Name": "ChaosClothAsset"`, `:82` `"Name": "ChaosClothAssetDataflowNodes"`, `:86` `"Name": "ChaosClothAssetEditorCore"` |
| **3** | "pin/longest-range constraints" | **`LongestRange` does not exist anywhere in this engine.** A recursive case-insensitive sweep of `Engine/Source` and `Engine/Plugins` for `Longest_?Range` returns **0 hits**. The real names are `FPBDSphericalConstraint` (the "Maximum Distance" constraint, the long-range tether) and `TetherReferenceLength` (the pin). | `ChaosClothConstraints.h:143` `GetLongRangeConstraints()`, `:144` `GetMaximumDistanceConstraints()`; `ChaosClothConstraints.cpp:996` `FString MaxDistanceString = TEXT("MaxDistance");` |
| **4** | "author it programmatically, prefer that over downloading one" | Agreed, and there is no download at all. **Licence: N/A — authored in-project.** No marketplace, no login, no ambientCG, no Sketchfab. | `_staging/geo/GN_CloakCloth_sim.pin.json` → `"licence": "AUTHORED IN-PROJECT. No download, no third-party source, no marketplace licence. Licence question does not arise."` |
| **5** | "the sim sheet's 192-vertex rim is valid" | **The 192 is real; it is not a property of the mesh I authored.** `cap_boundary_verts: 192`, `cap_components: 1`, `seam_total_all_pieces: 192`, `status: "OK"`. But it measures the *source* mesh's cap seam. A parametrised shell has no such seam, and inventing 192 vertices to imitate it would be fabricating topology. **My sheet therefore has no 192-vertex rim, and says so.** | `_staging/geo/cloth_seam_cost.json:6-8`, `:12-14`, `:29`; restated at `_staging/geo/decimate_cloth_sim.py:275-281` |
| **6** | "author it in FBX … the cloak is a skinned mesh parented to Grandpa's existing skeleton" | The FBX is correct for **geometry + colours**, but **it carries no skin**, deliberately: in 5.8 the skin lives in the cloth *collection*, not the FBX. See §3.2. | `ClothCollectionAttribute.h:74` `SimBoneIndices`, `:75` `SimBoneWeights`; `CollectionClothFacade.h:306` `SetSkeletalMeshSoftObjectPathName` |

---

## 1. What the mesh must be — the rig facts, verified

### 1.1 The skeleton

`Content/GN_Character/GN_Grandpa_Skeleton.uasset`, 6,794 B. A byte sweep for each bone name
over the decoded asset returned **exactly 2 hits per name** (FName table entry + one
usage) for all of:

```
root  pelvis  spine_01  spine_02  spine_03  neck  head  jaw
clavicle_L  upperarm_L  forearm_L  hand_L  fingers_L
clavicle_R  upperarm_R  forearm_R  hand_R  fingers_R
thigh_L  shin_L  foot_L  thigh_R  shin_R  foot_R
```

plus `GN_Endo` (2 hits) — the armature name `HOOD_FIX.md:45` records. **24 bones.** The
naming is **`clavicle_L`, not `clavicle.L`** — the Blender dot form in `HOOD_FIX.md:45` was
converted on import, and a bone-name lookup using the dot form would silently return nothing.

⛔ **`UNVERIFIED`:** the *bind* bone. `setup_cloak_cloth.py:1543` argues the CDO is the right
target for a Blueprint; I did not re-derive that and do not rely on it.

### 1.2 The skeletal mesh and its two UPROPERTYs of record

| Asset | Bytes | Role |
|---|---|---|
| `Content/GN_Character/GN_Grandpa.uasset` | 77,400,936 | BIND TARGET, 14.09 23:04:55 |
| `Content/GN_Character/GN_Grandpa_v43.uasset` | 6,410,524 | post-dates every `Research\` doc; `CLOTH_SETUP.md:61-64` says **ask LO before touching it**. I did not touch it. |
| `Content/GN_Character/GN_Grandpa_PhysicsAsset.uasset` | 5,248 | collision source |
| `Content/GN_Character/GN_Cloth.uasset` | 13,797 | ⛔ **a `UMaterialInterface`.** Prior lane's finding, consistent with `CLOTH_SETUP.md:590-592`. My test `Cloth.AssetIsAClothAssetNotAMaterial` asserts this out loud rather than letting the name pass unchallenged. |

### 1.3 What the cloth asset actually is in 5.8 — and why it is not a set of UPROPERTYs

ⓘ **The single most important structural fact, verified twice in this session** (once by
reading, once by finding a prior lane had reached it independently):

`UChaosClothAsset` has **exactly two** editable UPROPERTYs:

- `ClothAsset.h:245` `TObjectPtr<USkeleton> Skeleton;`
- `ClothAsset.h:249` `TObjectPtr<UPhysicsAsset> PhysicsAsset;`

There is **no** UPROPERTY for gravity, damping, stretch, MaxDistance, self-collision,
iterations, or substeps. A script that `setattr`'d those onto the asset would have produced a
run full of silent no-ops that looked like success.

The simulation data lives in **`FManagedArrayCollection` property collections**, addressed by
name (`ClothCollectionAttribute.h`), and the cloth asset holds an array of them:

- `ClothAsset.h:103` `SetClothCollections(TArray<TSharedRef<const FManagedArrayCollection>>&&, bool bReregisterComponents = false)`
- `ClothAsset.h:112` `Build(const TArray<TSharedRef<const FManagedArrayCollection>>&, FChaosClothAssetLodTransitionDataCache** , FText* ErrorText, FText* VerboseText)` — **`ErrorText` is the fail-loud hook.**

The parameter names, all from `ClothCollectionAttribute.h`:

| Group | Attribute | Line |
|---|---|---|
| Solvers | `SolverGravity`, `SolverAirDamping`, `SolverSubSteps`, `SolverTimeStep` | `:21-24` |
| Fabrics | `FabricBendingStiffness`, `FabricStretchStiffness`, `FabricBucklingStiffness`, `FabricDensity`, `FabricFriction`, `FabricDamping`, `FabricPressure`, `FabricCollisionThickness` | `:27-36` |
| SimVertices3D | `SimBoneIndices`, `SimBoneWeights` | `:74-75` |
| SimVertices3D | **`TetherKinematicIndex`, `TetherReferenceLength`** | `:76-77` |
| Lods | `SkeletalMeshSoftObjectPathName`, `PhysicsAssetSoftObjectPathName`, `ReferenceBoneName` | `:15-17` |

⚠ **Two literal typos in the engine's own attribute names**, reproduced verbatim because a
"corrected" spelling finds nothing: `FabricDensity` is the string `"FabricClothDensity"`
(`:31`), `FabricCollisionThickness` is `"FabricollisionThickness"` (`:36`, missing `C`).

### 1.4 Gravity and damping defaults — from the engine

`CollectionClothFacade.h:29-30`:

```cpp
inline static const FVector3f Gravity = FVector3f(0.0f, 0.0f, -980.665f);
inline static constexpr float AirDamping = 0.035f;
```

`-980.665 cm/s²` is 9.80665 m/s² in UE units. Authoring `-9.81` would be a **100× gravity
bug that still looks plausible in a still frame** — the same species as the recorded 200 L
drum at scale 100 measuring 8,800 cm.

Fabric defaults, `CollectionClothFabricFacade.h:13-22`: bending 100, stretch 100,
buckling ratio 0.5, buckling stiffness 50, density 0.35, friction 0.8, damping 0.1,
pressure 0.0, layer `INDEX_NONE`, collision thickness 1.0.

---

## 2. The pin mask, the long-range constraint, and the engine's silent no-op

This is the finding that most changes what the Phase-B lane has to write.

### 2.1 A pin in 5.8 is a tether, not a flag

`ClothCollectionAttribute.h:76-77` — `TetherKinematicIndex`, `TetherReferenceLength`.
`ClothCollection.h:23` — `static constexpr int8 MaxNumTetherAttachments = 4;`

`KinematicIndex >= 0` attaches a vertex to a kinematic position; `ReferenceLength` is the
maximum distance it may travel. **`ReferenceLength == 0` is a hard pin.** So one weight map
carries both roles: `0` at the collar (hard pin), growing downward (long-range tether). That
is the whole design, and it is why "pin / longest-range" is one channel and not two.

### 2.2 ⛔ The silent no-op this project would have walked into

`ChaosClothConstraints.cpp:995-1003`:

```cpp
FString MaxDistanceString = TEXT("MaxDistance");
MaxDistanceString = Softs::FPBDSphericalConstraint::GetMaxDistanceString(ConfigProperties, MaxDistanceString);
const TConstArrayView<FRealSingle> MaxDistances = WeightMaps.FindRef(MaxDistanceString);
if (MaxDistances.Num() != NumParticles)
{
    return;  // Legacy configs disable the constraint when the weight map is missing
}
```

**A missing or mis-sized `MaxDistance` weight map disables the entire long-range
constraint — no log, no assert, no warning.** The cloth then behaves as if it had no
tether, and every screenshot still looks plausible. Both my author (stage `[5]`) and my
test (`Cloth.PinMaskRoundTrips`) gate on the array length against
`GetNumSimVertices3D()`, because that is the only place the engine's silence is audible.

A second silent no-op in the same family: `AddWeightMapNode.cpp:281`
`ClothFacade.AddWeightMap(InName); // Does nothing if weight map already exists`.

### 2.3 Where the flag is actually consumed — the proof `bSuspendSimulation` is the right lever

`ClothSimulationProxy.cpp:453`:

```cpp
bIsSimulating = (DeltaTime > 0.f && !ClothComponentAdapter.IsSimulationSuspended() && bIsSolverEnabled);
```

`ClothComponent.cpp:312`, `:361`, `:399` all gate the end-tick wait on
`!IsSimulationSuspended()`.

**And there is no automatic visibility hook.** `UChaosClothComponent::UpdateVisibility()`
computes `bHasValidRenderDataForVisibility` from the LOD and calls `SetVisibility`. It never
touches `bSuspendSimulation` (`ClothComponent.h:463`) or `bEnableSimulation` (`:459`).
Confirmed this session by reading the function.

---

## 3. The cloth asset design

### 3.1 The factory is a modal-dialog trap — bypass it

`ClothAssetFactory.cpp:29-53`:

```cpp
const bool bIsNotInteractive = GIsAutomationTesting || FApp::IsUnattended() || IsRunningCommandlet() || GIsRunningUnattendedScript;
if (bIsNotInteractive) { /* ... /ChaosClothAsset/DF_EmptyClothAssetTemplate ... */ }   // :31-39
...
UE::DataflowAssetDefinitionHelpers::SetDataflowFromTemplatePicker(NewAsset, false);   // :51 — MODAL
```

⛔ **In interactive mode the factory opens a template picker.** A headless or MCP-driven
Phase-B run would hang there. `NewObject<UChaosClothAsset>` + `SetClothCollections` +
`Build` reaches the same object with no dialog and no Dataflow template to instantiate, so
`_staging/build/GNClothCollectionAuthor.cpp` does exactly that and never touches the
factory. Asset names get a `CA_` prefix from the factory (`:26`, `:36`); mine sets it
explicitly.

### 3.2 Why the FBX carries no skin — the skin belongs to the collection

`CollectionClothFacade.h:306` `SetSkeletalMeshSoftObjectPathName` points the collection at an
existing skeletal mesh asset, and the collection holds its own `SimBoneIndices` /
`SimBoneWeights` (`ClothCollectionAttribute.h:74-75`). So:

- **FBX supplies** geometry + `LayerElementColor` (the pin mask) + normals + UVs.
- **The author supplies** the skin, reading `GN_Grandpa.uasset`'s existing weights.

Hand-writing FBX `Cluster` / `SubDeformer` records would have been a large, unverifiable,
and redundant risk surface. My FBX contains **0** `Deformer:` records, **0** `Cluster`,
**0** `Limb`, **0** `Skin` — measured by regex over the written bytes.

### 3.3 The seven stages, and what each one refuses

`_staging/build/GNClothCollectionAuthor.cpp`. Every stage records a verdict whether or not it
worked; `Empty()` writes a failing stage rather than returning quietly.

| # | Stage | Does | Refuses when |
|---|---|---|---|
| 1 | `mesh` | loads `USkeletalMesh` + `UPhysicsAsset` | either is null |
| 2 | `collection` | `DefineSchema(Solvers\|Fabrics)`, skeletal-mesh + physics + ref-bone paths, `SetSolverGravity/AirDamping/TimeStep/SubSteps` | — |
| 3 | `fabric` | one fabric, engine `FDefaultFabric` with bending/stretch raised | — |
| 4 | `pattern` | `SetNumSimPatterns(1)`, `GetSimPattern(0)->Initialize(Pos2D, Pos3D, Tris, 0, Normals)` | sim mesh empty, or **outside 4,000–6,000** |
| 5 | `weightmaps` | `AddWeightMap` ×3, fill from the FBX vertex colours via a `ColourVertexIndex` indirection | any map mis-sized, **or zero fully-pinned vertices** |
| 6 | `tethers` | one tether per pinned vertex, `ReferenceLength = MaxD*(1-pin)`, so `pin==1` ⇒ length 0 | fewer than 8 tethers |
| 7 | `build` + `save` | `SetClothCollections`, `Build(..., &ErrorText, &VerboseText)`, `SavePackage` | `ErrorText` non-empty, **or `GetNumClothSimulationModels() == 0`** |

**The last one is the anti-empty-shell gate.** `ClothAsset.h:169-172`:

```cpp
virtual int32 GetNumClothSimulationModels() const override
{ return ClothSimulationModel.IsValid() ? 1 : 0; }
```

A freshly created asset **always** reports 0. Reporting 0 is not a failure; **saving 0 is**.
`GNClothCollectionAuthor.cpp` refuses to call `SavePackage` in that state.

### 3.4 ⛔ Why this had to be C++ and not a Python script

Every write path is a **plain C++ class with no `UCLASS`/`USTRUCT`**, so the editor's Python
API cannot reach any of it:

- `FCollectionClothFacade` — `CollectionClothFacade.h:39`. Plain class.
- `FCollectionClothSimPatternFacade` — `CollectionClothSimPatternFacade.h:79`. Plain class.
- `FManagedArrayCollection` — `GeometryCollection/ManagedArrayCollection.h:55`. Plain struct,
  and the element type of `SetClothCollections` (`ClothAsset.h:103`).

So `hasattr(unreal, 'FCollectionClothFacade')` is `False`. The Python-reachable route is the
runtime interactor (`UChaosClothAssetInteractor`, `ClothComponent.h:190`) — which is what
`setup_cloak_cloth.py` stage 4 uses, and which writes **solver parameters only**. It cannot
create the sim pattern, the tethers, or the weight maps.

⛔ **Build.cs hunk required, NOT APPLIED — not my file.** `GrandpaNight.Build.cs` today lists
neither cloth module; measured, its `PrivateDependencyModuleNames` ends at `"ImageCore"`.
Required addition:

```csharp
"ChaosClothAsset",        // Plugins/ChaosClothAsset/Source/ChaosClothAsset
"ChaosClothAssetEngine",  // Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine
"UnrealEd",               // UPackage::SavePackage
```

### 3.5 The `bSuspendSimulation` tick wiring — exact, and placed before the early-out

`_staging/build/GNClothGateTick.cpp`. The mechanism, from the engine:

| Symbol | Line |
|---|---|
| `void SuspendSimulation() { bSuspendSimulation = true; }` | `ClothComponent.h:149` |
| `void ResumeSimulation() { bSuspendSimulation = false; }` | `ClothComponent.h:153` |
| `bool IsSimulationSuspended() const override` | `ClothComponent.h:160` |
| `uint8 bSuspendSimulation : 1;` | `ClothComponent.h:463` |
| `return bSuspendSimulation \|\| !IsSimulationEnabled();` | `ClothComponent.cpp:112` |
| `bool WasRecentlyRendered(float Tolerance = 0.2f) const` | `PrimitiveComponent.h:999` (UFUNCTION at `:998`) |

Three decisions, each with a reason that is not obvious:

**1. Project tick, not a 5 Hz `SetTimer`.** `AGNThreat` already ticks —
`GNThreat.cpp:580` `PrimaryActorTick.bCanEverTick = true;`, `GNThreat.cpp:1336`
`void AGNThreat::Tick(float DeltaSeconds)`, work at `:1347-1348`. A second clock costs a
timer handle and an `EndPlay` clear for no benefit. `CLOTH_SETUP.md` §6.3 proposes the
timer; this supersedes it.

**2. ⛔ The gate goes BEFORE `if (!bEnabled) return;`** — `GNThreat.cpp:1340-1343`. Appended at
the end of `Tick`, the gate **stops gating** whenever the threat is disabled, which is most
of the night given the state machine. The cloak would keep simulating off-screen through
every disabled period.

**3. Tolerance (0.25 s) deliberately LARGER than the period (0.20 s)** so the sim resumes
*before* the character is on screen and the first visible frame is never a frozen pose.
Invert them and you ship a visible snap in the one shot this project cares about. G1
(suspend) only — never G2 (`SetEnableSimulation(false)`, `ClothComponent.h:164`), which snaps
to the *skinned* pose.

⛔ **The assertion trap, and it is why my test does not assert the obvious thing.**
`ClothComponent.cpp:115-120`:

```cpp
return bEnableSimulation && ClothSimulationProxy.IsValid() && (!CVarClothPhysics || CVarClothPhysics->GetBool());
```

`IsSimulationSuspended()` therefore returns **true** when the proxy is absent or
`p.ClothPhysics` is 0. A naive `TestFalse(IsSimulationSuspended())` right after
`ResumeSimulation()` **fails on any component whose proxy is not yet built** — i.e. every
component in the first frames after registration, and every component whose asset failed to
build. A test that fails for that reason teaches everyone to ignore it. Mine asserts the
round-trip is *observable* instead.

---

## 4. The authored FBX — `GN_CloakCloth_sim.fbx`

`_staging/geo/gen_cloak_cloth_sim_2026.py` → ran, `py_compile` clean, **exit 0**.

```
FBX 7.4.0 ASCII, Z-up, right-handed, metres, UnitScaleFactor 100
667,143 B   sha256 943B05B395CAC17617D0F7FB484AE75C4835EE26F595C04BBEEE2C8629A1DAC1
DETERMINISTIC — re-ran, byte-identical SHA
```

| Measured | Value |
|---|---|
| verts authored / used | 4,608 / **4,586** — inside the 4,000–6,000 budget (`CLOTH_SETUP.md` §4.14) |
| triangles | **9,000** |
| edges | 13,586 |
| **free boundary edges** | **172** (a cloth sheet with no hem cannot simulate) |
| non-manifold edges | **0** |
| edge length m | min 0.00824 · median 0.02943 · max 0.07717 → **2.62:1** anisotropy |
| fully pinned (R ≥ 1) | **128 of 4,586 = 2.8 %** |
| notched hem segments | 6, max depth 4 rings |
| bounds cm, read back from the file bytes | **x [−46.68, 46.80] · y [−38.88, 38.88] · z [3.22, 144.02]** |

**Pin constants are the measured ones, not invented.** Primary source:
`_staging/geo/cloth_pin_analysis.json` → `"pin_profile": {"weight1_above_z": 1.410151333808899,
"weight0_below_z": 1.295151333808899}`. Secondary, and explicitly labelled a fallback —
`_staging/geo/decimate_cloth_sim.py:207-211`, where `:207-208` reads *"Fallback pin profile,
identical to the constants in cloth_split_report.json. Used only if that report cannot be
read"* and `:211` adds `"pinned_expected": 2757`. Falloff span is **exactly 0.115 m**. The
sheet's own z range [0.0322, 1.4402] m brackets that band with margin at the top and leaves
the hem free.

**Colour channels** (FBX `LayerElementColor`, `ByVertice` + `Direct`): **R** = pin weight,
**G** = `MaxDistance` normalised by 100 (peaks at 0.6000 = 60.0 cm at the hem, **0.0 at the
collar = hard pin**), **B** = tear marker (peaks at 1.0 on the notch lips), **A** = 1.0.

### 4.1 Two bugs the gates caught — both the species this project keeps hitting

**Bug A — a default/parameter read as a property.** The first scallop formula was
`0.35 * HEM_SCALLOPS * (...)`, i.e. the scallop **count** multiplied by an amplitude. Seven
scallops became a 2.45 m amplitude. `hem_drop` reached **+1.64 m**, z topped out at **1.7719 m**
instead of 1.4402, and `check_mesh`'s z-extent gate **failed with exit code 3**. The count is
now a frequency and the amplitude is its own constant. Same shape as
`project_point_to_navigation`'s `query_extent=(0,0,0)`.

**Bug B — a self-check that shared a reference with the writer.** The colour array was built
channel-planar (`np.asarray([C[:,0],C[:,1],C[:,2],C[:,3]]).reshape(-1)` emits all R, then all
G…) while `ByVertice` + `Direct` means **interleaved RGBA**. My verify read the R channel as
`cols[0::4]` and **passed** — R is the first quarter under *both* layouts, so a corrupt file
looked clean. It was caught only because the printed G max was `1.0000` where the authored
ramp peaks at `0.6000`. Fixed with `np.stack(..., axis=1)`, and three gates were added so it
cannot recur: **G max must equal `HEM_MAX_DISTANCE_CM/100`**, **B must be non-zero**, **A
must be 1.0**. A fourth checks every normal is unit length. This is
`HOOD_FIX.md:139-140`'s lesson restated in a new costume — *"a UV self-check that shares a
reference with the writer proves nothing."*

### 4.2 A name shadowing bug, for completeness

`verify()` reused `f` for both the parsed-FBX dict and the sidecar file handle, so every
print after the sidecar load raised
`TypeError: '_io.TextIOWrapper' object is not subscriptable`. Renamed to `fh` rather than
reordered; comment kept in place. Same species as `set_actor_transform` and the bare
`except: return None` — one name, two meanings, failure far from the cause.

### 4.3 ⛔ The authored FBX will not be committed, and that is an owner decision

`.gitignore:78` is `_staging/**/*.fbx`. The 667 KB source sheet is therefore **invisible to
`git status`** — verified: the `.py` and the `.json` appear as untracked, the `.fbx` does
not. `.gitignore` is not my file.

**Mitigation already in place, inside my ownership:** the sidecar
`_staging/geo/GN_CloakCloth_sim.pin.json` (606,737 B, **not** gitignored) carries
`p_m`, `r`, `g`, `b` for **every one of the 4,586 vertices**. The sheet is fully
reproducible from a committed file; a rejected FBX costs a re-export, not the analysis.

---

## 5. The tests

`_staging/build/GNClothAssetTests.cpp`, staged for `Source/GrandpaNight/Tests/`.
⛔ **Never compiled — I ran no UBT.**

ⓘ **Zero cloth tests existed.** A sweep for `Cloth` across every `.cpp`/`.h` under
`Source/GrandpaNight` returns only comments: `Tests/GNNThreatCollisionTests.cpp:50-51`
`"Chaos Cloth (todo #9). …"` and `GNThreat.cpp:730-740` `UNVERIFIED (cloth, todo #9)`.
None of the 19 test files instantiate `UChaosClothAsset` or `UChaosClothComponent`.

| Test | Failure it catches |
|---|---|
| `Cloth.AssetIsAClothAssetNotAMaterial` | A Phase-B lane that opens the existing `GN_Cloth.uasset`, adds a Skeleton, and reports "the cloth asset is configured". Also asserts, **out loud**, that `GN_Cloth` really is a material — so the name never passes unchallenged again. And requires both `ClothAsset.h:245` / `:249` to be non-null. |
| `Cloth.AssetHasSimulationData` | The **empty shell**: `GetNumClothSimulationModels() == 0` (`ClothAsset.h:169-172`) — an asset that saves, opens, and simulates nothing. Plus `HasValidSimulationData` / `HasValidRenderData` (`:58` / `:61`), the 4,000–6,000 budget, and ≥ 8 tethers. |
| `Cloth.PinMaskRoundTrips` | `ChaosClothConstraints.cpp:998-1002` — a missing or mis-sized `MaxDistance` map silently disabling the whole long-range constraint. Also: zero fully-pinned verts (FBX colours lost on import), zero **zero-length** tethers (a soft pin wearing a hard pin's name), and a **non-zero** sim-vert count so the length checks cannot pass vacuously. |
| `Cloth.SuspensionFlagRoundTrips` | The gate bit not being observable, and the `IsSimulationSuspended()` trap — `ClothComponent.cpp:115-120` makes the predicate read *suspended* whenever the proxy is invalid or `p.ClothPhysics` is 0. Asserts the round-trip changes the predicate rather than asserting `false`, and *demonstrates* (a) by probing for the cvar. |
| `Cloth.CensusFailsLoudlyOnAMaterial` | **The meta-test.** Feeds the census a material and requires a hard failure with a non-empty reason and a per-stage verdict. Plus a nonexistent path must fail loudly. This is the test that stops the *family*: `GN_Cloth` being a material, the one-row settings page with no Back (green while all 63 tests passed), the "100/100" that was 161/156/5, the two-day `OnNightSurvived` receipt from a night with no player, `SetMaterial`'s struct-write returning `True` and doing nothing, and `connect_material_expressions` returning a bare `False`. |
| `Cloth.SimSheetProvenance` | Re-import drift: asserts the sidecar carries the predicted cm bounds, a `fully_pinned` count, `"nonmanifold_edges": 0`, and a **licence line**. That last one is `WAVE_BRIEF` §5 as a test: if the sheet ever stops being authored in-project, the licence must be recorded before the asset is rebuilt. |

⛔ **These are EDITION tests and they will FAIL until Phase B runs** — there is no cloth asset
in `Content/` today. That is authored-red on purpose, for the reason `AGENTS.md` §4 gives for
the five existing red tests: a test that turns red when the thing is fixed must have its
finding rewritten, not be silently invalidated.

⛔ **`RunTests` is a prefix filter and the `+` is load-bearing:**

```powershell
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```

`Automation RunTests NightWithGrandpa` alone silently skips every `GrandpaNight.*` test and
still exits 0.

---

## 6. `NEEDS-PHASE-B` — executable without re-reading this file

Each item is copy-pasteable.

### 6.1 Apply the Build.cs hunk and paste the C++  ⛔ BLOCKS EVERYTHING ELSE

```powershell
# GrandpaNight.Build.cs -- PrivateDependencyModuleNames.AddRange({ ... })
#   add: "ChaosClothAsset", "ChaosClothAssetEngine", "UnrealEd"
Copy-Item E:\GNight\_staging\build\GNClothCollectionAuthor.h E:\GNight\Source\GrandpaNight\
Copy-Item E:\GNight\_staging\build\GNClothCollectionAuthor.cpp E:\GNight\Source\GrandpaNight\
# then: kill editor -> UBT -> relaunch.  E:\GNight\_staging\rebuild_and_launch.ps1
```

Expected first-run outcome: `hasattr(unreal,'GNClothAuthorLibrary') == True`.

### 6.2 Paste the gate into `GNThreat`  (does **not** need the cloth asset to exist)

```powershell
# GNThreat.h   -- private section: UpdateClothVisibilityGate() + the three constants
# GNThreat.cpp -- UpdateClothVisibilityGate() body, the ClothComponent resolve in
#                BeginPlay, and the accumulator at the TOP of Tick, BEFORE
#                if (!bEnabled) { return; }   (GNThreat.cpp:1340-1343)
```
Full text: `_staging/build/GNClothGateTick.cpp`. Requires `"ChaosClothAssetEngine"` in
Private deps for `#include "ChaosClothAsset/ClothComponent.h"`.

⛔ **`BP_Threat.uasset` is not needed and must not be touched** — re-measure its SHA before
and after. The C++ route avoids the blueprint entirely.

### 6.3 Paste the tests

```powershell
Copy-Item E:\GNight\_staging\build\GNClothAssetTests.cpp E:\GNight\Source\GrandpaNight\Tests\
```
Then the full-suite command with the `+`.

### 6.4 Author the cloth asset

```powershell
# 1. import the sheet under a FRESH name (get_bounds/get_triangle_count are STALE on a
#    reused path), import scale 1.0, verify, then move into place.
#    PREDICTED UE bounds, cm:  x [-46.68, 46.80]  y [-38.88, 38.88]  z [3.22, 144.02]
#    Outside by >1% => the FBX UnitScaleFactor was not honoured. Check that FIRST.
# 2. run the driver:
UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject `
    -ExecutePythonScript=E:/GNight/_staging/build/run_cloth_collection_author.py
#    MODE is "DRY" at the top of that file and the editor does not forward --real.
#    Set MODE = "REAL" deliberately.
# 3. read _staging/build/cloth_collection_receipt.json, NOT the editor log.
```

### 6.5 Add physics bodies — **before** 6.4, or the cloak falls through him

`GN_Grandpa_PhysicsAsset.uasset` has **two** bodies, `pelvis` and `spine_03`
(`CLOTH_SETUP.md:23-26`, 14.09 mtime — I did not re-derive the count). `run_cloth_collection_author.py`
**refuses to author cloth below 5 bodies**, because `UPhysicsAsset` exposes no bone name in
5.8 and the count *is* the gate.

### 6.6 Owner decisions I did not make

| Decision | Why it is not mine |
|---|---|
| Un-ignore `_staging/**/*.fbx` (`.gitignore:78`), or accept the sidecar as the source of record | `.gitignore` is not mine |
| `GN_Grandpa_v43.uasset` (6,410,524 B, 26.09) vs `GN_Grandpa.uasset` as the bind target | `CLOTH_SETUP.md:61-64` says ask LO; no doc explains v43 |
| Whether the hood's 39 mm apex split is welded in Blender or pinned at the collar | `HOOD_FIX.md:244-249`; a silhouette decision |
| Whether the 1248-vertex cap dome is decimated at all | budget vs. silhouette, LO's call |

---

## 7. `UNVERIFIED` register

| # | Claim | Why unresolved |
|---|---|---|
| 1 | **`GN_CloakCloth_sim.fbx` imports.** | I cannot open the editor. The file is ASCII 7.4, self-consistent under a fresh parser, and declares `UpAxis=1` + `UnitScaleFactor=100`, but **no importer has seen it.** If the FBX importer rejects a hand-written ASCII file, the fallback is the sidecar, which is complete. |
| 2 | **The predicted cm bounds.** | Follows from "import scale is 1.0 and Interchange converts m→cm" — both measured by other lanes. Not re-measured here. The Phase-B check is a ±1 % comparison. |
| 3 | **The vertex-colour channel assignment reaches the collection.** | The path `LayerElementColor R → weight map` is my design. `CollectionClothFacade.h:482` (`AddWeightMap`) and `:485` (`GetWeightMap`) are verified; that the Dataflow "import mesh" node maps R into a named weight map is **not** — that node is `FChaosClothAssetAddWeightMapNode` (`AddWeightMapNode.h:54`, category `"Cloth"`) and I did not trace its input pin. My author reads the FBX colours **directly**, bypassing that node, so this only matters if a lane routes through Dataflow instead. |
| 4 | **`GN_Grandpa_PhysicsAsset` body count = 2.** | Inherited from `CLOTH_SETUP.md:23-26`; the `.uasset` mtime is 14.09 and `PHYSICS_REBUILD.md` exists. I did not enumerate the bodies (no editor). The Phase-B driver **counts** them and refuses below 5. |
| 5 | **The bind bone.** | `setup_cloak_cloth.py:1543` argues the CDO; not re-derived. |
| 6 | **`FClothCollection::MaxNumTetherAttachments` is 4.** | `ClothCollection.h:23` verified. The constant is **not nameable** from a game module (that header is under `ChaosClothAsset/Private`), so the author records the literal `4.0f` with the citation in a comment. |
| 7 | **Skeletal-mesh / physics-asset field names in `FGNClothAuthorStage::Numbers`.** | Compile-time; never compiled. |
| 8 | **All 6 tests' behaviour.** | Compile-time and asset-time; never run. `Cloth.AssetIsAClothAssetNotAMaterial` and `Cloth.AssetHasSimulationData` **will fail** until §6.4 succeeds. |

---

## 8. Files referenced but not modified

`BP_Threat.uasset` (SHA re-verified `109DEDAC…C4D3D`, 77,735 B, after every write),
`GN_Grandpa.uasset`, `GN_Grandpa_v43.uasset`, `GN_Cloth.uasset`, `GN_Grandpa_PhysicsAsset.uasset`,
`GN_Grandpa_Skeleton.uasset`, `Content/GrandpaNight/Maps/*.umap`, `Config/**`,
`GrandpaNight.Build.cs`, `GNThreat.cpp` / `GNThreat.h`, `GNMenuSystem.cpp`,
`_staging/geo/decimate_cloth_sim.py` (another lane's product — read, never overwritten),
`_staging/build/setup_cloak_cloth.py`, `_staging/build/CLOTH_SETUP.md`, `HOOD_FIX.md`,
`.gitignore`.

**Nothing was committed.** No `git checkout` / `reset` / `stash` was run.
