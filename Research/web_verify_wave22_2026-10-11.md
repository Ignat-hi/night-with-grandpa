# Web-verification wave 22 — 2026-10-11

**Lane:** WEB-VERIFICATION. **Scope:** 9 claims this project now depends on for delivery
decisions. **Mode:** no edits, no builds, no editor. One output file (this one).

**Primary sources used, and why they count as primary:**

| Source | Location / URL | Used for |
|---|---|---|
| Engine source (UE **5.8.3**, CL **58210709**, branch `++UE5+Release-5.8`) | `Engine\Build\Build.version` read this session | claims 1, 2, 5, 6, 7, 8, 9 |
| Epic Python API docs, UE 5.2 + 5.8 | `dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Rotator?application_version=5.2`, `…/class/Transform` | claims 3, 4 (corroboration, read in full) |
| Community conventions doc | `github.com/jingyyywu/unreal-agent-bridge/…/unreal_python.md` (read in full) | claim 3 (third source) |
| Project binaries | `Content\…\CS_01_Gate.uasset`, `CS_02_Factory.uasset`, `CS_03_Dawn.uasset`, `L_ParkNight.umap` | claim 9 (empirical) |
| Project source | `Source\GrandpaNight\GrandpaNightGameMode.cpp` | claim 1 (what the project actually measures) |

Method: engine source read directly (quote + `file:line`), byte-level scans parsed with the
engine's own serialization format, docs fetched and read in full. Where source and brief
prose disagree, both are reported and the runtime-governing one is named.

---

## 1. Summary table

| # | Claim | Verdict | Source | Quote / measurement |
|---|---|---|---|---|
| 1 | `pawn_fits=0` only demotes a PlayerStart to `OccupiedStartPoints`; both branches `Add()` | **CONFIRMED (1 refinement)** | `Engine\Source\Runtime\Engine\Private\GameModeBase.cpp:1116-1136` | see §2.1 — the 2nd branch is `else if (World->FindTeleportSpot(...))` |
| 2 | `EncroachingBlockingGeometry` is `UWorld::`; pawn's own object channel; blocking-only; shape shrunk 0.15 cm | **CONFIRMED (exact)** | `World.h:3942`, `LevelActor.cpp:1443`, `:37-42`, `:1271-1272`, `:1300`, `:1336-1337` | see §2.2 |
| 3 | `unreal.Rotator` positional order is `(roll,pitch,yaw)`; reflected order Pitch,Yaw,Roll; keywords accepted; do **not** transpose | **CONFIRMED (3 sources)** | `KismetMathLibrary.h:2253-2256`, `NoExportTypes.h:831-844`, `PyWrapperStruct.cpp:359-363`, `PyGenUtil.cpp:1112-1115`, Epic docs 5.2 | see §2.3 |
| 4 | `unreal.Transform` keywords are `location`/`scale`, not `translation`/`scale3d`; wrong keyword fails | **CONFIRMED** | `NoExportTypes.h:2116-2130`, `KismetMathLibrary.h:3932`, `PyGenUtil.cpp:1127-1147`, `PyWrapperStruct.cpp:475-476`, Epic docs 5.8 | see §2.4 |
| 5 | `bShouldTick` does not exist in 5.8 Chaos Cloth; real gate `p.ClothPhysics` default 1 | **CONFIRMED (scope correction)** | `ChaosClothAsset` plugin-wide scan + control; `SkeletalMeshComponentPhysics.cpp:59` | see §2.5 |
| 6 | `p.ChaosClothAsset.SimulationDataCheckFinite` default `true`; `:988` `UE_CLOGF`, `:989` `ensure` dedupes once/session | **CONFIRMED** | `ClothSimulationProxy.cpp:55-56`, `:986-994`, `AssertionMacros.h:362-366` | see §2.6 |
| 7 | Non-finite produced inside XPBD solver; only authorable handles are substeps/damping; solver exposes a stability knob reachable from C++/Dataflow | **PARTLY** | `ClothAssetSKMClothingSimulation.cpp:248-279`, `ClothAssetSKMClothingSimulationInteractor.h:48-50`, `SimulationSolverConfigNode.cpp:14-28` | knobs CONFIRMED; solver-side origin + damping NOT found — see §2.7 |
| 8 | Screenshot capture blocks and forces render flushes; ≥4 run-up frames forcing `r.ForceLOD=0`; cost scales with resolution | **CONFIRMED (path split)** | `UnrealClient.cpp:61-79`, `:2407-2429`, `:1620-1736`; `GameViewportClient.cpp:2369-2387` | see §2.8 |
| 9 | `.uasset` NAME TABLE retains every name ever referenced → byte-scans over-report | **CONFIRMED empirically (wording refinement)** | `UnrealNames.cpp:4457-4509`, `NameTypes.h:411-413`, `SavePackage2.cpp:1325-1340`, `PackageHarvester.cpp:1295/1333/1388` | see §2.9 |

---

## 2. Claim detail, with delivery consequence

### 2.1 Claim 1 — occupancy is a preference, not a spawn block — **CONFIRMED**

`AGameModeBase::ChoosePlayerStart_Implementation` (`GameModeBase.cpp:1093-1138`):

```cpp
1098:	APawn* PawnToFit = PawnClass ? PawnClass->GetDefaultObject<APawn>() : nullptr;
1099:	TArray<APlayerStart*> UnOccupiedStartPoints;
1100:	TArray<APlayerStart*> OccupiedStartPoints;
...
1116:			if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
1118:				UnOccupiedStartPoints.Add(PlayerStart);
1120:			else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
1122:				OccupiedStartPoints.Add(PlayerStart);
1124:		}
1126:	if (FoundPlayerStart == nullptr)
1128:		if (UnOccupiedStartPoints.Num() > 0)
1130:			FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
1132:		else if (OccupiedStartPoints.Num() > 0)
1134:			FoundPlayerStart = OccupiedStartPoints[FMath::RandRange(0, OccupiedStartPoints.Num() - 1)];
```

**Refinement to the brief's "both branches `Add()`":** it is a two-branch `Add`, but the
*occupied* branch is guarded by `else if (World->FindTeleportSpot(...))`. Three outcomes per
start: not-encroaching → `UnOccupied`; encroaching **but** a teleport spot exists →
`Occupied`; encroaching **and** no teleport spot → **in neither array**. So the combined
condition (encroach + no teleport spot) is the only occupancy case that removes a candidacy,
and it is invisible in a log that prints only the binary.

**What makes `pawn_fits=0` fire (engine sense):** `EncroachingBlockingGeometry` returning
**true** for the pawn **CDO** (`:1098`, not a live pawn) at the start transform — see §2.2
for the test itself.

**What actually produces a fallback/empty spawn (the part that matters for the delivery
decision).** Two distinct log families, from two different files:

- `GameModeBase.cpp:1184` `"FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating"` — fires only when `ChoosePlayerStart` returned **nullptr** (empty level, or every candidate dropped), after which `BestStart = World->GetWorldSettings()` (`:1188`).
- `GameModeBase.cpp:1234` `"SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type %ls at %ls"` — fires when `GetWorld()->SpawnActor<APawn>` returns null (`:1231`), i.e. the start **was** selected.
- The message the project's own receipt quoted (`LogSpawn: Warning: SpawnActor failed because of collision at the spawn location … for [GNCharacter]`, recorded at `GrandpaNightGameMode.cpp:322-323`) is emitted from `Actor.cpp:4478` (failed `FindTeleportSpot` under `AdjustIfPossibleButDontSpawnIfColliding`) or `Actor.cpp:4486` (`EncroachingBlockingGeometry` true under `DontSpawnIfColliding`) — i.e. the **pawn's own collision at the spawn transform**, not `ChoosePlayerStart`'s classification.

**⚠ Project-side correction — this is the delivery-relevant half.** The `pawn_fits=%d` column is
**not** the engine's occupancy classification. `GrandpaNightGameMode.cpp:505` calls the
project's own `CanPawnFitAt` (`:359-404`), which does
`World->OverlapMultiByObjectType(... FCollisionShape::MakeCapsule(Radius, HalfHeight) ...)`
against **`ECC_WorldStatic`** with **no epsilon shrink**, capsule size read from the
`AGNCharacter` CDO (34 r / 82 half-height) — and `:523-527` treats a `false` as a **veto**
("A blocked marker is NOT a candidate"). The engine would have demoted, not deleted. The
`Super::ChoosePlayerStart_Implementation` call at `:446` is still made and logged as
`engine_would_have_picked` for comparison.

**Consequence:** the engine-side claim is safe to keep in the docs ("a lone `pawn_fits=0`
cannot explain a fallback spawn"). But the shipped apr on rule rests on the *project's*
instrument, which is stricter than the engine's. The level fix (moving `AAA_Treeline_05`) is
what changed the output of **that** test; nothing in the engine's `ChoosePlayerStart` would
have selected `PlayerStart_0` over `PlayerStart_1` on occupancy grounds — the engine's list
contained both and preferred neither illegally.

### 2.2 Claim 2 — `EncroachingBlockingGeometry` — **CONFIRMED, exact**

- Declaration: `Engine\Source\Runtime\Engine\Classes\Engine\World.h:3942`
  `UE_API bool EncroachingBlockingGeometry( const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment = NULL );`
- Definition: `Engine\Source\Runtime\Engine\Private\LevelActor.cpp:1443`
  `bool UWorld::EncroachingBlockingGeometry(const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment)`
- Pawn's own object channel: `LevelActor.cpp:1271`
  `ECollisionChannel const BlockingChannel = PrimComp->GetCollisionObjectType();`
  (and the with-adjustment twin at `:1336`).
- Shape shrunk by epsilon: `LevelActor.cpp:1272`
  `FCollisionShape const CollisionShape = PrimComp->GetCollisionShape(-Epsilon);` with `:1265` `float const Epsilon = CVarEncroachEpsilon.GetValueOnGameThread();`
- Epsilon value: `LevelActor.cpp:37-42`
  `static TAutoConsoleVariable<float> CVarEncroachEpsilon(TEXT("p.EncroachEpsilon"), 0.15f, TEXT("Epsilon value used during encroachment checking for shape components\n0: use full sized shape. > 0: shrink shape size by this amount (world units)"), ECVF_Default);`
  → 0.15 **world units = 0.15 cm**. CONFIRMED.
- Blocking-only: `LevelActor.cpp:1300`
  `return World->OverlapBlockingTestByChannel(TestWorldTransform.GetLocation(), TestWorldTransform.GetRotation(), BlockingChannel, CollisionShape, Params, ResponseParams);`
- Null guards: `:1445-1448` (`TestActor == nullptr` → false), `:1451-1454` (no root component → false)
  — so a pawn class without a CDO/root reports "fits".
- Which shape is tested: `:1462-1474` picks the **movement component's** `UpdatedPrimitive`
  when the actor has one, else the `IMovementInterface`'s updated object.

**Consequence:** the engine's encroach test is exact and cheap, but it is a **CDO** test with a
0.15 cm shrink — marginal contacts read "fits". Where the project needs a *spawnability*
verdict it is right to use its own un-shrunk, `ECC_WorldStatic` capsule overlap; where it
needs to explain the engine's behaviour, the correct explanation is §2.1's third case, not
this test's strictness.

### 2.3 Claim 3 — `unreal.Rotator` argument order — **CONFIRMED**

Three corroborating sources.

**(a) Engine source.**

```cpp
KismetMathLibrary.h:2251-2256
/** Makes a rotator {Roll, Pitch, Yaw} from rotation values supplied in degrees */
UFUNCTION(BlueprintPure, Category="Math|Rotator", meta=(Keywords="construct build rotation rotate rotator makerotator", NativeMakeFunc))
static UE_INL_API FRotator MakeRotator(
    UPARAM(DisplayName="X (Roll)") float Roll,
    UPARAM(DisplayName="Y (Pitch)") float Pitch,
    UPARAM(DisplayName="Z (Yaw)") float Yaw);
```

```cpp
NoExportTypes.h:831-844
USTRUCT(immutable, noexport, BlueprintType, IsAlwaysAccessible, HasDefaults, HasNoOpConstructor, IsCoreType, meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator", HasNativeBreak="/Script/Engine.KismetMathLibrary.BreakRotator"))
struct FRotator
{
    ... Pitch;   // :836
    ... Yaw;     // :840
    ... Roll;    // :844
};
```

Binding chain: `PyWrapperStruct.cpp:359-363` "If this struct has a custom make function, use
that rather than the generic version" → `CallMakeFunction_Impl` (`:362`); the make function
is resolved from the `HasNativeMake` meta by `PyGenUtil.cpp:2522` /
`PyWrapperTypeRegistry.cpp:2329-2330`. Positional mapping happens in
`PyGenUtil::ParseMethodParameters`: `PyGenUtil.cpp:1112-1115` `else if (Index < NumArgs) { ParsedArg = PyTuple_GET_ITEM(InArgs, Index); }` — the i-th positional argument binds
to the **i-th parameter of `MakeRotator`**, i.e. `(Roll, Pitch, Yaw)`. Keywords are looked up
by parameter name (`:1096`) after `PythonizePropertyName(…, EPythonizeNameCase::Lower)`
(`PyGenUtil.cpp`), hence `roll=`, `pitch=`, `yaw=` are the accepted spellings.

**(b) Epic's Python API docs (UE 5.2), fetched and read in full:**

> *class* unreal.Rotator(*roll: float = 0.0*, *pitch: float = 0.0*, *yaw: float = 0.0*)
> … **Editor Properties:** `pitch` (double): Pitch (degrees) around Y axis · `roll` (double): Roll (degrees) around X axis · `yaw` (double): Yaw (degrees) around Z axis

**(c) Community conventions doc (read in full):**

> `unreal.Rotator(a, b, c)` is (roll, pitch, yaw), not (pitch, yaw, roll) … Always use the keyword form.

**"Do not transpose" is CORRECT, and here is why it is not a valid alternative:** transposing
to `(pitch, yaw, roll)` means the third value lands in `MakeRotator`'s **first** parameter
(`Roll`) — so `Rotator(-30, 0, 0)` intended as "pitch down 30" produces **Roll = −30**, a
silently wrong rotation. The generic property-order path (`NoExportTypes.h:836-844`:
Pitch, Yaw, Roll) is only reached for structs **without** a `HasNativeMake` function
(`PyWrapperStruct.cpp:365-390`); `FRotator` has one, so the make path always runs.

**Project-side measurement (informational):** `_staging\*.py` contains **60** positional
`unreal.Rotator(` / `unreal.Transform(` construction sites (regex
`unreal\.(Rotator|Transform)\(\s*[-0-9a-zA-Z_.]+\s*(,|\s)`, counted line-wise across 39
files), plus correct keyword forms in the same tree. The "24 remaining bugged sites" figure
in the brief is a subset (probably hand-triage); treat both as start points, and rewrite by
**keyword**, not by transposition.

**Consequence:** rewrite the sites as `unreal.Rotator(roll=…, pitch=…, yaw=…)`. A transposed
fix is a *silent* bug; a keyword fix is self-documenting and version-proof.

### 2.4 Claim 4 — `unreal.Transform` keywords — **CONFIRMED**

```cpp
NoExportTypes.h:2116-2130
USTRUCT(noexport, BlueprintType, IsAlwaysAccessible, HasDefaults, IsCoreType, meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeTransform", HasNativeBreak="/Script/Engine.KismetMathLibrary.BreakTransform"))
struct FTransform
{
    FQuat Rotation;      // :2121
    FVector Translation; // :2125
    FVector Scale3D;     // :2129
};
```

```cpp
KismetMathLibrary.h:3932
static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));
```

Epic's Python API docs (UE **5.8**, fetched and read in full) agree:

> class unreal.Transform(*location*: Vector = Ellipsis, *rotation*: Rotator = Ellipsis, *scale*: Vector = Ellipsis)
> **Editor Properties:** `rotation` (Quat) · `scale3d` (Vector) · `translation` (Vector)

**What happens on a wrong keyword — a hard error, not a silent ignore.**
`PyGenUtil::ParseMethodParameters` ends with:

```cpp
PyGenUtil.cpp:1127-1147
// Report any extra keyword args
if (RemainingKeywords > 0)
{
    ... const bool bIsExpected = InParamDef.ContainsByPredicate(...);
    if (!bIsExpected)
    {
        PyErr_Format(PyExc_TypeError, "%s() '%s' is an invalid keyword argument for this function", InPyMethodName, Keyword.GetData());
        return false;
    }
}
```

Related guards: too many positional+keyword args → `"…() takes at most %d arguments (%d given)"` (`:1081-1085`); the same argument by name and position → `"… argument given by name ('%s') and position (%d)"` (`:1104`); a missing required argument → `"required argument '%s' (pos %d) not found"` (`:1123`).

**Defaults are pre-seeded, so an omitted value cannot become a zero.**
`PyWrapperStruct.cpp:475-476`:

```cpp
PY_UFUNCTION_STACK(FuncParams, InFuncDef.Func);
PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);
```

with `ApplyParamDefaults` (`PyGenUtil.cpp`) doing `PyUtil::ImportDefaultValue(ParamDef.ParamProp, …, ParamDef.ParamDefaultValue.GetValue())` for every parameter that carries a declared C++ default — which is why `MakeTransform`'s omitted `Scale` is `(1,1,1)` and the identity-transform incident cannot be reproduced by this path.

**Consequence:** the trap is **loud** — `unreal.Transform(translation=…, scale3d=…)` raises a
`TypeError` immediately, so it cannot corrupt a wave of level edits quietly. The dangerous
variant is the **positional** mis-order (`location, rotation, scale` vs the property order
`rotation, translation, scale3d`), which fails silently. Audit call sites for positional
`Transform(` first, keywords second.

### 2.5 Claim 5 — `bShouldTick` and `p.ClothPhysics` — **CONFIRMED (with one scope correction)**

**The zero was proven, not assumed.** Instrument: 178 files in `Engine\Plugins\ChaosClothAsset`
(124 `.cpp`/`.h`). Positive control in the same tree: `ClothSimulationProxy` → **161 hits**.
Test: `bShouldTick` → **0 hits**. Cross-checks: `Engine\Source` → 0 hits;
`ClothingSystemRuntime*` (legacy) → 0 hits.

**Scope correction:** the *name* `bShouldTick` does exist in the engine — **67 hits across 15
other plugins** (StateTree 16, AnimationBudgetAllocator 11, MassGameplay 7, AppleImageUtils 5,
Niagara 3, AutomatedPerfTesting 2, ChaosMover 2, MetaHuman 2, Performance 4, Developer 16,
etc.). So the safe wording is: **`bShouldTick` does not exist in 5.8 Chaos Cloth (neither the
`ChaosClothAsset` plugin nor the legacy clothing plugins)** — not "0 hits engine-wide".

**The real gate is `p.ClothPhysics`, default 1:**
`Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp:59`
(⚠ path correction: it is directly under `Private\`, **not** `Private\Components\`):

```cpp
TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, TEXT("If 1, physics cloth will be used for simulation."), ECVF_Scalability);
```

Gate chain (all read this session):

- `SkeletalMeshComponent.cpp:871-889` `CanSimulateClothing()`: `if (!GetSkeletalMeshAsset() || !bAllowClothActors || !CVarEnableClothPhysics.GetValueOnAnyThread()) return false;` (plus `p.ClothPhysics.LODThreshold` at `:878-886` and `HasActiveClothingAssets()` at `:888`).
- `SkeletalMeshComponent.cpp:848-865` `ShouldRunClothTick()`: `if (bClothingSimulationSuspended) return false; if (!CanSimulateClothing()) return false; …`
- `SkeletalMeshComponent.cpp:891-898` `UpdateClothTickRegisteredState()` registers/unregisters the cloth tick from that verdict.
- Neighbouring CVars at the same site: `p.ClothPhysics.LODThreshold`, `p.ClothPhysics.UseTaskThread`, `p.ClothPhysics.WaitForParallelClothTask`, `p.ClothPhysics.UseEndTickWait`, `p.ClothPhysics.TickWithMontages`, `p.ClothPhysics.OnUpdateTransformTeleport` (`SkeletalMeshComponentPhysics.cpp:59-66`).

**Consequence:** the cloak's "no tick gate named `bShouldTick`, the switch is `p.ClothPhysics`"
diagnosis is correct as scoped. When triaging, also check the three other conditions in
`CanSimulateClothing()` (asset present, `bAllowClothActors`, active clothing assets on the
predicted LOD) — a missing `MeshClothingAssets` binding fails there, not at the CVar.

### 2.6 Claim 6 — the finite-check guard and the counting instrument — **CONFIRMED**

```cpp
ClothSimulationProxy.cpp:55-56
	bool bSimulationDataCheckFinite = true;
	FAutoConsoleVariableRef CVarSimulationDataCheckFinite(TEXT("p.ChaosClothAsset.SimulationDataCheckFinite"), bSimulationDataCheckFinite, TEXT("Check for nans/infs in cloth simulation data"));
```

(and `:57-58` `p.ChaosClothAsset.SimulationDataResetOnNonFinite`, which the same site consumes.)
The guard appears at **three** sites: `:942` (ISPC branch), `:964` (scalar branch), `:986`
(write-back decision):

```cpp
986:			if (bSimulationDataCheckFinite)
988:				UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.", *OwnerComponent.GetName());
989:				ensure(bSimDataIsFinite);
990:				if (!bSimDataIsFinite && bSimulationDataResetOnNonFinite)
992:					bNeedResetClothFromNanCheck = true;
```

Dedupe semantics, from `AssertionMacros.h:362-366`:

> ensure() resolves to just evaluate the expression when DO_CHECK is 0 (typically shipping or test builds).
> By default a given call site will only print the callstack and submit the 'crash report' the first time an ensure is hit in a session; ensureAlways can be used instead if you want to handle every failure

**Consequence:** the instrument is right — count `:988` (the `UE_CLOGF` warning, one line per
write-back failure, present in every build), never `:989` (fires once per session, and is
compiled out entirely in Shipping/Test). Also note the two *upstream* computations of the same
flag at `:942-950` and `:964-975`, which is where the project's per-run counter should be
sampled if it wants to see every attempt rather than one per component per frame.

### 2.7 Claim 7 — solver stability knobs — **PARTLY**

**(a) Knobs reachable from C++ — CONFIRMED.** `ClothAssetSKMClothingSimulationInteractor.h:48-50`:

```cpp
virtual void SetNumIterations(int32 NumIterations) override;
virtual void SetMaxNumIterations(int32 MaxNumIterations) override;
virtual void SetNumSubsteps(int32 NumSubsteps) override;
```

implemented at `ClothAssetSKMClothingSimulation.cpp:248-279` — each loops
`GetSolverPropertyFacades()` and calls
`SolverPropertyFacade->SetValue(::Chaos::FClothingSimulationSolver::NumIterationsName | MaxNumIterationsName | NumSubstepsName, …)` (`:254`, `:265`, `:276`).

**(b) Knobs reachable from Dataflow — CONFIRMED.**
`ChaosClothAssetDataflowNodes\…\SimulationSolverConfigNode.cpp:14-28`:

```cpp
PropertyHelper.SetProperty(this, &NumIterations);
PropertyHelper.SetProperty(this, &MaxNumIterations);
const float DynamicSubstepDeltaTimeValue = bEnableDynamicSubstepping ? DynamicSubstepDeltaTime : 0.f;
PropertyHelper.SetProperty(TEXT("DynamicSubstepDeltaTime"), DynamicSubstepDeltaTimeValue);
PropertyHelper.SetPropertyBool(this, &bEnableNumSelfCollisionSubsteps);
PropertyHelper.SetProperty(this, &NumSelfCollisionSubsteps);
PropertyHelper.SetSolverProperty(TEXT("NumSubsteps"), NumSubstepsImported, …);   // :23
```

So the authored handles are **substeps, iteration counts, max iterations, dynamic-substep
delta time and self-collision substeps** — reachable from both C++ (interactor) and Dataflow
(solver config node).

**(c) "Non-finite is produced inside the XPBD solver" — REFINED.** No finite check exists
inside the solver in this source. The only detection is in the proxy write-back
(`ClothSimulationProxy.cpp:934-975`), fed by solver particle data read at `:929-930`
(`Cloth->GetParticlePositions(Solver.Get())` / `GetParticleNormals`). A separate, unrelated
bounds finiteness check lives at `ClothComponent.cpp:547-549`. Search coverage: whole
`ChaosClothAssetEngine` tree for `IsFinite|NaN|bNeedResetClothFromNanCheck` — only those
three files. So: the *values* come from the solver, but the *detection* is post-simulation.

**(d) "Damping" as an authorable handle — NOT FOUND** as a solver property in the sites I
read; the handles listed in (b) are the ones confirmed.

**Consequence:** the fix path for NaN/Inf cloak sim is real and two-sided — author
substeps/iterations from Dataflow (asset build) or C++ (runtime interactor) — but there is no
in-solver guard and no damping knob to reach for. Measure with the `:988` counter (§2.6) and
then tune `NumSubsteps`/`NumIterations`.

### 2.8 Claim 8 — screenshot capture blocks and forces render flushes — **CONFIRMED (path split)**

**The blocking readback** — `Engine\Source\Runtime\Engine\Private\UnrealClient.cpp:61-79`:

```cpp
70:	// Read the render target surface data.
71:	ENQUEUE_RENDER_COMMAND(ReadSurfaceCommand)(
72:		[RenderTarget_RT = this, SrcRect_RT = InSrcRect, OutData_RT = &OutImageData, Flags_RT = InFlags](FRHICommandListImmediate& RHICmdList)
73:		{
74:			RHICmdList.ReadSurfaceData(RenderTarget_RT->GetShaderResourceTexture(), SrcRect_RT, *OutData_RT, Flags_RT);
75:		});
76:	FlushRenderingCommands();
```

The same pattern holds for `ReadFloat16Pixels` (`:116-124`) and `ReadLinearColorPixels`
(`:139-147`). `FlushRenderingCommands()` blocks the game thread until the render thread has
drained the command queue — that is the stall.

**Two distinct capture paths, and the brief's "≥4 run-up frames" applies to only one of them:**

| Path | Entry | Run-up frames | `r.ForceLOD` | Resolution |
|---|---|---|---|---|
| Ordinary `shot` | `UGameViewportClient::ProcessScreenShots` (`GameViewportClient.cpp:2369`) → `GetViewportScreenShot` (`UnrealClient.cpp:2407`) → `Viewport->ReadPixels` | none | not forced | reads `InViewport->GetRenderTargetTextureSizeXY()` (`GameViewportClient.cpp:2387`); full target (`:2426`) |
| High-res screenshot | `HighResScreenshot()` (`UnrealClient.cpp:1620-1736`) | **4 by default**, configurable by `r.HighResScreenshotDelay` (`:1685-1687`: `DefaultScreenshotDelay = 4; FrameDelay = Max(delay, 1)`) | **forced to 0** ("Force highest LOD") at `:1665`/`:1678-1682`, restored at `:1725-1727` | renders a `FDummyViewport` created at `GScreenshotResolutionX/Y or SizeX/SizeY` (`:1645-1650`) |

The high-res run-up loop (`:1693-1717`) calls `ViewportClientPtr->Draw(...)` (`:1704`),
`Canvas.Flush_GameThread()` (`:1706`), `HighResScreenshotEndFrame` (`:1712`) and
`FlushRenderingCommands()` (`:1714`) once per frame, plus a final `FlushRenderingCommands()`
at teardown (`:1731`). It also forces 128-bit scene/post formats while capturing
(`:1662-1676`).

**Does cost scale with resolution? Yes, on both paths:** the ordinary path's readback is the
size of the render target (so it scales if the *viewport* is scaled), and the high-res path
actually renders N frames at the requested resolution with 128-bit targets.

**What the project uses:** the render gate drives the MCP **`CaptureViewport`** tool
(`_staging\capture_eyes_gate.py` / `capture_eyes_gate_towerhome.py`) against the editor
viewport. That tool's own C++/Python implementation is outside this lane's read (it is in the
MCP plugin, and I did not open it), so I verified the engine paths it can land on and not the
exact one. Which engine path `CaptureViewport` maps to → **UNVERIFIED** (see §3).

**Consequence:** the premise behind the 640×360 wave is sound — capture cost scales with the
render target, and the readback forces a blocking flush. If the captured path is the editor
viewport (as the project's notes say), the saving comes from the smaller **viewport**, not
just the capture call, and it also cuts scene cost. If it maps to the high-res path, the
640×360 additionally buys 4 cheaper run-up frames. Either way the direction of the trade is
confirmed; the magnitude is a PIE measurement, not a source question.

### 2.9 Claim 9 — `.uasset` NAME TABLE retention — **CONFIRMED empirically**

**Format, from source.** `UnrealNames.cpp:4457-4509` (the name-map entry serializer):

```cpp
int32 StringLen;      Ar << StringLen;
// negative StringLen means wide; else ANSI
Ar.Serialize(AnsiName, StringLen);
uint16 DummyHashes[2]; Ar.Serialize(&DummyHashes, SkipPastHashBytes);   // "These are not used anymore but recalculated on save to maintain serialization format" — NameTypes.h:411-413
```

`LinkerLoad.cpp:2002-2049` (`FLinkerLoad::SerializeNameMap`) reads `NameCount` entries starting
at `Summary.NameOffset` — the name table is the first thing after the package summary
(`PackageFileSummary.h:81-96`: `TotalHeaderSize`, `NameCount`, `NameOffset`).

**Save-side construction** — `SavePackage2.cpp:1325-1340`:

```cpp
const TSet<FNameEntryId>& NamesReferencedFromExportData = SaveContext.GetNamesReferencedFromExportData();
TSet<FNameEntryId>& NamesReferencedFromPackageHeader = SaveContext.GetNamesReferencedFromPackageHeader();
Linker->NameMap.Reserve(NamesReferencedFromExportData.Num() + NamesReferencedFromPackageHeader.Num());
... Linker->NameMap.Add(NameEntryId); ...
Linker->Summary.NameCount = Linker->NameMap.Num();
```

with the two sets harvested by `PackageHarvester.cpp:1295`, `:1333`
(`RealmData.GetNamesReferencedFromPackageHeader().Add(InObject->GetFName().GetDisplayIndex())`)
and `:1388`.

**Empirical verification (measured this session, byte level).** Parsing the on-disk entries
with the format above — `[int32 StringLen][StringLen bytes incl. trailing NUL][uint16 × 2]`:

| File | String | Offset | Length prefix | Occurrences |
|---|---|---|---|---|
| `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` (18 045 B) | `MovieSceneCameraCutTrack` | 3 821 | 25 = 24 chars + 1 NUL | 1 |
| `Content\GrandpaNight\Cutscenes\CS_02_Factory.uasset` (18 188 B) | `MovieSceneCameraCutTrack` | 3 845 | 25 | 1 |
| `Content\GrandpaNight\Cutscenes\CS_03_Dawn.uasset` (19 283 B) | `MovieSceneCameraCutTrack` | 3 861 | 25 | 1 |
| `Content\GrandpaNight\Maps\L_ParkNight.umap` (669 675 B) | `PlayerStart_PIEGate` | 383 830 | 20 = 19 + 1 | 1 |
| `L_ParkNight.umap` | `AAA_Chain_01..06` | 525 950 / 526 181 / 526 412 / 526 643 / 526 874 / 527 105 | 13 = 12 + 1 each | 6 total |

Additional checks: `AAA_Chain_01` has **0 hits in every `.uasset` under `Content\`** and 0 hits
in `L_FactoryNight/L_HomeDawn/L_TowerNight` — it lives only in `L_ParkNight.umap`. For each
cutscene the hit is followed by a **valid next entry** (`CameraCutSection` and further names),
which is the signature of a name-table entry rather than stray bytes inside an object.

**Wording refinement.** "Retains every name ever referenced" is stronger than the mechanism I
can prove. What is proven: (i) the shipped files do contain these names as name-table entries,
in packages whose *loaded* content provably does not use them (the cutscenes load as
`tracks=1 cut_tracks=0 event_tracks=1`, `Research\evidence\pi_parknight_cutscene_2026-10-01.md`)
— i.e. a byte-scan **over-reports** relative to live content; and (ii) the save-side table is
built from names referenced by this package's imports/exports/export data
(`SavePackage2.cpp:1325-1340`). Whether a name with *no* remaining referencer survives a
re-save is **UNVERIFIED** here (needs an editor round-trip; §3).

**Consequence:** the byte-scan method cannot be used as evidence that a track/actor exists —
cite loaded data (`get_tracks`, a census) for existence, and a byte-scan only for "the name
is still in the file". The `bindings=1` vs `binding_count 0` reading in
`Research\evidence\pi_parknight_cutscene_2026-10-01.md` is the correct way to resolve that
pair, and this lane's byte-level result explains **why** the name was there.

---

## 3. UNVERIFIED — claims I could not settle, and what I searched

1. **"NAME TABLE retains every name ever referenced" as a permanence guarantee.** Not
   settled whether a referencer-free name is dropped on the next save. Searched:
   `SavePackage2.cpp` BuildNameMap region (`:1325-1340`), `PackageHarvester.cpp` name-reference
   sites (`:1295`, `:1333`, `:1388`), `SaveContext.h:443-447`. Would need an editor
   save/re-save round-trip (out of lane).
2. **`FClothingSimulationSolver::NumSubstepsName` (and `NumIterationsName`/`MaxNumIterationsName`) declaration site.** Only the three usage sites were found
   (`ClothAssetSKMClothingSimulation.cpp:254/265/276`, `ChaosCloth\…\ChaosClothingSimulationInteractor.cpp:326/334/342`,
   `ChaosClothingSimulationConfig.cpp:55-57`); a search for a `ClothSolvers.h` definition file
   returned nothing. **So the complete solver property inventory is not verified — only the
   three named knobs are.**
3. **Whether the non-finite values originate inside XPBD specifically.** No finite check
   exists in the solver in the source read; the detection is in the proxy write-back
   (`ClothSimulationProxy.cpp:934-975`). Searched the whole `ChaosClothAssetEngine` tree for
   `IsFinite|NaN|bNeedResetClothFromNanCheck`. The claim as worded ("produced inside the XPBD
   solver") is unproven; the defensible version is "the values arrive from the solver and are
   detected at write-back".
4. **A "damping" stability handle.** Not found among the solver properties in the sites read;
   unverified whether one exists at all.
5. **Which engine path the MCP `CaptureViewport` tool invokes.** Verified the two candidate
   engine paths (§2.8); the tool's own implementation is in the MCP plugin, not opened.
6. **Why `AAA_Chain_01..06` are in `L_ParkNight.umap`'s name table** (provenance, not
   presence) — presence is measured; the actor/asset that referenced them is not traced.
7. **`EncroachingBlockingGeometry`'s exact channel semantics for a pawn CDO** — I read the
   code path (`LevelActor.cpp:1271-1300`), but did not execute it; the reading is source-based.

## 4. Pointer corrections found while verifying

| Cited as | Actual | Impact |
|---|---|---|
| `bShouldTick` "0 hits engine-wide" | 0 hits in Chaos Cloth (`ChaosClothAsset`, legacy `ClothingSystemRuntime*`), **67 hits in 15 other plugins** | wording must stay scoped to cloth |
| `SkeletalMeshComponentPhysics.cpp` under `Engine\Source\Runtime\Engine\Private\Components\` | `Engine\Source\Runtime\Engine\Private\` (`:59` is right) | path only |
| "both branches `Add()`" | second branch is `else if (World->FindTeleportSpot(...))` (`GameModeBase.cpp:1120`) | a start that encroaches **and** has no teleport spot is dropped entirely — the only occupancy veto |
| `Rotator` "reflected order Pitch,Yaw,Roll" | members are `Pitch` `Yaw` `Roll` (`NoExportTypes.h:836/840/844`); the *functional* positional order is `Roll, Pitch, Yaw` (`MakeRotator`) | claim is right; the two orders coexist and must not be blended |
| `Transform` properties `Translation`/`Scale3D` at `NoExportTypes.h:2105/:2109` | those are the `FTransform3d` (float) struct's fields; the **double** `FTransform` uses `:2125`/`:2129` | minor; the struct at `:2116-2130` is the one Python exposes |
| `Ensure` "dedupes to once per session" | confirmed — and additionally compiled out when `DO_CHECK=0` (Shipping/Test) | the `:988` `UE_CLOGF` is the only counter valid in all builds |

## 5. Bottom line for the delivery decision

- **Safe to rely on (engine-confirmed):** `pawn_fits` occupancy can only *prefer* a start
  unless the pawn also fails `FindTeleportSpot` — a real fallback spawn has a different root
  cause (pawn collision at the transform, `Actor.cpp:4478`/`4486`), and the project's own
  `CanPawnFitAt` is the instrument that actually gates its choice.
- **Safe to rely on:** the cloth tick gate is `p.ClothPhysics` (+ `bAllowClothActors`,
  active clothing assets, LOD threshold) — `bShouldTick` does not exist in 5.8 Chaos Cloth.
- **Safe to rely on:** the finite-check instrument is `:988` (log warning), with `:989`
  (ensure) firing once and vanishing in Shipping; clamp it to a checked build.
- **Safe to rely on:** the rewrite rule for the remaining Python call sites is **keywords**
  (`roll=`, `pitch=`, `yaw=`, `location=`, `rotation=`, `scale=`); a wrong Transform keyword
  raises a `TypeError`, and a transposed Rotator is a silent bug.
- **Safe to rely on:** capture cost scales with the render target and forces a blocking
  flush; the "4 run-up frames + `r.ForceLOD=0`" detail belongs to the **high-res** path only.
- **Method rule confirmed:** a `.uasset` byte-scan sees the name table, not live content —
  never use it as evidence that a track or actor is present.
