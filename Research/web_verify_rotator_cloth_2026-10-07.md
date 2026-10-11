# Web Verification — `unreal.Rotator`, `EncroachingBlockingGeometry`, `set_actor_transform`, Chaos Cloth non-finite, screenshot hitch

**Lane:** WEB-VERIFICATION · **Date:** 2026-10-07 · **Target build:** UE 5.8.3 at `C:\Users\Ignat\UE5.8\UE_5.8`
**Writes:** this file only. No other file touched.

---

## 0. Instrument note — the prior lane's warning was partly wrong

The brief said `dev.epicgames.com` doc pages are unreadable client-rendered SPAs. **That is not true
for the Python API reference.** `https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Rotator?application_version=5.8`
returned HTTP 200 with the full Sphinx-rendered page including the class signature, the Editor
Properties list, and every method. Same for `.../class/Transform?application_version=5.8`.

The reason the earlier lane got an empty `<h1>` is almost certainly that it used a plain HTTP GET.
These pages are rendered by a JS bundle, but the payload is present in a `Sphinx` doc tree that a
real browser executes; a non-JS fetch sees only the spinner.

**Recommendation for the next lane: `mcp__scrapling__stealthy_fetch` with `solve_cloudflare: true`
DOES read these pages.** The DDG search backend also responded on the first attempt, contrary to the
"both search backends timed out" note. Budget one attempt each; do not skip the web.

Everything below is cited to either a URL I fetched and read, or `file:line` in the installed engine.

---

## 1. Verdict table

| # | Claim | Verdict | Primary source | Exact quote |
|---|---|---|---|---|
| 1 | `unreal.Rotator` Python positional arg order is **(roll, pitch, yaw)** | **CONFIRMED** | `.../python-api/class/Rotator?application_version=5.8` (fetched, read) + mechanism proven below | `class unreal.Rotator(*roll: float = 0.0*, *pitch: float = 0.0*, *yaw: float = 0.0*)` · Bases: `StructBase` · Module: CoreUObject · File: `NoExportTypes.h` |
| 1b | Keyword arguments are accepted | **CONFIRMED** | `PyWrapperStruct.cpp:465` and `PyGenUtil.cpp:1087-1096` | `if (!PyGenUtil::ParseMethodParameters(InArgs, InKwds, InFuncDef.InputParams, "call", Params))` · `// Parse both keyword and index args in the same loop (favor keywords, fallback to index)` · `ParsedArg = PyDict_GetItemString(InKwds, ParamDef.ParamName.GetData());` |
| 1c | The order is the C++ `FRotator(Pitch, Yaw, Roll)` order | **REFUTED** | `Rotator.h:566` + `NoExportTypes.h:835-844` + the mechanism | `inline TRotator<T>::TRotator( T InPitch, T InYaw, T InRoll )` — yet the Python order is roll-first. See §2. |
| 2 | `AActor::EncroachingBlockingGeometry` exists | **REFUTED** — it is `UWorld::`, not `AActor::` | `Engine/Source/Runtime/Engine/Classes/Engine/World.h:3942`, impl `Private/LevelActor.cpp:1443` | `UE_API bool EncroachingBlockingGeometry( const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment = NULL );` |
| 2b | It is a real blocking-geometry test on the pawn capsule, and a `pawn_fits=0` verdict does **not** block a spawn | **CONFIRMED** | `LevelActor.cpp:1271-1300`, `GameModeBase.cpp:1096-1137` | see §3 |
| 3 | `set_actor_transform` omitted fields become **IDENTITY**; a scale-only call zeroed 27 actors | **REFUTED as stated** | `PyWrapperStruct.cpp:476`, `KismetMathLibrary.h:3932`, `actor.py:122-123` | `PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);` and `MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));` |
| 4a | `ClothSimulationProxy.cpp:988` / `bSimDataIsFinite` non-finite write-back path | **CONFIRMED** | `ChaosClothAsset/…/ClothSimulationProxy.cpp:986-995` | `UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.", *OwnerComponent.GetName());` |
| 4b | `NumSubsteps` is read from a **property key** populated by `FChaosClothAssetSimulationSolverConfigNode` | **CONFIRMED** | `SimulationSolverConfigNode.cpp:23-27`, `ChaosClothingSimulationSolver.cpp:1530-1534` | `PropertyHelper.SetSolverProperty(FName(TEXT("NumSubsteps")), NumSubstepsImported, [](…& ClothFacade)-> int32 { return ClothFacade.GetSolverSubSteps(); }, {});` |
| 4c | The asset's `SolverSubSteps` field is a **different** one, consumed only by a type hash | **CONFIRMED** | `CollectionClothFacade.cpp:71` (only consumer) | `ResultHash = HashCombineFast(ResultHash, GetTypeHash(GetSolverSubSteps()));` |
| 4d | Project Settings cannot reach `NumSubsteps` | **CONFIRMED** (indirectly) | no `config` UPROPERTY anywhere on that path; the value lives in `Config->GetProperties(SolverLOD)` | `ChaosClothingSimulationSolver.cpp:1533: GetNumSubsteps(Config->GetProperties(SolverLOD), ClothingSimulationSolverDefault::NumSubsteps) : …` |
| 4e | `MaxPhysicsDeltaTime` clamps cloth dt and is Project-Settings-reachable | **CONFIRMED** | `ClothSimulationProxy.cpp:131`, `ClothSimulationContext.cpp:20`, `PhysicsSettings.cpp:22`, `PhysicsSettings.h:319-321` | `, MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)` · `DeltaTime = FMath::Min(InDeltaTime, MaxDeltaTime);` · default `1.f / 30.f` |
| 5 | `ReadPixels`/`CaptureScreenshot` block the game thread; cost scales with resolution | **CONFIRMED** | `UnrealClient.cpp:61-79`, `:1684-1701`, `ConsoleManager.cpp:4183-4188` | `ENQUEUE_RENDER_COMMAND(ReadSurfaceCommand)(…); FlushRenderingCommands();` |
| 5b | **"0.45 s" hitch figure** | **UNVERIFIED** — not measured here and not found in any source | — | — |

---

## 2. Claim 1 — `unreal.Rotator(roll, pitch, yaw)`: the surprising part is *why*

The claim is **correct**, but the obvious derivation is wrong, and getting the derivation wrong is
how this class of bug gets "fixed" in the wrong direction twice. Recording the real path.

### 2.1 The declaration order is the OPPOSITE of the Python order

`Engine/Source/Runtime/CoreUObject/Public/UObject/NoExportTypes.h:831-845` — the reflected
`FRotator`, in declaration order:

```
835: UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Rotator, SaveGame, meta=(DisplayName="Y"))
836: FLargeWorldCoordinatesReal Pitch;
839: UPROPERTY(… DisplayName="Z")
840: FLargeWorldCoordinatesReal Yaw;
843: UPROPERTY(… DisplayName="X")
844: FLargeWorldCoordinatesReal Roll;
```

C++ agrees: `Engine/Source/Runtime/Core/Public/Math/Rotator.h:566`
`inline TRotator<T>::TRotator( T InPitch, T InYaw, T InRoll )`.

So **`(pitch, yaw, roll)` is the reflected order.** If you read only the header you will conclude
the Python constructor is `(pitch, yaw, roll)` and you will be wrong.

### 2.2 Why the constructor escapes that order

Struct properties become Python init params by reflection order —
`PyWrapperTypeRegistry.cpp:2293` iterates `TFieldIterator<const FProperty> PropIt(InStruct, …)`
and `:2352-2361` appends `StructMetaData->InitParams` from `TypeGetSets` in that same order.
That is `(pitch, yaw, roll)`.

**But `Rotator` never reaches that path.** `NoExportTypes.h:831` carries
`meta = (… HasNativeMake = "/Script/Engine.KismetMathLibrary.MakeRotator", HasNativeBreak = "…/BreakRotator")`.
`FPyWrapperStruct::MakeStruct` — the `tp_init` handler for every generated struct type —
short-circuits on it:

```
PyWrapperStruct.cpp:346  int FPyWrapperStruct::MakeStruct(FPyWrapperStruct* InSelf, PyObject* InArgs, PyObject* InKwds)
PyWrapperStruct.cpp:360      // If this struct has a custom make function, use that rather than the generic version
PyWrapperStruct.cpp:361      if (StructMetaData->MakeFunc.Func)
PyWrapperStruct.cpp:362      {
PyWrapperStruct.cpp:363          return CallMakeFunction_Impl(InSelf, InArgs, InKwds, StructMetaData->MakeFunc);
PyWrapperStruct.cpp:364      }
PyWrapperStruct.cpp:373      if (!PyGenUtil::ParseMethodParameters(InArgs, InKwds, StructMetaData->InitParams, "call", Params))
```

`CallMakeFunction_Impl` (`PyWrapperStruct.cpp:462-505`) parses against
`InFuncDef.InputParams` — the **Make function's** parameters, not the struct's — then invokes it and
copies the returned struct onto `self` (`:500`). The binding order is therefore
`KismetMathLibrary::MakeRotator`:

```
Engine/Source/Runtime/Engine/Classes/Kismet/KismetMathLibrary.h:2252  UFUNCTION(BlueprintPure, Category="Math|Rotator", meta=(Keywords="…", NativeMakeFunc))
KismetMathLibrary.h:2253      static UE_INL_API FRotator MakeRotator(
KismetMathLibrary.h:2254          UPARAM(DisplayName="X (Roll)") float Roll,
KismetMathLibrary.h:2255          UPARAM(DisplayName="Y (Pitch)") float Pitch,
KismetMathLibrary.h:2256          UPARAM(DisplayName="Z (Yaw)") float Yaw);
```

**(roll, pitch, yaw).** Corroborated three independent ways:

1. Epic's own generated Python API page for 5.8 (fetched and read) states
   `class unreal.Rotator(*roll: float = 0.0*, *pitch: float = 0.0*, *yaw: float = 0.0*)`.
2. The doc writer emits that signature from the **same array the constructor uses** —
   `PyWrapperTypeRegistry.cpp:3726-3735`: `if (StructMetaData->MakeFunc.Func) { … for (const … & InitParam : StructMetaData->MakeFunc.InputParams) … }`.
   Doc and runtime cannot disagree here, which is why the doc is trustworthy here and only here.
3. Epic's own shipping plugin code and test suite behaves accordingly —
   `Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/tests/test_scene.py:132`
   `parent_rot = unreal.Rotator(0, 0, 90)  # roll=0, pitch=0, yaw=90`, with the test asserting that
   a child offset along local +X lands on world **+Y** (`:136-141`). A yaw is the only reading under
   which that assertion can hold; under `(pitch,yaw,roll)` the third argument would be roll=90 and
   the offset would not move. That test is load-bearing, not decorative.

### 2.3 The doc's own property list is sorted and is NOT the signature order

On the same Epic page, Editor Properties are listed `pitch`, `roll`, `yaw` — alphabetical, because
`PyWrapperTypeRegistry.cpp:2308` sorts `PropertyDocs` (`PropertyDocs.Sort(&…SortPredicate)`).
The constructor signature is **not** sorted. **Do not read the property list to infer argument
order.** That is precisely the trap this lane was asked to close.

### 2.4 `Transform` behaves the same way, and the names differ from the property names

`.../python-api/class/Transform?application_version=5.8` (fetched and read):
`class unreal.Transform(*location: Vector = Ellipsis*, *rotation: Rotator = Ellipsis*, *scale: Vector = Ellipsis*)`
while the same page lists Editor Properties as `rotation`, `scale3d`, `translation`.
`NoExportTypes.h:2080-2089` declares them `Rotation`, `Translation`, `Scale3D`.

Both facts follow from `HasNativeMake = ".../KismetMathLibrary.MakeTransform"` +
`KismetMathLibrary.h:3932`
`static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));`

⛔ **Consequence: the keyword names you must use are `location` and `scale`, NOT `translation` and
`scale3d`.** Those are the *property* names; the *constructor* keywords are the Make function's
parameter names. `unreal.Transform(translation=…)` is a TypeError.

### 2.5 Practical consequence for the project's fix

- **Use keyword arguments, always.** `unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)` — the form
  already used at `Research/park_lamp_mount_plan_2026-10-07.md:180`. It is unambiguous, it is what
  Epic's own tooling uses
  (`Engine/Plugins/Experimental/Toolsets/AnimationAssistantToolset/Content/Python/animation_toolset/toolsets/controlrig_sequencer.py:389`
  `unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll)`; `:517`; `USDImportNode` siblings; and
  `Engine/Plugins/MetaHuman/MetaHumanCharacter/Content/Python/examples/example_conform_from_custom_mesh.py:39`
  `CAMERA_ROTATION = unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0)`), and it survives any future
  change to the Make function.
- **Do not "fix" a positional call by transposing to `(pitch, yaw, roll)`.** That transposes a real
  bug into a different real bug. The existing defect at
  `_staging/build/art_pass_park_v2.py:1695`
  `unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` must be rewritten to keywords, and the
  11 knocked-over lamp housings must then be re-derived — the yaw that was applied as pitch has never
  actually been applied.
- **Pass all three arguments.** `MakeRotator`'s three parameters are declared without C++ defaults
  (`KismetMathLibrary.h:2253-2256`). The doc prints `= 0.0` for each, but I did **not** execute an
  omitted-argument call. `PyGenUtil.cpp:1123` raises `"… required argument '<name>' (pos N) not
  found"` when a param has no `ParamDefaultValue`. Do not rely on the omission working.
- **Park authored in metres is irrelevant here.** Rotator is degrees; the metres-vs-cm rule
  (§2.2 of `AGENTS.md`) touches `Vector`/`Transform` translation only. Do not let the unit rule
  bleed into the rotation fix and produce a `2.2` where `2.2` degrees was intended, or vice versa.
- **Add a lint:** a regex banning `unreal\.Rotator\(\s*[^-)]` (positional, non-keyword) in every
  `_staging/build/*.py`, `Saved/**/*.py` and `.tools/**` script. `Rotator(` with a bare literal is
  the exact shape that produced the lamp defect.

---

## 3. Claim 2 — `EncroachingBlockingGeometry`, and what `pawn_fits=0` actually means

### 3.1 It is `UWorld::`, not `AActor::`

`Engine/Source/Runtime/Engine/Classes/Engine/World.h:3942`
`UE_API bool EncroachingBlockingGeometry( const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment = NULL );`

Implementation: `Engine/Source/Runtime/Engine/Private/LevelActor.cpp:1443`
`bool UWorld::EncroachingBlockingGeometry(const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment)`

A repo-wide grep of the whole `Engine/` tree returns **10 hits** and **none** is an `AActor`
member. Any project note that cites `AActor::EncroachingBlockingGeometry` is citing a function that
does not exist.

### 3.2 What it tests

`LevelActor.cpp:1450-1454` — returns `false` (does not encroach) if `TestActor == nullptr` **or if
the actor has no root component**. Then:

- `:1462-1474` picks a single component: `MoveComponent->UpdatedPrimitive` if the actor has a
  `UMovementComponent`, else `IMovementInterface::GetUpdatedObject()`. **Only that one component is
  tested**, and only if `:1481` `MovedPrimComp->IsQueryCollisionEnabled()`.
- Without a movement component (`:1506-1532`) it tests the **root** primitive component, then
  **every colliding child component** (`:1538-1562`).
- The actual overlap test — `ComponentEncroachesBlockingGeometry_NoAdjustment`, `LevelActor.cpp:1263`:

```
1271:  ECollisionChannel const BlockingChannel = PrimComp->GetCollisionObjectType();
1272:  FCollisionShape const CollisionShape = PrimComp->GetCollisionShape(-Epsilon);
1284:      PrimComp->InitSweepCollisionParams(Params, ResponseParams);
1300:      return World->OverlapBlockingTestByChannel(TestWorldTransform.GetLocation(), TestWorldTransform.GetRotation(), BlockingChannel, CollisionShape, Params, ResponseParams);
```

So: **query channel = the pawn's own object channel** (`GetCollisionObjectType()`), **blocking-only**
(via `FCollisionResponseParams`), shape = the component's collision shape **shrunk by
`p.EncroachEpsilon`**, whose default is `0.15` **cm** —
`LevelActor.cpp:37-40`
`static TAutoConsoleVariable<float> CVarEncroachEpsilon(TEXT("p.EncroachEpsilon"), 0.15f, TEXT("Epsilon value used during encroachment checking for shape components\n0: use full sized shape. > 0: shrink shape size by this amount (world units)"));`

⚠️ Note the unit: 0.15 **world units = 0.15 cm**, not 0.15 m. A park mesh at actor scale 100 has
its collision in cm, so the tolerance is effectively nil there. Do not treat `p.EncroachEpsilon` as a
scale correction.

### 3.3 ⛔ The load-bearing consequence: `pawn_fits=0` is a *preference*, not a block

`Engine/Source/Runtime/Engine/Private/GameModeBase.cpp:1096-1137`, `AGameModeBase::FindPlayerStart`:

```
1098:  APawn* PawnToFit = PawnClass ? PawnClass->GetDefaultObject<APawn>() : nullptr;
1114:      FVector ActorLocation = PlayerStart->GetActorLocation();
1115:      const FRotator ActorRotation = PlayerStart->GetActorRotation();
1116:      if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
1117:      {
1118:          UnOccupiedStartPoints.Add(PlayerStart);
1119:      }
1120:      else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
1121:      {
1122:          OccupiedStartPoints.Add(PlayerStart);
1123:      }
...
1128:      if (UnOccupiedStartPoints.Num() > 0)
1129:      {
1130:          FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
1131:      }
1132:      else if (OccupiedStartPoints.Num() > 0)
1133:      {
1134:          FoundPlayerStart = OccupiedStartPoints[FMath::RandRange(0, OccupiedStartPoints.Num() - 1)];
1135:      }
```

Three facts, all decisive:

1. **`PawnToFit` is the class default object** (`GetDefaultObject<APawn>()`), tested at the
   `PlayerStart`'s location/rotation. So the verdict is "does the *default* capsule fit here",
   not "does the pawn that will actually be spawned fit here".
2. **A start that encroaches is still used** — it moves to `OccupiedStartPoints` and
   `FindTeleportSpot` (`LevelActor.cpp:1123-1260`) nudges it up in Z, then in XY, trying up to
   **8 axis permutations** before the pawn has begun play (`:1204`
   `const int32 Iterations = (TestActor->HasActorBegunPlay() ? 1 : 8);`).
   **Only an encroaching start that `FindTeleportSpot` also rejects is discarded entirely.**
3. **Discards are silent.** No log line, no warning. Both remaining arrays are still selected from.

**Consequence:** a census field `pawn_fits=0` on `PlayerStart_0` is **not** a spawn-blocking verdict
and must never be reported as one. It means "this start is second choice". The recorded
`L_HomeDawn` behaviour — a pawn spawning at the engine fallback `(-94, -10, 80)` rather than the
authored start — is *consistent with* `FindPlayerStart` returning `nullptr`, which requires **both**
arrays empty, i.e. `EncroachingBlockingGeometry` AND `FindTeleportSpot` both failing. **A lone
`pawn_fits=0` does not explain that**, and a fix justified by `pawn_fits=0` alone would be chasing a
preference flag. If `L_HomeDawn` needs a diagnosis, the instrument must also report
`FindTeleportSpot` success, or the raw reason `GetRootComponent()`/`IsQueryCollisionEnabled()` was
false.

---

## 4. Claim 3 — `set_actor_transform` and "omitted fields become IDENTITY"

### 4.1 The MCP tool has no per-component parameters at all

`set_actor_transform` is Epic's own `EditorToolset` plugin, not project code —
`Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/actor.py:120-152`:

```
120:    @toolset_registry.tool_call
121:    @staticmethod
122:    def set_actor_transform(
123:        actor: unreal.Actor, xform: unreal.Transform, worldspace: bool = True) -> bool:
...
136:        require_editable(actor)
137:        blueprint = unreal.BlueprintEditorLibrary.get_blueprint_asset(actor.get_outer())
138:        if blueprint:
139:            root = ActorTools.get_root_component(actor)
140:            if root:
141:                root.modify()
142:                root.set_relative_transform(xform, False, True)
143:                BlueprintTools.compile_blueprint(blueprint)
144:            return True
145:        root = actor.root_component
146:        if root:
147:            root.modify()
148:        if worldspace:
149:            actor.set_actor_transform(xform, False, True)
150:        else:
151:            actor.set_actor_relative_transform(xform, False, True)
152:        return True
```

`xform` is **required**. There is no `location=` / `rotation=` / `scale=` on this tool. Every
project note that describes `set_actor_transform` as taking three optional components is describing
**the caller's `unreal.Transform(...)` expression**, not the tool.

### 4.2 ⛔ Omitted fields get the UFUNCTION's declared defaults — and for `scale` that is `(1,1,1)`, not zero

`PyWrapperStruct.cpp:462-505`, the MakeFunc path:

```
475:      PY_UFUNCTION_STACK(FuncParams, InFuncDef.Func);
476:      PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);
477:      for (int32 ParamIndex = 0; ParamIndex < Params.Num(); ++ParamIndex)
...
481:          PyObject* PyValue = Params[ParamIndex];
482:          if (PyValue)
483:          {
484:              if (!PyConversion::NativizeProperty_InContainer(PyValue, ParamDef.ParamProp, FuncParams.GetMemory(), 0))
```

`:476` pre-seeds **every** parameter with the UFUNCTION's declared default, and the loop at `:477-489`
overwrites only the arguments actually supplied. There is no "leave the existing value alone" and no
injection of identity. The two paths are:

- **Omitted and has a C++ default** → that default is used. For `Transform`:
  `KismetMathLibrary.h:3932` `MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));`
  so an omitted `scale` is **`(1,1,1)`**.
- **Omitted and has no default** → hard `TypeError` from `PyGenUtil.cpp:1123`
  `"%s() required argument '%s' (pos %d) not found"`.

⛔ **Therefore "omitted fields become IDENTITY" is refuted as written.** Specifically, an omitted
`scale` **cannot** be `(0,0,0)`, so an omitted scale cannot be what zeroed 27 factory actors. Either
the caller passed a zero vector explicitly, or a wrapper/MCP schema injected `"0,0,0"`, or a
sequence/dict path default-constructed a `Vector` on the caller's side. The "27 actors zeroed"
incident therefore has **no established root cause**, and the standing project rule
(`AGENTS.md` §2.5, "`set_actor_transform` treats OMITTED fields as IDENTITY") is carrying a
mechanism that does not exist in this build.

**Consequence for the fix:**
- Keep sending the **complete** transform, with **keywords**, on every call. That is correct under
  every reading and costs nothing.
- Use `location=` / `rotation=` / `scale=` (Make-function names), not `translation=` / `scale3d=`.
- **Delete or re-word the `AGENTS.md` §2.5 identity rule.** Replace it with the measured rule:
  *omitted arguments are filled from `KismetMathLibrary::Make*`'s C++ defaults — `Transform.scale`
  defaults to `(1,1,1)`, `Rotator`'s three have none — and never from identity; the binding raises a
  `TypeError` for a missing required argument rather than silently zeroing.*
- Re-open the "27 actors zeroed" incident as **UNVERIFIED / unexplained by this binding**, and
  capture the actual caller script next time. Do not cite the identity rule as its cause.

---

## 5. Claim 4 — Chaos Cloth non-finite values and the stability knobs

All paths relative to `Engine/Plugins/`.

### 5.1 The non-finite write-back — CONFIRMED at the cited line

`ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothSimulationProxy.cpp:986-995`:

```
986:          if (bSimulationDataCheckFinite)
987:          {
988:              UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.", *OwnerComponent.GetName());
989:              ensure(bSimDataIsFinite);
990:              if (!bSimDataIsFinite && bSimulationDataResetOnNonFinite)
991:              {
992:                  bNeedResetClothFromNanCheck = true;
993:              }
994:          }
```

`bSimDataIsFinite` is declared `:934` and computed at `:944`
(`ispc::TransformClothSimulDataAndCheckFinite(...)`) plus a per-element check at `:974`.

⛔ **Note for triage:** the guard is `bSimulationDataCheckFinite`, a separate switch. If that flag
is off you get **no warning and no `ensure`** — a silent non-finite write-back. Any claim that
"the non-finite warning did not fire" must therefore first establish that
`bSimulationDataCheckFinite` was on.

### 5.2 `NumSubsteps` — the property-key mechanism, exactly as the project recorded

**The Dataflow node registers the key** —
`ChaosClothAssetDataflowNodes/Source/…/ChaosClothAssetDataflowNodes/Private/ChaosClothAsset/SimulationSolverConfigNode.cpp:14-28`:

```
14:  void FChaosClothAssetSimulationSolverConfigNode::AddProperties(FPropertyHelper& PropertyHelper) const
15:  {
16:      PropertyHelper.SetProperty(this, &NumIterations);
17:      PropertyHelper.SetProperty(this, &MaxNumIterations);
18:      const float DynamicSubstepDeltaTimeValue = bEnableDynamicSubstepping ? DynamicSubstepDeltaTime : 0.f;
19:      PropertyHelper.SetProperty(TEXT("DynamicSubstepDeltaTime"), DynamicSubstepDeltaTimeValue);
20:      PropertyHelper.SetPropertyBool(this, &bEnableNumSelfCollisionSubsteps);
21:      PropertyHelper.SetProperty(this, &NumSelfCollisionSubsteps);
22:
23:      PropertyHelper.SetSolverProperty(FName(TEXT("NumSubsteps")), NumSubstepsImported,
24:          [](UE::Chaos::ClothAsset::FCollectionClothFacade& ClothFacade)-> int32
25:           {
26:               return ClothFacade.GetSolverSubSteps();
27:           }, {});
28:  }
```

Two distinct mechanisms in one function: `NumIterations` / `MaxNumIterations` /
`DynamicSubstepDeltaTime` / self-collision substeps are **node-local properties**, while
`NumSubsteps` goes through `SetSolverProperty(FName(TEXT("NumSubsteps")), …)` — a **solver property
key** written into the Chaos collection.

**The solver reads the key** — `ChaosCloth/Source/ChaosCloth/Private/ChaosCloth/ChaosClothingSimulationSolver.cpp:1530-1534`:

```
1530:  int32 FClothingSimulationSolver::GetNumSubsteps() const
1531:  {
1532:      return Config ? GetNumSubsteps(Config->GetProperties(SolverLOD), ClothingSimulationSolverDefault::NumSubsteps) :
1534:             ClothingSimulationSolverDefault::NumSubsteps;
```

`Config->GetProperties(SolverLOD)` is the per-LOD solver property map. **Not Project Settings.**
A repo-wide grep for `SetNumSubsteps(` finds **only two callers, both in Movie Render Pipeline**
(`Engine/Plugins/MovieScene/MovieRenderPipeline/Source/MovieRenderPipelineCore/Private/MoviePipelineUtils.cpp:1338`
and `:1393`). There is no PIE/game path that pushes a `NumSubsteps` value into the solver after
construction — it is baked at asset-build time from the Dataflow graph.

**`SolverSubSteps` really is a different field consumed only by a hash** —
`ChaosClothAsset/Source/ChaosClothAsset/Private/ChaosClothAsset/CollectionClothFacade.cpp:71`
`ResultHash = HashCombineFast(ResultHash, GetTypeHash(GetSolverSubSteps()));`

A whole-engine grep for `GetSolverSubSteps(` returns 5 hits, all inside that same file plus the
declaration at `CollectionClothFacade.h:102`: the hash (`:71`), the const getter (`:236-238`), a copy
(`:752`), the setter (`:1070-1076`), and the Dataflow default-reader
(`SimulationSolverConfigNode.cpp:26`). **No consumer feeds it to the solver.**

⚠️ **One correction to the project's wording, and it matters.** It is not quite true that
`SolverSubSteps` is consumed *only* by a type hash: it is also the **default the Dataflow node seeds
the `"NumSubsteps"` key from** (`SimulationSolverConfigNode.cpp:26`). So the two fields are related:
the asset field is the *input* that seeds the property key; the hash is the only other consumer. The
project's operational conclusion — that editing the asset's `SolverSubSteps` is not the same as
changing the live substep count, and that neither is reachable from Project Settings — **holds**.

### 5.3 `NumIterations` and the other stability knobs — defaults and clamps

`ChaosClothingSimulationSolver.cpp:98-103` — the shipped defaults:

```
 98:  static const int32 NumIterations = 1;
 99:  static const int32 MinNumIterations = 1;
100:  static const int32 MaxNumIterations = 10;
101:  static const int32 NumSubsteps = 1;
102:  static const int32 MinNumSubsteps = 1;
103:  static const FRealSingle DynamicSubstepDeltaTime = 0.f;
```

`:2211-2217` — dynamic substepping:

```
2211:  const int32 ConfigNumSubsteps = FMath::Max(GetNumSubsteps(Properties, ClothingSimulationSolverDefault::NumSubsteps),
2212:      ClothingSimulationSolverDefault::MinNumSubsteps);
2214:  const Softs::FSolverReal ConfigDynamicSubstepDeltaTime = GetDynamicSubstepDeltaTime(Properties, ClothingSimulationSolverDefault::DynamicSubstepDeltaTime); //  This is in ms
2217:  NumUsedSubsteps = ConfigDynamicSubstepDeltaTime > (Softs::FSolverReal)0.f ? FMath::Clamp(FMath::RoundToInt32(DeltaTime * 1000.f / ConfigDynamicSubstepDeltaTime), 1, ConfigNumSubsteps) : ConfigNumSubsteps;
```

`:2232-2248` — iterations, and the frame-rate coupling:

```
2232:  const int32 ConfigMaxNumIterations = FMath::Max(
2233:      GetMaxNumIterations(Properties, ClothingSimulationSolverDefault::MaxNumIterations),
2234:      ClothingSimulationSolverDefault::MinNumIterations);
2236:  const int32 ConfigNumIterations = FMath::Clamp(
2237:      GetNumIterations(Properties, ClothingSimulationSolverDefault::NumIterations),
2238:      ClothingSimulationSolverDefault::MinNumIterations,
2239:      ConfigMaxNumIterations);
2244:  const int32 TimeDependentNumIterations = bClothSolverDisableTimeDependentNumIterations ?
2245:      ConfigNumIterations :
2246:      FMath::RoundToInt32(SolverFrequency * DeltaTime * (Softs::FSolverReal)ConfigNumIterations);
2248:  PBDEvolution->SetIterations(FMath::Clamp(TimeDependentNumIterations, 1, ConfigMaxNumIterations));
```

`:2252` `const Softs::FSolverReal SubstepDeltaTime = DeltaTime / (Softs::FSolverReal)NumUsedSubsteps;`

**Engineering reading:** `NumIterations` is scaled by `SolverFrequency * DeltaTime` and hard-clamped
to `1..MaxNumIterations` (default max **10**). Raising `DeltaTime` raises the iteration *demand*, but
it saturates at 10 — so **more sim time buys you capped iterations over a longer step, which is the
worst case for a stiff cloth.** Increasing `NumSubsteps` (or enabling dynamic substepping) shortens
`SubstepDeltaTime` and is the lever that actually costs time. Damping and the other
`FChaosClothAssetSimulationAerodynamicsConfigNode` values are node-local properties (same pattern as
`:16-21`) and are likewise baked at asset build time.

### 5.4 `MaxPhysicsDeltaTime` — the one knob Project Settings *can* reach

```
ClothSimulationProxy.cpp:131    , MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)
ClothSimulationProxy.h:212      const float MaxDeltaTime;        // const, captured in the ctor
ClothSimulationContext.cpp:20   DeltaTime = FMath::Min(InDeltaTime, MaxDeltaTime);
ClothSimulationContext.cpp:34-40 static const IConsoleVariable* const CVarMaxDeltaTimeTeleportMultiplier = IConsoleManager::Get().FindConsoleVariable(TEXT("p.Cloth.MaxDeltaTimeTeleportMultiplier"));
                                 constexpr float MaxDeltaTimeTeleportMultiplierDefault = 1.5f;
                                 bTeleport = (InDeltaTime > MaxDeltaTime * MaxDeltaTimeTeleportMultiplier) ? true : …
```

`PhysicsSettings.h:319-321`
`/** Max Physics Delta Time to be clamped. */ UPROPERTY(config, EditAnywhere, meta=(ClampMin="0.0013", … ClampMax="1.0"), Category=Framerate) float MaxPhysicsDeltaTime;`
default `PhysicsSettings.cpp:22` `, MaxPhysicsDeltaTime(1.f / 30.f)` = **33.3 ms**.

⛔ **Two traps this creates for the cloth lane:**
1. `MaxDeltaTime` is `const` and captured **in the proxy constructor** (`ClothSimulationProxy.h:212`,
   `.cpp:131`). Raising the Project Settings value does **not** affect an already-constructed proxy —
   it must be re-created (PIE restart / respawn the component). A lane that edits the setting and
   sees no change has not disproved anything.
2. Lowering `MaxPhysicsDeltaTime` makes the sim **more stable per step but slow-motion relative to
   wall clock** whenever a frame exceeds it, and at `> 1.5 ×` the value it triggers
   `bTeleport`, i.e. a **reset**, not a smoother step. `p.Cloth.MaxDeltaTimeTeleportMultiplier` is the
   knob that decides reset-vs-continue.

**Consequence:** the only stability lever reachable without rebuilding the cloth asset through the
Dataflow graph is `MaxPhysicsDeltaTime` + `p.Cloth.MaxDeltaTimeTeleportMultiplier`, and it must be
evaluated on a **fresh** proxy. `NumSubsteps` requires editing the Dataflow graph of the asset
(a `SimulationSolverConfig` node) and re-saving `CA_GN_Cloak.uasset`. `SolverSubSteps` on the asset
is the seed value for the key, not the live value — so if the graph node already has the intended
`NumSubsteps`, editing `SolverSubSteps` will do nothing observable.

---

## 6. Claim 5 — screenshot cost and the 640×360 decision

### 6.1 What is confirmed from source

**A readback is an explicit game-thread block.** `Engine/Source/Runtime/Engine/Private/UnrealClient.cpp:61-79`:

```
61:  bool FRenderTarget::ReadPixels(TArray< FColor >& OutImageData, FReadSurfaceDataFlags InFlags, FIntRect InSrcRect)
62:  {
63:      if(InSrcRect == FIntRect(0, 0, 0, 0))
64:      {
65:          InSrcRect = FIntRect(0, 0, GetSizeXY().X, GetSizeXY().Y);
66:      }
68:      OutImageData.Reset();
70:      // Read the render target surface data back.
71:      ENQUEUE_RENDER_COMMAND(ReadSurfaceCommand)(
72:          [RenderTarget_RT = this, SrcRect_RT = InSrcRect, OutData_RT = &OutImageData, Flags_RT = InFlags](FRHICommandListImmediate& RHICmdList)
73:          {
74:              RHICmdList.ReadSurfaceData(RenderTarget_RT->GetShaderResourceTexture(), SrcRect_RT, *OutData_RT, Flags_RT);
75:          });
76:      FlushRenderingCommands();
78:      return OutImageData.Num() > 0;
79:  }
```

Same shape in the hit-proxy path, `UnrealClient.cpp:2045-2055`
(`ENQUEUE_RENDER_COMMAND(ReadSurfaceCommand)` … `FlushRenderingCommands();`), scoped
`SCOPED_NAMED_EVENT(HitProxyReadback, FColor::Red)` at `:2030`. `OutData_RT` is a `TArray<FColor>`,
so the buffer is **`W × H × 4` bytes** and it is allocated and filled before the game thread resumes.

**A high-res screenshot is not one frame — the engine deliberately renders several.**
`UnrealClient.cpp:1684-1701`:

```
1684:      // Render the requested number of frames (at least once)
1685:      static const auto HighResScreenshotDelay = IConsoleManager::Get().FindTConsoleVariableDataInt(TEXT("r.HighResScreenshotDelay"));
1686:      const uint32 DefaultScreenshotDelay = 4;
1687:      uint32 FrameDelay = HighResScreenshotDelay ? FMath::Max(HighResScreenshotDelay->GetValueOnGameThread(), 1) : DefaultScreenshotDelay;
...
1693:      // Perform run-up.
1694:      while (FrameDelay)
1695:      {
1696:          HighResScreenshotBeginFrame(DummyViewport.Get());
1697:          if (FrameDelay == 1)
1698:          {
1699:              GIsHighResScreenshot = true;
```

and `UnrealClient.cpp:1660-1682` forces motion blur off, forces
`r.SceneColorFormat=5` / `r.PostProcessingColorFormat=1` and **`r.ForceLOD=0`** (highest LOD,
`:1681`) before that run-up.

The cvar, `Engine/Source/Runtime/Core/Private/HAL/ConsoleManager.cpp:4183-4188`:

```
4183:  static TAutoConsoleVariable<int32> CVarHighResScreenshotDelay(
4184:      TEXT("r.HighResScreenshotDelay"),
4185:      4,
4186:      TEXT("When high-res screenshots are requested there is a small delay to allow temporal effects to converge.\n"
4187:           " Default: 4. Using a value below the default will disable TemporalAA for improved image quality."),
```

`UnrealClient.cpp:1684-1700` + `ConsoleManager.cpp:4186` together state the design intent in
Epic's own words: the run-up exists **so temporal effects converge**. That is the cost being paid
for: extra full-quality, highest-LOD frames before the capture.

### 6.2 What that justifies, and what it does not

Justified from source: **the cost of a capture is proportional to pixels × frames, and it forces
maximum LOD and a 128-bit scene colour.** Going from a full-window capture to 640×360 reduces the
readback buffer by the pixel ratio and reduces the run-up frame cost by the same ratio. That is a
real, sourced reason to prefer a small capture for iteration shots.

⛔ **The "0.45 s" figure is UNVERIFIED.** I did not measure it and found it in no engine source, no
Epic doc and no log. Nothing above licenses a number. If the project wants that figure it must come
from a timed run with a stat/`SCOPED_NAMED_EVENT` counter, and the number must be recorded with the
resolution it was measured at — per `Research/CAPTURE_EXPOSURE_ARTIFACT.md`, a cost figure without
its conditions is not a cost figure.

### 6.3 A source-level caution specific to this project

`r.HighResScreenshotDelay` "allows temporal effects to converge". This project renders with DLSS SR +
RR + Reflex (`AGENTS.md` §4). **Temporal effects therefore do not converge from a cold start at
640×360** — the first frames are ghosting, not scene. A tiny capture is defensible for *layout and
silhouette* gates (does the lamp stand up, is the actor in frame) and **not** for image-quality
gates. §4.1's render gate asks "does it render / can the player leave it / can the player read it" —
those are layout and legibility questions, and a 640×360 temporal-unconverged frame answers the
first two and is **weak evidence for the third**. Keep 640×360 for the cheap gate; do not let it
become the reason a lighting or aliasing defect is declared closed.

---

## 7. UNVERIFIED — what I could not confirm, and what I searched

| Item | Why unverified | What I searched |
|---|---|---|
| **`unreal.Rotator(0)` / `unreal.Rotator()` with omitted args at runtime** | Requires a live editor or a `-ExecutePythonScript` run; I am the read-only web lane and must not touch the shared editor. `MakeRotator`'s three params have no C++ defaults (`KismetMathLibrary.h:2253-2256`) yet the doc prints `= 0.0`; `PyGenUtil.cpp:1117-1124` raises a `TypeError` when `ParamDefaultValue` is unset. **Pass all three.** | `KismetMathLibrary.h`, `PyWrapperStruct.cpp:346-395`, `PyGenUtil.cpp:1072-1131` |
| **The MCP `set_actor_transform` JSON schema** — whether it injects `"0,0,0"` for an omitted scale, which is the only mechanism I found that could explain the "27 actors zeroed" incident | The tool is generated from the Python signature, but the **MCP resource layer** that turns it into a tool schema lives in `Engine/Plugins/Experimental/ModelContextProtocol` and I did not locate a `set_actor_transform` string anywhere in it | `ModelContextProtocol` (all `.cpp`/`.h`), all engine `Content/Python/*.py` for `set_actor_transform` / `capture_viewport`, project `Plugins/`, `_staging/**/*.py` |
| **`CaptureViewport`'s implementation** — the six-`annotations` contract, its actual resolution source, and whether it uses `HighResShot` or `ReadPixels` | Not present in the engine's Python plugins, not in `ModelContextProtocol`; the only `Screenshot` hits there are in
`ModelContextProtocolResourcesTests.cpp:133-146`, a resource-URI test | same search as above, plus `Engine/`-wide `set_actor_transform`/`CaptureViewport` grep |
| **The "0.45 s" screenshot hitch** | No source, no doc, no log. Not measured by me. | §6 |
| **`bSimulationDataCheckFinite` default value** — whether the non-finite `Warning`/`ensure` at `:988-989` fires by default in a Shipping/packaged build | I confirmed the guard name and the line, but did not trace its default | `ClothSimulationProxy.cpp` grep for `bSimulationDataCheckFinite` |
| **`p.EncroachEpsilon` under actor scale 100 (the park)** | Source confirms the value is `0.15` in *world units*; whether the project's scale-100 park meshes express collision in cm at runtime needs a live measurement | `LevelActor.cpp:37-40`, `:1265`, `:1272` |
| **Whether `test_scene.py:132` currently passes** | It is a runtime assertion; I read the file but did not execute it. Its *content* is consistent with the confirmed MakeRotator order, which is corroboration, not proof. | `editor_toolset/tests/test_scene.py:125-146` |
| **Cloth damping / `FChaosClothAssetSimulationAerodynamicsConfigNode` defaults** | Out of the brief's itemised list; the node-local-property pattern is confirmed but I did not enumerate the aerodynamics node's values | `SimulationSolverConfigNode.cpp`, whole-`Engine` grep for `SetSolverProperty` |

---

## 8. Two corrections the project should make regardless of this lane's conclusions

1. **`AGENTS.md` §2.5 / `docs/topic/tooling-contracts.md`: the "`set_actor_transform` treats OMITTED
   fields as IDENTITY" rule is wrong for UE 5.8.** Replace it with §4.2's measured rule. The rule as
   written makes a reader believe an omitted scale is `(0,0,0)`; it is `(1,1,1)`. The standing
   "always send the complete transform" practice is right and should be kept — for the right reason.
2. **`AGENTS.md` §2.4 / any note citing `AActor::EncroachingBlockingGeometry` is citing a
   non-existent function.** It is `UWorld::EncroachingBlockingGeometry`
   (`World.h:3942`, `LevelActor.cpp:1443`), and — more importantly — a `pawn_fits=0` census field is
   a **preference flag inside `FindPlayerStart`**, not a collision verdict that blocks a spawn. Any
   level-fix justified by `pawn_fits=0` is fixing the wrong thing.

Both are pointer-level mistakes of exactly the class §2.4's own "There is no stable anchor" rule
warns about: the sentence read as verified and nobody re-opened it.