# Web Verification Round 6 — 2026-10-05

**Lane:** mandatory web-verification. **Scope:** 9 claims (A1–A4 cloth, B5–B7 footsteps, C8–C9 audio channels).
**Output file:** this one. Nothing else was written.

---

## 0. 🚨 THE HEADLINE: this lane did not mostly need the web, because the engine source is on this machine

**Round 5's stated premise is REFUTED by direct measurement.** Round 5 opened with:

> "there is no `UE_5.8\Engine\Source` and no `ChaosCloth` plugin tree"

Both halves are false. Measured this session:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source          -> exists (True)
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime  -> exists (True)
Engine\Build\Build.version -> 5.8.3, Changelist 58210709, BranchName ++UE5+Release-5.8
Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\ClothGeometryTools.cpp -> exists
Engine\Plugins\ChaosClothAssetDataflowNodes\Source\ChaosClothAssetDataflowNodes\  -> exists
```

The engine root was located via `C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat`
(`"InstallLocation": "C:\Users\Ignat\UE5.8\UE_5.8"`, `"AppVersion": "5.8.3-58210709+++UE5+Release-5.8-Windows"`).
It matches `EngineAssociation: "5.8"` in `NightWithGrandpa.uproject` and the CL quoted throughout `AGENTS.md`.

**Why this is the most important line in the report.** Every claim in A and C, and most of B, is
answerable from the *actual shipping 5.8.3 artifacts* — not from a docs page, not from a mirror,
not from a different version. Two of the two prior refutations happened because a lane substituted
a weaker source than the one that was available. This lane therefore treats the local tree as
**primary** and the web as **corroboration**, and labels every single citation `[LOCAL]` or `[WEB]`.

A secondary consequence: `.uasset` files are zip-like packages whose **name tables retain every
FName ever referenced**, so Epic's own shipped cloth-graph templates can be byte-scanned for node
names. That is how A3 got a real answer instead of a plausible one.

### 0.1 Instrument status — read this before trusting any "0" in this report

| Instrument | Status | Consequence |
|---|---|---|
| `ddg-search__search` | ✅ works (control query returned 5 results) | usable |
| `ddg-search__fetch_content` | ⚠️ **intermittent** — worked on some URLs, timed out on others | used where it returned; failures marked |
| `scrapling` (all fetchers) | ❌ **DEAD this session** — `https://example.com` also times out | **not an Epic-site problem; the tool is down** |
| `dev.epicgames.com` via plain HTTP | ❌ JS SPA — returns only `Table of Contents` | needs the exact slug; see 0.2 |
| Exact-phrase DDG search | ⚠️ returned 0 for two Epic sentences | **control query passed**, so these are genuine non-matches, not instrument failure |

Per `AGENTS.md` §2.4 ("Never report a zero without proving the instrument"), every negative in this
report carries its control.

### 0.2 A note on "UE 5.8 source is not publicly reachable"

The brief said: *"⛔ If UE 5.8 source is not publicly reachable, say so plainly rather than
substituting another version. Epic does not publish it and the one 5.5+ mirror is DMCA-blocked."*

**That is correct about the public internet and irrelevant to this machine.** Epic does not publish
5.8 source; the public mirrors are unusable. But the licensee **copy is installed locally** and is
the shipping 5.8.3 build. So no version substitution was needed anywhere in this report, and none
was performed. Every `[LOCAL]` line below is 5.8.3 CL 58210709 unless stated otherwise.

---

## 1. The nine claims

| # | Claim | Verdict | Strongest evidence |
|---|---|---|---|
| **A1** | Clothing asset applies to a **Skeletal Mesh LOD section**, not the `PhysicsAsset` | ✅ **CONFIRMED** `[LOCAL]` | `ClothingAssetBase.h:35-41` — *"Binds a clothing asset submesh to a skeletal mesh section."* |
| **A2** | Dataflow node is `TransferSkinWeights`; inputs/outputs? | ✅ **CONFIRMED** `[LOCAL]` | `TransferSkinWeightsNode.h:62,67,68,71` — node name, doc sentence, passthrough pin |
| **A3** | Correct 5.8 Dataflow graph for a cloak on a skinned character | ✅ **CONFIRMED** `[LOCAL]` — **and it contradicts the prior round's recommendation** | Epic's own `DF_SkeletalMeshClothTemplate.uasset` node table |
| **A4** | Is the cloth asset self-contained, or must the mesh reference it? | ❌ **REFUTED as self-contained** `[LOCAL]` — it takes **two** writes, not one | `SkeletalMesh.h:2291-2297` + `PersonaMeshDetails.cpp:6951` |
| **B5** | Correct 5.8 route for surface-aware footsteps; is there a built-in footstep interface? | ⚠️ **PARTIALLY CONFIRMED** `[LOCAL]`+`[WEB]` — APIs confirmed; **no built-in interface exists** | 0 hits / 79 882 headers (control 189); 0 hits / 658 MetaSound files |
| **B6** | Is `UAnimNotify_FootPlay` stock in 5.8? | ❌ **REFUTED** `[LOCAL]` — **it does not exist in 5.8.3** | `AnimNotifies/` contains exactly 11 headers; none is `FootPlay` |
| **B7** | Idiomatic trigger for procedurally-synthesised footsteps, no notifies | ✅ **CONFIRMED** `[LOCAL]` — **and this project already implements it** | `GNAudioDirector.cpp:1193,1295,1346` |
| **C8** | `SPEAKER_Count` caps at 8; 7.1 yes, 7.1.4 (12ch) no | ✅ **CONFIRMED** `[LOCAL]` — from the header itself | `Audio/AudioSpeakers.h`, whole file, 8 named speakers + `SPEAKER_Count` |
| **C9** | Multichannel sources are 2D-only (no spatialisation) | ✅ **CONFIRMED** `[LOCAL]` — the engine's own error string | `SoundWave.cpp:4055` |

---

## 2. Claim A1 — where the cloth asset is applied · ✅ CONFIRMED `[LOCAL]`

The brief asked for the exact doc wording. Here it is, from the shipping header.

**`Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothingAssetBase.h:35-41`:**

```cpp
/**
 * Binds a clothing asset submesh to a skeletal mesh section.
 *
 * @param InMeshLodIndex Mesh LOD to bind this asset to.
 * @param InSectionIndex Section in the skel mesh to replace.
 * @param InAssetLodIndex Internal clothing LOD to use.
 */
virtual bool BindToSkeletalMesh(USkeletalMesh* InSkelMesh, const int32 InMeshLodIndex,
                                const int32 InSectionIndex, const int32 InAssetLodIndex)
```

That is the claim, in Epic's own words: **a skeletal mesh LOD section.** Three independent
confirmations in the same tree:

**(a) The array lives on `USkeletalMesh`, not on the physics asset.**
`Engine\Source\Runtime\Engine\Classes\Engine\SkeletalMesh.h:2290-2297`:

```cpp
/**
 * Clothing assets imported to this mesh. May or may not be in use currently on the mesh.
 * Ordering not guaranteed, use the provided getters to access elements in this array
 * whenever possible
 */
UE_DEPRECATED(4.27, "Please do not access this member directly; use USkeletalMesh::GetMeshClothingAssets() or USkeletalMesh::SetMeshClothingAssets().")
UPROPERTY(VisibleAnywhere, BlueprintGetter = GetMeshClothingAssets, BlueprintSetter = SetMeshClothingAssets, Category = Clothing)
TArray<TObjectPtr<UClothingAssetBase>> MeshClothingAssets;
```

**(b) The `PhysicsAsset`'s actual role is collision, and it is set on the *cloth collection*.**
`Engine\Plugins\ChaosClothAssetDataflowNodes\...\Public\ChaosClothAsset\SetPhysicsAssetNode.h:13`:

> `/** Replace the current physics assets to collide the simulation mesh against. */`

…and `SetPhysicsAssetNode.cpp` calls `CollectionClothFacade.SetPhysicsAssetSoftObjectPathName(...)`.

**(c) The skeletal-mesh import node pulls the PhysicsAsset *from the character*, it does not bind
to it.** `SkeletalMeshImportNode.cpp:202-204`:

```cpp
if (const UPhysicsAsset* PhysicsAsset = bSetPhysicsAsset ? InSkeletalMesh->GetPhysicsAsset() : nullptr)
{
    ClothFacade.SetPhysicsAssetSoftObjectPathName(PhysicsAsset->GetPathName());
```

The property name on the import node is the giveaway: *"Set the **same** physics asset as the one
**used by** the imported skeletal mesh"* — i.e. collision geometry, opt-in via `bSetPhysicsAsset`.

**⚠️ One 5.8-specific API change worth knowing** `[LOCAL]`: the `UnbindFromSkeletalMesh` 3-argument
overloads are `UE_DEPRECATED(5.8, ...)` (`ClothingAssetBase.h:57,60`), replaced by the
4-argument `UnbindFromSkeletalMesh(USkeletalMesh*, InMeshLodIndex, InSectionIndex)`. The
**section index became part of the 5.8 contract** — it was not in the older signature. Any plan
written against a pre-5.8 cloth binding is aimed at a signature the engine now deprecates.

---

## 3. Claim A2 — the Dataflow node · ✅ CONFIRMED `[LOCAL]`

`Engine\Plugins\ChaosClothAssetDataflowNodes\...\Public\ChaosClothAsset\TransferSkinWeightsNode.h`

| Line | Content |
|---|---|
| `:62` | `/** Transfer the skinning weights set on a skeletal mesh to the simulation and/or render mesh stored in the cloth collection. */` |
| `:67` | `DATAFLOW_NODE_DEFINE_INTERNAL(FChaosClothAssetTransferSkinWeightsNode, "TransferSkinWeights", "Cloth", "Cloth Transfer Skin Weights")` |
| `:68` | `DATAFLOW_NODE_RENDER_TYPE("SurfaceRender", FName("FClothCollection"), "Collection")` |
| `:71` | `UPROPERTY(Meta = (Dataflowinput, DataflowOutput, DataflowPassthrough = "Collection"))` → `FManagedArrayCollection Collection;` |
| `:76` | `TargetMeshType = EChaosClothAssetTransferTargetMeshType::All` — enum: `All` / `Simulation` / `Render` |
| `:86` | `RenderMeshSourceType = EChaosClothAssetTransferRenderMeshSource::SimulationMesh` — enum: `SkeletalMesh` / `SimulationMesh` |
| `:89` | `SkeletalMesh` — the **only real graph input pin** besides the collection |
| `:155` | `MaxNumInfluences = EChaosClothAssetMaxNumInfluences::Eight` (options 4 / 8 / 12) |

**Inputs:** `Collection` (passthrough, the cloth collection to modify), `SkeletalMesh` (DataflowInput),
plus a `SimCollection` passthrough. Non-pin properties: `TargetMeshType`, `RenderMeshSourceType`,
`LODIndex`, `Transform`, `TransferMethod`, `RadiusPercentage` (0.05), `NormalThreshold` (30),
`LayeredMeshSupport` (true), `NumSmoothingIterations` (10), `SmoothingStrength` (0.1), `InpaintMask`,
`MaxNumInfluences`.

**Output:** the **same** `Collection` — `DataflowPassthrough = "Collection"` means it mutates and
returns the collection in place, it does not emit a new type. Two algorithms: `ClosestPointOnSurface`
and `InpaintWeights` (default), the latter documented at `:160-163` as based on *"Robust Skin Weights
Transfer via Weight Inpainting, Siggraph Asia 2023"*, implemented in
`Engine\Plugins\Runtime\GeometryProcessing\Source\DynamicMesh\Private\Operations\TransferBoneWeights.cpp`.

The node's own doc comment at `:165` recommends the **sim mesh** as the render-side source:

> *"When transferring to render meshes, you can control the source of the transfer which can either
> be the body or the simulation mesh **(recommended)**."*

**Corroboration `[WEB]`** — Epic Developer Community forum, 2026-08-29, *"Engine version: 5.6-5.8"*:
a user reports *"TransferSkinWeights, matching by proximity, assigns full head influence to the top
of it"* on a rigid collar — independently confirming both the node's existence in 5.8 and its
proximity/inpaint character. <https://forums.unrealengine.com/t/chaos-cloth-transferskinweights-can-you-exclude-specific-bones-from-influencing-a-region/2747277>

---

## 4. Claim A3 — the correct graph for a cloak on a skinned character · ✅ CONFIRMED `[LOCAL]`

This is the claim where the prior round went wrong, so the method matters: **I did not reason about
what the graph "should" look like. I byte-scanned Epic's own shipped template.**

`UChaosClothAssetFactory` (`ClothAssetFactory.cpp:35,51`) reveals that cloth assets are created from
**templates**, with the comment *"No default blank option since cloth templates already provide one"*.
The templates live in `Engine\Plugins\ChaosClothAsset\Content\`. There is one named
`DF_SkeletalMeshClothTemplate.uasset` (64 472 B) — Epic's own skeletal-mesh cloth graph.

**Node table extracted from `DF_SkeletalMeshClothTemplate.uasset`:**

| Node class in the package | Graph name |
|---|---|
| `FGetSkeletalMeshDataflowNode` | supplies the `SkeletalMesh` pin |
| `FChaosClothAssetSkeletalMeshImportNode_v2` ×2 | `SkeletalMeshImport_SIM`, `SkeletalMeshImport_RENDER` |
| `FChaosClothAssetMergeClothCollectionsNode_v2` | `MergeClothCollections` |
| `FChaosClothAssetWeightMapNode` ×2 | `WeightMap`, `WeightMap_MaxDistance` |
| `FChaosClothAssetSetPhysicsAssetNode` | `SetPhysicsAsset` |
| `FChaosClothAssetSimulation{Stretch,Bending,Damping,Collision,Mass,Solver,MaxDistance,SelfCollisionSpheres,Aerodynamics,LongRangeAttachment}ConfigNode` | 10 sim-config nodes |
| `FChaosClothAssetStripUserAttributesNode` | `StripUserAttributes` |
| `FChaosClothAssetTerminalNode_v2` | `ClothAssetTerminal` |

### The node sequence

```
  [ Get Skeletal Mesh Data ]  (SkeletalMesh + LODIndex pins)
        │
        ├──────────────────────────────┐
        ▼                              ▼
 [SkeletalMeshImport_SIM]      [SkeletalMeshImport_RENDER]
   bImportSimMesh = true          bImportRenderMesh = true
   bImportSingleSection = true    bImportSingleSection = true
   SectionIndex = <cloak section>  SectionIndex = <cloak section>
   bSetPhysicsAsset = true        UVChannel = -1  (unwrap 3D → 2D patterns)
        │                              │
        └──────────────┬───────────────┘
                       ▼
            [ MergeClothCollections ]
                       │
                       ▼
              [ WeightMap ]  [ WeightMap_MaxDistance ]
                       │
                       ▼
   [ SetPhysicsAsset ] → [ StripUserAttributes ]
                       │
                       ▼
   [ SimulationCollisionConfig ]  [ SimulationStretchConfig ]
   [ SimulationBendingConfig ]    [ SimulationSolverConfig ]
   [ SimulationDampingConfig ]     [ SimulationMassConfig ]
   [ SimulationMaxDistanceConfig ] [ SimulationAerodynamicsConfig ]
   [ SimulationSelfCollisionSpheresConfig ] [ SimulationLongRangeAttachmentConfig ]
                       │
                       ▼
              [ ClothAssetTerminal ]
```

### 🚨 `TransferSkinWeights` is **not** in the skeletal-mesh template

Measured across all 20 `.uasset` files in the plugin's `Content\`:

| Asset | `TransferSkinWeights` | `BindToRootBone` |
|---|---|---|
| **`DF_SkeletalMeshClothTemplate.uasset`** | **False** | False |
| `DF_StaticMeshClothTemplate.uasset` | **True** | False |
| `CA_Template.uasset` | **True** | False |
| `ClothAssetTemplate.uasset` | **True** | False |
| `DF_EmptyClothAssetTemplate`, `DF_LegacyClothingAssetTemplate`, `DF_ClothSolver`, all Materials/Textures | False | False |

`BindToRootBone` appears in **zero** shipped content assets.

**Why the weights arrive without `TransferSkinWeights`.** `SkeletalMeshImportNode.h:44-45` builds a
DynamicMesh from the MeshDescription, and `ClothGeometryTools.cpp:949-957` (and `:1008-1039`) then
copies the skin weights straight across:

```cpp
const UE::Geometry::FDynamicMeshVertexSkinWeightsAttribute* const SkinWeights = Mesh2D.Attributes() ? Mesh2D.Attributes()->GetSkinWeightsAttribute(FName(...)) : nullptr;
...
SkinWeights->GetValue(MeshVertexIndex, BoneIndices[ClothVertexIndex], BoneWeights[ClothVertexIndex]);
```

The template's own string table contains `VertexWeights`, `DynamicVertices3D`, `KinematicVertices3D`,
`bImportSimMesh`, `bImportRenderMesh`, `bImportSingleSection`, `SectionIndex`, `LODIndex`,
`SkeletalMesh_SIM`, `SkeletalMesh_RENDER` — consistent with that path.

**`TransferSkinWeights` is the node for the *decoupled* case**: cloth authored as a **separate
static mesh** (`DF_StaticMeshClothTemplate` uses `StaticMeshImport_SIM` + `StaticMeshImport_RENDER`
+ `TransferSkinWeights`) or as a parametric outfit fitted to a body (the MetaHuman case in the
forum thread). That is the opposite of this project, whose cloak geometry lives on the character.

**Corroboration `[WEB]`, third-party and labelled as such** — <https://adventuresincausality.com/unreal/unreal-chaos-physics/cloth/>:
*"Import/build the render and simulation meshes… Define skin weights, fixed/kinematic regions,
seam/panel construction, and cloth-to-character mapping. Paint/author constraint masks… Add collision
primitives/physics asset… Configure gravity, wind, animation drive… Build cloth simulation LODs."*
This matches the template-derived order but is **not** Epic, and is cited only as corroboration.

---

## 5. Claim A4 — does the mesh have to reference it? · ❌ REFUTED as self-contained `[LOCAL]`

**No, the cloth asset is not self-contained, and "picked up by the section" is wrong.** It takes
**two** distinct writes, and getting only one produces a file that looks bound and is not.

1. **Membership.** The asset is appended to the mesh's unordered pool:
   `SkeletalMesh.h:2323-2330` → `UFUNCTION(BlueprintSetter) void SetMeshClothingAssets(const TArray<UClothingAssetBase*>&)`.
   Note `:2291-2293`: *"May or may not be in use currently on the mesh. **Ordering not guaranteed**"* —
   membership alone binds nothing.

2. **The actual per-section binding.** A section points into that pool by index, stored on the LOD
   model's section user data. `PersonaMeshDetails.cpp:6948-6953`:

   ```cpp
   //Successful bind so set the SectionUserData
   int32 AssetIndex = INDEX_NONE;
   verify(Mesh->GetMeshClothingAssets().Find(ClothingAsset, AssetIndex));
   OriginalSectionData.CorrespondClothAssetIndex = static_cast<int16>(AssetIndex);
   OriginalSectionData.ClothingData.AssetGuid = ClothingAsset->GetAssetGuid();
   OriginalSectionData.ClothingData.AssetLodIndex = AssetLodIndex;
   ```

   `LODUtilities.cpp:3562` shows the same four-argument call in the LOD-rebuild path, so the binding
   survives LOD regeneration.

### The exact authoring step a human performs

In the **Skeletal Mesh Editor's details panel**, under a category literally named **"Clothing"**:

- `PersonaMeshDetails.cpp:4691` — `DetailLayout.EditCategory("Clothing", FText::GetEmpty(), ECategoryPriority::TypeSpecific);`
- `:5659` — `.Text(LOCTEXT("Clothing", "Clothing"))` — the per-section row label
- `:5666-5674` — an `SClothComboBox` per section, `.OnSelectionChanged(... OnClothingSelectionChanged, ClothComboBoxes.Num()-1, LODIndex, SectionIndex)`, reading its current value from `OnGetClothingComboText(LODIdx, SectionIdx)` (`:6869`, which displays `"{0} - LOD{1}"`), with `"None"` (`:6862`) as the clear option.

So the human action is: **open the skeletal mesh, expand the "Clothing" category, and pick the cloth
asset in the combo box of the specific LOD section that the cloak occupies.** `:6937` then does the
bind; picking `"None"` unbinds (`:6956-6964`).

**Two operational gotchas, both `[LOCAL]`:**
- `:6969-6972` — `IsClothingPanelEnabled()` returns `!GEditor->bIsSimulatingInEditor && !GEditor->PlayWorld`. **The panel is disabled during PIE.** A headless or PIE-driven lane cannot use it.
- `:5205` — `bool bClothSection = Model.Sections[SectionIdx].HasClothingData();` — a section already carrying clothing data is flagged, so the combo knows it is in use.

---

## 6. Claim B5 — surface-aware footsteps in 5.8 · ⚠️ PARTIALLY CONFIRMED

**What is confirmed `[WEB]`** — Epic's own Audio Engine Overview, *Gameplay Audio API → PlaySound
and SpawnSound*:

> *"PlaySound functions: This includes PlaySoundAtLocation, PlaySound2D, PlayDialogue2D, and so on.
> SpawnSound functions: This includes SpawnSoundAtLocation, SpawnSound2D, and Spawn[SoundAttached]…"*

<https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-engine-overview-in-unreal-engine>
(note: the slug is `audio-engine-overview-in-unreal-engine`; `…/audio-engine-overview` returns an
empty SPA shell — round-5-era links of that shape silently yield nothing.)

`GameplayStatics.h:732` `[LOCAL]` gives the real signature:

```cpp
static ENGINE_API void PlaySoundAtLocation(const UObject* WorldContextObject, USoundBase* Sound, FVector Location,
    FRotator Rotation, float VolumeMultiplier = 1.f, float PitchMultiplier = 1.f, float StartTime = 0.f,
    USoundAttenuation* AttenuationSettings = nullptr, USoundConcurrency* ConcurrencySettings = nullptr,
    const AActor* OwningActor = nullptr, const UInitialActiveSoundParams* InitialParams = nullptr);
```

Both `PlaySoundAtLocation` (fire-and-forget, engine-managed component) and an explicit
`UAudioComponent` are legitimate; for one-shot footsteps the former is the idiomatic choice, and it
accepts `USoundConcurrency` — which is exactly Epic's documented footstep mechanism (same page,
*Concurrency Management*: *"for example, a sound designer could choose to … limit the total number of
footsteps"*).

### The three things the brief asked about that do **not** exist

| Candidate | Verdict | Proof `[LOCAL]` |
|---|---|---|
| `USurfaceNoiseInterface` | ❌ **does not exist in 5.8.3** | 0 occurrences of `USurfaceNoiseInterface` across **79 882** `.h` files in `Engine\Source` + `Engine\Plugins`. **Control: the same sweep finds `USoundBase` 189 times.** Also `Engine\Plugins\Runtime\SurfaceNoiseInterface` does not exist. |
| `UFootstepInterface` | ❌ **does not exist in 5.8.3** | same sweep, same control |
| MetaSound Source driven by a `SurfaceType` | ❌ **no such binding exists** | 0 occurrences of `SurfaceType` / `PhysicalMaterial` / `EPhysicalSurface` in **658** MetaSound `.h`/`.cpp` files. **Control: 658 files scanned.** |

**What exists instead** `[LOCAL]`: `UPhysicalMaterial::SurfaceType` — `PhysicalMaterial.h:181`,
`TEnumAsByte<EPhysicalSurface> SurfaceType`, category `PhysicalProperties` — and the resolver
`PhysicalMaterial.h:242`:

```cpp
static PHYSICSCORE_API EPhysicalSurface DetermineSurfaceType(UPhysicalMaterial const* PhysicalMaterial);
```

So **surface awareness is a trace + material lookup, not an engine interface.** There is no stock
footstep abstraction to find.

---

## 7. Claim B6 — is `UAnimNotify_FootPlay` stock? · ❌ REFUTED `[LOCAL]`

**It does not exist in UE 5.8.3.** Authoritative listing — `Engine\Source\Runtime\Engine\Classes\Animation\AnimNotifies\`
contains **exactly 11 headers**:

```
AnimNotify.h                          AnimNotify_PlayParticleEffect.h
AnimNotify_PauseClothingSimulation.h  AnimNotify_PlaySound.h
AnimNotify_ResetClothingSimulation.h  AnimNotify_ResetDynamics.h
AnimNotify_ResumeClothingSimulation.h AnimNotifyState.h
AnimNotifyState_DisableRootMotion.h   AnimNotifyState_TimedParticleEffect.h
AnimNotifyState_Trail.h
```

No `AnimNotify_FootPlay.h`; `Test-Path` on the conventional path returns `False`; the loose sweep in
§6 (0 hits, control 189) finds no `AnimNotify_FootPlay` symbol either. **Three independent
instruments agree.**

**The stock notify that does exist** is `UAnimNotify_PlaySound` (`AnimNotify_PlaySound.h`), display
name `"Play Sound"`. **What it requires on the skeletal mesh:** the sound must be authored **into
the animation asset** as a notify — it is a per-`UAnimSequenceBase` object, not a runtime lookup.
It carries `USoundBase* Sound`, `VolumeMultiplier`, `PitchMultiplier`, `bFollow`, and
`FName AttachName` (*"Socket or bone name to attach sound to"*), and fires from
`Notify(USkeletalMeshComponent*, UAnimSequenceBase*, const FAnimNotifyEventReference&)`.

**Why that route is wrong for this project anyway** — see claim B7: the clips are procedurally
synthesised WAVs selected at runtime by surface, and the antagonist is a full skeletal mesh, so
per-sequence notifies would hard-code the surface and duplicate the variant logic that already
exists in C++. **`UAnimNotify_PlaySound` is not the recommended route here — a distance-gated C++
step detector is.**

---

## 8. Claim B7 — the idiomatic trigger for synthesised footsteps · ✅ CONFIRMED `[LOCAL]`

**The answer is a three-part idiom: distance-gated step detection → surface trace → resolved play.**

All three parts are verified in the engine, and — worth stating plainly — **this project already
implements exactly this**, so claim B7 is a confirmation of shipped code rather than a
recommendation:

| Stage | Engine-side API `[LOCAL]` | Project implementation |
|---|---|---|
| Step detection | — (no engine abstraction) | `GNAudioDirector.cpp:1193` `EmitPlayerFootsteps()`, called from `Tick`; `:1242-1243` compares travel against `Character->GetFootstepIntervalDistance()` (`GNCharacter.h:1076` = 120 cm). **Distance-based, so frame-rate independent** — and `GNCharacter.cpp:357-362` already gates its *noise* event on the same constant. |
| Surface resolve | `PhysicalMaterial.h:242` `DetermineSurfaceType()` | `GNAudioDirector.cpp:1295` `ResolveFootstepSurface()`; `:1323-1324` traces `FootLocation ± (Up 200 cm / Down 400 cm)`; `:1343` calls `UPhysicalMaterial::DetermineSurfaceType(Hit.PhysMaterial.Get())` |
| Map + play | `GameplayStatics.h:732` | `:1346` `SurfaceTypeToFootstepSurface()` maps `SurfaceType1/2/3` → `WetConcrete/Gravel/MetalGrate`, default → `WetConcrete`; `:909` `PlayFootstep()` with pitch/volume jitter and a `MinFootstepIntervalSeconds = 0.20` gate |

Two design details in the project that match Epic's documented guidance and are worth keeping:

- **A trace that hits nothing must still produce a footstep.** `:1356-1357` deliberately maps
  `SurfaceType_Default` to `WetConcrete` *"rather than an error"* — the comments at
  `GNAudioDirector.h:1171-1172` note `DetermineSurfaceType(nullptr)` falls back to
  `GEngineDefaultPhysMaterial`. An un-hit trace must not be a silent step, and in a game where the
  antagonist hunts by sound, silence *is* information.
- **Concurrency, not rate limiting alone.** Epic documents Sound Concurrency as the footstep
  mechanism; the project has both — the 0.20 s gate at `:921` plus the role-lane ring at `:1611-1614`.

⚠️ One honest note: `GNAudioDirector.cpp:1161-1190` is dated **2026-10-06** (lane W8-1) and states
that a scan of all 643 `.uasset` + 4 `.umap` finds `OnFootstepTaken` in **0** of them. So the
step is currently driven from `Tick` inside the director, **not** from the character's
`OnFootstepTaken` BP event. That is a *wiring* observation about the project, not a UE question,
and is outside this lane's remit to adjudicate.

---

## 9. Claim C8 — `SPEAKER_Count` and 7.1 vs 7.1.4 · ✅ CONFIRMED `[LOCAL]`

**`Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h`, in full — the authoritative artifact,
not a paraphrase of a docs page:**

```cpp
enum EAudioSpeakers  : int
{							//	4.0	5.1	6.1	7.1
	SPEAKER_FrontLeft,		//	*	*	*	*
	SPEAKER_FrontRight,		//	*	*	*	*
	SPEAKER_FrontCenter,	//		*	*	*
	SPEAKER_LowFrequency,	//		*	*	*
	SPEAKER_LeftSurround,	//	*	*	*	*
	SPEAKER_RightSurround,	//	*	*	*	*
	SPEAKER_LeftBack,		//			*	*		If there is no BackRight channel, this is the BackCenter channel
	SPEAKER_RightBack,		//				*
	SPEAKER_Count
};
```

**Enumerators (the list the brief asked for), 9 total:** `SPEAKER_FrontLeft`, `SPEAKER_FrontRight`,
`SPEAKER_FrontCenter`, `SPEAKER_LowFrequency`, `SPEAKER_LeftSurround`, `SPEAKER_RightSurround`,
`SPEAKER_LeftBack`, `SPEAKER_RightBack`, `SPEAKER_Count`.

Three things this header proves on its own, better than any doc sentence could:

1. **`SPEAKER_Count` = 8.** The largest valid channel count is 8 = **7.1**.
2. **The trailing comment row is `4.0 5.1 6.1 7.1`** — Epic's own column header names 7.1 as the
   widest layout. There is no height row and no 7.1.4 column.
3. **No height speakers exist.** No `SPEAKER_TopFront`, no `SPEAKER_TopBack`, no fourth dimension.
   **7.1.4 = 12 channels is therefore unreachable as an asset**, which is a stronger and cleaner
   statement than "the platform downmixes it".

`SoundWave.cpp:1787-1789` corroborates the enum is the channel-map authority: for `NumChannels > 2`
it indexes `DefaultChannelOrder[SPEAKER_Count]`.

⚠️ **Separating the two claims the project conflates.** `EAudioSpeakers` governs the **asset's
channel count** (a hard 8-channel ceiling). It does **not** govern the **output** configuration.
`AGENTS.md` currently attributes 7.1.4's impossibility partly to "the engine refuses it / the enum
caps `SPEAKER_Count`". Half of that is right for a different reason than stated: the enum makes 7.1.4
**impossible as a sound asset**, while **7.1 output is reachable** and is a different question.
Round 5 quoted an Epic sentence *"Unreal Audio supports panning for multiple output configurations:
stereo, 5.1, and 7.1"* — **I could not re-verify that sentence this session** (the page is an SPA
and two exact-phrase searches returned 0 against a passing control), so per `AGENTS.md` it stays
**UNVERIFIED / inherited** and should not be quoted as measured. It does not affect the verdict:
the enum above is the stronger evidence either way.

---

## 10. Claim C9 — multichannel is 2D-only · ✅ CONFIRMED `[LOCAL]`

The engine states it in its own error string. `Engine\Source\Runtime\Engine\Private\SoundWave.cpp:4050-4055`:

```cpp
// Sanity check
if (NumChannels > 2 && !WaveInstance->bIsAmbisonics && WaveInstance->GetUseSpatialization() && !WaveInstance->bReportedSpatializationWarning)
{
    static TSet<USoundWave*> ReportedSounds;
    if (!ReportedSounds.Contains(this))
    {
        FString SoundWarningInfo = FString::Printf(TEXT("Spatialization on sounds with channels greater than 2 is not supported. SoundWave: %s"), *GetName());
```

> **"Spatialization on sounds with channels greater than 2 is not supported."**

Notes that matter operationally:
- The exemption is **`bIsAmbisonics`** — ambisonic sources are the documented exception, which is
  why "multichannel ⇒ never spatialised" needs that one carve-out.
- It is a **sanity check**, and the log call at `:4069/:4073` is **`UE_LOGF(LogAudio, Verbose, …)`**.
  ⛔ **At `Verbose` this warning is invisible in a normal log.** A team can ship a 7.1 asset with
  spatialisation on and see *nothing*. That is a real trap and it is worth a line in
  `docs/topic/audio-and-music.md`.
- `SoundWave.cpp:5034-5039`: files with >2 channels also **cannot carry cue points or loop regions**
  (*"Files with a channel count > 2 are not currently supported so new cue points or loop regions
  were not written"*), and the function returns early.

### What it means for a multichannel music bed in a first-person game

A 7.1 bed **cannot be positioned, cannot be a spot emitter, and cannot be spatialised** — it is
forced 2D, i.e. it plays from the listener with no world position. Consequences for this project:

- Music beds and ambience are the *correct* place for multichannel; the TTS voice lines, the 49 SFX
  and the footsteps — which **are** positioned and attenuated in `GNAudioDirector` — **must be
  stereo**. A multichannel voice line would lose its positioning and its attenuation.
- Because the bed is 2D, it cannot duck *by distance* or move with the listener. It is only ever
  "there".
- Combined with `AudioSpeakers.h` (§9), the 44 archived 12-channel WAVs cannot reach this machine's
  output as assets at all, and a 7.1 bed would still not be spatialised even if it could.
- ⚠️ Inherited, **not re-verified this session**: round 5 quoted Epic's *"Multichannel sound sources
  (such as quad, 5.1, and 7.1 sound sources) are only supported for 2D audio."* My local evidence
  (`SoundWave.cpp:4055`) says the same thing in the engine's own voice and is the stronger citation.
  Quote the source line, not the inherited doc sentence.

---

## 11. The three highest-impact corrections

### ① The UE 5.8.3 engine source is installed on this machine — stop paying web-lane prices for engine questions

Round 5 asserted `there is no UE_5.8\Engine\Source` and therefore routed every cloth question to
the public web, landing on mirror-quality answers. **The tree is at `C:\Users\Ignat\UE5.8\UE_5.8`**
and it contains `ChaosClothAsset`, `ChaosClothAssetDataflowNodes`, the whole `Runtime/Engine`, and
Epic's shipped cloth-graph templates. Every claim in this report that mattered was settled there in
one or two greps.

Concretely: A1, A2, C8, C9 became *provable* rather than *quotable*, and B6/B5's three negative
answers became measurable (79 882 headers, control 189) rather than assertions. It also produced a
finding no web page could have given: `BindToRootBone`'s defaults are `bBindSimMesh = true` **and**
`bBindRenderMesh = true`, so it collapses **both** meshes to bone 0 out of the box
(`BindToRootBoneNode.h:25-31`), which is why `ClothGeometryTools.cpp:850-853` writing
`BoneIndices = {0}; BoneWeights = {1.0f}` is the exact failure mode to avoid.

### ② `TransferSkinWeights` is the WRONG node for this project's cloak — and the prior round recommended exactly that

Round 5 concluded *"The correct authoring is a single `TransferSkinWeights` node in the Dataflow
graph."* Epic's own `DF_SkeletalMeshClothTemplate.uasset` **does not contain it**
(`TransferSkinWeights=False`, measured across all 20 shipped cloth `.uasset`s). The skeletal-mesh
path carries skin weights in through `SkeletalMeshImport_v2` →
`ClothGeometryTools.cpp:949-957` → `FDynamicMeshVertexSkinWeightsAttribute::GetValue(...)` →
per-vertex `BoneIndices`/`BoneWeights`.

`TransferSkinWeights` is the **decoupled** path: cloth authored as a separate **static** mesh
(`DF_StaticMeshClothTemplate` = `StaticMeshImport_SIM` + `StaticMeshImport_RENDER` +
`TransferSkinWeights`) or a parametric outfit fitted to a body. Adding it to a cloak section that
already lives on `GN_Grandpa` is at best a no-op and at worst a second, competing weight source.

**This is the correction the blocked engine lane most needs.** For a cloak on a skinned character,
the graph is `SkeletalMeshImport_SIM` + `SkeletalMeshImport_RENDER` → `MergeClothCollections` →
`WeightMap` → sim-config nodes → `ClothAssetTerminal` — and the *hard* part is the A4 binding, not
the graph.

### ③ The binding blocker has a named setter, and it needs **two** writes — not one

`_staging\W6_RECEIPT.md:110-124` concluded that `USkeletalMesh::MeshClothingAssets` is
*"read-only in this build"*, that `set_editor_property` refuses, and that binding *"needs the
Skeletal Mesh Editor's Cloth panel or a C++ change"*. The conclusion is right; the actionable API
was missed.

`SkeletalMesh.h:2296` declares it `VisibleAnywhere` — which is exactly why Python's
`set_editor_property` refuses (no `CPF_Edit`) — **but** the same line declares
`BlueprintSetter = SetMeshClothingAssets`, and `:2323-2324` is:

```cpp
UFUNCTION(BlueprintSetter)
void SetMeshClothingAssets(const TArray<UClothingAssetBase*>& InMeshClothingAssets)
```

So the setter is **Blueprint- and C++-callable**; the "read-only" observation is a property-flag
artefact, not an API wall. And crucially, a C++ or Blueprint write must do **both** halves:

1. `SetMeshClothingAssets(...)` — add to the pool (unordered, `:2291-2293`), **and**
2. `ClothingAsset->BindToSkeletalMesh(Mesh, MeshLodIndex, SectionIndex, AssetLodIndex)`
   (`ClothingAssetBase.h:41`) **plus** write `CorrespondClothAssetIndex` into the LOD model's
   section user data (`PersonaMeshDetails.cpp:6948-6953`).

Doing only (1) yields a file whose name table contains the cloth asset and whose
`CA_GN_Cloak` byte-scan still hits `ChaosClothAsset ×4`, while nothing is bound — **the exact
signature of a false-positive binding receipt.** The panel route is unavailable to automation
anyway: `IsClothingPanelEnabled()` is false under PIE (`:6969-6972`).

---

## 12. What remains UNVERIFIED in this lane

Stated plainly rather than papered over:

1. **The Epic sentence *"Unreal Audio supports panning for multiple output configurations: stereo,
   5.1, and 7.1"*** — inherited from round 5, **not re-verified this session** (SPA + two
   exact-phrase searches returned 0 against a passing control). Immaterial to the verdict;
   `AudioSpeakers.h` is stronger. Do not quote it as measured.
2. **The Epic sentence *"Multichannel sound sources … are only supported for 2D audio"*** — same.
   Superseded by `SoundWave.cpp:4055`.
3. **The official Epic docs wording for "Apply Clothing Asset" / "Create Clothing Asset from Section"**
   that round 5 quoted from the Clothing Tool properties page. `dev.epicgames.com` is an SPA and
   could not be rendered. **However**, this does not weaken A1/A4: the binding function
   (`ClothingAssetBase.h:41`) and the actual panel that performs it (`PersonaMeshDetails.cpp:5659-5674`,
   `:6937`) were both read directly, and the "Clothing Tool properties reference" page describes the
   **legacy** workflow — round 5 itself established that the **Chaos Dataflow Cloth Editor is the
   default cloth editor in 5.8**, which is consistent with this lane's finding that a Dataflow
   template picker, not that panel, is now the entry point (`ClothAssetFactory.cpp:35,51`).
4. **Whether `bImportSingleSection` should be true for a cloak that shares a section with the body.**
   `SkeletalMeshImportNode.h:48-52` offers the choice and the templates ship both flags, but no
   source comment or Epic page states the rule for a *partial-section* garment. **This is a
   design decision, not a fact to look up** — and it is the first thing the engine lane should try.
5. **`UAnimNotify_FootPlay` in Epic's public API reference.** I proved it absent from the 5.8.3
   *source tree* (three instruments). I did **not** reach the API reference page to check whether
   Epic documents a type that does not ship. Given 79 882 headers scanned with a passing control,
   treat "not stock in 5.8.3" as settled and any doc mention as a documentation error.
6. **scrapling was down for the entire session** (`example.com` timed out). Had it been up, the
   Epic API pages would have been cross-checkable in one pass. Worth a retry next wave.

---

## 13. Source list

**`[LOCAL]` — UE 5.8.3 CL 58210709, `C:\Users\Ignat\UE5.8\UE_5.8` (installed 5.8.3 licensee build):**

| Path | Used for |
|---|---|
| `Engine\Build\Build.version` | version proof (5.8.3 / 58210709 / `++UE5+Release-5.8`) |
| `Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothingAssetBase.h` | **A1**, A4 (`:35-41`, `:57-60`) |
| `Engine\Source\Runtime\Engine\Classes\Engine\SkeletalMesh.h` | A4, correction ③ (`:2290-2330`) |
| `Engine\Source\Runtime\PhysicsCore\Public\PhysicalMaterials\PhysicalMaterial.h` | B5, B7 (`:181`, `:242`) |
| `Engine\Source\Runtime\Engine\Classes\Kismet\GameplayStatics.h` | B5 (`:732`) |
| `Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h` | **C8** (whole file) |
| `Engine\Source\Runtime\Engine\Private\SoundWave.cpp` | **C9** (`:4050-4055`, `:1787`, `:5034-5039`) |
| `Engine\Source\Runtime\Engine\Classes\Animation\AnimNotifies\` (11 files) | **B6** |
| `Engine\Source\Runtime\Engine\Classes\Animation\AnimNotifies\AnimNotify_PlaySound.h` | B6 |
| `Engine\Source\Editor\Persona\Private\PersonaMeshDetails.cpp` | A4, ③ (`:4691`, `:5659-5674`, `:6869-6967`) |
| `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\ClothGeometryTools.cpp` | A3, ① (`:529`, `:624-627`, `:820-856`, `:949-957`, `:1008-1039`) |
| `Engine\Plugins\ChaosClothAssetDataflowNodes\...\Public\ChaosClothAsset\TransferSkinWeightsNode.h` | **A2**, A3 (`:62-155`, `:160-165`) |
| `...\Public\ChaosClothAsset\BindToRootBoneNode.h` | ① (`:11`, `:15`, `:25-31`) |
| `...\Public\ChaosClothAsset\SkeletalMeshImportNode.h` | **A3** (`:11-13`, `:30-66`) |
| `...\Public\ChaosClothAsset\SetPhysicsAssetNode.h` | A1 (`:13`, `:18`, `:24`) |
| `...\Private\ChaosClothAsset\SkeletalMeshImportNode.cpp` | A1 (`:202-204`) |
| `...\Private\ChaosClothAsset\CopySimulationToRenderMeshNode.cpp` | A3 ordering trap |
| `Engine\Plugins\ChaosClothAsset\Content\DF_SkeletalMeshClothTemplate.uasset` | **A3** (node table) |
| `Engine\Plugins\ChaosClothAsset\Content\DF_StaticMeshClothTemplate.uasset` | **A3** (the contrast) |
| `Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin`, `...\ChaosClothAssetTools\Private\...\ClothAssetFactory.cpp` | A3 (template picker, `:35`, `:51`) |
| `Engine\Source\Runtime\ClothingSystemRuntimeInterface\…\LODUtilities.cpp` | A4 (`:3562`) |
| `E:\GNight\NightWithGrandpa.uproject` | project enables `ChaosClothAsset` + `ChaosClothAssetDataflowNodes` |
| `E:\GNight\Source\GrandpaNight\GNAudioDirector.cpp` / `.h`, `GNCharacter.h` | **B7** |
| `E:\GNight\_staging\W6_RECEIPT.md` | the blocker being corrected (`:110-124`, `:251`) |

**`[WEB]`:**

| URL | Authority | Used for |
|---|---|---|
| `dev.epicgames.com/documentation/en-us/unreal-engine/audio-engine-overview-in-unreal-engine` | **Epic, primary** | B5 PlaySound/SpawnSound API list |
| `forums.unrealengine.com/t/chaos-cloth-transferskinweights-can-you-exclude-specific-bones-from-influencing-a-region/2747277` | Epic-hosted forum, user report, "5.6-5.8" | A2 corroboration |
| `forums.unrealengine.com/t/tutorial-chaos-cloth-updates-5-8/2729420` | Epic-hosted, **Epic staffer Tim Brakensiek** | *"The Chaos Dataflow Cloth Editor in 5.8 is Production-Ready and is now the default cloth editor"*; `AddCollisionSource`/`RemoveCollisionSource`/`ResetCollisionSources` on the Cloth Component (collision, again) |
| `adventuresincausality.com/unreal/unreal-chaos-physics/cloth/` | **third-party — corroboration only** | A3 authoring sequence |

**Not reachable this session:** all `dev.epicgames.com` documentation *pages* by plain HTTP (SPA);
all scrapling fetchers (tool down). `dev.epicgames.com/community/…` API reference pages — the
`EAudioSpeakers` enum could not be re-read from Epic's API docs; the local header was used instead,
which is the better source for this claim in any case.
