# BSP builder brush: permanent deletion in UE 5.8.3

**Date:** 2026-09-29 · **Lane:** read-only research · **Engine:** UE 5.8.3 (`++UE5+Release-5.8`)
**Source tree:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`

---

## 0. Bottom line

**Persistent deletion of the BSP builder brush is IMPOSSIBLE in the editor, by design.**
It is not a tool bug and not a `save_assets` bug.

`UWorld::InitWorld` unconditionally calls `UWorld::RepairDefaultBrush()`, which re-spawns a
**256 cm cube** whenever the default brush is missing:

- `Engine/Source/Runtime/Engine/Private/World.cpp:2305-2314` — `RepairDefaultBrush()` + the comment
  that names the exact bug class: *"It was possible in earlier builds to accidentally delete the
  default brush of sublevels so we simply spawn a new one if we encounter it missing."*
- `Engine/Source/Runtime/Engine/Private/World.cpp:2330` — `constexpr float HalfSize = 128.0f;` → the 256 cm cube.
- `Engine/Source/Runtime/Engine/Private/World.cpp:2571-2572` — `#if WITH_EDITOR` / `RepairDefaultBrush();`,
  inside `UWorld::InitWorld` (which begins at `World.cpp:2414`). **Runs on every editor world init.**
- Second call site: `Engine/Source/Runtime/Engine/Private/WorldPartition/WorldPartitionLevelHelper.cpp:554`.
- Declaration: `Engine/Source/Runtime/Engine/Classes/Engine/World.h:1751`.

So the delete **does** reach the file, and the file **is** written — the brush simply reappears on the
next load. Both of the original hypotheses are **refuted**:

| Hypothesis | Verdict | Evidence |
|---|---|---|
| `UModel` regenerates the brush on load | **REFUTED** | `UModel::PostLoad` (`Model.cpp:419-454`) and `ABrush::PostLoad` (`Brush.cpp:344-417`) create nothing. The re-spawn is `UWorld::RepairDefaultBrush`, a different function. |
| `save_assets` on a map does not write the BSP | **REFUTED** | A plain `ABrush` **cannot** be an external actor (`Brush.cpp:308-312`), so it is serialized *inside* the level package (`Level.cpp:734-745`). Saving the map necessarily writes/omits it. |

### Secondary finding — the name in the files is `Brush`, not `Brush_0`

The user called `remove_from_scene(actor=Brush_0)`. **No exported object in either map is named
`Brush_0`** — the literal string `Brush_0` is absent from both `.umap` files (see §4). The brush's
object name is `Brush`. So the call also targeted the wrong identifier. The MCP tool's schema
(`_staging/toolsets/editor_toolset.toolsets.scene.SceneTools.json`) requires
`actor = {"refPath": "<full UObject path>"}`, not a bare name — matching the already-documented
contract trap in `AGENTS.md` §2.5 (*"Actor paths must use the world's real outer name"*).

**Even with the correct name, the brush returns.** The wrong identifier is a second, independent bug.

---

## 1. How brushes are stored and rebuilt

### 1.1 Ownership chain

`ABrush` owns a `UModel` as an **instanced subobject**, and a `UBrushBuilder` as an editor-only
instanced subobject:

```
ABrush (Brush.h:75-287)
├── TEnumAsByte<EBrushType> BrushType          Brush.h:82-83
├── TObjectPtr<UModel>     Brush   (Instanced) Brush.h:106-107
├── TObjectPtr<UBrushComponent> BrushComponent  (private) Brush.h:110-111
└── TObjectPtr<UBrushBuilder> BrushBuilder     (WITH_EDITORONLY_DATA, Instanced) Brush.h:114-116
```

`UBrushBuilder` is where the 256 cm cube actually lives — a `UCubeBuilder` instance whose parameters
are serialized. It is the CSG *source*, not the CSG *result*.

### 1.2 What is and is not written to disk

`Engine/Public/Model.h`:

| Member | Line | Serialized? |
|---|---|---|
| `TObjectPtr<UPolys> Polys` | 408-409 | `UPROPERTY(SkipSerialization)` — but see below |
| `TArray<FBspNode> Nodes` | 412 | **yes** |
| `TArray<FVert> Verts` | 413 | **yes** |
| `TArray<FVector3f> Vectors` | 414 | **yes** |
| `TArray<FVector3f> Points` | 415 | **yes** |
| `TArray<FBspSurf> Surfs` | 417-418 | `UPROPERTY(SkipSerialization)` |
| `TArray<FLightmassPrimitiveSettings> LightmassSettings` | 425 | **yes** |
| `MaterialIndexBuffers` | 428 | **yes** (render data) |
| `FModelVertexBuffer VertexBuffer` | 431 | **yes** (render data) |
| `LeafHulls`, `Leaves` | 421-423 | `#if WITH_EDITOR` only |

`SkipSerialization` on `Polys` is **overridden by the custom `Serialize`**. The property tag is
skipped, but `UModel::Serialize` writes the array explicitly:

- `Engine/Source/Runtime/Engine/Private/Model.cpp:306-320` — editor build, `bHasEditorOnlyData = !Ar.IsFilterEditorOnly()`,
  then **`Ar << Polys;`** → the `FPoly` source data **is** written into a `.umap` saved by the editor.
- `Engine/Source/Runtime/Engine/Private/Model.cpp:321-339` — non-editor build: `UPolys* DummyPolys = NULL; Ar << DummyPolys;`
  → during a **cook** (`PKG_FilterEditorOnly`) only a null is written.

### 1.3 Rebuild path

`UModel` is **not** the source of truth for the builder brush; `UBrushBuilder` is. The CSG chain is
`UWorld::GetModel()` → `ABrush::Brush->Polys` → `FModel::Nodes/Verts/Points/Surfs` → `ULevel::ModelComponents`
→ `UModelComponent`. Deleting the `UModel` would not help: the actor owns it as an instanced subobject.

---

## 2. What actually deletes a brush, and what re-adds it

### 2.1 The delete path (all editor-only, all real)

```
unreal.EditorLevelLibrary.destroy_actor(actor)
  → UEditorActorSubsystem::DestroyActor      EditorActorSubsystem.cpp:539-544
    → UEditorActorSubsystem::DestroyActors   EditorActorSubsystem.cpp:546-626
      → FScopedTransaction "Delete Actors"                     :550
      → InternalActorUtilitiesSubsystemLibrary::IsEditorLevelActor  :564
      → UUnrealEditorSubsystem::GetEditorWorld()               :578   ← the EDITOR world
      → UWorld::EditorDestroyActor(Actor, /*bShouldModifyLevel*/true)   :617
        → FNavigationSystem::OnActorUnregistered               LevelActor.cpp:818
        → UWorld::DestroyActor(ThisActor, false, true)        LevelActor.cpp:820 / 839
          → UWorld::RemoveActor                               World.cpp:2874-2903
```

`UWorld::RemoveActor` (`World.cpp:2874-2903`) does **not** erase the array slot:

```cpp
CheckLevel->Actors[ActorListIndex] = nullptr;      // World.cpp:2892 — a HOLE, not a removal
CheckLevel->ActorsForGC.RemoveSwap(Actor);         // World.cpp:2897
```

The hole is compacted later by `ULevel::SortActorsHierarchy`
(`Level.cpp:1806-1833`): the depth sorter maps `nullptr` to `MAX_int32` (`:1808-1810`), so nulls
stable-sort to the end, and the trailing nulls are lopped off (`:1823-1833`).

On save, `ULevel::Serialize` filters nulls out of the written array
(`Level.cpp:709-711`: `if (!Actor) { return false; }`). **So the delete genuinely persists to disk.**

### 2.2 What re-adds it — the actual answer

`ABrush::Destroyed()` (`Brush.cpp:419-428`) only calls `SetNeedRebuild`. `ABrush::PostLoad()`
(`Brush.cpp:344-417`) creates nothing. **`ULevel::GetDefaultBrush()`** (`Level.cpp:3570-3585`)
just reads `Actors[1]` and returns `nullptr` if absent — no creation.

The re-spawn is `UWorld::RepairDefaultBrush()`, reached from `UWorld::InitWorld`:

```cpp
// World.cpp:2305-2314
#if WITH_EDITOR
void UWorld::RepairDefaultBrush()
{
    // See whether we're missing the default brush. It was possible in earlier builds to accidentally
    // delete the default brush of sublevels so we simply spawn a new one if we encounter it missing.
    ABrush* DefaultBrush = PersistentLevel->Actors.Num()<2 ? NULL : Cast<ABrush>(PersistentLevel->Actors[1]);
    if (GIsEditor)
    {
        if (!DefaultBrush || !DefaultBrush->IsStaticBrush() || DefaultBrush->BrushType != Brush_Default
            || !DefaultBrush->GetBrushComponent() || !DefaultBrush->Brush
            || !DefaultBrush->Brush->Polys || DefaultBrush->Brush->Polys->Element.IsEmpty())
        {
            DefaultBrush = SpawnBrush();                                        // :2317
            DefaultBrush->Brush = NewObject<UModel>(DefaultBrush->GetOuter(), TEXT("Brush")); // :2319
            DefaultBrush->Brush->Initialize(DefaultBrush, true);                // :2320
            DefaultBrush->GetBrushComponent()->Brush = DefaultBrush->Brush;      // :2321
            DefaultBrush->SetNotForClientOrServer();                            // :2322
            ...
            constexpr float HalfSize = 128.0f;                                  // :2330  ← the 256cm cube
            ... 6 FPoly faces built by hand ...                                 // :2351-2365
            DefaultBrush->Brush->BuildBound();                                 // :2367
            DefaultBrush->SetIsTemporarilyHiddenInEditor(true);                 // :2371
            Exchange(PersistentLevel->Actors[1], PersistentLevel->Actors[DefaultBrushActorIndex]); // :2378
            PersistentLevel->SortActorList();                                  // :2381
```

`World.cpp:2370-2371` states the design intent outright:

> *"The default brush is legacy but has to exist for some old bsp operations. However it should not
> be interacted with in the editor."*

`ABrush::IsStaticBrush()` is `Brush.cpp:495-498` — `BrushComponent->Mobility == Static`, **not**
builder-ness. A freshly spawned builder brush satisfies the guard, so the repair is a no-op until
the actor is missing or invalid — and then it fires unconditionally.

---

## 3. Python / C++ API surface

### 3.1 What exists

| API | File:line | Persists? |
|---|---|---|
| `unreal.EditorLevelLibrary.destroy_actor(actor)` | `Editor/UnrealEd/Private/Subsystems/EditorActorSubsystem.cpp:539` | writes to disk; **resurrected on load** |
| `unreal.EditorActorSubsystem.destroy_actor(actor)` | same | same |
| `unreal.EditorActorSubsystem.destroy_actors(actors)` | `:546` | same |
| `SceneTools.remove_from_scene(actor={"refPath": ...})` | MCP toolset, `_staging/toolsets/` | delegates to the above |
| `GEditor->EditorDestroyActor(...)` (C++) | `Editor/UnrealEd/Private/EditorActor.cpp:1487, 1619, 1661` | same |
| `UEditorEngine::MapSetBrush(...)` | `Editor/UnrealEd/Private/EditorCsg.cpp:1230`, `EditorEngine.h:1664` | sets properties, not a delete |

**No API exists that permanently removes the builder brush.** There is no "allow no default brush"
flag, no ini switch, no commandlet flag. `RepairDefaultBrush` has no opt-out parameter
(`World.h:1751` — `UE_API void RepairDefaultBrush();`, no arguments).

### 3.2 Modelling-mode API is NOT the answer

`UEditorActorSubsystem::ConvertActors` with `AStaticMeshActor` / `AVolume` converts a brush to
something else (`EditorActorSubsystem.cpp:1367, 1430, 1669, 1862`) — but it converts a *content*
brush, not the reserved builder brush at `Actors[1]`, and `RepairDefaultBrush` re-seats whatever it
finds at index 1. It does not remove the slot.

---

## 4. What the two `.umap` files actually contain

Binary-inspected read-only. No file was modified.

```
E:\GNight\Content\GrandpaNight\Maps\L_TowerNight.umap   109063 bytes  2026-09-29 04:14:03
E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap     102542 bytes  2026-09-29 04:13:39
```

Package header of both: `C1 83 2A 9E` = `PACKAGE_FILE_TAG` (0x9E2A83C1), `LegacyFileVersion = -9`,
`LegacyUE3Version = 864`, `FileVersionUE4 = 522`, engine `++UE5+Release-5.8`. Uncompressed, uncooked,
not `PKG_FilterEditorOnly` (an editor-saved map).

### 4.1 The literal string `Brush_0` does not exist in either file

```
L_TowerNight.umap : IndexOf("Brush_0") = -1
L_HomeDawn.umap   : IndexOf("Brush_0") = -1   ("NO Brush_0 string present")
```

The relevant name-table entries in **both** files (count 1 each — deduplicated `FName` list):

```
Brush  Brush_Add  BrushBodySetup  BrushBuilder  BrushComponent  BrushComponent0
BrushType  CubeBuilder  EBrushType  Model  Polys  VertexData  IndexData
```

- `Brush` — the actor / `UModel` object name (`World.cpp:2319` names the new `UModel` exactly `TEXT("Brush")`).
- `BrushComponent0` — the `UBrushComponent` instanced subobject, `<Property><Index>` convention.
- `BrushBodySetup` — the `UBodySetup` subobject (`BrushComponent.h:30`, created at `BrushComponent.cpp:739-742`).
- `CubeBuilder` — the `UBrushBuilder` (`UCubeBuilder`) instance ⇒ **the 256 cm cube parameters are on disk.**
- `Polys` — the `FPoly` source payload, consistent with `Model.cpp:317`.

### 4.2 The brush is NOT an external actor

`ActorsMetaData` (the external-actor roster) contains **no brush**:

- `L_TowerNight` — 40 entries: `StaticMeshActor_0..20`, `DirectionalLight_0`, `SkyLight_0`,
  `PointLight_0..7`, `SpotLight_0..1`, `ExponentialHeightFog_0`, `LocalFogVolume_0`,
  `PostProcessVolume_0`, `NavMeshBoundsVolume_0`, `PlayerStart_0`, `TargetPoint_0..7`,
  `RecastNavMesh-Default`, `BP_Threat_C_0`. No `Brush*`.
- `L_HomeDawn` — 45 entries, same shape. No `Brush*`.

This is *required* by `ABrush::SupportsExternalPackaging` (`Brush.cpp:308-312`):

```cpp
bool ABrush::SupportsExternalPackaging() const
{
    // Base class ABrush actors do not support OFPA
    return GetClass() != ABrush::StaticClass() && Super::SupportsExternalPackaging();
}
```

and consumed by the save filter at `Level.cpp:734-745`. The brush is therefore an **embedded**
actor in the `.umap` itself.

**There IS a real `Model`/BSP payload.** `Polys`, `CubeBuilder`, `BrushBodySetup` and
`BrushComponent0` in the name table are object names, not import class names — a plain
`/Script/Engine.Brush` import would only need the single name `Brush`. So the cube is stored, not
synthesised at load.

### 4.3 Corroborating side evidence

`EditorFactories.cpp:1419-1433` — the level-import factory deliberately **skips** re-importing the
default brush (`bIsDefaultBrush`), consistent with the engine treating it as reserved.

---

## 5. Are BSP brushes rendered in a packaged build?

**Yes — legacy BSP is a supported *runtime* feature, not editor-only. But the builder brush
specifically is excluded from cooked data.**

### 5.1 BSP surfaces (`UModel`) — shipped and rendered

- `Engine/Classes/Components/ModelComponent.h:32-33` — `UCLASS(MinimalAPI) class UModelComponent : public UPrimitiveComponent`.
- `ModelComponent.h:95` — `virtual FPrimitiveSceneProxy* CreateSceneProxy() override;` is declared
  **outside** the `#if WITH_EDITOR` block that starts at `ModelComponent.h:97`.
- `Engine/Private/ModelRender.cpp:839-843` — the definition, with **no editor guard at all**:
  ```cpp
  FPrimitiveSceneProxy* UModelComponent::CreateSceneProxy()
  {
      FPrimitiveSceneProxy* Proxy = ::new FModelSceneProxy(this);
      return Proxy;
  }
  ```
- `ModelRender.cpp:812-837` — `CreateRenderState_Concurrent` / `DestroyRenderState_Concurrent`, unguarded.
- The render payload it needs is serialized: `Model.h:428` `MaterialIndexBuffers`, `Model.h:431` `VertexBuffer`,
  and `Model.cpp:354` `Ar << VertexBuffer;`.

⇒ Any **real BSP geometry** (subtractive walls, additive volumes built by CSG) cooks and renders.

### 5.2 Brush volume wireframe (`UBrushComponent`) — shipped, gated by a virtual returning `true`

- `Engine/Private/Components/BrushComponent.cpp:433-456` — `UBrushComponent::CreateSceneProxy()` is
  **not** editor-guarded; it consults `GEngine->ShouldDrawBrushWireframe(Owner)` (`:444`).
- `Engine/Classes/Engine/Engine.h:2738` — the **runtime base implementation**:
  `virtual bool ShouldDrawBrushWireframe( class AActor* InActor ) { return true; }`
- The **only** override is in the editor: `Editor/UnrealEd/Classes/Editor/EditorEngine.h:908` →
  `Editor/UnrealEd/Private/EditorEngine.cpp:1272-1274` →
  `GLevelEditorModeTools().ShouldDrawBrushWireframe(InActor)`
  (`EditorModeManager.cpp:1350-1356`, defaults `true` at `UEdMode.h:124` / `EdMode.h:134`).

⇒ In a packaged build `GEngine` is `UEngine`/`UGameEngine`, the base `return true` applies, and a
`FBrushSceneProxy` **is** created for any `UBrushComponent` that survives the cook.

### 5.3 But the builder brush never reaches a cook

- `World.cpp:2322` — `DefaultBrush->SetNotForClientOrServer();`
- `Engine/Classes/Engine/Brush.h:102-104` — `bNotForClientOrServer`:
  *"If true, this brush is a builder or otherwise does not need to be loaded into the game"*
- `Engine/Classes/Engine/Brush.h:160-168` — `NeedsLoadForClient()` / `NeedsLoadForServer()` both
  return `!IsNotForClientOrServer() && …` ⇒ **false** ⇒ excluded from cooked client/server data.
- `World.cpp:2371` — `SetIsTemporarilyHiddenInEditor(true)` ⇒ invisible in the editor viewport too.
- `RepairDefaultBrush` itself is inside `#if WITH_EDITOR` (`World.cpp:2305`, call site `:2571`),
  so it never runs at runtime.
- `Engine/Private/ActorEditorUtils.cpp:20-40` — `IsABuilderBrush` is entirely `#if WITH_EDITOR`,
  returning `false` in a cooked build.

⇒ **The 256 cm builder cube exists in the editor only. It is not cooked, not loaded, and not
rendered in a packaged build.** Real CSG BSP geometry is a different thing and does ship.

---

## 6. Recommendation

### 6.1 Do not try to delete it. It cannot be deleted, and it does not matter.

1. **Persistent deletion is impossible in the editor.** `UWorld::InitWorld` → `RepairDefaultBrush`
   (`World.cpp:2571-2572`, `:2305-2344`) re-spawns a 256 cm cube on every world init. No API, ini
   setting, or commandlet flag disables it.
2. **It is already inert.** Hidden in the editor (`World.cpp:2371`) and stripped from cooked data
   (`World.cpp:2322` + `Brush.h:102-104, 160-168`).
3. **It is not the "greybox" artifact it appears to be.** The `Brush` in the outliner is the
   reserved builder slot, not authored geometry. It carries no gameplay collision and no
   navigation. Do not spend more lanes on it.

### 6.2 If the goal is a clean outliner, hide it — do not delete it

The engine's own answer to "don't show the builder brush" is already applied
(`SetIsTemporarilyHiddenInEditor`). If outliner filtering is wanted, use the shipped filter rather
than deletion:

- `Editor/LevelEditor/Private/LevelEditorOutlinerSettings.cpp:301` —
  `FindOrAddClassFilter(ABrush::StaticClass(), *GeometryFilterCategory);`
  i.e. the **Geometry** outliner category already filters `ABrush`.

### 6.3 Fix the real bug in the tool call

The call used the wrong identifier and the wrong argument shape:

```python
# WRONG — bare name; no such exported object exists; schema wants a full refPath
unreal.SceneTools.remove_from_scene(actor="Brush_0")

# RIGHT — the builder brush's real name is "Brush"; give the full object path
unreal.SceneLibrary.find_actors(name="Brush")   # confirm the real path first
```

This is the same class of failure already recorded at `AGENTS.md` §2.5: *"Actor paths must use the
world's real outer name, or the tool returns `null`, not an error."* Correcting the identifier
will not stop the resurrection (§2.2) but it will stop the tool from silently no-opping on a
non-existent actor.

### 6.4 Two latent hazards found while auditing — do not trigger these

1. **`ABrush::IsLevelBoundsRelevant` dereferences `Actors[1]` unconditionally** —
   `Engine/Private/Brush.cpp:441-446`:
   ```cpp
   bool ABrush::IsLevelBoundsRelevant() const
   {
       ULevel* Level = GetLevel();
       return (Level && this != Level->Actors[1].Get());   // :445 — no Num() guard
   }
   ```
   `ULevel::GetDefaultBrush` guards with `if (Actors.Num() >= 2)` (`Level.cpp:3573`) and
   `FActorEditorUtils::IsABuilderBrush` guards too (`ActorEditorUtils.cpp:27`), but this one does
   not. Out-of-bounds `TArray` access on a level with fewer than 2 actors.
2. **`RepairDefaultBrush` re-seats via `Exchange(Actors[1], …)`** (`World.cpp:2378`) after
   `SpawnBrush`, with no `Num()` guard. It is safe today only because `SpawnBrush` appends at least
   two actors first.

### 6.5 UNVERIFIED items

- **`BrushType` stored value.** The name table contains `Brush_Add` and **not** `Brush_Default`.
  `BrushType` is an `FEnumProperty` (`Brush.h:82-83`) serialized by name, which *suggests* the
  stored value is `Brush_Add` rather than `Brush_Default`. If so, the guard at `World.cpp:2313`
  (`DefaultBrush->BrushType != Brush_Default`) is true on **every** load and `RepairDefaultBrush`
  replaces the brush every single time — a stronger version of the observed symptom. Not confirmed:
  a package name table can retain stale entries across incremental saves, and I did not decode the
  export table to resolve the enum by index. Worth one `list_actors` call to settle.
- **Whether `save_assets` writes the level through `FEditorFileUtils::SaveMap` or a bare
  `UPackage::SavePackage`.** Both would write the embedded brush (`Level.cpp:709-745`), so the
  conclusion is unaffected, but the exact code path was not traced.
- **Whether the tool's `True` return from `remove_from_scene(actor=Brush_0")` was a vacuous
  success.** The MCP toolset is a third-party binary tool; only its JSON schema was readable. The
  engine-side conclusion is independent of this.

---

## 7. Citation index

| Fact | Location |
|---|---|
| `ABrush::Brush` = instanced `UModel` | `Runtime/Engine/Classes/Engine/Brush.h:106-107` |
| `BrushBuilder` = editor-only instanced | `Runtime/Engine/Classes/Engine/Brush.h:114-116` |
| `bNotForClientOrServer` + comment | `Runtime/Engine/Classes/Engine/Brush.h:102-104` |
| `NeedsLoadForClient/Server` guard | `Runtime/Engine/Classes/Engine/Brush.h:160-168` |
| `Polys` / `Surfs` = `SkipSerialization` | `Runtime/Engine/Public/Model.h:408-409, 417-418` |
| `Nodes/Verts/Vectors/Points` serialized | `Runtime/Engine/Public/Model.h:412-415` |
| `Polys` **is** written in editor saves | `Runtime/Engine/Private/Model.cpp:306-320` |
| `Polys` nulled during cook | `Runtime/Engine/Private/Model.cpp:321-339` |
| `UModel::PostLoad` creates nothing | `Runtime/Engine/Private/Model.cpp:419-454` |
| `ABrush::PostLoad` creates nothing | `Runtime/Engine/Private/Brush.cpp:344-417` |
| `ABrush::Destroyed` only flags rebuild | `Runtime/Engine/Private/Brush.cpp:419-428` |
| `IsStaticBrush` = mobility Static | `Runtime/Engine/Private/Brush.cpp:495-498` |
| Plain `ABrush` cannot be external | `Runtime/Engine/Private/Brush.cpp:308-312` |
| `Actors[1]` unguarded in bounds check | `Runtime/Engine/Private/Brush.cpp:441-446` |
| `IsABuilderBrush` is `WITH_EDITOR` | `Runtime/Engine/Private/ActorEditorUtils.cpp:20-40` |
| `GetDefaultBrush` = `Actors[1]`, null-safe | `Runtime/Engine/Private/Level.cpp:3570-3585` |
| Null actors filtered on save | `Runtime/Engine/Private/Level.cpp:709-711` |
| External-actor save filter | `Runtime/Engine/Private/Level.cpp:734-745` |
| Null-hole compaction | `Runtime/Engine/Private/Level.cpp:1806-1833` |
| `RemoveActor` sets `Actors[i]=nullptr` | `Runtime/Engine/Private/World.cpp:2874-2903` (:2892) |
| **`RepairDefaultBrush` + rationale** | **`Runtime/Engine/Private/World.cpp:2305-2314`** |
| **`HalfSize = 128.0f` → 256 cm cube** | **`Runtime/Engine/Private/World.cpp:2330`** |
| **"legacy but has to exist" + hide** | **`Runtime/Engine/Private/World.cpp:2370-2371`** |
| **Re-seats `Actors[1]`** | **`Runtime/Engine/Private/World.cpp:2375-2381`** |
| **`InitWorld` calls the repair** | **`Runtime/Engine/Private/World.cpp:2414, 2571-2572`** |
| WP level-load repair call | `Runtime/Engine/Private/WorldPartition/WorldPartitionLevelHelper.cpp:554` |
| `RepairDefaultBrush` decl, no args | `Runtime/Engine/Classes/Engine/World.h:1751` |
| `EditorDestroyActor` | `Runtime/Engine/Private/LevelActor.cpp:816-826` |
| `DestroyActor`/`DestroyActors` | `Editor/UnrealEd/Private/Subsystems/EditorActorSubsystem.cpp:539-626` |
| Level import skips default brush | `Editor/UnrealEd/Private/Factories/EditorFactories.cpp:1419-1433` |
| CSG null-safe on default brush | `Editor/UnrealEd/Private/EditorServer.cpp:1903-1909` |
| Brush wireframe proxy, no editor guard | `Runtime/Engine/Private/Components/BrushComponent.cpp:433-456` |
| Runtime `ShouldDrawBrushWireframe` = true | `Runtime/Engine/Classes/Engine/Engine.h:2738` |
| Editor-only override | `Editor/UnrealEd/Private/EditorEngine.cpp:1272-1274` |
| BSP `CreateSceneProxy`, no guard | `Runtime/Engine/Private/ModelRender.cpp:839-843` |
| `UModelComponent` is a PrimitiveComponent | `Runtime/Engine/Classes/Components/ModelComponent.h:32-33, 95` |
| Outliner Geometry filter hides `ABrush` | `Editor/LevelEditor/Private/LevelEditorOutlinerSettings.cpp:301` |
| MCP `remove_from_scene` needs `refPath` | `E:\GNight\_staging\toolsets\editor_toolset.toolsets.scene.SceneTools.json` |
