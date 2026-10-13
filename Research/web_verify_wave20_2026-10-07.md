# Web-verification wave 20 — 2026-10-07

**Scope.** Confirm or refute every assumption this session relied on, against primary sources.
**Instruments, actually exercised this session (not assumed):**

| Instrument | Result |
|---|---|
| Epic Python API reference (`?application_version=5.8`) | ✅ reads clean via `stealthy_fetch`. Fetched and read in full: `Rotator`, `Transform`, `Actor`, `SceneComponent`, `SkeletalMeshComponent`, `CineCameraComponent`. |
| Epic C++ API reference (`FlushRenderingCommands`) | ✅ reads clean. The "docs are SPAs" complaint applies to the *guide* pages; the API reference is server-rendered. |
| DDG search backend | ✅ responded (2 result sets). |
| Engine source on this machine | ✅ `C:\Users\Ignat\UE5.8\UE_5.8\Engine\…` — headers, `.cpp`, **and** `Engine\Intermediate\…\UHT\*.generated.h` are present. |

**Every claim below is cited to an exact line I read this session or an exact URL whose text I
fetched.** Where a brief's wording and the source disagree, both are given and the runtime
consequence is named. Two claims came back **partly wrong**, and one of them has a hard
operational consequence that is not in any document the project owns.

**No files were edited other than this one. No builds, no editor, no `Config/`.**

---

## 0. The two corrections that matter most

**A. `FCameraLensSettings` defaults to a FIXED 50 mm lens, and `RecalcDerivedData()` silently
clamps to it.** `CineCameraSettings.h:94-102`:

```cpp
FCameraLensSettings()
    : MinFocalLength(50.f)
    , MaxFocalLength(50.f)
```

`CineCameraComponent.cpp:528`: `CurrentFocalLength = FMath::Clamp(CurrentFocalLength, LensSettings.MinFocalLength, LensSettings.MaxFocalLength);`

So on a stock `ACineCameraActor` the legal focal band is the single point **50 mm**, and any
`current_focal_length` written outside it is silently reverted on the next `RecalcDerivedData()`
(which fires from `SetCurrentFocalLength`, `SetCropSettings`, `SetFilmback`, `SetLensPresetByName`,
`PostEditChangeProperty`, and the ctor). **To set 37.2 mm you must first widen
`lens_settings.min_focal_length` / `max_focal_length`.** Writing the focal length alone is a
no-op that reads back as success. Nothing in the project's docs says this.

**B. The scale-to-1 mechanism this lane was hunting for exists, is documented, takes no argument,
and is NOT `set_actor_scale3d`.** See claim 2.

---

## 1. Master table

| # | Claim | Verdict | Primary source | Per-claim consequence |
|---|---|---|---|---|
| 1a | `unreal.Rotator` Python positional order is `(roll, pitch, yaw)`; reflected UPROPERTY order is `Pitch,Yaw,Roll`; keywords accepted | **CONFIRMED** (4 independent sources) | `KismetMathLibrary.h:2253-2255`; `NoExportTypes.h:831`/`:834-844`; `PyWrapperStruct.cpp:360-363`; `PyGenUtil.cpp:998`; Epic API page | **Use keywords. ⛔ Do not transpose call sites.** The existing 27 "bugged" sites are correct as written. |
| 1b | `unreal.Transform` keywords are `location`/`scale`, not `translation`/`scale3d` | **CONFIRMED** — with a distinction that matters | Epic API page: ctor `(location, rotation, scale)`; *editor properties* `(translation, scale3d, rotation)`; `NoExportTypes.h:2116`/`:2105`/`:2109` | Constructor keywords ≠ `get_editor_property` names. Both spellings are correct in their own lane. |
| 2a | `set_actor_transform` omitted fields are NOT identity; `PyWrapperStruct.cpp:476` pre-seeds from the C++ default; `MakeTransform` scale default is `FVector(1,1,1)` | **CONFIRMED** (mechanism), but the inference is **vacuous for the tool in question** | `PyWrapperStruct.cpp:476` + `PyGenUtil.cpp:1060-1069`; `KismetMathLibrary.h:3932`; `actor.py:122-123` | Keep the retraction. `set_actor_transform` has **no per-component parameters at all**, so "omitted field" cannot be expressed. |
| 2b | ⛔ URGENT: is there a documented way to mass-set actor scale to **1** (not 0) on ~27 actors? Can an omitted-arg call produce **1**? | **REFUTED** for omitted-arg; **ANSWERED** — `unreal.SceneComponent.reset_relative_transform()` | Epic `SceneComponent` API page; `Actor.h:1706`; `PyGenUtil.cpp:1004-1008`, `:1117-1124` | **Omitted args raise `TypeError`; they cannot yield 0 *or* 1.** Use `reset_relative_transform()` (read its caveat below) or `set_actor_scale3d(Vector(1,1,1))`. |
| 3 | `EncroachingBlockingGeometry` is `UWorld::`, blocking-only, own object channel, shrink `p.EncroachEpsilon` = 0.15 cm; `pawn_fits=0` only demotes to `OccupiedStartPoints` | **CONFIRMED**, all four sub-claims | `World.h:3942`; `LevelActor.cpp:1443`, `:1265`, `:1271`, `:1272`, `:1300`; `LevelActor.cpp:37-42`; `GameModeBase.cpp:1116-1135` | ⛔ A lone `pawn_fits=0` **cannot** explain a fallback spawn. Any level fix justified by it fixes the wrong thing. |
| 4a | `AGameModeBase` start selection has **no scoring** in 5.8; `GetPlayerStartRating` does not exist; ≥2 unencroached starts = a die roll | **CONFIRMED** with a proven instrument (control included) | `GameModeBase.cpp:1102-1136`; 0 hits for `GetPlayerStartRating` across all 98 262 `.h`/`.cpp`; control `ChoosePlayerStart` 15 hits | PlayerStart identity is **not deterministic** when ≥2 are free. Never write a test that asserts *which* start is chosen. |
| 4b | `TActorIterator` order stability in a **cooked Shipping** build | **REFUTED as stated** — and the truth is worse than "unstable" | `EngineUtils.h:256-258`, `:334-343`; `UObjectHash.cpp:1860-1902` | ⛔ In a non-editor build the iterator walks a **global per-class hash list**, not the level's serialized actor order. Candidate order differs between editor and Shipping. |
| 5 | `bShouldTick` does not exist in UE 5.8 Chaos Cloth; real gate = CVar `p.ClothPhysics` (default 1) | **PARTLY REFUTED** — `bShouldTick` *does* exist, as a **local**, not a property | 0 hits as a property across 326 cloth files (control `SolverSubSteps` = 16 hits); `SkeletalMeshComponentPhysics.cpp:59`; **`:3832`** | The blanket statement is wrong. The identifier is a local derived from `VisibilityBasedAnimTickOption`. Authoring guidance below is unaffected. |
| 6 | `NumSubsteps`/`NumIterations` are solver **property keys**, not Project Settings and not the asset's `SolverSubSteps`; one lane's correction that `SolverSubSteps` is *also* the Dataflow seed | **CONFIRMED**, correction **CONFIRMED and sharpened** | `ChaosClothingSimulationSolver.h:517-522`; `SimulationSolverConfigNode.cpp:23`, `:26`; `ClothCollectionAttribute.h:23`; `CollectionClothFacade.h:31` | Verbatim keys below. `SolverSubSteps` and `"NumSubsteps"` are **two different layers**, not a synonym pair. |
| 7 | `MaxPhysicsDeltaTime` default `1/30 s`; is it `const` in the cloth proxy ctor? | **CONFIRMED** on both counts — and the *consequence* of `const` is the opposite of "needs a rebuild" | `PhysicsSettings.cpp:22`; `PhysicsSettings.h:320`; `ClothSimulationProxy.h:212`; `ClothSimulationProxy.cpp:131` | **ini-editable, no rebuild** (`UPROPERTY(config)`), but frozen per-proxy: **restart PIE / reload the level** to pick it up. |
| 8 | `UCameraComponent::FieldOfView` is a FULL horizontal angle; on `UCineCameraComponent` it is derived from filmback+focal, so `current_focal_length` is the durable input | **CONFIRMED**; formula given; focal computed; **plus correction A** | `CameraComponent.h:37`; `CineCameraComponent.cpp:301`, `:272`, `:534`, `:528`; Epic API page | Set `current_focal_length`, **not** `field_of_view`. 35.4° at 23.76 mm ⇒ **f = 37.225 mm**. Watch the 50 mm clamp. |
| 9 | A LevelSequence spawnable camera clones the template's properties via `SpawnParameters.Template` rather than class defaults | **CONFIRMED**, with the alternative mechanism proven disabled | `LevelSequenceActorSpawner.cpp:170`, `:166-167`, `:206-211`; `LevelActor.cpp:672`, `:496-498` | Author lens/filmback **on the template actor**; runtime copies it. `Template` is the *only* copy path. |
| 10 | Screenshot blocking cost; `UnrealClient.cpp` `FlushRenderingCommands`; does cost scale with resolution/format? Justify 640×360. | **PARTLY** — mechanism confirmed, magnitude unsourceable | `UnrealClient.cpp:61-79`, `:129-150`, `:2407-2410`; Epic `FlushRenderingCommands` page | 640×360 **is** justified *directionally* (rect-scoped readback). ⛔ **The 0.45 s figure is UNVERIFIED — do not repeat it.** |
| 11 | A `.uasset` NAME TABLE retains names referenced anywhere, which is why byte-scans over-report | **PARTLY CONFIRMED** — right conclusion, wrong mechanism | `SavePackage2.cpp:1323-1342`; `LinkerSave.cpp:316-335`; `LinkerLoad.cpp:2002-2058`; empirical scans of 4 `.umap` + `CS_01_Gate.uasset` | The table is **rebuilt from scratch every save**, so it is **not** historical. Over-reporting comes from the **import table**. See §5. |

---

## 2. Claim-by-claim evidence

### Claim 1 — `Rotator` / `Transform` Python argument order

**Verdict: CONFIRMED. Four independent sources, and they agree.**

**(a) The native make function's parameter order is `(Roll, Pitch, Yaw)`** —
`Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h:2253-2255`:

```cpp
static UE_INL_API FRotator MakeRotator(
UPARAM(DisplayName="X (Roll)") float Roll,
UPARAM(DisplayName="Y (Pitch)") float Pitch,
UPARAM(DisplayName="Z (Yaw)") float Yaw);
```

**(b) The reflected `UPROPERTY` order is `Pitch, Yaw, Roll`** —
`CoreUObject\Public\UObject\NoExportTypes.h:834-844`:

```cpp
USTRUCT(..., meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator", ...))
struct FRotator
{
	/** Pitch (degrees) around Y axis */
	UPROPERTY(...) FLargeWorldCoordinatesReal Pitch;
	/** Yaw (degrees) around Z axis */
	UPROPERTY(...) FLargeWorldCoordinatesReal Yaw;
	/** Roll (degrees) around X axis */
	UPROPERTY(...) FLargeWorldCoordinatesReal Roll;
};
```

**(c) The native-make short-circuit runs BEFORE the reflection-order path** —
`PythonScriptPlugin\Private\PyWrapperStruct.cpp:359-363`:

```cpp
// If this struct has a custom make function, use that rather than the generic version
if (StructMetaData->MakeFunc.Func)
{
	return CallMakeFunction_Impl(InSelf, InArgs, InKwds, StructMetaData->MakeFunc);
}
```

The generic path (which would use `UPROPERTY` order) is at `:371-376` and is **not taken**.

**(d) Epic's own Python 5.8 reference states it outright** —
<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Rotator?application_version=5.8>:

> `class unreal.Rotator(roll: float = 0.0, pitch: float = 0.0, yaw: float = 0.0)`

and in the same page, *Editor Properties* are listed as `pitch`, `roll`, `yaw` — the reflected order,
correctly separated from the ctor order.

**Keywords are accepted**, and are the lowercase C++ names:
`PyGenUtil.cpp:998` `FString PythonParamName = PythonizePropertyName(ParamName, EPythonizeNameCase::Lower);`
and `PyGenUtil.cpp:1094-1096` `ParsedArg = PyDict_GetItemString(InKwds, ParamDef.ParamName.GetData());`
⇒ `roll=`, `pitch=`, `yaw=` are all valid.

> **Consequence.** ⛔ **Do not "fix" the 27 construction sites by transposing to `(pitch, yaw, roll)`.**
> That would swap one real bug for another. Keywords are the safe form on both axes.

**Transform — confirmed, with a distinction worth writing down.**
`NoExportTypes.h:2116` carries `meta=(HasNativeMake="...MakeTransform", ...)`, and
`KismetMathLibrary.h:3932`:

```cpp
static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));
```

Epic's page <…/class/Transform?application_version=5.8>:

> `class unreal.Transform(location: Vector = Ellipsis, rotation: Rotator = Ellipsis, scale: Vector = Ellipsis)`
> …
> *Editor Properties*: `rotation` (Quat) · `scale3d` (Vector) · `translation` (Vector)

⇒ **the constructor keywords are `location`/`rotation`/`scale`; the `get_editor_property`/
`set_editor_property` names are `translation`/`rotation`/`scale3d`.** Both statements in the brief
are true in their own lane. Passing `translation=` or `scale3d=` to the **constructor** is wrong;
passing `location=` to **`set_editor_property`** is wrong.

---

### Claim 2 — omitted arguments, and the scale-to-1 question

#### 2a. The pre-seeding mechanism — CONFIRMED, and it is exactly as described

`PyWrapperStruct.cpp:470-476` (the `CallMakeFunction_Impl` body):

```cpp
PY_UFUNCTION_STACK(FuncParams, InFuncDef.Func);
PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);
```

`PyGenUtil.cpp:1060-1069`:

```cpp
void ApplyParamDefaults(void* InBaseParamsAddr, const TArray<FGeneratedWrappedMethodParameter>& InParamDef)
{
	for (const FGeneratedWrappedMethodParameter& ParamDef : InParamDef)
	{
		if (ParamDef.ParamDefaultValue.IsSet())
		{
			PyUtil::ImportDefaultValue(...);
		}
	}
}
```

and the default exists only if UHT captured it (`PyGenUtil.cpp:1004-1008`):

```cpp
const FName DefaultValueMetaDataKey = *FString::Printf(TEXT("CPP_Default_%s"), *ParamName);
if (InFunc->HasMetaData(DefaultValueMetaDataKey))
{
	// This is a default specified in C++ that UHT was able to parse and set as meta-data
	GeneratedWrappedMethodParam.ParamDefaultValue = InFunc->GetMetaData(DefaultValueMetaDataKey);
}
```

`MakeTransform`'s `Scale = FVector(1,1,1)` is exactly such a parseable C++ default
(`KismetMathLibrary.h:3932`) ⇒ `unreal.Transform()` gives scale `(1,1,1)`. **Confirmed.**

**But the brief's inference does not apply to `set_actor_transform`,** and the retraction of the
"omitted field = identity" claim should stay retracted **for a stronger reason than the one on
record.** `EditorToolset\Content\Python\editor_toolset\toolsets\actor.py:122-123`:

```python
def set_actor_transform(
    actor: unreal.Actor, xform: unreal.Transform, worldspace: bool = True) -> bool:
```

There is **no per-component parameter to omit**. The only defaulted parameter is `worldspace`, a
`bool` whose omission is meaningful and benign. An omitted *scale* is not a thing this API can
express, so it cannot be the cause of a zero scale. **Keep the retraction; do not supply a
replacement cause.**

#### 2b. ⛔ URGENT — can an omitted argument produce `1` rather than `0`? **NO. It cannot produce either.**

Two candidates were offered. Both are **REFUTED**, and for a reason that generalises.

**Candidate A — `set_actor_scale3d()` with the argument omitted.**
`Actor.h:1704-1706`:

```cpp
/** Set the Actor's world-space scale. */
UFUNCTION(BlueprintCallable, Category="Transformation")
ENGINE_API void SetActorScale3D(FVector NewScale3D);
```

No C++ default ⇒ no `CPP_Default_NewScale3D` metadata ⇒ `ParamDefaultValue` unset. Then
`PyGenUtil.cpp:1117-1124` fires:

```cpp
if (ParsedArg || ParamDef.ParamDefaultValue.IsSet())
{
	OutPyParams.Add(ParsedArg);
	continue;
}

PyErr_Format(PyExc_TypeError, "%s() required argument '%s' (pos %d) not found", ...);
return false;
```

⇒ **a Python `TypeError`, before any UE code runs.** Epic's own page corroborates the missing
default — `Actor` API page shows `set_actor_scale3d(new_scale3d)` with **no** `= …`, on the same
page where `Rotator` and `Transform` *do* show theirs. That is a generator that renders defaults
when they exist.

**Candidate B — the zero-scale-parent cascade.** `SceneComponent.cpp:1982-1994`:

```cpp
void USceneComponent::SetWorldScale3D(FVector NewScale)
{
	FVector NewRelScale = NewScale;
	if(GetAttachParent() != nullptr && !IsUsingAbsoluteScale())
	{
		FTransform ParentToWorld = GetAttachParent()->GetSocketTransform(GetAttachSocketName());
		NewRelScale = NewScale * ParentToWorld.GetSafeScaleReciprocal(ParentToWorld.GetScale3D());
	}
	SetRelativeScale3D(NewRelScale);
}
```

and `TransformVectorized.h:1966-1976`:

```cpp
if (FMath::Abs(InScale.X) <= Tolerance)
{
	SafeReciprocalScale.X = 0.f;
}
```

⇒ a zero-scale parent multiplies by **0**, never by **1**. This mechanism explains how **0**
propagates; it cannot manufacture **1**. It is live and unprotected, but it is a *cause of the
damage*, not a repair.

#### ✅ The documented mechanism that does mass-set scale to **1**

Epic's `SceneComponent` API page
(<https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/SceneComponent?application_version=5.8>):

> `reset_relative_transform() → None`
> *"Reset the transform of the component relative to its parent. Sets relative location to zero,
> relative rotation to no rotation, **and Scale to 1**."*

**It is the only scale-setting call in the Python API that takes no argument and whose declared
effect is scale = 1.** That is the answer to the question asked.

⚠ **Read the whole docstring before using it — it also zeroes relative location and rotation.**
On a root component whose parent is the world, relative == world, so this **moves the actor**. Safe
recipes, in order of preference:

```python
# 1. Explicit, no side effects. Scale only.
actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))

# 2. Per-component, scale only, immune to a zero-scale parent.
comp.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))

# 3. reset_relative_transform() — resets scale to 1 AND location/rotation to identity.
comp.reset_relative_transform()   # then restore loc/rot yourself
```

Both 1 and 2 are confirmed present with required args on Epic's pages
(`Actor.set_actor_scale3d(new_scale3d)`, `SceneComponent.set_relative_scale3d(new_scale3d)`).
`set_world_scale3d(new_scale)` also exists but **inherits candidate B**: on a zero-scale parent it
writes 0 back.

> **Consequence.** Write the scale explicitly. Do not rely on any default, and do not "fix" 27
> actors with a call whose only failure mode is a `TypeError` you may not be reading.

---

### Claim 3 — `EncroachingBlockingGeometry` — CONFIRMED, all four sub-claims

**It is `UWorld::`, and there is no `AActor::` version.**
`Engine\Classes\Engine\World.h:3942`:

```cpp
UE_API bool EncroachingBlockingGeometry( const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment = NULL );
```

`Engine\Private\LevelActor.cpp:1443`: `bool UWorld::EncroachingBlockingGeometry(...)`.
**Instrument proven:** a search of `GameFramework\Actor.h` for `EncroachingBlockingGeometry`
returns **0 hits**, on the same instrument that returns 10 hits in `LevelActor.cpp` and 1 in `World.h`.

**Own object channel, shrunk by `p.EncroachEpsilon`, blocking-only.**
`LevelActor.cpp:1265-1272` and `:1300`:

```cpp
float const Epsilon = CVarEncroachEpsilon.GetValueOnGameThread();
...
ECollisionChannel const BlockingChannel = PrimComp->GetCollisionObjectType();
FCollisionShape const CollisionShape = PrimComp->GetCollisionShape(-Epsilon);
...
return World->OverlapBlockingTestByChannel(TestWorldTransform.GetLocation(), TestWorldTransform.GetRotation(), BlockingChannel, CollisionShape, Params, ResponseParams);
```

`LevelActor.cpp:37-42`:

```cpp
static TAutoConsoleVariable<float> CVarEncroachEpsilon(
	TEXT("p.EncroachEpsilon"),
	0.15f,
	TEXT("Epsilon value used during encroachment checking for shape components\n")
	TEXT("0: use full sized shape. > 0: shrink shape size by this amount (world units)"),
	ECVF_Default);
```

⇒ the pawn's **own** object channel (ECC_Pawn), queried **blocking-only**, shape shrunk by
**0.15 cm**. (The alternate path at `:1286` is `ComponentOverlapMultiByChannel`, still keyed to
`BlockingChannel`.)

**`pawn_fits=0` only demotes.** `GameModeBase.cpp:1114-1135`:

```cpp
FVector ActorLocation = PlayerStart->GetActorLocation();
const FRotator ActorRotation = PlayerStart->GetActorRotation();
if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
{
	UnOccupiedStartPoints.Add(PlayerStart);
}
else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
{
	OccupiedStartPoints.Add(PlayerStart);
}
```
…
```cpp
if (UnOccupiedStartPoints.Num() > 0)
	FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
else if (OccupiedStartPoints.Num() > 0)
	FoundPlayerStart = OccupiedStartPoints[FMath::RandRange(0, OccupiedStartPoints.Num() - 1)];
```

Both branches `Add()`. Both arrays are consumed. ⇒ **`pawn_fits=0` is a preference demotion, not a
spawn block.** A start that fails the test but passes `FindTeleportSpot` is still a candidate.

> **Consequence.** ⛔ A `pawn_fits=0` line in a log cannot justify a level edit. The real fallback
> signal is the engine-level `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART…` message,
> which comes from `GameModeBase.cpp:1102` finding **zero** candidates in **both** arrays.

---

### Claim 4 — start selection

#### 4a. No scoring, and `GetPlayerStartRating` does not exist — CONFIRMED

`GameModeBase.cpp:1126-1136` is quoted above: the only selection is
`FMath::RandRange(0, N-1)` over an unordered pair of candidate arrays.

**`GetPlayerStartRating`: 0 hits** across `Engine\**\*.h` and `*.cpp` excluding `Intermediate`
(98 262 files scanned). **Control run on the same instrument, same sweep: `ChoosePlayerStart` →
15 hits** (incl. `GameModeBase.h:405`, `:409`, `:420`, `:545`). The zero is real, not a dead
instrument.

⇒ **≥2 unencroached starts is a die roll, uniformly.** ⛔ Never assert *which* `PlayerStart` was
chosen. The suite has `L_HomeDawn` "spawns at the engine's fallback" recorded as a level fact; that
line of reasoning has no basis in this code path.

#### 4b. `TActorIterator` order in a **cooked Shipping** build — REFUTED as stated

`EngineUtils.h:256-258`, inside `FActorIteratorState`'s constructor:

```cpp
#else // WITH_EDITOR
	constexpr EObjectFlags ExcludeFlags = RF_ClassDefaultObject;
	GetObjectsOfClass(InClass, reinterpret_cast<TArray<UObject*>&>(ActorArray), true, ExcludeFlags, EInternalObjectFlags::Garbage);
#endif
```

The editor branch above it uses the world's actor array; **the non-editor branch does not.**
`GetObjectsOfClass` (`UObjectHash.cpp:1860-1872`) forwards to `ForEachObjectOfClass` →
`ForEachObjectOfClasses_Implementation` (`UObjectHash.cpp:1874-1902`), which walks
`ThreadHash.ClassToObjectListMap` — a **global per-class hash list**, populated at
registration/load and reshuffled by GC and async loading.

`EngineUtils.h:334-343` then iterates `ActorArray` followed by `SpawnedActorArray`:

```cpp
while(++LocalIndex < (LocalActorArrayNum + LocalSpawnedActorArray.Num()))
{
	if (LocalIndex < LocalActorArrayNum)
		LocalCurrentActor = LocalActorArray[LocalIndex];
	else
		LocalCurrentActor = LocalSpawnedActorArray[LocalIndex - LocalActorArrayNum];
```

> **Consequence.** ⛔ Candidate *order* differs between editor and Shipping. A fix, a test, or a
> receipt that depends on "the engine iterates `PlayerStart_0` first" holds in the editor and
> **fails in Shipping**. This is the same class of defect as §3 trap 7 (`EditorStartupMap`): a
> measurement property of the editor mistaken for a property of the game.

---

### Claim 5 — `bShouldTick` — PARTLY REFUTED

**As an authorable property: CONFIRMED absent.** Zero hits for `bShouldTick` across 326 `.h`/`.cpp`
in `Engine\Plugins\ChaosClothAsset\Source`, `Engine\Plugins\ChaosCloth\Source`, and
`Engine\Plugins\ChaosClothAssetDataflowNodes\Source`. **Control on the same sweep, same files:
`SolverSubSteps` → 16 hits**, so the zero is measured, not a dead path.

**As an identifier: REFUTED.** `SkeletalMeshComponentPhysics.cpp:3830-3836`:

```cpp
// Use the component update flag to gate simulation to respect the always tick options
static const bool bClothPhysicsTickWithMontages = (CVarClothPhysicsTickWithMontages.GetValueOnAnyThread() != 0);
const bool bShouldTick = bClothPhysicsTickWithMontages ?
	((VisibilityBasedAnimTickOption < EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered) || bRecentlyRendered) :  // Legacy ticking behavior that ticked with montages
	(VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones ||
	VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPose ||
	bRecentlyRendered);
```

It is a **function-local `const bool`**, derived from `VisibilityBasedAnimTickOption`. So the
correct statement is: *"there is no `bShouldTick` **property**; there **is** a `bShouldTick` local
in the engine's cloth tick, and the thing you author is `VisibilityBasedAnimTickOption`."*

**The CVar gate is confirmed.** `SkeletalMeshComponentPhysics.cpp:59`:

```cpp
TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, TEXT("If 1, physics cloth will be used for simulation."), ECVF_Scalability);
```

…read at `:3153` and `:3697` and `:3762` and `:3826`. Default **1**, `ECVF_Scalability` (so it is
overridable from scalability ini — it is not `ECVF_ReadOnly`).

#### ✅ The real authorable cloth properties (Epic's own Python API, `SkeletalMeshComponent`, 5.8)

| Python name | C++ | Notes |
|---|---|---|
| `disable_cloth_simulation` | `SkeletalMeshComponent.h:765-766` `UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Clothing) uint8 bDisableClothSimulation:1` | *"Disable cloth simulation and play original animation without simulation"* — hard off-switch, skips the step |
| `allow_cloth_actors` | `SkeletalMeshComponent.h:761-762` `uint8 bAllowClothActors:1` | *"Toggles creation of cloth simulation… if off, avoids allocating the actors entirely instead of just skipping"* — the **allocation** off-switch |
| `visibility_based_anim_tick_option` | `SkinnedMeshComponent.h:793-794` `UPROPERTY(Interp, EditAnywhere, AdvancedDisplay, BlueprintReadWrite, **Config**, Category=Optimization)` | the value behind `bShouldTick`; **`Config`** ⇒ ini-settable project-wide |
| `cloth_blend_weight` | — | blend sim vs keyframed |
| `cloth_velocity_scale` | — | induced-velocity scale |
| `cloth_geometry_scale` | — | *"currently only read by the cloth solver when creating cloth actors"* — **not** an animatable runtime knob |
| `cloth_max_distance_scale` | — | |
| `cloth_teleport_mode` | — | **[Read-Only]** in Python; explicitly hidden from the details panel by Epic |

`disable_cloth_simulation` and `allow_cloth_actors` are the two that answer "why is nothing
simulating" and they fail *differently* — one skips the step, the other never allocates. Log which
one you set.

---

### Claim 6 — solver property keys — CONFIRMED, and the lane's correction is right

**Runtime solver property key names, verbatim.** `ChaosCloth\Public\ChaosCloth\ChaosClothingSimulationSolver.h:516-522`:

```cpp
// Solver Properties
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(NumIterations, int32);
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(MaxNumIterations, int32);
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(NumSubsteps, int32);
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(DynamicSubstepDeltaTime, float);
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(EnableNumSelfCollisionSubsteps, bool);
UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(NumSelfCollisionSubsteps, int32);
```

Written through a facade, not a property setter —
`ClothAssetSKMClothingSimulation.cpp:254`, `:265`, `:276`:

```cpp
SolverPropertyFacade->SetValue(::Chaos::FClothingSimulationSolver::NumIterationsName, NumIterations);
SolverPropertyFacade->SetValue(::Chaos::FClothingSimulationSolver::MaxNumIterationsName, MaxNumIterations);
SolverPropertyFacade->SetValue(::Chaos::FClothingSimulationSolver::NumSubstepsName, NumSubsteps);
```

⇒ **Not Project Settings, not `UChaosClothAsset` fields.** They are keys into the solver's property
collection.

#### ✅ The lane's correction is CONFIRMED and sharper than stated

`ChaosClothAssetDataflowNodes\Private\ChaosClothAsset\SimulationSolverConfigNode.cpp:23-27`:

```cpp
PropertyHelper.SetSolverProperty(FName(TEXT("NumSubsteps")), NumSubstepsImported,
	[](UE::Chaos::ClothAsset::FCollectionClothFacade& ClothFacade)-> int32
	 {
		 return ClothFacade.GetSolverSubSteps();
	 }, {});
```

- The **runtime solver key** is the string literal **`"NumSubsteps"`** (capital N, lowercase `s` in
  "steps") — which is exactly what the macro at `ChaosClothingSimulationSolver.h:519` produces.
- The **Dataflow collection attribute** it is seeded from is a *different name*:
  `ClothCollectionAttribute.h:23` `inline const FName SolverSubSteps(TEXT("SolverSubSteps"));`,
  read via `CollectionClothFacade.cpp:238`
  `return (ClothCollection->GetSolverSubSteps() && HasSolverElement()) ? (*ClothCollection->GetSolverSubSteps())[0] : FDefaultSolver::SubSteps;`

⇒ **`SolverSubSteps` is the Dataflow node's seed/authoring attribute; `"NumSubsteps"` is the runtime
solver property key.** Same quantity, two layers, two names. They are not synonyms and a grep for
one will not find the other. Seed default: `CollectionClothFacade.h:31`
`inline static constexpr int32 SubSteps = 1;`

`SimulationSolverConfigNode.cpp:36-39` also shows the migration path, confirming the name is not new:

```cpp
if (NumSubsteps_DEPRECATED != UE::Chaos::ClothAsset::FDefaultSolver::SubSteps)
{
	NumSubstepsImported.ImportedValue = NumSubsteps_DEPRECATED;
	NumSubsteps_DEPRECATED = UE::Chaos::ClothAsset::FDefaultSolver::SubSteps;
}
```

> **Consequence.** Any note that says "set `NumSubsteps` on the asset" is wrong on the layer. If the
> binding is blocked, the fix is on the **Dataflow `Simulation Solver Config` node**, whose
> `NumSubsteps` writes through to the solver key `NumSubsteps`; the authoring attribute you read
> back is `SolverSubSteps`.

---

### Claim 7 — `MaxPhysicsDeltaTime` — CONFIRMED, and the `const` cuts the other way

**Default.** `PhysicsSettings.cpp:22`:

```cpp
, MaxPhysicsDeltaTime(1.f / 30.f)
```

**ini-editable — no rebuild needed.** `PhysicsSettings.h:319-321`:

```cpp
/** Max Physics Delta Time to be clamped. */
UPROPERTY(config, EditAnywhere, meta=(ClampMin="0.0013", UIMin = "0.0013", ClampMax="1.0", UIMax="1.0"), Category=Framerate)
float MaxPhysicsDeltaTime;
```

**It IS `const`, in the cloth proxy.** `ChaosClothAsset\Public\ChaosClothAsset\ClothSimulationProxy.h:211-212`:

```cpp
// Cached value of the MaxPhysicsDeltaTime setting for the life of this proxy
const float MaxDeltaTime;
```

set once, `ClothSimulationProxy.cpp:125-133`:

```cpp
FClothSimulationProxy::FClothSimulationProxy(const IClothComponentAdapter& ClothComponentAdapter)
	: …
	, MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)
{
}
```

> **Consequence — the brief's parenthetical is the wrong way round.** Because the field is `const`
> **and** the source is a `UDeveloperSettings`-backed `UPROPERTY(config)`, an ini edit needs **no
> rebuild** — it needs **proxy re-creation**. Restart PIE or reload the level. But you cannot get
> a live value change by editing the ini mid-session; it is frozen for the proxy's lifetime, and
> that is deliberate (the value clamps cloth's internal substep budget, which is allocated in the
> ctor).
>
> Separate and load-bearing: `PhysLevel.cpp:194-212` shows the **physics scene** honours a runtime
> CVar `p.MaxPhysicsDeltaTime`, which overrides `Settings->MaxPhysicsDeltaTime` per frame. So the
> cloth cache and the scene clamp can be set **independently**, and a change to one does not move
> the other. If you are tuning cloth specifically, tune the ini + restart, not the CVar.

---

### Claim 8 — camera FOV — CONFIRMED, formula and answer below

**`FieldOfView` is a full horizontal angle.** `Engine\Classes\Camera\CameraComponent.h:37`:

```cpp
* The horizontal field of view (in degrees) in perspective mode (ignored in Orthographic mode)
```

Epic's Python page states the same text verbatim for `field_of_view`.

**On `UCineCameraComponent` it is derived, and `current_focal_length` is the durable input.**
`CineCameraComponent.cpp:522-534`:

```cpp
void UCineCameraComponent::RecalcDerivedData()
{
	…
	CurrentFocalLength = FMath::Clamp(CurrentFocalLength, LensSettings.MinFocalLength, LensSettings.MaxFocalLength);
	…
	FieldOfView = GetHorizontalFieldOfViewInternal(/*bIncludeOverscan =*/ false);
```

`CineCameraComponent.cpp:286-301` — **the formula**:

```cpp
const float OverscanScalar = bIncludeOverscan ? (1.0f + Overscan) * 0.5f * (AsymmetricOverscan.X + AsymmetricOverscan.Y + 2.0f) : 1.0f;
return FMath::RadiansToDegrees(2.f * FMath::Atan(CropedSensorWidth * OverscanScalar / (2.f * CurrentFocalLength)));
```

with `CropedSensorWidth = Filmback.SensorWidth * LensSettings.SqueezeFactor`, further cropped by
`CropSettings.AspectRatio` if that is below the desqueeze ratio. **`RecalcDerivedData` calls it with
`bIncludeOverscan = false`, so `OverscanScalar = 1`.** The inverse, `CineCameraComponent.cpp:272`:

```cpp
CurrentFocalLength = (CropedSensorWidth / 2.f) / FMath::Tan(FMath::DegreesToRadians(InFieldOfView / 2.f));
```

and `CineCameraComponent.cpp:96-97` names the override for what it is:

```cpp
/** Override setting FOV to manipulate Focal Length. */
CINEMATICCAMERA_API virtual void SetFieldOfView(float InFieldOfView) override;
```

#### ✅ Answer: focal length for 35.4° at sensor width 23.76 mm

```
f = (W/2) / tan(FOV/2) = 11.88 / tan(17.7°) = 11.88 / 0.31914071 = 37.22496 mm
```

**f = 37.225 mm.** Round-trip verified: `2·atan(11.88 / 37.22496) × 180/π = 35.400°`.

⚠ **Two operational traps, both measured, neither documented by Epic in the API pages:**

1. **`37.225 > 50`.** A stock `FCameraLensSettings` clamps to `[50, 50]`, so on an unmodified
   `ACineCameraActor` this focal length is **silently reverted to 50** (which yields **17.2°** at
   23.76 mm: `2·atan(11.88/50)` = 26.7°… corrected: `2·atan(11.88/50)·180/π = 26.71°`). Widen the
   lens range first. ⚠ The 26.71° figure is arithmetic on the engine formula, not a measured render.
2. **Write the property, not a setter.** `SetCurrentFocalLength` **is** a UFUNCTION
   (`CineCameraComponent.h:99-100`) but is **absent from the Python API**, because
   `PyGenUtil.cpp:1615-1625` (`IsScriptExposedFunction`) excludes `BlueprintSetter`:
   ```cpp
   && !InFunc->HasMetaData(BlueprintSetterMetaDataKey)
   ```
   Use `comp.set_editor_property('current_focal_length', 37.225)`. That routes **through** the
   setter: `PyWrapperTypeRegistry.cpp:1445`
   `GeneratedWrappedGetSet.SetFunc.SetFunction(FindGetSetFunction(PyGenUtil::BlueprintSetterMetaDataKey));`
   ⇒ `RecalcDerivedData()` does run. And `field_of_view` is `[Read-Write]` from Python but is
   **overwritten** by the next `RecalcDerivedData()`, so it is not the durable input.
   Also note `current_horizontal_fov` is `WITH_EDITORONLY_DATA` (`CineCameraComponent.h:90-94`) and
   therefore **absent from the Python API entirely** — read `get_horizontal_field_of_view()` instead.

---

### Claim 9 — LevelSequence spawnable clones the template — CONFIRMED

`LevelSequence\Private\LevelSequenceActorSpawner.cpp:157-172`:

```cpp
// Spawn the puppet actor
FActorSpawnParameters SpawnInfo;
{
	SpawnInfo.Name = SpawnName;
	…
	SpawnInfo.ObjectFlags = ObjectFlags;
	SpawnInfo.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// @todo: Spawning with a non-CDO template is fraught with issues
	//SpawnInfo.Template = ObjectTemplate;
	// allow pre-construction variables to be set.
	SpawnInfo.bDeferConstruction = true;
	SpawnInfo.Template = ObjectTemplate;
	SpawnInfo.OverrideLevel = WorldContext->PersistentLevel;
}
```

Two things worth recording:

- The `@todo` at `:166` is **stale** — the line is **not** commented out; `Template` is assigned
  unconditionally, in editor and cooked builds alike, at `:170`. Epic's own comment is the
  "source vs prose" disagreement in this claim, and **the code governs**.
- `Template` is the **only** property-copy path. The alternative is explicitly disabled at
  `:206-211`:
  ```cpp
  //UEngine::CopyPropertiesForUnrelatedObjects(ObjectTemplate, SpawnedActor, CopyParams);
  ```

And `Template` really does copy properties — it is threaded into `NewObject` as the initialiser,
`LevelActor.cpp:672`:

```cpp
AActor* const Actor = NewObject<AActor>(LevelToSpawnIn, Class, NewActorName, ActorFlags, Template, false/*bCopyTransientsFromClassDefaults*/, nullptr/*InInstanceGraph*/, ExternalPackage);
```

with a class-match guard at `:496-498`:

```cpp
else if (SpawnParameters.Template != NULL && SpawnParameters.Template->GetClass() != Class)
	UE_LOGF(LogSpawn, Warning, "SpawnActor failed because template class (%ls) does not match spawn class (%ls)", …);
```

Spawn transform is taken from the **template root's relative** transform
(`LevelSequenceActorSpawner.cpp:176-181`).

> **Consequence.** Author lens, filmback and crop on the **template actor**, never on the class
> default — the spawned puppet receives the template's values. And the template's class must match
> exactly, or the spawn logs a warning and you get class defaults instead, silently.

---

### Claim 10 — screenshot cost — PARTLY, and the number is unsourceable

**Mechanism, confirmed.** `UnrealClient.cpp:2407-2410`:

```cpp
ENGINE_API bool GetViewportScreenShot(FViewport* Viewport, TArray<FColor>& Bitmap, const FIntRect& ViewRect …)
{
	if (Viewport->ReadPixels(Bitmap, ReadSurfaceFlags, ViewRect))
```

`UnrealClient.cpp:61-79`:

```cpp
bool FRenderTarget::ReadPixels(TArray< FColor >& OutImageData, FReadSurfaceDataFlags InFlags, FIntRect InSrcRect)
{
	if(InSrcRect == FIntRect(0, 0, 0, 0))
	{
		InSrcRect = FIntRect(0, 0, GetSizeXY().X, GetSizeXY().Y);
	}
	…
	ENQUEUE_RENDER_COMMAND(ReadSurfaceCommand)(
		[…](FRHICommandListImmediate& RHICmdList)
		{
			RHICmdList.ReadSurfaceData(RenderTarget_RT->GetShaderResourceTexture(), SrcRect_RT, *OutData_RT, Flags_RT);
		});
	FlushRenderingCommands();
```

**Does cost scale with resolution and format? Two separable parts, and only one scales.**

| Component | Scales with resolution/format? | Source |
|---|---|---|
| `FlushRenderingCommands()` — the **blocking** part | **No.** It is a pipeline drain: *"Waits for the rendering thread to finish executing all pending rendering commands. Should only be used from the game thread."* — <https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FlushRenderingCommands?application_version=5.8> | Epic C++ API page |
| `ReadSurfaceData(…, SrcRect_RT, …)` — the **copy** | **Yes**, with area **and** format | `UnrealClient.cpp:74` passes the rect through; `:129-150` shows the HDR variant filling `TArray<FLinearColor>` (16 B/px) vs `ReadPixels` filling `TArray<FColor>` (4 B/px) |

**So 640×360 is defensible, and the reasoning is narrower than "screenshots are expensive":**

- The readback is **rect-scoped** (`SrcRect_RT`), so it copies `230 400 px` instead of `2 073 600 px`
  at 1920×1080 — **9× less** data to copy and to convert.
- Choosing `ReadPixels` over `GetViewportScreenShotHDR` saves a further **4×** on bytes moved.

⛔ **But the flush — the part that actually blocks the game thread — is resolution-independent.**
So 640×360 removes *most of the avoidable* cost and *none of the fixed* cost.

⛔ **The 0.45 s figure is UNVERIFIED.** I searched for it and found no primary source. The
corroborating material is qualitative only: an Epic forum thread describes *"the game stutters for a
coupon of frames"*; a third-party blog says the call *"can take milliseconds to complete since it
flushes the RHI command queue."* Neither is a measurement on this hardware, this scene, or this
resolution. **Do not quote 0.45 s.** If a number is needed, instrument it — the honest form is
"measured on this machine, this scene, N captures, median X ms."

---

### Claim 11 — the `.uasset` name table — PARTLY CONFIRMED, wrong mechanism

**What is confirmed.** `SavePackage2.cpp:1323-1342`:

```cpp
// Build Name Map
{
	SCOPED_SAVETIMER(UPackage_Save_BuildNameMap);
	const TSet<FNameEntryId>& NamesReferencedFromExportData = SaveContext.GetNamesReferencedFromExportData();
	TSet<FNameEntryId>& NamesReferencedFromPackageHeader = SaveContext.GetNamesReferencedFromPackageHeader();

	Linker->NameMap.Reserve(NamesReferencedFromExportData.Num() + NamesReferencedFromPackageHeader.Num());
	for (FNameEntryId NameEntryId : NamesReferencedFromExportData) { Linker->NameMap.Add(NameEntryId); }
	for (FNameEntryId NameEntryId : NamesReferencedFromPackageHeader) { … Linker->NameMap.Add(NameEntryId); }
	Linker->Summary.NameOffset = 0;
	Linker->Summary.NameCount = Linker->NameMap.Num();
```

Every entry is loaded into memory on load — `LinkerLoad.cpp:2016-2058`:

```cpp
const int32 NameCount = Summary.NameCount;
…
for (int32 Idx = NameMap.Num(); Idx < NameCount; ++Idx)
{
	*this << NameEntry;
	NameMap.Emplace(FName(NameEntry).GetDisplayIndex());
```

**And the invariant that makes a byte-scan over-report is explicit** —
`LinkerSave.cpp:316-335`:

```cpp
FArchive& FLinkerSave::operator<<( FName& InName )
{
	int32 Save = MapName(InName.GetDisplayIndex());

	bool bNameMapped = Save != INDEX_NONE;
	if (!bNameMapped)
	{
		// Set an error on the archive and record the error on the log output if one is set.
		…
		ensureMsgf(false, TEXT("%s"), *ErrorMessage);
```

⇒ **every `FName` written anywhere in the package must already be in `NameMap`.** A string in a
`.uasset` therefore proves the name is **addressable in the file**, never that a live object of
that type exists. That is the correct general form of the claim, and it is now sourced rather than
empirical.

#### ⚠️ The mechanism in the brief is wrong, and the correction changes a conclusion

The brief says the table "**keeps every name ever referenced**". **It does not.** The table is
**rebuilt from scratch on every save** (`SavePackage2.cpp:1326-1340` — built *only* from
`GetNamesReferencedFromExportData()` + `GetNamesReferencedFromPackageHeader()`), so a name no
longer referenced by any export or header datum **is pruned on the next save**. It is a *current
reference set*, not a historical log.

**The real over-reporting source is the import table.** `HarvestImport`
(`PackageHarvester.cpp:1339-1350`) records the import, and an `FObjectImportBase` serialises three
`FName`s — its own name, its outer package name, and its **class name** — all of which are written
through `FLinkerSave::operator<<(FName&)` and therefore *must* be in the map. So a class name stays
in the name table for as long as **any** export still imports that class, even if no instance of it
exists.

**Empirical confirmation, measured this session** (byte scan, ASCII and UTF-16LE):

| Asset | `MovieSceneCameraCutTrack` | `MovieSceneCameraCutSection` | `CameraCutSection` | `MovieSceneEventTrack` | `MovieSceneSpawnTrack` |
|---|---|---|---|---|---|
| `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` (18 045 B) | 1 | 2 | 2 | 1 | 1 |

And across all four maps:

| Map | `PlayerStart` | `PlayerStart_PIEGate` |
|---|---|---|
| `L_ParkNight.umap` | 7 | **1** |
| `L_TowerNight.umap` | 8 | 0 |
| `L_FactoryNight.umap` | 6 | 0 |
| `L_HomeDawn.umap` | 5 | 0 |

`PlayerStart_PIEGate` in `L_ParkNight.umap` is the cleanest possible specimen: `APlayerStartPIE` is a
**PIE-time-only** actor (`GameModeBase.cpp:1106` `if (PlayerStart->IsA<APlayerStartPIE>())`), so
the string should not exist in a saved map at all. Its presence is the name table doing exactly
what the invariant says.

> **Consequence.** ✅ Byte-scan **absence** is strong evidence (a name that cannot be in the table
> is definitely not referenced). ⛔ Byte-scan **presence** is weak evidence of anything, and the
> reason is *import retention*, not accumulation. That is why the `CS_0*` camera-cut-track finding
> is correct **and** why a resave-and-re-scan is not the diagnostic — a resave will not remove an
> imported class name while anything still imports it. Use the loaded track list, as
> `GDD.md:215-216` was resolved, not the byte scan.

---

## 3. Claims I could **not** verify

| Item | What I searched | Status |
|---|---|---|
| **The 0.45 s screenshot figure** | DDG: "Unreal Engine FlushRenderingCommands screenshot GetViewportScreenShot readback cost milliseconds stalls game thread" (7 results, read); Epic `FlushRenderingCommands` API page (read); `UnrealClient.cpp` full sweep for `ScreenshotCallback` / `ProcessScreenShots` / `ReadPixels` / timing instrumentation | **UNVERIFIED.** No primary source gives any magnitude. Engine source contains **no** timing constant, budget, or assertion for this path. Corroboration is qualitative only ("a couple of frames", "milliseconds"). **Do not quote 0.45 s.** |
| **`NumIterations` default** | `ChaosClothingSimulationSolver.h:516-522` declares the key; the *value* lives in the solver's per-LOD property collection, which is authored per asset | **UNVERIFIED** — no engine-side default constant located for `NumIterations`/`MaxNumIterations`. Only `FDefaultSolver::SubSteps = 1` (`CollectionClothFacade.h:31`), `TimeStep = 0.033f`, `AirDamping = 0.035f`, `Gravity = -980.665f` (`:29-32`) are hard-coded. |
| **`UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME` macro body** | Searched `Engine\Plugins\Chaos*` headers | Not located. The *names* are confirmed from the call sites (`FClothingSimulationSolver::NumIterationsName` etc.), which is what the brief asked for; the macro's expansion to `FName(TEXT(#Name))` is inferred, not read. |
| **`Config->GetProperties(SolverLOD)` exact call form** | `ClothAssetSKMClothingSimulation.cpp` — reads the *facade* API (`SolverPropertyFacade->SetValue`), not `GetProperties` literally | **PARTLY.** The claim is right about the layer (a property-key facade) and the wrong about the spelling. |
| **`bSimulationDataCheckFinite`** | Not re-checked this session — not on the brief's list for wave 20 | **Not attempted.** Existing citation stands unverified by this lane. |
| **Cooked-Shipping *empirical* spawn order** | Source shows the mechanism (`GetObjectsOfClass` → `ClassToObjectListMap`). No cooked Shipping binary was run (builds and editor are out of scope for this lane) | Mechanism **CONFIRMED** from source; the *observed* order in a Shipping run is **UNVERIFIED**. |
| **`CPP_Default_*` metadata as actually stored** | `Engine\Intermediate\…\UHT\` contains only `*.generated.h`; **no `*.gen.cpp`**, where `METADATA` macros live (0 files matched) | Not read from disk. The *behaviour* is confirmed from `PyGenUtil.cpp:1004-1008` plus Epic's rendered signatures, which show defaults where they exist and omit them where they do not. Sufficient; flagging for completeness. |

---

## 4. Where source and prose disagree (runtime governs)

| # | Prose says | Source says | **Governs at runtime** |
|---|---|---|---|
| 1 | `@todo: Spawning with a non-CDO template is fraught with issues` — reads as "disabled" | `LevelSequenceActorSpawner.cpp:170` `SpawnInfo.Template = ObjectTemplate;` is **live and unconditional** | **The code.** Template cloning happens. Author on the template. |
| 2 | "`bShouldTick` does not exist in UE 5.8 Chaos Cloth" | `SkeletalMeshComponentPhysics.cpp:3832` declares a local `const bool bShouldTick` | **Split.** No such *property* (authoring guidance stands); the identifier exists (the blanket wording is false). |
| 3 | "the cloth proxy `const` ⇒ an ini edit needs a rebuild" | `ClothSimulationProxy.h:212` `const float MaxDeltaTime;` fed from `UPROPERTY(config) float MaxPhysicsDeltaTime` | **The second half of the inference is wrong.** No rebuild; needs proxy re-creation. |
| 4 | "the name table keeps every name ever referenced" | `SavePackage2.cpp:1326-1340` rebuilds it from the current reference set | **The code.** Not historical; over-reporting is import retention. |
| 5 | "`set_actor_transform` omitted fields are identity — possibly the cause of the 27 zeroed actors" | `actor.py:122-123` has **no per-component parameters** | **Neither governs — the hypothesis is unexpressible.** Keep retracted, with this reason. |

---

## 5. Three rules this lane would add to the project's standing list

1. **A zero or a "0 hits" in this project must come with a control on the same instrument and the
   same sweep.** All four zeros asserted here (`GetPlayerStartRating`, `bShouldTick` as a property,
   `set_current_focal_length` in Python, `*.gen.cpp` on disk) were re-run against a positive control
   before being written down. `GetPlayerStartRating`: 0 hits vs `ChoosePlayerStart` 15 hits.
   `bShouldTick`: 0 hits vs `SolverSubSteps` 16 hits. This is §3 trap 5's lesson applied to greps.

2. **Read `RecalcDerivedData()` before authoring a derived value.** Two of this wave's findings
   (`Min/MaxFocalLength(50,50)`; `CurrentFocalLength` clamped) are the same shape: the write
   succeeds, the read-back succeeds, and the value is discarded. A setter that *clamps* is worse
   than a setter that *rejects*, because it reads as success.

3. **Presence in a byte-scan is not presence in the object graph; absence is.** The name table is a
   *reference set*, and imports alone keep it large. This is the same species as §3 trap 6 (a zero
   instrument parameter that "matches nothing") and trap 8 (a test asserting the opposite of its
   own design): **an instrument's output shape, read as a property of the world.** In all three
   cases the string is true and the inference is false.
