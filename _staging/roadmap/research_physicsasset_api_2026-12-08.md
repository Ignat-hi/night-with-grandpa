# Research: PhysicsAsset authoring API — UE 5.9 (2026-12-08)

Read-only pass. Engine tree `E:\fortnite\UE_5.9` (= `++UE5+Release-5.9`, CL 60738873). No editor
launched, no UBT run, no project file touched. Every engine claim below was read from the local
5.9 tree in this session; every claim about the project was read from the project tree. Web
sources are listed separately and are used only where the local tree cannot answer.

## Summary

Python **can create** a PhysicsAsset with generated bodies/constraints in 5.9
(`unreal.SkeletalMeshEditorSubsystem.create_physics_asset`), but **cannot read or mutate
`SkeletalBodySetups`** — that property is flagless `UPROPERTY(instanced)` and 5.9's Python glue
gates property access on editor/Blueprint flags. `FPhysicsAssetUtils` is **not** in
`Engine/Private/PhysicsEngine` (the brief's path does not exist); it is a **namespace** exported
with `PHYSICSUTILITIES_API` from the Developer module `PhysicsUtilities`, reachable by editor
code transitively through `UnrealEd`. The least-risk unblock is a `WITH_EDITOR` static
`UFUNCTION` in the existing `GrandpaNight` runtime module using Engine headers only — the same
seam the project already ships for cloth (`UGNClothAuthorLibrary`).

## Q1 — Python routes in 5.9

### 1a. Create a PhysicsAsset with bodies: YES

- API: `unreal.SkeletalMeshEditorSubsystem.create_physics_asset(skeletal_mesh, b_set_to_mesh=True, lod_index=0) -> PhysicsAsset`
  — `Engine\Source\Editor\SkeletalMeshEditor\Public\SkeletalMeshEditorSubsystem.h:317-325`
  (`UCLASS(MinimalAPI) USkeletalMeshEditorSubsystem : public UEditorSubsystem`, `:38-40`;
  module macro `SKELETALMESHEDITOR_API`, `:12`). Siblings `is_physics_asset_compatible`
  (`:327-336`), `assign_physics_asset` (`:338-349`).
- Implementation `Engine\Source\Editor\SkeletalMeshEditor\Private\SkeletalMeshEditorSubsystem.cpp:1100-1153`:
  names the asset `"%s_PhysicsAsset"` in the mesh's folder (`:1108`), reuses an existing
  `UPhysicsAsset` of that name (`:1115-1131`), then calls
  `FPhysicsAssetUtils::CreateFromSkeletalMesh(NewPhysicsAsset, SkeletalMesh, NewBodyData, CreationErrorMessage, bSetToMesh)`
  with `NewBodyData.LodIndex = LodIndex` only (`:1136-1139`).
- Defaults therefore come from `FPhysAssetCreateParams`
  (`Engine\Source\Developer\PhysicsUtilities\Public\PhysicsAssetUtils.h:44-63`):
  `MinBoneSize = 20.0f`, `GeomType = EFG_Sphyl`, `bCreateConstraints = true`,
  `bBodyForAll = false`, `bDisableCollisionsByDefault = true`, `LodIndex = 0`.
- This is exactly what `_staging\build\rebuild_physics_v2.py:934` already calls. Creation is
  **not** the blocker.

### 1b. Append/populate individual `SkeletalBodySetups`: NO exposed route

- The property is `UPROPERTY(instanced) TArray<TObjectPtr<USkeletalBodySetup>> SkeletalBodySetups;`
  with **no** specifiers — `Engine\Source\Runtime\Engine\Classes\PhysicsEngine\PhysicsAsset.h:212-213`;
  `ConstraintSetup` is the same shape (`:219-220`).
- Python's export/access policy is flag-based: `PyGenUtil::ShouldExportProperty`
  (`Engine\Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyGenUtil.h:1260-1261`)
  and the comment at `:1266-1278` — `PythonReadOnly`/`PythonReadWrite` metadata is "only valid
  on a property with none of the editor/Blueprint flags"; the access checks "require the
  editor/Blueprint flags". Neither applies here.
- `UPhysicsAsset` exposes **no** BlueprintCallable add-body function. Its script-facing surface
  is the editor-only constraint getters at `PhysicsAsset.h:392-411`; the public `ENGINE_API`
  helpers (`:299-382`) are query/maintenance only (`FindBodyIndex`, `FindConstraintIndex`,
  `GetBodyIndicesBelow`, `CalcAABB`, `Disable/EnableCollision`, `UpdateBodySetupIndexMap`,
  `UpdateBoundsBodiesArray`, …). None creates a body or generates from a mesh.
- `unreal.new_object(unreal.SkeletalBodySetup, outer=pa)` would create an object, but there is
  no exposed mutator to insert it into the instanced array (inference from the absent API, not
  a measured failure).
- Measured history, and it matters which way it reads: in **5.8** plain attribute access
  **worked** — `_staging\blender\physics_apply_ue_v2.py:398,437,449` enumerated bodies via
  `phys.skeletal_body_setups`, and `_staging\blender\out\physics_apply_report.json:50` records
  `GENERATED 19 bodies`. In 5.8 only `get_editor_property` failed
  (`_staging\build\v43_physassign.json:11-12`). In **5.9 both channels fail** (`AttributeError`;
  `Failed to find property 'skeletal_body_setups'`). So this is a **5.9 binding regression**, not
  a limit that was always there.

### 1c. UNVERIFIED candidate: subobject access by name

Body and constraint subobjects are created **unnamed**:
`NewObject<USkeletalBodySetup>(PhysAsset, NAME_None, RF_Transactional)`
(`PhysicsAssetUtils.cpp:111`) and `NewObject<UPhysicsConstraintTemplate>(PhysAsset, NAME_None, …)`
(`:1642`) — i.e. the engine's usual `SkeletalBodySetup_0..N` / `PhysicsConstraintTemplate_0..M`
suffixes. Their `AggGeom` (`Engine\Source\Runtime\Engine\Classes\PhysicsEngine\BodySetup.h:158-159`,
`EditAnywhere`) and `DefaultInstance` (`:287-288`, `EditAnywhere`) **are** script-editable.
So `unreal.load_object(pa, "SkeletalBodySetup_0")` + property writes is a conceivable pure-Python
reshape path. **UNVERIFIED and not testable in this lane** (needs the editor): whether 5.9's
Python resolves instanced subobjects through `load_object`, and whether array order matches bone
order (it need not — `bone_name` would have to be read per object). Treat as a lead, not a plan.

## Q2 — `FPhysicsAssetUtils` from a game/plugin module

**Location.** The brief's path
`Engine\Source\Runtime\Engine\Private\PhysicsEngine\PhysicsAssetUtils.h` **does not exist** in
5.9. The real pair is
`Engine\Source\Developer\PhysicsUtilities\Public\PhysicsAssetUtils.h` and
`…\Private\PhysicsAssetUtils.cpp`. It is a **namespace**, not the old struct:
`namespace FPhysicsAssetUtils` at header `:147`, closing at cpp `:1716`.

**Exports are `PHYSICSUTILITIES_API`, never `ENGINE_API`.** Exact signatures:

- `:159 bool CreateFromSkeletalMesh(UPhysicsAsset* PhysicsAsset, USkeletalMesh* SkelMesh, const FPhysAssetCreateParams& Params, FText& OutErrorMessage, bool bSetToMesh = true, bool bShowProgress = true);`
- `:250 int32 CreateNewBody(UPhysicsAsset* const PhysAsset, const FName InBodyName, const FPhysAssetCreateParams& Params);`
- `:233 int32 CreateNewConstraint(UPhysicsAsset* PhysAsset, FName InConstraintName, UPhysicsConstraintTemplate* InConstraintSetup = NULL);`
- Also exported: `CreateCollisionFromBone` `:177-180`, `CreateCollisionFromBones` `:192`,
  `CreateCollisionsFromBones` `:204`, `GenerateSkinnedTriangleMesh` `:216`, `WeldBodies` `:223`,
  `DestroyConstraint` `:241`, `DestroyBody` `:258`, `RecreateBody` `:268`,
  `CanCreateConstraints` `:273`.

**Reachability.** `UnrealEd` publicly depends on `PhysicsUtilities`
(`Engine\Source\Editor\UnrealEd\UnrealEd.Build.cs:97`), so any **editor** module already in
UnrealEd's dependency graph can include the public header and link the exports.
`PhysicsUtilities.Build.cs:10-27`: public `Core, CoreUObject, Engine, PhysicsCore, Chaos`;
private `MeshUtilitiesCommon, MeshUtilitiesEngine, GeometryCore`; **no `Type` line**.
For a **game (Runtime) module** the honest answer is: it would have to add `PhysicsUtilities`
to its own deps, and (a) the project's `GNModuleBoundaryTests.cpp:368-371` defines forbidden as
`Type != TEXT("Runtime")` while classifying modules by `Engine/Source/<Category>/` folder
(`:199-220`) — `Source/Developer/*` is Developer; and (b) whether UBT's *default* module type
for `PhysicsUtilities` makes it legal in a Shipping target is **UNVERIFIED** (`ModuleRules.cs`
was not present at the expected local path; do not infer the default).

**`PhysicsAsset.h` has no creation helper.** Public `ENGINE_API` functions `:299-382` are the
query/maintenance set above. Nothing generates bodies from a mesh. So there is no
"stay in Engine headers and call the sanctioned generator" route.

## Q3 — least-risk C++ route (recommendation)

**Recommended: Option A — a `WITH_EDITOR` static `UFUNCTION(BlueprintCallable)` on a
`UBlueprintFunctionLibrary` inside the existing `GrandpaNight` runtime module**, using Engine
headers only, modeled on `UGNClothAuthorLibrary`
(`Source\GrandpaNight\GNClothCollectionAuthor.h:236-278`; described as "consumed only by editor
Python and by Tests/GNClothAssetTests.cpp" in `GrandpaNight.Build.cs:207-210`).

- Python does step 1 (`create_physics_asset` → 19 default bodies, 18 constraints, correct
  import-equivalent defaults). C++ does step 2 only: read `pa->SkeletalBodySetups` (public,
  `PhysicsAsset.h:212-213`), match by `BoneName`, write `AggGeom` / `DefaultInstance` /
  `CollisionReponse`, and return a receipt struct. That is exactly what the 5.8 Python script
  did, with no new module and no Developer dependency.
- The runtime module already compiles against these headers today:
  `Tests\GNNThreatCollisionTests.cpp:1357-1391` iterates `SkeletalBodySetups` and reads
  `BoneName`, `CollisionReponse`, `AggGeom.GetElementCount()`.
- It passes `GNModuleBoundaryTests` (Engine is Runtime; nothing new enters either dependency
  list — `GrandpaNight.Build.cs:177-210` records why `UnrealEd` was removed for Shipping).
- If body *creation* in C++ is ever needed, it is ~20 lines to mirror
  `CreateNewBodyAtIndexInternal` (`PhysicsAssetUtils.cpp:109-131`: `NewObject` → `CTF_UseSimpleAsComplex`
  → `PhysType_Default` → `BoneName` → assign → `UpdateBodySetupIndexMap` / `UpdateBoundsBodiesArray`
  → `DisableCollision` against every existing body), using only public `ENGINE_API` helpers.

**Option B (only if `FPhysAssetCreateParams` fidelity is required): a separate Editor-type
project module** with `PhysicsUtilities` in its dependency list, added to
`NightWithGrandpa.uproject` Modules and to `GrandpaNightEditor.Target.cs:20`
(`ExtraModuleNames`). Costs a `.uproject` edit and a new module; `GNModuleBoundaryTests` parses
only `Source/GrandpaNight/GrandpaNight.Build.cs` (`:381-403`), so a sibling module is probably
ungated — **UNVERIFIED**, do not rely on it.

**Rejected: copying the declarations into the project.** The header defines `UENUM`/`USTRUCT`
(`FPhysAssetCreateParams`, generated.h include), so a copy collides at UHT with the engine's own
type names; and every symbol is `PHYSICSUTILITIES_API`, so the copy still fails to link unless
`PhysicsUtilities` is a dependency — at which point the copy bought nothing.

## Contradictions

1. **"`CreateNewConstraint` appends a new joint every time."** Stated in
   `_staging\build\rebuild_physics_v2.py:23-24` and `_staging\roadmap\design_physicsasset.md:457-474`,
   used as the reason never to call `create_physics_asset` twice. 5.9 source says otherwise:
   `CreateNewConstraint` first returns an existing index via `PhysAsset->FindConstraintIndex(InConstraintName)`
   (`PhysicsAssetUtils.cpp:1631-1635`), which compares `DefaultInstance.JointName`
   (`Engine\Source\Runtime\Engine\Private\PhysicsEngine\PhysicsAsset.cpp:470`); `CreateNewBody`
   likewise returns the existing body (`:1664-1668`). Recorded, not silently resolved: the
   dedupe is keyed on the **name**, so re-running generation over the same bone-named constraints
   should dedupe — but end-to-end regeneration semantics are **UNVERIFIED**. Do not treat
   "never call twice" as a proven safety invariant; treat it as untested caution.

## Missing evidence

- 5.9 Python API documentation does not exist publicly: the 5.9 URL
  (`…/python-api/class/SkeletalMeshEditorSubsystem?application_version=5.9`) 302-redirects to
  `/documentation/404`. The function list is confirmed from the 5.9 **header**, not from docs.
- `unreal.load_object` subobject route (1c): untestable without launching the editor.
- UBT default `ModuleType` and whether `PhysicsUtilities` can be linked into a Shipping target:
  `ModuleRules.cs` not found at the expected local path.
- Whether `GNModuleBoundaryTests` would scan a new sibling project module (Option B): its parser
  reads only the one Build.cs path.
- No packaged/editor run was performed in this lane, so *any* runtime Python behaviour above is
  inference from the API surface plus the blocked lane's own measured failure messages.

## Sources

- Kept: `Engine\Source\Developer\PhysicsUtilities\Public\PhysicsAssetUtils.h` + `Private\PhysicsAssetUtils.cpp`
  (local 5.9 tree) — the authoritative answer for Q2 and for creation semantics.
- Kept: `Engine\Source\Editor\SkeletalMeshEditor\{Public,Private}\SkeletalMeshEditorSubsystem.*`
  — the exact Python-callable creation API and its parameter flow.
- Kept: `Engine\Source\Runtime\Engine\Classes\PhysicsEngine\PhysicsAsset.h` and `BodySetup.h`
  — property flags and the public helper surface.
- Kept: `PythonScriptPlugin\Private\PyGenUtil.h` — the flag rule that explains the 5.9 failure.
- Kept: `Engine\Source\Editor\UnrealEd\UnrealEd.Build.cs` — `PhysicsUtilities` public dependency
  and the non-editor-target build exception.
- Kept (corroboration): Epic Python API 5.6 page for `SkeletalMeshEditorSubsystem`
  https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SkeletalMeshEditorSubsystem?application_version=5.6
  — same three functions; used only because the 5.9 page is a 404.
- Kept (corroboration, community): `ChiR24/Unreal_mcp`, `McpSkeletonPhysicsAssets.cpp` — comment
  "UE 5.7 ships PhysicsAssetUtils.h in Developer/PhysicsUtilities (a public dependency of
  UnrealEd); earlier versions ship it in UnrealEd itself", plus a live `FPhysicsAssetUtils::CreateFromSkeletalMesh`
  call. Matches the 5.9 tree.
- Kept (corroboration, old layout): `windystrife/UnrealEngine_NVIDIAGameWorks` mirror,
  `Engine/Source/Editor/UnrealEd/Public/PhysicsAssetUtils.h` — confirms the pre-5.7 location.
- Rejected/deprioritized: search-engine result pages (DDG anti-bot, Bing RSS unrelated, Mojeek
  403, grep.app 429) — no snippet was used as evidence.
- Rejected: the brief's `Runtime\Engine\Private\PhysicsEngine\PhysicsAssetUtils.h` — the file does
  not exist in 5.9; every conclusion that depended on it was re-derived from the real path.

## Recommended next step for the build lane

Do **not** spend another round on `create_physics_asset` alone, and do **not** add
`PhysicsUtilities` to `GrandpaNight.Build.cs` — the project's own boundary test forbids it and
Shipping would carry the risk. Add one `WITH_EDITOR` static `UFUNCTION` to the existing
`GrandpaNight` module (new file pair, e.g. `GNPhysicsAssetAuthor.h/.cpp`, `UCLASS` modeled
verbatim on `UGNClothAuthorLibrary`), taking the `UPhysicsAsset*` plus the design's per-bone
shape table and writing `AggGeom`/`DefaultInstance`/`CollisionReponse` by bone name. Python then
becomes: `create_physics_asset(mesh, True, 0)` → call the library → save. That keeps the 19-body
generation in the engine's own code (`CreateFromSkeletalMesh`, identical defaults to FBX import),
keeps the reshape in code that can actually see the array, and leaves the build graph unchanged.
Before writing it, have the lane re-run `create_physics_asset` once and dump the resulting body
count from **C++** (a test or a log line), because the current 5.9 evidence that it produces 19
bodies is inherited from the 5.8 report, not measured on 5.9.
