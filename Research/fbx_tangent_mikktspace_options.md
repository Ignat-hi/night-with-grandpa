# FBX / OBJ tangent & MikkTSpace import options — UE 5.8.3 (CL 58210709)

**Scope of evidence.** Every `file:line` below was read directly out of the installed engine tree at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\`.
Engine identity confirmed from `Engine/Build/Build.version`: `5.8.3`, `Changelist 58210709`, `BranchName ++UE5+Release-5.8`.
All paths below are relative to `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\`.

**Read-only research.** No editor, no MCP, no build, no project files were touched. One file created: this one.

---

## 1. Where the "degenerate tangent bases" warning is emitted, and what actually triggers it

The warning is emitted by the **static mesh build**, not by the FBX importer. Three separate messages exist; the
string reported in this project ("contains near-zero binormals, degenerate tangent bases…") is a **paraphrase /
concatenation** of two of them. The literal format strings are:

| Literal engine string | file:line |
|---|---|
| `"{Meshname} has degenerate tangent bases which will result in incorrect shading. {Options} {MikkTSpace}"` | `Runtime/Engine/Private/StaticMeshBuild.cpp:562` |
| `"{Meshname} has some nearly zero normals which can create some issues. (Tolerance of {Tolerance})"` | `Runtime/Engine/Private/StaticMeshBuild.cpp:586` |
| `"{Meshname} has some nearly zero tangents which can create some issues. (Tolerance of {Tolerance})"` | `Runtime/Engine/Private/StaticMeshBuild.cpp:607` |
| `"{Meshname} has some nearly zero bi-normals which can create some issues. (Tolerance of {Tolerance})"` | `Runtime/Engine/Private/StaticMeshBuild.cpp:629` |
| `"1E-4"` (the `Tolerance` argument) | `Runtime/Engine/Private/StaticMeshBuild.cpp:580` |
| `"Consider enabling Recompute Tangents in the mesh's Build Settings."` | `Runtime/Engine/Private/StaticMeshBuild.cpp:560` |
| `"MikkTSpace relies on tangent bases and may result in mesh corruption, consider disabling this option."` | `Runtime/Engine/Private/StaticMeshBuild.cpp:561` |

### Trigger conditions, exactly

Detector: `static bool HasBadNTB(UStaticMesh*, bool& bZeroNormals, bool& bZeroTangents, bool& bZeroBinormals)`
— `Runtime/Engine/Private/StaticMeshBuild.cpp:40-79`. It iterates every vertex of every LOD's
`StaticMeshVertexBuffer` (`StaticMeshBuild.cpp:49-53`).

| Flag | Condition | file:line |
|---|---|---|
| `bZeroTangents` | `TangentX.IsNearlyZero(UE_KINDA_SMALL_NUMBER)` | `Runtime/Engine/Private/StaticMeshBuild.cpp:59-62` |
| `bZeroBinormals` | `TangentY.IsNearlyZero(UE_KINDA_SMALL_NUMBER)` | `Runtime/Engine/Private/StaticMeshBuild.cpp:63-66` |
| `bZeroNormals` | `TangentZ.IsNearlyZero(UE_KINDA_SMALL_NUMBER)` | `Runtime/Engine/Private/StaticMeshBuild.cpp:67-70` |
| **return value** (`bBadTangents`) | `(TangentX - TangentZ).IsNearlyZero(1.0f / 255.0f)` | `Runtime/Engine/Private/StaticMeshBuild.cpp:71-74` |

The return value is the **hard gate**: `return bBadTangents;` — `Runtime/Engine/Private/StaticMeshBuild.cpp:78`.
So the "degenerate tangent bases" message at `:562` only appears when **at least one vertex has `TangentX ≈ TangentZ`
within 1/255** (i.e. tangent frame axis collapsed onto the normal).

Additional gating conditions before anything is printed:

- Only when render data actually changed: `if (bHasRenderDataChanged)` where
  `bHasRenderDataChanged = GetRenderData()->DerivedDataKey != ExistingDerivedDataKey` —
  `Runtime/Engine/Private/StaticMeshBuild.cpp:544-546`. A no-op rebuild prints nothing.
- The `:562` message additionally requires `bZeroTangents || bZeroBinormals` —
  `Runtime/Engine/Private/StaticMeshBuild.cpp:553`. This is why the bi-normal message is the useful discriminator.
- The "MikkTSpace … consider disabling" clause is appended only when
  `SourceModelLOD0.BuildSettings.bUseMikkTSpace && (bRecomputeTangents || bRecomputeNormals)` —
  `Runtime/Engine/Private/StaticMeshBuild.cpp:556`.
- Logged as `Display` under `FApp::IsUnattended()`, else `Warning` —
  `Runtime/Engine/Private/StaticMeshBuild.cpp:564-571` (and `:588-595`, `:609-616`, `:631-638`).
- **The build "validator" that surfaced this in the import dialog is a `Build()`-time check, not an import-time one.**
  Confirmed: the only emitters of the string "degenerate tangent bases" in the whole engine source tree are
  `StaticMeshBuild.cpp:38` (doc comment) and `StaticMeshBuild.cpp:562`.

---

## 2. Every import option that affects tangent / UV0 generation

**Important structural fact for 5.8.3:** the flags named in the brief as "`FbxMeshImportUI` members" are **mostly
not on `UFbxImportUI` any more**. `UFbxImportUI` is only a *container*; the tangent-relevant settings live on
`UFbxMeshImportData` / `UFbxStaticMeshImportData` and are flattened into the plain struct
`FBXImportOptions`. Verified absences (exhaustive grep over `Engine/Source`):

| Flag asked about | Status in UE 5.8.3 | Evidence |
|---|---|---|
| `bComputeNormals` | **Not an import option.** Only exists as a MeshUtilities/skeletal build flag; the static-mesh equivalent is `bRecomputeNormals` | `Editor/UnrealEd/Private/SkinWeightsUtilities.cpp:321`, `Developer/MeshUtilities/Public/MeshUtilities.h:225` |
| `bComputeTangents` | **Not an import option.** Same; equivalent is `bRecomputeTangents` | `Editor/UnrealEd/Private/SkinWeightsUtilities.cpp:322`, `Developer/MeshUtilities/Public/MeshUtilities.h:225` |
| `bImportTangents` | **Does not exist.** Replaced by `NormalImportMethod` + `ShouldImportTangents()` | `Editor/UnrealEd/Public/FbxImporter.h:221-224` |
| `bUseLegacyAsbimportPaths` | **Does not exist anywhere in the engine source** (grep: 0 hits) | — |
| `bFlipUVs` | **Does not exist anywhere in the engine source** (grep: 0 hits). Y-flip is hard-coded | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:927`, and `:758` |
| `bGenerateLightmapUVs` | Exists | `Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:45` |
| `bRemoveDegenerates` | Exists | `Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:35` |
| `bConvertScene` | Exists, but on the **asset** base class, not `UFbxImportUI` | `Editor/UnrealEd/Classes/Factories/FbxAssetImportData.h:44`; runtime copy `Editor/UnrealEd/Public/FbxImporter.h:129` |

### Canonical option tables

**A. `FBXImportOptions` — the flat enumeration actually consumed by the importer**
`Editor/UnrealEd/Public/FbxImporter.h:116-224`

- `Editor/UnrealEd/Public/FbxImporter.h:136` — `EFBXNormalImportMethod NormalImportMethod`
- `Editor/UnrealEd/Public/FbxImporter.h:137` — `EFBXNormalGenerationMethod::Type NormalGenerationMethod`
- `Editor/UnrealEd/Public/FbxImporter.h:138` — `bool bComputeWeightedNormals`
- `Editor/UnrealEd/Public/FbxImporter.h:147` — `bool bRemoveDegenerates`
- `Editor/UnrealEd/Public/FbxImporter.h:150` — `bool bGenerateLightmapUVs`
- `Editor/UnrealEd/Public/FbxImporter.h:129` — `bool bConvertScene`
- `Editor/UnrealEd/Public/FbxImporter.h:216-219` — `ShouldImportNormals()`: true iff
  `NormalImportMethod == FBXNIM_ImportNormals || == FBXNIM_ImportNormalsAndTangents`
- `Editor/UnrealEd/Public/FbxImporter.h:221-224` — `ShouldImportTangents()`: true iff
  `NormalImportMethod == FBXNIM_ImportNormalsAndTangents`

**B. `EFBXNormalImportMethod`** — `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:10-17`
`FBXNIM_ComputeNormals` (:13) / `FBXNIM_ImportNormals` (:14) / `FBXNIM_ImportNormalsAndTangents` (:15)

**C. `EFBXNormalGenerationMethod`** — `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:19-29`
`BuiltIn` (:25) / `MikkTSpace` (:27)

**D. `UFbxMeshImportData`** — `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:61`

- `:79` `NormalImportMethod` — `config`, `AdvancedDisplay`, `ImportType="Mesh|GeoOnly"`, **no `OBJRestrict`**
- `:83` `NormalGenerationMethod` — `config`, `AdvancedDisplay`, `ImportType="Mesh|GeoOnly"`, **no `OBJRestrict`**
- `:86-87` `bComputeWeightedNormals` — `config`, **`OBJRestrict = "true"`** ⇒ hidden for OBJ
- `:74` `bImportMeshLODs` — **`OBJRestrict = "true"`**
- `:90-91` `bReorderMaterialToFbxOrder` — **`OBJRestrict = "true"`**
- `:60` class specifier `config=EditorPerProjectUserSettings` ⇒ settable project-wide in
  `Config/DefaultEditorPerProjectUserSettings.ini`

**E. `UFbxStaticMeshImportData`** — `Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:17`

- `:35` `bRemoveDegenerates` — no `OBJRestrict` (has `ReimportRestrict="true"`) ⇒ **available for OBJ**
- `:38` `bBuildReversedIndexBuffer` — no `OBJRestrict` ⇒ available
- `:42` `bBuildNanite` — no `OBJRestrict` ⇒ available
- `:45` `bGenerateLightmapUVs` — no `OBJRestrict` ⇒ **available for OBJ**
- `:26-27`, `:30-31`, `:48-49`, `:52-53` — vertex colour / convex hull / auto-collision: all `OBJRestrict="true"`

**F. What `OBJRestrict="true"` actually does** — grey-out, not removal:
`Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:1281-1284`
```
if(bIsObjImport && InProperty->GetBoolMetaData(TEXT("OBJRestrict")))
{
    bIsMutable = false;
}
```

**G. `FMeshBuildSettings`** — the per-asset build-side struct, `Runtime/Engine/Classes/Engine/EngineTypes.h:2942`

- `:2948` `bUseMikkTSpace` — `EditAnywhere, BlueprintReadWrite, Category=BuildSettings`
- `:2952` `bRecomputeNormals`
- `:2956` `bRecomputeTangents`
- `:2960` `bComputeWeightedNormals`
- `:2964` `bRemoveDegenerates`
- `:2972` `bUseHighPrecisionTangentBasis`
- `:2976` `bUseFullPrecisionUVs`
- `:2983` `bGenerateLightmapUVs`
- `:3036-3044` defaults: `bUseMikkTSpace(true)`, `bRecomputeNormals(true)`, `bRecomputeTangents(true)`,
  `bComputeWeightedNormals(false)`, `bRemoveDegenerates(true)`
- ⚠ **Engine doc-comment bug worth knowing:** the comment above `bUseMikkTSpace` at `EngineTypes.h:2946` reads
  *"If true, degenerate triangles will be removed"* — a copy/paste from `bRemoveDegenerates` at `:2962`. The field
  actually toggles the tangent-space generator (see §3). Do not trust that comment.
- `FSkeletalMeshBuildSettings` mirror: `Runtime/Engine/Classes/Engine/EngineTypes.h:3096`, fields `:3102/:3106/:3110`,
  defaults `:3168-3172`.

**H. Where import options become build settings** — `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp`

- `:2055` `SrcModel.BuildSettings.bRemoveDegenerates = ImportOptions->bRemoveDegenerates;`
- `:2056` `bBuildReversedIndexBuffer`
- `:2057` `bRecomputeNormals = (ImportOptions->NormalImportMethod == FBXNIM_ComputeNormals);`
- `:2058` `bRecomputeTangents = (ImportOptions->NormalImportMethod != FBXNIM_ImportNormalsAndTangents);`
- `:2059` `bUseMikkTSpace = …` (see §3)
- `:2060` `bComputeWeightedNormals`
- `:2065-2070` `bGenerateLightmapUVs` + `DstLightmapIndex = FirstOpenUVChannel`
- `:2091-2098` re-import path re-patches the same fields into `ExistingBuildSettings`

**I. UV / UV0 handling** — `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp`

- `:185` `struct FFBXUVs` — the FBX UV-set collector
- `:205-262` constructor: enumerates `lLayer->GetUVSetCount()` / `GetUVSets()`, dedups by name, reorders
  `UVChannel_N` sets, then `:262` `UniqueUVCount = UVSets.Num();`
- `:211-218` unnamed UV sets are synthesised as `UVmap_<N>`
- `:293-294` caches `UVReferenceMode` / `UVMappingMode` per set
- `:305` warns and discards UV channels beyond `MAX_MESH_TEXTURE_COORDS_MD`
- `:311-320` `FindLightUVIndex()` — locates a set literally named `LightMapUV`
- `:327-357` `ComputeUVIndex(UVLayerIndex, ControlPointIndex, FaceCornerIndex)` — the eByControlPoint /
  eByPolygonVertex / eByPolygon resolution
- `:710-718` channel-count synthesis — **critical, see §5**
- `:916-929` per-vertex-instance UV write; `:927` `FinalUVVector.Y = 1.f - UVVector[1];` (hard-coded flip)
- `:1168-1195` per-triangle UV index resolution
- `:1926-1927` `FirstOpenUVChannel = (GetNumChannels() >= MAX_MESH_TEXTURE_COORDS_MD) ? 1 : GetNumChannels()`

---

## 3. Is MikkTSpace forced? Is there a switch?

### Answer: **MikkTSpace is NOT unconditionally forced. There are three real switches, and no console variable.**

**(a) Import-level switch — `EFBXNormalGenerationMethod::BuiltIn`**
`Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:25` (`BuiltIn`) vs `:27` (`MikkTSpace`).
The assignment into the build settings is a plain conditional expression, not a hard-coded `true`:

`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2059`
```cpp
SrcModel.BuildSettings.bUseMikkTSpace = (ImportOptions->NormalGenerationMethod == EFBXNormalGenerationMethod::MikkTSpace) && (!ImportOptions->ShouldImportNormals() || !ImportOptions->ShouldImportTangents());
```
Setting `NormalGenerationMethod = BuiltIn` makes this `false`. The default is `MikkTSpace` —
`Editor/UnrealEd/Private/Fbx/FbxMeshImportData.cpp:14`.

**(b) Build-level switch — `FMeshBuildSettings::bUseMikkTSpace`**, and the call site is explicitly conditional.
Enclosing function: `FStaticMeshUtilityBuilder::GatherSourceMeshesPerLOD` at
`Developer/MeshUtilities/Private/MeshUtilities.cpp:2533`.

`Developer/MeshUtilities/Private/MeshUtilities.cpp:2589-2605`
```cpp
uint32 TangentOptions = ETangentOptions::BlendOverlappingNormals;                     // :2589
if (SrcModel.BuildSettings.bRemoveDegenerates)
{
    TangentOptions |= ETangentOptions::IgnoreDegenerateTriangles;                       // :2593
}

//MikkTSpace should be use only when the user want to recompute the normals or tangents otherwise should always fallback on builtin
if (SrcModel.BuildSettings.bUseMikkTSpace && (SrcModel.BuildSettings.bRecomputeNormals || SrcModel.BuildSettings.bRecomputeTangents))  // :2597
{
    ComputeTangents_MikkTSpace(RawMesh, OverlappingCorners, TangentOptions);           // :2599
}
else
{
    ComputeTangents(RawMesh, OverlappingCorners, TangentOptions);                       // :2603
}
```
So: unchecking **either** "Use MikkTSpace Tangent Space" **or** "Recompute Tangents" **or** "Recompute Normals"
in the mesh's build settings takes the built-in path. This is the opposite of "unconditional".

**(c) Per-asset UI checkboxes** — see §6.

**No engine/config switch exists beyond the above.** Specifically:
- `UNormalCalculationMethod` — **does not exist** in UE 5.8.3 (grep over all of `Engine/Source`: 0 hits).
- `EMikkTSpaceTargetSpace` / `MikkTSpaceTargetSpace` — **does not exist** (grep: 0 hits).
- `MikkTSpaceLibrary` — **no such symbol exists.** The third-party lib is a plain static lib:
  `ThirdParty/MikkTSpace/MikkTSpace.build.cs`, `ThirdParty/MikkTSpace/inc/mikktspace.h`,
  `ThirdParty/MikkTSpace/lib/Win64/VS2017/MikkTSpace.lib`.
- **No console variable.** Exhaustive sweep of `Engine/Source/{Runtime,Developer,Editor}` for
  `TAutoConsoleVariable|FAutoConsoleVariableRef|FAutoConsoleCommand` mentions of `Mikk`/`Tangent` returns
  only GPU-skin-cache, hair-strand, sequencer and Chaos-tangential cvars — none of which touch static-mesh
  tangent generation. `UNVERIFIED` only in the sense that this is a negative result from a source grep; no
  binary was disassembled to double-check for a hidden cvar.

**All MikkTSpace call sites in the engine (complete list of files that reference it):**
`Runtime/Engine/Classes/Engine/EngineTypes.h`, `Runtime/Engine/Private/SkinnedAssetCommon.cpp`,
`Runtime/Engine/Private/StaticMesh.cpp`, `Runtime/Engine/Private/StaticMeshBuild.cpp`,
`Runtime/Experimental/GeometryCollectionEngine/Private/GeometryCollection/GeometryCollectionEngineConversion.cpp`,
`Runtime/GeometryCore/Private/DynamicMesh/MeshTangents.cpp`,
`Runtime/StaticMeshDescription/{Private/StaticMeshOperations.cpp,Public/StaticMeshOperations.h}`,
`Runtime/Core/Public/UObject/ObjectVersion.h`, `Runtime/Datasmith/DatasmithCore/Private/DatasmithMeshSerialization.cpp`,
`Developer/MeshBuilder/Private/{MeshDescriptionHelper.cpp,SkeletalMeshBuilder.cpp}`,
`Developer/MeshDescriptionOperations/{Private/MeshDescriptionOperations.cpp,Public/MeshDescriptionOperations.h}`,
`Developer/MeshMergeUtilities/Private/MeshMergeHelpers.cpp`,
`Developer/MeshUtilities/{Private/MeshUtilities.cpp,Private/MeshUtilitiesPrivate.h,Public/MeshUtilities.h}`,
`Developer/NaniteBuilder/Private/NaniteBuilder.cpp`,
`Developer/SkeletalMeshUtilitiesCommon/{Private/LODUtilities.cpp,Private/StaticToSkeletalMeshConverter.cpp,Public/LODUtilities.h}`,
`Editor/Persona/Private/PersonaMeshDetails.{cpp,h}`,
`Editor/StaticMeshEditor/Private/StaticMeshEditorTools.{cpp,h}`,
`Editor/UnrealEd/Classes/Factories/{FbxMeshImportData.h,FbxSceneImportOptionsStaticMesh.h}`,
`Editor/UnrealEd/Private/Factories/EditorFactories.cpp`,
`Editor/UnrealEd/Private/Fbx/{FbxMeshImportData.cpp,FbxSceneImportOptionsStaticMesh.cpp,FbxSkeletalMeshImport.cpp,FbxStaticMeshImport.cpp,SFbxSceneOptionWindow.cpp}`,
`Editor/UnrealEd/Private/{FbxMeshUtils.cpp,SkinWeightsUtilities.cpp}`

**Notable second Mikk path (skeletal, not our case but worth knowing):**
`Developer/NaniteBuilder/Private/NaniteBuilder.cpp:232` `SMikkTSpaceInterface MikkTInterface;`
`:241` `SMikkTSpaceContext MikkTContext;`
`:247` `ensureMsgf(false, TEXT("MikkTSpace tangent generation is not supported on this platform."));`
`Developer/NaniteBuilder/NaniteBuilder.Build.cs:30` `AddEngineThirdPartyPrivateStaticDependencies(Target, "MikkTSpace");`

**Secondary Mikk branches (not static-mesh import):**
- `Editor/UnrealEd/Private/FbxMeshUtils.cpp:86` — rebuilds `ImportOptions->NormalGenerationMethod` from
  `SourceModel.BuildSettings.bUseMikkTSpace`
- `Editor/UnrealEd/Private/FbxMeshUtils.cpp:711` — Interchange / scene-import equivalent of `FbxStaticMeshImport.cpp:2059`
- `Editor/UnrealEd/Private/Factories/EditorFactories.cpp:6481` — legacy editor-factory re-import
- `Editor/UnrealEd/Private/Fbx/FbxSkeletalMeshImport.cpp:1930-1932`, `:2594`, `:4887-4889`
- `Developer/MeshUtilities/Private/MeshUtilities.cpp:4608-4668` — generated-LOD path
  (`FStaticMeshBuilder` equivalent, `RecomputeTangentsAndNormalsForRawMesh`)
- `Developer/MeshUtilities/Private/MeshUtilities.cpp:3556`, `:3914`, `:4001` — skeletal build
- `Developer/MeshUtilities/Private/MeshUtilities.cpp:5266-5268` — generic `FMeshUtilities` entry point

---

## 4. The OBJ import path and its tangents-relevant flags

### There is **no** `ImportObj` in UE 5.8.3. OBJ is handled by the same `UFbxFactory` / `FbxStaticMeshImport` path as FBX.

Evidence:
- `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:53` — `Formats.Add(TEXT("obj;OBJ Static meshes"));`
  (the `.obj` extension is registered on `UFbxFactory`)
- `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:320-324` — `bIsObjFormat = FString(Type).Equals(TEXT("obj"), IgnoreCase)`
- `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:370` — that flag is passed into `GetImportOptions(…)`
- `Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:90` — `GetImportOptions(…, bool bIsObjFormat, …)` signature
- `Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:141` — `ImportUI->bIsObjImport = bIsObjFormat;`
- `Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:267` — `.IsObjFormat( bIsObjFormat )` into the option window
- `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:1281` — the `OBJRestrict` grey-out
- Static-mesh entry points: `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:171`
  (`UnFbx::FFbxImporter::ImportStaticMesh`) and `:1699`
  (`UnFbx::FFbxImporter::ImportStaticMeshAsSingle`), reached from
  `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:146`, `:499`, `:566`, `:582`
- Option population for the static-mesh case: `Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:434-436`
  (and `:433` for `bImportStaticMeshLODs`)

### OBJ-relevant tangent flags actually reachable

| Flag | Reachable for OBJ? | Evidence |
|---|---|---|
| `UFbxMeshImportData::NormalImportMethod` | **Yes** (no `OBJRestrict`) | `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:79` |
| `UFbxMeshImportData::NormalGenerationMethod` | **Yes** (no `OBJRestrict`) | `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:83` |
| `UFbxStaticMeshImportData::bRemoveDegenerates` | **Yes** | `Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:35` |
| `UFbxStaticMeshImportData::bGenerateLightmapUVs` | **Yes** | `Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:45` |
| `UFbxStaticMeshImportData::bBuildReversedIndexBuffer` | Yes (not tangent-relevant) | `…FbxStaticMeshImportData.h:38` |
| `UFbxAssetImportData::bConvertScene` | Yes (not tangent-relevant) | `Editor/UnrealEd/Classes/Factories/FbxAssetImportData.h:44` |
| `UFbxMeshImportData::bComputeWeightedNormals` | **No** — greyed out for OBJ | `…FbxMeshImportData.h:86` + `FbxFactory.cpp:1281` |
| `bImportMeshLODs`, `bReorderMaterialToFbxOrder` | **No** — greyed out for OBJ | `…FbxMeshImportData.h:74`, `:90` |

`UNVERIFIED`: which component actually parses the OBJ text. There is **no** UE-side OBJ text parser left in the
source tree (no `ObjFile*.cpp`, no `FObjFile`, no `ImportObj`), and `UnFbx::FFbxImporter` is the only reader
reached. That the Autodesk FBX SDK 2020.2 (`ThirdParty/FBX/2020.2/`) contains the ASCII/OBJ reader was **not
verified** — the SDK is present as headers + prebuilt libs only, and its `lib` was not disassembled.

---

## 5. Can an OBJ with **no** `vt` at all produce valid tangents?

### Answer: the importer **synthesizes** a UV0 channel filled with a constant `(0,0)`, and from there the
### **built-in** generator still yields a valid, non-degenerate frame. The **Mikk** generator does not.

**Step 1 — UV0 is forced to exist.**
`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:708-718`
```cpp
int32 ExistingUVCount = VertexInstanceUVs.GetNumChannels();

int32 NumUVs = FMath::Max(FBXUVs.UniqueUVCount, ExistingUVCount);
NumUVs = FMath::Min<int32>(MAX_MESH_TEXTURE_COORDS_MD, NumUVs);
// At least one UV set must exist.
// @todo: this needn't be true; we should be able to handle zero UV channels
NumUVs = FMath::Max(1, NumUVs);

//Make sure all Vertex instance have the correct number of UVs
VertexInstanceUVs.SetNumChannels( NumUVs );
MeshDescription->SetNumUVChannels(NumUVs);
```
With zero `vt`, `FFBXUVs::UniqueUVCount == 0` (`…FbxStaticMeshImport.cpp:262`, fed by `:205-221`), so
`NumUVs` becomes 1 — a synthesized channel. The engine's own `@todo` at `:713` admits this is a workaround.

**Step 2 — nothing writes into it, so every UV is `(0,0)`.**
`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:915-930`
```cpp
//UVs attributes
for (int32 UVLayerIndex = 0; UVLayerIndex < FBXUVs.UniqueUVCount; UVLayerIndex++)   // :916  -> 0 iterations
{
    FVector2f FinalUVVector(0.0f, 0.0f);                                           // :918
    …
}
```
The loop body never executes when `UniqueUVCount == 0`, so the registered UV0 channel keeps the attribute
default `FVector2f(0,0)` for every vertex instance — a **constant, fully degenerate UV set**.
Second, independent `(0,0)` fallback in the vertex writer: `Developer/MeshUtilities/Private/MeshUtilities.cpp:2285-2292`
(`Vertex.UVs[i] = FVector2f(0.0f, 0.0f);` at `:2291`).

**Step 3 — the built-in generator survives that; Mikk does not.**
Built-in: `Developer/MeshUtilities/Private/MeshUtilities.cpp:1304` `static void ComputeTangents(…)`
→ `:1325-1333` `ComputeTriangleTangents` → `:1209-1248` → `:1238`
`CalculateTriangleTangentInternal(…)` → defined at `MeshUtilities.cpp:166-240`:
- `:190-195` builds `ParameterToTexture` from the (all-zero) UVs ⇒ its determinant is 0
- `:197` `if (!FMath::IsNearlyZero(ParameterToTexture.Determinant()))` ⇒ **false**
- `:205-225` falls into the **Duff & Frisvad (2017, JCGT) branch**, which *"construct[s] a consistent tangent
  from a single normal vector"* — producing non-zero `OutTangents[0]` / `[1]` from the face normal alone
  (`:214-215` and `:222-223`), plus `OutTangents[2] = Normal` at `:227`

Mikk: `Developer/MeshUtilities/Private/MeshUtilities.cpp:2097-2154`
`ComputeTangents_MikkTSpace` — the degenerate UV array is handed straight to `genTangSpaceDefault(&MikkTContext)`
at `MeshUtilities.cpp:2153` with `MikkTContext.m_bIgnoreDegenerates = bIgnoreDegenerateTriangles;` at `:2152`.
There is **no equivalent fallback in UE's Mikk adapter** (`MikkGetTexCoord` at `:1724-1730` just returns
`InUVs[...]`).

**Step 4 — but the build does not even skip, because of a safety net.**
`Developer/MeshUtilities/Private/MeshUtilities.cpp:2569-2570`
```cpp
bool bRecomputeNormals  = SrcModel.BuildSettings.bRecomputeNormals  || RawMesh.WedgeTangentZ.Num() != NumWedges;
bool bRecomputeTangents = SrcModel.BuildSettings.bRecomputeTangents || RawMesh.WedgeTangentX.Num() != NumWedges || RawMesh.WedgeTangentY.Num() != NumWedges;
```
This is inside `FStaticMeshUtilityBuilder::GatherSourceMeshesPerLOD` (`MeshUtilities.cpp:2533`), reached from
`SrcModel.LoadRawMesh(RawMesh)` at `:2553`. If a file supplies no tangents, the wedge arrays are the wrong size
and recomputation is forced regardless of the import flags. Same pattern in the sibling paths:
`MeshUtilities.cpp:4629-4630` and `MeshUtilities.cpp:3980-3981`.

**Conclusion for §5:** a no-`vt` OBJ **can** produce valid tangents — but only on the built-in path. The
degenerate-warning + black-shard symptom is specific to the Mikk branch
(`MeshUtilities.cpp:2597-2599`), which is also exactly what the engine's own warning text says at
`Runtime/Engine/Private/StaticMeshBuild.cpp:561`. Marking the black-shard **visual** symptom as
`UNVERIFIED` — I did not render anything; only the code paths are proven.

---

## 6. Regenerating tangents on an already-imported static mesh

### 6a. No console command exists

Exhaustive grep of `Engine/Source/{Runtime,Developer,Editor}` for
`FAutoConsoleCommand*` whose identifier contains `Tangent`: **0 results**. The only tangent-named cvars are
GPU skin cache (`CVarGPUSkinCacheRecomputeTangents`, `CVarRecomputeTangentsParallelDispatch`,
`CVarGPUSkinNumTangentIntermediateBuffers`), hair (`r.HairStrands.MaterialCompaction.TangentThreshold`), and
sequencer interpolation. None affect static-mesh tangent generation.

### 6b. Editor UI — Static Mesh Editor → Build Settings panel

`Editor/StaticMeshEditor/Private/StaticMeshEditorTools.cpp`, class `FMeshBuildSettingsLayout`
(declared `Editor/StaticMeshEditor/Private/StaticMeshEditorTools.h:195-217`):

| Control | Row construction | Getter | Setter |
|---|---|---|---|
| "Recompute Normals" | `StaticMeshEditorTools.cpp:588-603` | `:958-961` | `:1063-1073` |
| **"Recompute Tangents"** | `StaticMeshEditorTools.cpp:606-620` | `:963-966` | `:1076-1086` |
| **"Use MikkTSpace Tangent Space"** | `StaticMeshEditorTools.cpp:622-637` | `:968-971` | `:1090-1095` |
| "Compute Weighted Normals" | `StaticMeshEditorTools.cpp:640-654` | — | — |
| "Remove Degenerates" | `StaticMeshEditorTools.cpp:656-672` | — | — |
| "Use High Precision Tangent Basis" | `StaticMeshEditorTools.cpp:691-706` | — | — |
| "Generate Lightmap UVs" | `StaticMeshEditorTools.cpp:742-…` | — | — |

This is exactly the panel the engine's warning message points at
(`Runtime/Engine/Private/StaticMeshBuild.cpp:560` and `:561`).

### 6c. Python / Blueprint — `UStaticMeshEditorSubsystem`

`Editor/StaticMeshEditor/Public/StaticMeshEditorSubsystem.h`:

- `:80-81` `GetLodBuildSettings(UStaticMesh*, int32 LodIndex, FMeshBuildSettings& OutBuildOptions)` —
  `UFUNCTION(BlueprintCallable, Category = "Editor Scripting | StaticMesh")`
- `:89-90` `SetLodBuildSettings(UStaticMesh*, int32 LodIndex, const FMeshBuildSettings& BuildOptions)` —
  `UFUNCTION(BlueprintCallable, Category = "Editor Scripting | StaticMesh")` — **this is the API to flip Mikk off
  on an existing asset and force a rebuild**
  Implementation `Editor/StaticMeshEditor/Private/StaticMeshEditorSubsystem.cpp:547`:
  - `:578` `StaticMesh->Modify();`
  - `:583` `LODModel.BuildSettings = BuildOptions;`
  - `:586` `StaticMesh->PostEditChange();`  ⇒ triggers a full rebuild
- `:477-478` `SetGenerateLightmapUVs(UStaticMesh*, bool)` (`ScriptName = "SetGenerateLightmapUv"`)
- `:500-501` `GetNumUVChannels`
- `:509-510` `AddUVChannel(UStaticMesh*, int32 LodIndex)` — impl `StaticMeshEditorSubsystem.cpp:2097-2125`
  (`:2118-2122` caps at `MAX_MESH_TEXTURE_COORDS_MD`, `:2124` `StaticMesh->AddUVChannel(LODIndex)`)
- `:519-520` `InsertUVChannel`, `:529-530` `RemoveUVChannel`
- `:542-543` `GeneratePlanarUVChannel(UStaticMesh*, LodIndex, UVChannelIndex, Position, Orientation, Tiling)`
- `:555-556` `GenerateCylindricalUVChannel(...)`
- `:568-569` `GenerateBoxUVChannel(UStaticMesh*, LodIndex, UVChannelIndex, Position, Orientation, Size)`

### 6d. DDC invalidation is automatic — no manual purge needed

`Runtime/Engine/Private/StaticMesh.cpp:3633-3645`
```cpp
static void SerializeBuildSettingsForDDC(FArchive& Ar, FMeshBuildSettings& BuildSettings)
{
    …
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bRecomputeNormals);    // :3636
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bRecomputeTangents);   // :3637
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bUseMikkTSpace);       // :3638
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bComputeWeightedNormals); // :3639
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bRemoveDegenerates);   // :3640
    FArchive_Serialize_BitfieldBool(Ar, BuildSettings.bGenerateLightmapUVs); // :3645
    …
}
```
Because `bUseMikkTSpace` and `bRecomputeTangents` are part of the DDC key, changing them changes
`DerivedDataKey`, which is exactly the comparison the warning is gated on
(`Runtime/Engine/Private/StaticMeshBuild.cpp:544`). Skeletal-mesh mirror:
`Runtime/Engine/Private/SkinnedAssetCommon.cpp:125-143` (`bRecomputeNormals` `:129`, `bRecomputeTangents`
`:130`, `bUseMikkTSpace` `:131`).

---

## Table: option / flag → path → file:line → what it controls → reachability

| Option / flag | Full C++ path | file:line | What it controls | Editor UI? |
|---|---|---|---|---|
| `EFBXNormalImportMethod` (enum) | `UnrealEd::FbxMeshImportData.h` | `Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:10-17` | Import-vs-compute source of normals/tangents | Yes (enum editor) |
| `FBXNIM_ComputeNormals` | ″ | `…FbxMeshImportData.h:13` | `bRecomputeNormals = true` | Yes |
| `FBXNIM_ImportNormals` | ″ | `…FbxMeshImportData.h:14` | `ShouldImportNormals()=true`, `ShouldImportTangents()=false` | Yes |
| `FBXNIM_ImportNormalsAndTangents` | ″ | `…FbxMeshImportData.h:15` | `ShouldImportTangents()=true` → Mikk off, recompute off | Yes |
| `EFBXNormalGenerationMethod` (namespace) | `UnrealEd::FbxMeshImportData.h` | `…FbxMeshImportData.h:19-29` | Mikk vs built-in | Yes (enum editor) |
| `BuiltIn` | ″ | `…FbxMeshImportData.h:25` | **Disables Mikk** | Yes |
| `MikkTSpace` | ″ | `…FbxMeshImportData.h:27` | Enables Mikk (default) | Yes |
| `NormalImportMethod` (UPROPERTY) | `UFbxMeshImportData` | `…FbxMeshImportData.h:78-79` | serialized import option | **Yes**, incl. OBJ (no `OBJRestrict`) |
| `NormalGenerationMethod` (UPROPERTY) | `UFbxMeshImportData` | `…FbxMeshImportData.h:82-83` | **the Mikk on/off import switch** | **Yes**, incl. OBJ |
| `bComputeWeightedNormals` (import) | `UFbxMeshImportData` | `…FbxMeshImportData.h:86-87` | area+angle weighted normals | **No for OBJ** (`OBJRestrict`) |
| `bImportMeshLODs` | `UFbxMeshImportData` | `…FbxMeshImportData.h:74-75` | LODs from file | No for OBJ |
| `bRemoveDegenerates` (import) | `UFbxStaticMeshImportData` | `…FbxStaticMeshImportData.h:33-35` | drop degenerate tris; also sets `IgnoreDegenerateTriangles` | **Yes** |
| `bGenerateLightmapUVs` (import) | `UFbxStaticMeshImportData` | `…FbxStaticMeshImportData.h:44-45` | build-time lightmap UV generation | **Yes** |
| `bBuildReversedIndexBuffer` | `UFbxStaticMeshImportData` | `…FbxStaticMeshImportData.h:37-38` | double index buffer | Yes |
| `bBuildNanite` | `UFbxStaticMeshImportData` | `…FbxStaticMeshImportData.h:41-42` | Nanite mesh; gates `bRemoveDegenerates` via `EditCondition` | Yes |
| `bConvertScene` (asset) | `UFbxAssetImportData` | `Editor/UnrealEd/Classes/Factories/FbxAssetImportData.h:44` | FBX→UE axis conversion (affects UV handedness) | Yes |
| `bConvertScene` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:129` | ″ | n/a |
| `NormalImportMethod` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:136` | flat copy consumed by importer | n/a |
| `NormalGenerationMethod` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:137` | ″ | n/a |
| `bComputeWeightedNormals` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:138` | ″ | n/a |
| `bRemoveDegenerates` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:147` | ″ | n/a |
| `bGenerateLightmapUVs` (runtime) | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:150` | ″ | n/a |
| `ShouldImportNormals()` | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:216-219` | derived predicate | n/a |
| `ShouldImportTangents()` | `FBXImportOptions` | `Editor/UnrealEd/Public/FbxImporter.h:221-224` | derived predicate | n/a |
| import defaults | `UFbxMeshImportData` ctor | `Editor/UnrealEd/Private/Fbx/FbxMeshImportData.cpp:13-15` | `ComputeNormals` + `MikkTSpace` + weighted=true | n/a |
| Mikk grey-out rule | `UFbxMeshImportData::CanEditChange` | `Editor/UnrealEd/Private/Fbx/FbxMeshImportData.cpp:30-36` | disables Mikk/weighted when importing N+T | n/a |
| `bRecomputeNormals` assignment | `ImportStaticMeshAsSingle` | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2057` | import option → build setting | n/a |
| `bRecomputeTangents` assignment | ″ | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2058` | ″ | n/a |
| **`bUseMikkTSpace` assignment** | ″ | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2059` | **import → build Mikk switch** | n/a |
| re-import re-patch | `RestoreExistingMeshSettings` path | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2091-2098` | re-import overwrites existing build settings | n/a |
| **`bUseMikkTSpace` (build)** | `FMeshBuildSettings` | `Runtime/Engine/Classes/Engine/EngineTypes.h:2948` | per-asset Mikk switch (default `true` at `:3037`) | **Yes** (Build Settings panel) |
| `bRecomputeNormals` (build) | `FMeshBuildSettings` | `…EngineTypes.h:2952` (default `true` `:3038`) | discard file normals | Yes |
| `bRecomputeTangents` (build) | `FMeshBuildSettings` | `…EngineTypes.h:2956` (default `true` `:3039`) | discard file tangents | Yes |
| `bRemoveDegenerates` (build) | `FMeshBuildSettings` | `…EngineTypes.h:2964` (default `true` `:3041`) | also sets `IgnoreDegenerateTriangles` | Yes |
| `bGenerateLightmapUVs` (build) | `FMeshBuildSettings` | `…EngineTypes.h:2983` | lightmap UV gen | Yes |
| `bUseHighPrecisionTangentBasis` | `FMeshBuildSettings` | `…EngineTypes.h:2972` (default `false` `:3043`) | 16-bit vs 8-bit tangent storage | Yes |
| **`Mikk vs built-in call site** | `FStaticMeshUtilityBuilder::GatherSourceMeshesPerLOD` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:2597-2604` | **the conditional dispatch** | n/a |
| recompute safety net | ″ | `Developer/MeshUtilities/Private/MeshUtilities.cpp:2569-2570` | forces recompute when wedge tangents missing | n/a |
| `ETangentOptions` | `FMeshUtilities` flags | `Developer/MeshUtilities/Public/MeshUtilities.h:45` (`UseMikkTSpace = 0x4`) | bit flags | n/a |
| `ComputeTangents` (built-in) | `MeshUtilities` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:1304`, `:1641` | per-triangle + fan-face frame | n/a |
| `CalculateTriangleTangentInternal` | `MeshUtilities` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:166-240` | **Duff & Frisvad fallback at `:205-225`** | n/a |
| `ComputeTangents_MikkTSpace` | `MeshUtilities` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:2097-2154` (`genTangSpaceDefault` `:2153`) | Mikk invocation | n/a |
| UV0 synthesis | `FFbxImporter::ImportMesh` | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:714`, `:717-718` | forces ≥1 UV channel | n/a |
| UV write loop (skipped when no vt) | ″ | `Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:916-929` | leaves UV = (0,0) | n/a |
| `ComputeNumTexCoords` | `MeshUtilities` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:1000-1013` | counts real UV channels | n/a |
| UV (0,0) fallback in vertex writer | `BuildStaticMeshVertex` | `Developer/MeshUtilities/Private/MeshUtilities.cpp:2285-2292` | second degenerate-UV guard | n/a |
| `AddUVChannel` | `UStaticMeshEditorSubsystem` | `Editor/StaticMeshEditor/Public/StaticMeshEditorSubsystem.h:509-510`; impl `…/Private/StaticMeshEditorSubsystem.cpp:2097-2125` | add empty UV channel | **Python/BP only** |
| `GeneratePlanarUVChannel` | ″ | `…StaticMeshEditorSubsystem.h:542-543` | generate real planar UVs | **Python/BP only** |
| `GenerateCylindricalUVChannel` | ″ | `…StaticMeshEditorSubsystem.h:555-556` | generate real cylindrical UVs | **Python/BP only** |
| `GenerateBoxUVChannel` | ″ | `…StaticMeshEditorSubsystem.h:568-569` | generate real box UVs | **Python/BP only** |
| `GetLodBuildSettings` | ″ | `…StaticMeshEditorSubsystem.h:80-81` | read build settings | **Python/BP only** |
| **`SetLodBuildSettings`** | ″ | `…StaticMeshEditorSubsystem.h:89-90`; impl `…/Private/StaticMeshEditorSubsystem.cpp:547`, `:583`, `:586` | **set build settings + `PostEditChange()` rebuild** | **Python/BP only** |
| DDC key includes tangent settings | `SerializeBuildSettingsForDDC` | `Runtime/Engine/Private/StaticMesh.cpp:3633-3645` | auto DDC invalidation | n/a |
| OBJ registered on `UFbxFactory` | `UFbxFactory` ctor | `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:53` | OBJ → FBX path | n/a |
| OBJ flag detection | `UFbxFactory::FactoryCreateFile` | `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:320-324` | `bIsObjFormat` | n/a |
| `bIsObjImport` set | `GetImportOptions` | `Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:141` | drives `OBJRestrict` grey-out | n/a |
| `OBJRestrict` enforcement | `UFbxImportUI::CanEditChange` | `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:1281-1284` | greys out per-OBJ-hidden props | n/a |

---

## PRACTICAL FIX RECOMMENDATION

**Root cause, as proven from source.** The OBJ has no `vt`, so `FBXUVs.UniqueUVCount == 0`
(`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:262`) and the importer registers a **synthesized, constant
`(0,0)` UV0** (`:714`, `:717-718`, `:916-929`). The default import leaves
`bUseMikkTSpace = true` (`Editor/UnrealEd/Private/Fbx/FbxMeshImportData.cpp:14`; assignment at
`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:2059`), so the build dispatches to Mikk
(`Developer/MeshUtilities/Private/MeshUtilities.cpp:2597-2599`), which is handed the degenerate UVs with no
fallback (`:2153`). The built-in path *does* have a fallback for exactly this input
(`Developer/MeshUtilities/Private/MeshUtilities.cpp:205-225`, Duff & Frisvad) — which is why the engine's own
warning tells you to disable Mikk (`Runtime/Engine/Private/StaticMeshBuild.cpp:561`).

Ranked best-first. **Option 0 is the actual correct fix**; 1–3 are mitigation.

### 0. (BEST) Give the OBJ real UVs and real `s`/`vn`, so none of this machinery matters

- Emit `vt` (a planar/triplanar UV per face is entirely sufficient — the engine does not need non-overlapping
  UVs, only a non-degenerate one per triangle) and emit `s 1` smoothing groups, plus `vn` if you want your own
  normals.
- Why: it removes the root condition. The per-triangle determinant test at
  `Developer/MeshUtilities/Private/MeshUtilities.cpp:197` then succeeds, the normal path at `:202-203` runs,
  and Mikk becomes safe (Mikk is the industry-standard generator and gives the best normal-map results).
- Cost: change only the Python exporter in `_staging/geo/`; no UE re-plumbing.

### 1. If you must import no-UV OBJs: turn Mikk OFF, in this order of preference

1a. **Per-asset, Python (best procedural route):**
```python
sm = unreal.load_asset('/Game/.../SM_FactoryShelf')
bs = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) \
        .get_lod_build_settings(sm, 0)
bs.use_mikk_t_space = False          # FMeshBuildSettings::bUseMikkTSpace
bs.recompute_tangents = True         # FMeshBuildSettings::bRecomputeTangents
bs.recompute_normals = True          # FMeshBuildSettings::bRecomputeNormals
bs.remove_degenerates = True         # FMeshBuildSettings::bRemoveDegenerates
unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem) \
     .set_lod_build_settings(sm, 0, bs)   # -> PostEditChange() -> rebuild + new DDC key
```
  API: `Editor/StaticMeshEditor/Public/StaticMeshEditorSubsystem.h:80-81` (get) and `:89-90` (set);
  impl `Editor/StaticMeshEditor/Private/StaticMeshEditorSubsystem.cpp:547`, `:583`, `:586`.
  DDC invalidation is automatic: `Runtime/Engine/Private/StaticMesh.cpp:3638` is in the DDC key.
  *`UNVERIFIED`: the exact Python property spelling `use_mikk_t_space` — the C++ member is `bUseMikkTSpace` and
  the UHT name-stripping rule for `b` prefixes is standard, but I did not enumerate the generated Python API on
  disk. Verify with `dir(unreal.MeshBuildSettings)` before relying on it; the C++ route is certain.*

1b. **Per-asset, editor UI:** Static Mesh Editor → Build Settings → uncheck
  "Use MikkTSpace Tangent Space" (`Editor/StaticMeshEditor/Private/StaticMeshEditorTools.cpp:622-637`, setter
  `:1090-1095`), keep "Recompute Tangents" checked (`:606-620`, `:1076-1086`).

1c. **Import-time, for every future import:** in the import dialog set
  `NormalGenerationMethod = BuiltIn` (`Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:83`; value
  `BuiltIn` at `:25`). This is **available for OBJ** (no `OBJRestrict`; contrast `bComputeWeightedNormals` at
  `:86` which is hidden for OBJ per `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:1281`).
  Via Python: set `unreal.FbxImportUI.static_mesh_import_data.normal_generation_method` before `import_asset_tasks`.
  It is also a `config` property on a `config=EditorPerProjectUserSettings` class
  (`Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:60`, `:82`), so it can be pinned project-wide in
  `Config/DefaultEditorPerProjectUserSettings.ini` under
  `[/Script/UnrealEd.FbxStaticMeshImportData] NormalGenerationMethod=BuiltIn`.
  *`UNVERIFIED`: the ini section-path spelling for a `config=EditorPerProjectUserSettings` class on an
  `Instanced` sub-object — plausible but not confirmed on disk.*

**Do NOT use `NormalImportMethod = ImportNormalsAndTangents` as the fix.** It does disable Mikk (via the `&&`
clause at `…FbxStaticMeshImport.cpp:2059`) and it greys the Mikk option out
(`Editor/UnrealEd/Private/Fbx/FbxMeshImportData.cpp:30-36`), but it also sets `bRecomputeTangents = false`
(`…FbxStaticMeshImport.cpp:2058`). The build will then recompute anyway via the safety net at
`Developer/MeshUtilities/Private/MeshUtilities.cpp:2570` — but only because the file supplies no tangents. It
couples your fix to an accident.

### 2. Generate real UVs in-editor on the already-broken asset (procedural, no re-export)

```python
s  = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
s.add_uv_channel(sm, 0)                                   # StaticMeshEditorSubsystem.h:509-510
s.generate_planar_uv_channel(sm, 0, 1, unreal.Vector(0,0,2000), unreal.Rotator(-90,0,0), unreal.Vector2D(1,1))
s.generate_box_uv_channel(sm, 0, 1, unreal.Vector(0,0,0), unreal.Rotator(0,0,0), unreal.Vector(600,600,400))
```
  API: `…StaticMeshEditorSubsystem.h:509-510` (`AddUVChannel`, impl `…/Private/StaticMeshEditorSubsystem.cpp:2097-2125`),
  `:542-543` (`GeneratePlanarUVChannel`), `:555-556` (`GenerateCylindricalUVChannel`),
  `:568-569` (`GenerateBoxUVChannel`).
  Do this **before** or **together with** 1a — with real UVs, Mikk becomes safe again.
  *`UNVERIFIED`: these three are `BlueprintCallable` and I confirmed the C++ signatures, but not the generated
  Python argument packing for `FVector`/`FRotator`/`FVector2D` by-value parameters.*

### 3. Non-tangent mitigations that do NOT fix tangents (listed so they are not mistaken for a fix)

- `bGenerateLightmapUVs` (`Editor/UnrealEd/Classes/Factories/FbxStaticMeshImportData.h:45`,
  applied at `…FbxStaticMeshImport.cpp:2065-2070`) writes into the **first open** channel
  (`FirstOpenUVChannel`, `…FbxStaticMeshImport.cpp:1926-1927`, `:2068`) — i.e. **UV1**, not UV0. It does not
  rescue a degenerate UV0.
- `bRemoveDegenerates` (`…FbxStaticMeshImportData.h:35`) only sets
  `ETangentOptions::IgnoreDegenerateTriangles` (`Developer/MeshUtilities/Private/MeshUtilities.cpp:2590-2594`),
  which becomes `MikkTContext.m_bIgnoreDegenerates` (`:2152`). It skips *degenerate triangles*, not a degenerate
  UV parameterisation.
- `bComputeWeightedNormals` is **greyed out for OBJ** anyway
  (`Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:86` + `Editor/UnrealEd/Private/Fbx/FbxFactory.cpp:1281`).
- No console command exists (§6a). No DDC purge is needed (§6d).

### Verification loop for the fix

1. Re-run the build; the three messages at `Runtime/Engine/Private/StaticMeshBuild.cpp:562`, `:607`, `:629`
   must all be absent from the log.
2. `Runtime/Engine/Private/StaticMeshBuild.cpp:546` gates the warning on
   `GetRenderData()->DerivedDataKey != ExistingDerivedDataKey` — so a silent rebuild can hide a still-broken
   mesh. Force a real settings change (or a DDC purge) so the comparison actually flips.
3. Confirm per-asset `bUseMikkTSpace` is `False` and `bRecomputeTangents`/`bRecomputeNormals` are `True` via
   `GetLodBuildSettings` (`Editor/StaticMeshEditor/Public/StaticMeshEditorSubsystem.h:80-81`).

---

## UNVERIFIED items (explicit)

1. **The literal warning text quoted in the brief** — `"Mesh SM_FactoryShelf contains near-zero binormals,
   degenerate tangent bases…"` — does **not** exist as a single string in the engine source. The three real
   strings are `StaticMeshBuild.cpp:562`, `:607`, `:629`. Treat the brief's wording as a paraphrase/concatenation.
2. **Black triangular shards as the visual symptom.** Only the code paths are proven here. I did not render,
   did not open the editor, did not read the project's import log. Causal link = inference.
3. **Which component parses the OBJ text.** No UE-side OBJ parser exists in 5.8.3 source; the FBX SDK 2020.2
   headers/libs are present but the SDK was not inspected for an ASCII/OBJ reader.
4. **Python property names** (`use_mikk_t_space`, `get_editor_subsystem`, argument packing for
   `GeneratePlanarUVChannel`) — C++ signatures verified, generated Python API not enumerated on disk.
5. **The `Config/DefaultEditorPerProjectUserSettings.ini` section path** for pinning
   `NormalGenerationMethod=BuiltIn`.
6. **`UNVERIFIED` by absence-of-evidence:** no cvar/command to toggle Mikk. Established by exhaustive source grep
   over `Engine/Source/{Runtime,Developer,Editor}` only; no binary inspection was performed.
7. `EngineTypes.h:2946` — the doc comment on `bUseMikkTSpace` is factually wrong (copy-paste of
   `bRemoveDegenerates`). Reported as an engine bug, not as a citation of intent; the field's real effect is
   proven by `MeshUtilities.cpp:2597`.
