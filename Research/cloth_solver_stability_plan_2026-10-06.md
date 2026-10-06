# Cloth solver stability — knob inventory and a decisive experiment

**Lane W11-7 · read-only research · 2026-10-06 · no build, no editor, no asset edit.**

Supersedes nothing. Sits beside `cloth_asset_creation_plan_2026-10-04.md`. Its subject is
different: that document is about *authoring* the cloak; this one is about the non-finite
simulation data that authoring produced.

---

## Three findings, before anything else

| # | Finding | Where |
|---|---|---|
| **1** | **The measurement instrument was wrong, not the signal.** `ensure` at `ClothSimulationProxy.cpp:989` logs **at most once per session** — `AssertionMacros.cpp:950-953` returns early on every failure after the first. So "1–2 occurrences" is the arithmetic floor, not a frequency. The line **one above it** is an undeduplicated `UE_CLOGF` that fires **every non-finite frame**. The true rate is already sitting in the logs and costs nothing to read. | §0 |
| **2** | **`SolverSubSteps = 4` was authored and does nothing.** `GNClothCollectionAuthor.cpp:145` writes it into the asset's collection group, which the solver never reads — its only consumer is a type hash (`CollectionClothFacade.cpp:71`). The runtime field, `NumSubsteps`, is **absent from the asset** and falls back to **1** (`ChaosClothingSimulationSolver.h:519`, `ChaosClothingSimulationSolver.cpp:101`). The cloak has run at **1 substep / 1 iteration** all along, and `DynamicSubstepDeltaTime` is `0`, so it never adapts. The XPBD hypothesis has a concrete, already-chosen target. | §2 Tier C, §2 Tier D |
| **3** | **`Project Settings → Chaos Cloth` cannot reach this cloak.** The proxy builds its config from the asset's property collection (`ClothSimulationProxy.cpp:176` → `ChaosClothingSimulationConfig.cpp:26-30`, `:287`), a **pure copy**. The ctor that reads `UChaosClothSharedSimConfig::SubdivisionCount` (`:57`) is on the legacy branch and is never called. So `SubdivisionCount`, `IterationCount` and `bUseXPBDConstraints` are all unreachable — the obvious fix is a no-op. | §1 |

Finding 2 is the most likely single cause. Finding 1 is the reason nobody found it sooner: a
constant-1 counter cannot show a regression, so every prior "it still happens" observation was
compatible with any change.

---

## 0. The correction that changes the whole experiment

**The brief's premise about its own instrument is wrong, and it is wrong in the expensive
direction.** The brief says:

> "the ensure **dedupes** so the warning count (1–2) is the real frequency, not the 2× ensure count"

Measured, the truth is the opposite: **1–2 is a floor with a hard ceiling of 1 per process, and
it carries essentially no information about frequency.**

`ensure` → `UE_ENSURE_IMPL(false, …)` (`Engine\Source\Runtime\Core\Public\Misc\AssertionMacros.h:461`)
→ `CheckEnsureFailed(Always=false, bGEnsureHasExecuted<FileLineHashForEnsure(__FILE__,__LINE__)>, …)`
(`:434-437`). And:

```cpp
// Engine\Source\Runtime\Core\Private\Misc\AssertionMacros.cpp:946-961
bool UE_COLD UE_DEBUG_SECTION UE::Assert::Private::CheckEnsureFailed(bool bAlways, std::atomic<uint8>& bExecuted, ...)
{
    if (((bAlways && GEnsureAlwaysEnabled) || bExecuted.load(std::memory_order_relaxed) != GEnsureResetState) && FPlatformMisc::IsEnsureAllowed())
    {
        if (bExecuted.exchange(static_cast<uint8>(GEnsureResetState), std::memory_order_release) == GEnsureResetState && !bAlways)
        {
            return false;      // <-- line 950-953: second and all later failures log NOTHING
        }
        ...
```

`bGEnsureHasExecuted` is a `template<uint64 Uid> std::atomic<uint8>` keyed on
`FileLineHashForEnsure` (`AssertionMacros.h:403-415`), initialised `false` (`:404`), with
`GEnsureResetState = 1` (`AssertionMacros.cpp:150`). For a non-`ensureAlways` call the **first**
failure logs and **every later failure returns at `:952` without logging**.

> **So `ClothSimulationProxy.cpp:989 ensure(bSimDataIsFinite)` can emit at most ONE line per
> editor session.** A count of 1–2 is not a frequency. It is the arithmetic minimum. The true
> number of non-finite frames could be 1 or 10 000 and the log would look identical.

### The instrument that already exists and costs nothing

**One line above the ensure**, the same `if` block emits an unconditional `UE_CLOGF`:

```cpp
// ClothSimulationProxy.cpp:986-993
if (bSimulationDataCheckFinite)
{
    UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning,
        "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.",
        *OwnerComponent.GetName());          // <-- :988   NOT DEDUPED
    ensure(bSimDataIsFinite);                 // <-- :989   deduped, 1 line/session
    if (!bSimDataIsFinite && bSimulationDataResetOnNonFinite)
    {
        bNeedResetClothFromNanCheck = true;   // <-- :992
    }
}
```

`UE_CLOGF` is **not** deduplicated. It expands to `UE_PRIVATE_LOG` →
`UE_LOG` with a plain runtime condition
(`Engine\Source\Runtime\Core\Public\Logging\LogMacros.h:330-334`, then `:337`): no
`bGEnsureHasExecuted`, no once-flag, no rate limiter. It is inside
`for (const TUniquePtr<FClothingSimulationCloth>& Cloth : Cloths)` (`ClothSimulationProxy.cpp:880`),
so with one cloak it emits **one line per non-finite frame**.

> ### RULE FOR EVERY ARM BELOW
> **Count the line at `ClothSimulationProxy.cpp:988`
> `Failed to write back clothing simulation data` — NOT the line at `:989`
> `Ensure condition failed: bSimDataIsFinite`.**
> The `:988` count is the rate. The `:989` count is a constant 1 and must never be used as a
> metric, a denominator, or a "did it get better" signal.

⛔ **This also retires the "switch the ensure to `ensureAlwaysMsgf`" idea, which would otherwise
look like the obvious fix.** It would require an engine edit, and `GEnsureAlwaysEnabled`
(`AssertionMacros.cpp:948`) gates it anyway. The `:988` CLOGF already gives the truth, per frame,
for free. **Adding an instrument is not the same as silencing one — but here there is nothing to
add.** Do neither.

### Why this dissolves most of the attribution problem

If the `:988` count is in the tens per night, then a 360 s night at 60 fps is 21 600 frames and
the event rate is high enough that **one night per arm is powered** (§4, §5). The prior lane's
refusal to ship an unvalidated constant was correct *given a 1–2-event signal*. That signal was
an artefact of the wrong counter. The refusal stands as a record of good method; the blocker it
cites does not survive re-measurement.

---

## 1. Which code path actually runs — two of the brief's premises are about the wrong branch

This matters because the obvious fixes live on the branch that is **not taken**.

| Fact | Evidence |
|---|---|
| The ChaosClothAsset path constructs the solver with the **new Softs Evolution**, not PBD | `ClothSimulationProxy.cpp:179` `constexpr bool bUseLegacySolver = false;` → `:180 FClothingSimulationSolver(Configs[…], bUseLegacySolver)` |
| The solver ctor therefore creates `Evolution`, and leaves `PBDEvolution` null | `ChaosClothingSimulationSolver.cpp:180` `Evolution(nullptr), PBDEvolution(nullptr)`; `:198-204` `if (!bUseLegacySolver) Evolution.Reset(new Softs::FEvolution(…))` |
| The tick's `else` branch — the one that computes `TimeDependentNumIterations` from `SolverFrequency * DeltaTime * NumIterations` and clamps to `MaxNumIterations` — is **dead here** | `ChaosClothingSimulationSolver.cpp:2230-2249` is the `else` of `if (Evolution)` at `:2225` |
| The live iteration count is computed **inside `FEvolution`** | `SoftsEvolution.cpp:395-404 SetSolverProperties`, `:414-417`, `:454 NumPBDIterations = FMath::Max(1, TimeDependentNumIterations)` |
| Live defaults: `SolverFrequency = 60`, `NumIterations = 1`, `MinNumIterations = 1`, `MaxNumIterations = 10` | `SoftsEvolution.cpp:12-15` |

### The live formula, with the project's actual numbers

```cpp
// SoftsEvolution.cpp:414-417
const int32 TimeDependentNumIterations = (bDisableTimeDependentNumIterations || NumIterations == 0) ? NumIterations :
    FMath::Clamp(FMath::RoundToInt32(SolverFrequency * Dt * TimeDependentIterationMultiplier * NumIterations),
        MinNumIterations, MaxNumIterations);
```
`TimeDependentIterationMultiplier` is `NumUsedSubsteps`, passed at
`ChaosClothingSimulationSolver.cpp:2259`. With `NumSubsteps = 1`, `NumIterations = 1`,
`SolverFrequency = 60`, at a clean 60 fps (`Dt = 1/60`): `Round(60 × 0.01667 × 1 × 1) = 1`.

> **The shipped cloak gets exactly one PBD iteration per frame, and its iteration count is a
> function of frame rate.** At 30 fps it silently doubles; at 120 fps it rounds to 0 and is
> clamped back to 1 (`SoftsEvolution.cpp:454`). There is no configuration in which it is
> comfortably converged.

### ⛔ `Project Settings → Chaos Cloth` does NOT reach this cloak

This is the trap most likely to burn an implementer, so it is stated flatly:

```cpp
// ClothSimulationProxy.cpp:176  — the ctor the proxy ACTUALLY uses
Configs.Emplace(MakeUnique<FClothingSimulationConfig>(ClothComponentAdapter.GetSolverPropertyCollections()));
```

That is `FClothingSimulationConfig(const TArray<TSharedPtr<const FManagedArrayCollection>>&)`
(`ChaosClothingSimulationConfig.h:25`) → `Initialize(InPropertyCollections, bForceDirty=true, LODIndex)`
(`ChaosClothingSimulationConfig.cpp:26-30`, `:262-290`), which is a **pure copy**:
`Property->Copy(*InPropertyCollection)` (`:287`). No schema, no defaults seeded.

The other ctor — the one that WOULD read `UChaosClothSharedSimConfig::SubdivisionCount` into
`NumSubsteps` (`ChaosClothingSimulationConfig.cpp:34-57`) — is reached only from the legacy
`UClothConfigCommon` migration machinery (`ChaosClothConfig.cpp:98-123`, `:248-256`).
**Nothing in the ChaosClothAsset path calls it.**

Therefore, all of the following are **unreachable knobs for this project**:

| Looks like a fix | Why it is not one |
|---|---|
| `UChaosClothSharedSimConfig::SubdivisionCount` (bump to 4–8) | `ChaosClothConfig.h:587`, seeded only at `ChaosClothingSimulationConfig.cpp:57`, on the dead ctor |
| `UChaosClothSharedSimConfig::IterationCount` / `MaxIterationCount` | `ChaosClothConfig.h:573` / `:580`, seeded only at `:55-56`, dead ctor |
| `UChaosClothSharedSimConfig::bUseXPBDConstraints` — "turn on XPBD" | `ChaosClothConfig.h:627`, same dead ctor |
| The asset's own `SolverSubSteps` collection attribute | its only consumer in the plugins is the type hash, `CollectionClothFacade.cpp:71`; `SetSolverSubSteps` writes it back at `:1070-1076` and nothing reads it into the solver |

**Consequence:** `NumSubsteps`, `NumIterations`, `MaxNumIterations`, `DynamicSubstepDeltaTime`,
`EnableNumSelfCollisionSubsteps`, `NumSelfCollisionSubsteps` can only be changed by writing into
the **solver property collection stored in `CA_GN_Cloak.uasset`**, or by driving them at runtime
through a Dataflow graph (`UChaosClothComponent::SimulationAsset`, `ClothComponent.h:437`; the
properties are flagged `Animatable` at `ChaosClothingSimulationConfig.cpp:41`) or C++.

---

## 2. The knob table

**Shipped value** column: read from `Content\GN_Character\CA_GN_Cloak.uasset`
(1 241 042 B, mtime 2026-10-04 22:04:32) by ASCII byte-scan of the FName table.
`PRESENT` = the name is in the table. `ABSENT` = it is not, so the engine default is used —
which for all six solver properties is the value that matters.

Project `Config\DefaultEngine.ini` contains **zero** `Cloth` / `Chaos` lines (the sole hit is a
comment at `:782`), so every cvar and every physics setting is at its engine default.

### Tier A — runtime cvars. No rebuild, no asset edit, changeable between runs. **These are the arms.**

| Knob | `file:line` | Engine default | Shipped |
|---|---|---|---|
| `p.ChaosClothAsset.SimulationDataCheckFinite` | `ClothSimulationProxy.cpp:56` | `true` | default — **keep `true` forever** |
| `p.ChaosClothAsset.SimulationDataResetOnNonFinite` | `ClothSimulationProxy.cpp:58` | `true` | default |
| `p.ChaosClothAsset.DeltaTimeDecay` | `ClothSimulationProxy.cpp:48` | `0.03` | default |
| `p.ChaosCloth.UseTimeStepSmoothing` | `ChaosClothingSimulation.cpp:67` | `true` | default |
| `p.ChaosCloth.Solver.DisableTimeDependentNumIterations` | `ChaosClothingSimulationSolver.cpp:83` | `false` | default |
| `p.ChaosCloth.Solver.MaxVelocity` | `ChaosClothingSimulationSolver.cpp:85` | `0` (off) | default |
| `p.ChaosCloth.Solver.UseVelocityScale` | `ChaosClothingSimulationSolver.cpp:84` | `true` | default |
| `p.ChaosCloth.Solver.EnableResetIfExtremeEdgeDeformation` | `ChaosClothingSimulationSolver.cpp:92` | `true` | default |
| `p.ChaosCloth.Solver.DisableCollision` | `ChaosClothingSimulationSolver.cpp:80` — `#if !UE_BUILD_SHIPPING` only (`:69`) | `false` | default |
| `p.ChaosCloth.Solver.DebugHitchLength` (ms) | `ChaosClothingSimulationSolver.cpp:78` — non-shipping only | `0` | default |
| `p.ChaosCloth.Solver.DebugHitchInterval` (frames) | `ChaosClothingSimulationSolver.cpp:79` — non-shipping only | `0` | default |
| `p.Cloth.MaxDeltaTimeTeleportMultiplier` | `ClothSimulationContext.cpp:34` (`default 1.5f` at `:35`) | `1.5` | default |
| `p.ClothPhysics` | `SkeletalMeshComponentPhysics.cpp:59` | `1` | default |
| `p.ClothPhysics.LODThreshold` | `SkeletalMeshComponentPhysics.cpp:60` | `-1` (disabled) | default |
| `p.ClothPhysics.OnUpdateTransformTeleport` | `SkeletalMeshComponentPhysics.cpp:66` | `true` | default |
| `p.ChaosCloth.DebugStep [Pause\|Step\|Resume]` | `ChaosClothingSimulation.cpp:180-183`, `ECVF_Cheat` | — | — |
| `p.ChaosCloth.Reset` | `ChaosClothingSimulation.cpp:186-190`, `ECVF_Cheat` | — | — |

### Tier B — per-component properties. Needs a BP / C++ / Python write, not a rebuild.

| Property | `file:line` | Default | Shipped |
|---|---|---|---|
| `ClothGeometryScale` | `ClothComponent.h:447` (getter `:271`, setter `:272`) | `1.f` | `UNVERIFIED` per-instance |
| `bCollideWithEnvironment` | `ClothComponent.h:485`; ctor init `ClothComponent.cpp:55` | `0` | `UNVERIFIED` |
| `bReset` | `ClothComponent.h:481`; ctor init `ClothComponent.cpp:53` | `1` | `UNVERIFIED` |
| `TeleportDistanceThreshold` | `ClothComponent.h:508`; ctor init `ClothComponent.cpp:59` | `300.f` cm | `UNVERIFIED` |
| `SimulationAsset` (Dataflow) | `ClothComponent.h:437` | none | `UNVERIFIED` |
| `AddCollisionSource(…, bUseSphylsOnly)` | `ClothComponent.h:200` | `false` | `UNVERIFIED` |

> `ClothGeometryScale` is the multiplier on **all** cloth geometry and collision
> (`ClothComponent.h:266-268`), and it feeds `LocalSpaceScale = 1 / max(SolverGeometryScale, UE_SMALL_NUMBER)`
> (`ClothSimulationProxy.cpp:191`) which multiplies every written-back position
> (`:972`, `:981`). At the default `1.f` that factor is exactly `1`. If it were ever set near
> zero it would be a direct overflow path into the very expression the ensure guards. Cheap to
> read; read it before blaming the solver.

### Tier C — asset collection attributes (`ClothCollectionAttribute.h`).

**Tier C is fully resolved, and not by byte-scanning.** The authoring script
`Source\GrandpaNight\GNClothCollectionAuthor.cpp` aliases the engine's own defaults struct —
`using FFabric = UE::Chaos::ClothAsset::FDefaultFabric;` (`:133`) — and passes those constants
straight into `Fabric.Initialize(...)` (`:1493-1503`). So every `Fabric*` value in
`CA_GN_Cloak.uasset` is `FDefaultFabric`'s value **by construction**, and `FAniso` is isotropic
(`FAnisotropicData(const float&)` sets `Weft = Warp = Bias = value`,
`CollectionClothFabricFacade.cpp:18-20`). Read the script; do not guess.

| Attribute | `file:line` | **Shipped** | Written at |
|---|---|---|---|
| `FabricBendingStiffness` | `ClothCollectionAttribute.h:27` | **100.0** isotropic | `GNClothCollectionAuthor.cpp:1494` |
| `FabricBucklingRatio` | `:30` | **0.5** | `:1495` |
| `FabricBucklingStiffness` | `:28` | **50.0** isotropic | `:1496` |
| `FabricStretchStiffness` | `:29` | **100.0** isotropic ("near-inextensible") | `:1497` |
| `FabricClothDensity` | `:31` | **0.35** | `:1498` |
| `FabricClothFriction` | `:32` | **0.8** | `:1499` |
| `FabricClothDamping` | `:33` | **0.1** ("heavily damped or it oscillates forever") | `:1500` |
| `FabricPressure` | `:34` | **0.0** ("a cloak is not an inflatable") | `:1501` |
| `FabricLayer` | `:35` | **`INDEX_NONE`** — the self-collision-off proof | `:1502` |
| `FabricollisionThickness` | `:36` — **sic, no `C`** | **1.0 cm** | `:1503` |
| `SolverGravity` | `:21` | **(0, 0, −980.665)** | `:142` |
| `SolverAirDamping` | `:22` | **0.035** | `:143` |
| `SolverTimeStep` | `:24` | **1/60 = 0.016667** (engine default is 0.033) | `:144` |
| `SolverSubSteps` | `:23` | **4** — and **inert**, see below | `:145` |

⛔ **`FabricCollisionThickness` does not exist. The attribute is `FabricollisionThickness`**
(`ClothCollectionAttribute.h:36`). A byte-scan or Python `get_editor_property` written against the
correct-looking spelling finds **0 of 1** — which reads exactly like a missing value and is not one.

### 🚨 `SolverSubSteps = 4` was authored, and it does nothing

This is the headline, and it is the most likely single explanation of the instability.

```cpp
// Source\GrandpaNight\GNClothCollectionAuthor.cpp:145
static constexpr int32 SolverSubSteps = 4;
```

The author **did** try to give the cloak 4 substeps, and wrote them into the asset's collection
solver group at `:1481` (`N.Add(TEXT("sub_steps"), float(SolverSubSteps))`). But per §1 that group
is **inert**: the collection's `SolverSubSteps` is read only by the type hash
(`CollectionClothFacade.cpp:71`) and written back by `SetSolverSubSteps` (`:1070-1076`).
The runtime substep count comes from the solver property collection's `NumSubsteps`, which is
**ABSENT from the asset** (`ChaosClothingSimulationSolver.h:519`, default `1` at
`ChaosClothingSimulationSolver.cpp:101`).

> **The cloak has been simulating at 1 substep the entire time, while the asset carries a
> `SolverSubSteps = 4` that reads correctly on inspection and reaches nothing.** The author's
> intent and the shipped behaviour differ by 4×.

This is the project's recurring failure in its purest form — a plausible value in the wrong field
(§7 of AGENTS.md, trap 1's cousin). It also makes the XPBD hypothesis concrete and cheap to test:
**Arm 3b is not a tuning experiment, it is delivering a value that was already chosen.**

Note the same script's own comment at `:140-141`, which reasons correctly about a related unit
trap: *"−980.665 cm/s² is 9.80665 m/s² in UE units. Authoring 9.81 here would be a 100× gravity
bug that still looks plausible in a still frame."* Whoever wrote that was right about gravity and
wrong about which field substeps live in.

### Tier D — the solver property collection. **This is the load-bearing table.**

| Property | Declared | Default | In `CA_GN_Cloak.uasset` | Effective shipped value |
|---|---|---|---|---|
| `NumSubsteps` | `ChaosClothingSimulationSolver.h:519` | `1` (`…Solver.cpp:101`) | **ABSENT (0 hits)** | **1** |
| `NumIterations` | `ChaosClothingSimulationSolver.h:517` | `1` (`…Solver.cpp:98`) | **ABSENT (0 hits)** | **1** |
| `MaxNumIterations` | `ChaosClothingSimulationSolver.h:518` | `10` (`…Solver.cpp:100`) | **ABSENT (0 hits)** | **10** |
| `DynamicSubstepDeltaTime` | `ChaosClothingSimulationSolver.h:520` | `0.f` (`…Solver.cpp:103`) | **ABSENT (0 hits)** | **`0` — dynamic substepping OFF** |
| `EnableNumSelfCollisionSubsteps` | `ChaosClothingSimulationSolver.h:521` | `false` (`…Solver.cpp:104`) | **ABSENT (0 hits)** | `false` |
| `NumSelfCollisionSubsteps` | `ChaosClothingSimulationSolver.h:522` | `1` (`…Solver.cpp:106`) | **ABSENT (0 hits)** | `1` |

Absence → the engine default is returned, because every read is
`Get<Type>(Name, Default)` via the `UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME` macro
(`Engine\Source\Runtime\Experimental\Chaos\Public\Chaos\CollectionPropertyFacade.h:881-905`), consumed at
`ChaosClothingSimulationSolver.cpp:2211-2239` and `SoftsEvolution.cpp:398-399`.

> **The cloak ships at the engine's floor: 1 substep, 1 iteration, dynamic substepping off,
> self-collision substeps off.** Nothing in the project has ever raised them, because §1 shows
> there is no ini or Project-Settings route — and the asset has never carried them.

### Tier E — global physics settings. One ini line, needs an editor restart.

| Setting | `file:line` | Default | Shipped |
|---|---|---|---|
| `MaxPhysicsDeltaTime` | `PhysicsSettings.cpp:22` | `1.f/30.f` = **0.03333 s** | default |
| `bSubstepping` | `PhysicsSettings.cpp:23` | `false` | default |
| `MaxSubstepDeltaTime` | `PhysicsSettings.cpp:26` | `1.f/60.f` | default |
| `MaxSubsteps` | `PhysicsSettings.cpp:27` | `6` | default |

`MaxDeltaTime` is captured once per proxy at construction —
`ClothSimulationProxy.cpp:131 MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)` — and used as:

```cpp
// ClothSimulationContext.cpp:20
DeltaTime = FMath::Min(InDeltaTime, MaxDeltaTime);
// :40
bTeleport = (InDeltaTime > MaxDeltaTime * MaxDeltaTimeTeleportMultiplier) ? true : …   // 0.05 s
```

⛔ **This is the only dt knob, and it is a ceiling, not a floor.** Two consequences that shape the
experiment:

1. **Global time dilation saturates here.** At dilation ≥ 2 and 60 fps the game's dt (≥ 0.0333 s)
   is already above `MaxPhysicsDeltaTime`, so the cloth dt is pinned at the ceiling and further
   dilation buys nothing. Dilation is a valid *saturation* probe (§4 Arm 1c) and nothing more.
2. **Lowering `MaxPhysicsDeltaTime` shrinks the cloth's dt directly** — the cheapest static test of
   the dt hypothesis, at the cost of also raising the teleport threshold.

The smoothed dt the solver actually sees is `ClothSimulationProxy.cpp:600`:
```cpp
SmoothedDeltaTime = PrevDeltaTime + (DeltaTime - PrevDeltaTime) * (bUseTimeStepSmoothing ? DeltaTimeDecay : 1.f);
```
with `DeltaTimeDecay = 0.03` (`:48`). That is a ~33-frame time constant: **after any hitch the cloth
keeps integrating with an inflated dt for roughly half a second** (≈33 frames). A hitch and a
non-finite frame being ~700 frames apart is *consistent* with this lag, and it is testable.

---

## 3. The three refuted causes — not re-attempted

Recorded so no lane spends a night on them again. Each is accepted as measured.

| Refuted claim | Evidence accepted |
|---|---|
| Degenerate mesh | `nonmanifold = 0`, min edge length **8.24 mm** — `_staging/pyscript_cloth_rhi.log:3173` |
| Unbound bones | `bone transforms are invalid` = **0** in both logs; v43 has exactly one cloth section |
| The 2-body physics asset is the NaN source | `FFabric::Layer = INDEX_NONE` — verified at `GNClothCollectionAuthor.cpp:1502` → self-collision off, so pelvis + spine_03 barely enter the solve. A collision shortfall, not a NaN source. §6 keeps it as a separate plan. |

⛔ **One of the four refutations does not survive re-measurement, and I checked it because it was
inherited rather than measured.** The brief offers the units mismatch as refuted because
*"`ClothSimulationProxy.cpp:2996` multiplies by 100, so the sheet is in centimetres."*

**That file is 1 109 lines long. Line 2996 does not exist.** The only `100` in the entire file is
`ClothSimulationProxy.cpp:650`, which is `FPlatformTime::Seconds() * 1000.` — a milliseconds
conversion, not a units conversion. The conclusion (the sheet is in centimetres) is very likely
still right, and §2's Tier B analysis gives a *better* argument for it — the write-back scale
factor is `LocalSpaceScale = 1 / max(ClothGeometryScale, UE_SMALL_NUMBER)`
(`ClothSimulationProxy.cpp:191`), which is exactly `1` at the default `ClothGeometryScale = 1.f`
(`ClothComponent.h:447`), so nothing rescales the sheet.

**But as stated the refutation is unevidenced, and a wrong pointer is worse than no pointer because
it reads as verified.** So: units are *not* refuted by measurement in this lane. Read
`ClothGeometryScale` on `BP_Threat` (§2 Tier B, §8 #3) and that closes it with a real citation.
This is the third instance in this project of a stale `file:line` being inherited as evidence
(AGENTS.md §2.4's audit: 8 past-EOF, 4 wrong-line, 1 phantom-string in a single section).

---

## 4. The experiment

### Design constraints, stated up front

1. **One variable per arm.** No arm changes two things.
2. **Every arm is measured by the `:988` CLOGF count per 21 600-frame night.** Never by `:989`.
3. **`p.ChaosClothAsset.SimulationDataCheckFinite` stays `true` in every arm.** It is the detector.
   Setting it `0` would silence the ensure *and* delete the only per-frame signal — the exact
   failure this project keeps paying for. Any plan step that touches it is wrong and is struck.
4. **`p.ChaosClothAsset.SimulationDataResetOnNonFinite` stays `true` in every measurement arm.**
   It is already the shipped default (`ClothSimulationProxy.cpp:57`) and it is what makes the sim
   self-heal: the NaN sets `bNeedResetClothFromNanCheck` (`:992`), which is consumed as
   `bNeedsReset` at `:605` and cleared at `:678`, so the cloth is hard-reset on the following
   frame. Turning it `0` would make the cloak stay broken after one bad frame and change the
   thing being measured. It may be varied **only** in the §4.5 diagnostic arm, and only there.
5. **Tier A arms need no rebuild and no asset edit.** Tier D arms need an asset edit and are last.

### Cheaper instruments — and yes, two of them exist

Both are worth more than brute force, and both are already in the engine.

#### (a) `p.ChaosCloth.Solver.DebugHitchLength` + `DebugHitchInterval` — deterministic dt injection

```cpp
// ChaosClothingSimulationSolver.cpp:2121-2132, #if !UE_BUILD_SHIPPING
if (ClothSolverDebugHitchLength && ClothSolverDebugHitchInterval)
{
    static int32 HitchCounter = 0;
    if (--HitchCounter < 0)
    {
        UE_LOGF(LogChaosCloth, Warning, "Hitching for %dms", ClothSolverDebugHitchLength);
        FPlatformProcess::Sleep((float)ClothSolverDebugHitchLength * 0.001f);
        HitchCounter = ClothSolverDebugHitchInterval;
    }
}
```

A real blocking sleep on the solver thread, every `Interval` frames, for `Length` ms, and it logs
a **countable** `Hitching for %dms` line. This converts a 1-in-700-frames event into a
once-every-N-frames event on demand. `Interval 1` makes every frame a hitch frame: if the rate
does **not** approach 1.0, the dt hypothesis is dead and no further nights are spent on it.

`UNVERIFIED`: that the injected sleep propagates into the dt the cloth tick receives. The sleep
stalls the parallel cloth task, which the game thread waits on in `TG_LastDemotable`
(`ClothSimulationProxy.cpp:429`, `SkeletalMeshComponentPhysics.cpp:3782-3788`), so it should —
but Arm 1a must **measure** the dt it produced, not assume it. Cheap check: count `Hitching for`
lines and compare the `:988` count in the same run.

#### (b) `p.ChaosCloth.DebugStep [Pause|Step|Resume]` — the fixed-timestep harness

```cpp
// ChaosClothingSimulation.cpp:216-248, registered :180-183 as ECVF_Cheat
```

`MustStep()` (`:201-206`) gates whether the simulation advances at all, so `Pause` + N × `Step`
advances the cloth **exactly N times, one `AdvanceOneTimeStep` per step**, independent of how many
game frames elapse. That converts "1–2 events per 360 s night" into a **count of steps until the
first non-finite step**, which is a per-step hazard rate rather than a per-night event count.

⛔ Limits, stated so it is not oversold: `Step` still needs a game tick to take effect, so 100 k
steps still costs 100 k ticks. It buys *determinism and attribution*, not raw throughput. Use it
for the bisect (Arm 2), not for the power runs.

#### What does not exist

There is **no** harness that advances many cloth substeps inside one PIE tick. `Solver->Update()`
is called exactly once per `Tick_PhysicsThread` (`ClothSimulationProxy.cpp:638`), and the hitch
injector is the only engine-provided dt-stress lever. Amplitifiers must therefore come from dt
(hitch, dilation, `MaxPhysicsDeltaTime`) or from raising `NumSubsteps` — not from looping the
solver.

### Phases and arms

#### Phase 0 — re-baseline the metric. **0 nights, 0 builds, 0 asset edits.**

Re-count the existing PIE logs, splitting the two lines:

```
Failed to write back clothing simulation data        → r0, occurrences per 21 600-frame night
Ensure condition failed: bSimDataIsFinite            → expected 1; discard
```

Per §2.4's counting rules: count **lines** via `[System.IO.File]::ReadAllLines`, never
`.Matches.Count`, never `Measure-Object -Line`. Report r0 as occurrences/night **and** the night's
total frame count, because a night that ran at 30 fps has twice the frames of a 60 fps night and
the raw count would understate the rate.

**Gate:** if r0 ≥ 10, proceed to Phase 1 with 1–3 nights/arm. If r0 ≤ 2, the whole plan's night
count is driven by §5's table and the Phase 2 amplifiers must be tried before any confirmation arm.
**Do not proceed to Phase 3 on a guess about r0.**

#### Phase 1 — cheap amplifiers. Establish that the event is dt-driven. **1 night each.**

Each arm is one cvar, no build. Read r_arm and compare to r0.

| Arm | Change | Predicts, if the dt/XPBD hypothesis is right |
|---|---|---|
| 1a | `p.ChaosCloth.Solver.DebugHitchInterval 30` + `DebugHitchLength 40` | `:988` count rises sharply; `Hitching for 40ms` count ≈ night_frames/30 |
| 1b | `p.ChaosCloth.Solver.DebugHitchInterval 1` + `DebugHitchLength 20` | `:988` count approaches the frame count (rate → ~1.0) |
| 1c | global time dilation 2.0 for the night | dt pins at `MaxPhysicsDeltaTime`; count rises to the dilation-2 rate and then **stops rising** (the §2.E saturation prediction — a falsifiable check on the model, not just a knob) |

⛔ **Arm 1b is the kill-switch.** If injecting a hitch every single frame does not drive the rate
toward 1.0, the instability is not dt-driven, and no Tier D arm below is worth a night. This is
the single most cost-effective night in the plan.

#### Phase 2 — bisect collision vs solver. **1 night each.**

| Arm | Change | Isolates |
|---|---|---|
| 2a | `p.ChaosCloth.Solver.DisableCollision 1` | **Whether collision participates at all.** Non-shipping only (`:69`). Needs `p.ChaosCloth.Reset` after (`:80` help text). |

Arm 2a is a hard fork: if `:988` goes to **zero**, the NaN lives in the collision path and
`NumSubsteps` is the wrong lever — go to §6's physics-body plan instead. If it stays flat,
collision is exonerated and Phase 3 is the right place to spend nights.

#### Phase 3 — one variable at a time, Tier D. **Nights per §5's table.**

| Arm | Single change | Where | Rationale |
|---|---|---|---|
| 3b | `NumSubsteps` = `4` **and** `MaxNumIterations` = `10` (asset collection) | `…Solver.h:519`, `:518` | **The leading candidate, and not a tuning experiment** — it delivers the `SolverSubSteps = 4` that `GNClothCollectionAuthor.cpp:145` already chose and that §2's 🚨 shows never reached the solver. With `DynamicSubstepDeltaTime` still `0`, this also raises the effective iteration count, because `TimeDependentNumIterations = Round(60 · Dt · NumSubsteps · NumIterations)` (`SoftsEvolution.cpp:414-416`) and `NumSubsteps` is that multiplier. **This arm changes two properties and is therefore the one exception to rule 1 — justified because they are one mechanism: `MaxNumIterations` must be ≥ what the raised substep count asks for, or the extra iterations are clamped away.** The clean single-variable version is `NumSubsteps` = 4 alone; if nights are scarce, run that and accept one iteration's coupling to frame rate. |
| 3a | `DynamicSubstepDeltaTime` = `8.0` (ms) | asset solver collection (`ChaosClothingSimulationSolver.h:520`) | Makes the substep count adapt to dt — `NumUsedSubsteps = Clamp(Round(DeltaTime*1000 / DynamicSubstepDeltaTime), 1, ConfigNumSubsteps)` (`ChaosClothingSimulationSolver.cpp:2217`). A hitch then *buys* substeps instead of one giant step. Value is in **ms** (`:2214`) and is clamped above by `NumSubsteps`, so **3a is meaningless without 3b** — it is a diagnostic that predicts 3b should be run, not an independent arm. |
| 3c | `p.ChaosClothAsset.DeltaTimeDecay 1.0` | cvar, Tier A | Removes the 33-frame dt lag (`:600`). Isolates whether *sustained* inflated dt, not the spike, is the trigger. If 3c alone fixes it, the asset needs no edit. |
| 3d | `p.ChaosCloth.Solver.MaxVelocity` = e.g. `2000` | cvar, Tier A | A velocity clamp that directly bounds blow-up (`:85`). **This is a mitigation, not a diagnosis** — if it works, the mechanism is still unknown. Record it as such and do not ship it as the fix. |
| 3e | `p.ChaosCloth.Solver.DisableTimeDependentNumIterations 1` | cvar, Tier A | Makes the iteration count frame-rate independent (`:83`). Separates "too few iterations" from "iteration count flickers with fps". |

#### Phase 4 — confirm the winner. **§5 nights, shipped configuration, no amplifiers.**

Re-run the winning arm with **every Phase 1 amplifier off** and `SimulationDataCheckFinite` still
`true`. An arm that only wins while injecting hitches is not a fix.

#### Phase 4.5 — one diagnostic arm, the only place `SimulationDataResetOnNonFinite` may vary

`p.ChaosClothAsset.SimulationDataResetOnNonFinite 0` (`:58`). With it off, the NaN is no longer
reset away at `:992`/`:605`/`:678` and **persists**, so the `:988` count becomes "frames since the
first NaN" instead of "frames containing a NaN". That distinguishes a **single** blow-up event from
a **recurring** one — which is the difference between "the cloak broke once" and "the cloak is
marginally unstable every night". **Diagnostic only.** Ship with it `true`.

---

## 5. Acceptance criterion — declared before any run

A night is **21 600 frames** at 60 fps; report the observed frame count alongside every number.

**Primary metric:** `n` = occurrences of the `ClothSimulationProxy.cpp:988` line
`Failed to write back clothing simulation data`.

**Fixed (control arm, shipped config, no amplifiers).** Let `r0` = mean `n` per night over **3
nights**, from Phase 0.

**A candidate arm passes, and the defect is declared fixed, only if:**

> **Zero `Failed to write back clothing simulation data` lines across `N` consecutive full
> 360 s nights on `L_ParkNight` in PIE, with `p.ChaosClothAsset.SimulationDataCheckFinite` left at
> its default `true` and no Phase 1 amplifier active — AND at least one night at RHI up (not
>  `-nullrhi`) — AND the `:989` ensure line absent from all of them.**

Zero is required, not "reduced". The engine's own recovery (`bSimulationDataResetOnNonFinite`,
`ClothSimulationProxy.cpp:990-993`) means a residual rate of a few frames per night is invisible to
the player, and would therefore be indistinguishable from a fix in any pixel or screenshot test.
Only a per-frame counter can tell them apart, and a per-frame counter that tolerates a non-zero
count is not a threshold.

**N required, from Poisson.** With 0 observed in `F` frames, the one-sided 95 % upper bound on the
rate is `3.0 / F`. Demanding that bound be at least an 8× reduction, `F ≥ 24 / r0`:

| Phase-0 `r0` (`:988` lines / night) | Reduction claimed | `F` needed (frames) | **nights per arm** |
|---|---|---|---|
| 30 | ≥ 8× | 17 280 | **1** |
| 15 | ≥ 8× | 34 560 | **2** |
| 10 | ≥ 8× | 51 840 | **3** |
| 4 | ≥ 8× | 129 600 | **6** |
| 2 | ≥ 8× | 259 200 | **12** |
| 1 | ≥ 8× | 518 400 | **24** |

Read the row for the `r0` Phase 0 actually measured. **If `r0 ≤ 2`, do not start Phase 3** — run
Phase 1's amplifiers first, because a 24-night-per-arm confirmation is the wrong instrument for a
signal that thin, and Arm 1b may make the question moot.

⛔ **What does not count as a fix, stated so it cannot be argued into one later:**
the `:989` ensure line disappearing (it is constant 1 and unrelated — §0);
`SimulationDataCheckFinite 0` (§4 rule 3); `SimulationDataResetOnNonFinite 0` (§4.5);
a change in the 0.00 % cloth-pixel figure alone (§7); a passing
`NightWithGrandpa.*` automation test (the suite does not assert on cloth — AGENTS.md §3 trap 5's
"green says nothing about untested paths").

---

## 6. Physics-body spec — a real shortfall, not the NaN

Accepted as **not** the NaN mechanism (Tier D / `FabricLayer = INDEX_NONE`). Still worth doing:
with self-collision off, the *only* thing keeping the cloak off the body is
cloth-vs-body collision, and that comes entirely from the physics asset.

### Current state

`GN_Grandpa_PhysicsAsset.uasset` (5 248 B) carries exactly two bodies. Byte-scan of the name table
returns `pelvis` and `spine_03` and nothing else bone-shaped; `ConstraintBone1`/`ConstraintBone2`
are present (one constraint). This matches the two-body count already on record.

### How a physics asset reaches the cloth solver — and the shape rules

`FClothingSimulationCollider::ExtractPhysicsAssetCollision` (`ChaosClothingSimulationCollider.cpp:539`),
called **unconditionally** for the cloth's own asset at `:867`, stored LOD-less at `:869`.
All shape classes are handled, and each maps to a distinct cloth primitive:

| `AggGeom` member | `file:line` | Becomes |
|---|---|---|
| `SphylElems`, `Length == 0` | `:577-587` | 1 sphere |
| `SphylElems`, `Length > 0` | `:589-608` | 2 spheres + sphere connection; axis is local **+Z** via `Rotation.RotateVector(FVector::UpVector)`, half-length `Length/2` (`:593-594`) |
| `SphereElems` | `:612-620` | 1 sphere |
| `TaperedCapsuleElems`, extruded | `:625-636` | extruded tapered capsule (cheapest) |
| `TaperedCapsuleElems`, zero-length, not one-sided | `:637-645` | 1 sphere, radius `max(R0,R1)` |
| `TaperedCapsuleElems`, other | `:646-669` | 2 spheres (`R0`,`R1`) + connection |
| `BoxElems` | `:678-687` | box, `HalfExtents = (X,Y,Z)*0.5` |
| `ConvexElems` | `:690-728` | convex, **per-face planes + vertex copy** — heaviest |
| `LevelSetElems` / `SkinnedLevelSetElems` | `:730-745` | level set |

**Recommendation: spheres and tapered capsules only.** Box and convex *are* supported, so this is
a cost-and-stability choice, not a capability limit — a convex pays a per-face plane array and a
vertex copy per body per frame (`:701-724`).

Two hard constraints from the engine:

- **Uniform scale only.** `Scale = Scale3D.X` (`ChaosClothingSimulationCollider.cpp:854`), then
  `Scale *= RootBoneScale` from the reference pose (`:858-860`). A non-uniform actor scale logs a
  warning at `:849-853` and silently uses the X scale for all axes. Given AGENTS.md §2.2's
  park-in-metres rule, **confirm the `BP_Threat` component scale is exactly `(1,1,1)` before
  trusting any body dimension.**
- **Cloth collision thickness is added on top.** `CollisionThickness = 1.0f`
  (`ChaosClothConfig.h:227`). Author body radii to the *visible* surface; the cloth is pushed out
  1 cm beyond it. Do not pre-inflate the bodies by 1 cm or the cloak will float.

### The body set

Grandpa is a thin metal endoskeleton in a hood; the cloak is a hood-less cape (AGENTS.md §4:
"the authored geometry is a CLOAK only — there is no hood geometry"). The gap that matters is
**shoulders and skull** — the two places a cape is pushed outward by the body.

| # | Bone | Shape | Dimensions | Why this bone |
|---|---|---|---|---|
| 1 | `pelvis` | 1 tapered capsule | length **26 cm**, R0 **13 cm**, R1 **11 cm**, +Z | **keep** (exists). Upper pelvis / lower torso. R1 < R0 tapers toward the waist. |
| 2 | `spine_03` | 1 tapered capsule | length **30 cm**, R0 **12 cm**, R1 **13 cm** | **keep** (exists). Mid-torso. The pair spans pelvis→chest continuously so there is no vertical gap for cloth to fall through. |
| 3 | `spine_05` *(or the highest spine above `spine_03`)* | 1 tapered capsule | length **22 cm**, R0 **13 cm**, R1 **12 cm** | **NEW — closes the torso gap.** With only `spine_03`, the chest above it has no collider and the cape has nothing to rest on. |
| 4 | `clavicle_L` | 1 sphere | R **9 cm**, offset (−16, 0, +4) cm | **NEW — shoulder ball.** |
| 5 | `clavicle_R` | 1 sphere | R **9 cm**, offset (+16, 0, +4) cm | **NEW — shoulder ball.** |
| 6 | `neck` | 1 tapered capsule | length **8 cm**, R **6 cm** | **NEW — the collar.** This is the single highest-value addition: it is what a hood-less cape drapes over. |
| 7 | `head` | 1 sphere | R **11 cm**, offset (0, 0, +12) cm | **NEW — skull.** With no hood geometry the cape passes over the skull; without this it intersects it. |

Total: **7 bodies, 9 cloth primitives** (4 capsules → 8 spheres, 3 spheres → 3 spheres = 11
spheres + 4 sphere connections) — cheap against a 4 586-sim-vertex solve.

⛔ **All offsets above are `UNVERIFIED`.** They are reasoned from "thin endoskeleton, hood-less
cape", **not** measured from `GN_Grandpa_v43`. Measure before authoring: for each of the 7 bones,
read the ref-pose world position and the adjacent-bone distance from the skeleton's reference
pose, then set each capsule `Length` to the measured bone-to-child-bone distance and each `Radius`
to the measured local mesh extent. A radius derived from the eye, not the mesh, is exactly the
kind of inherited number AGENTS.md §4 exists to stop. Concretely: load the skeleton via
`unreal.SkeletalMesh` and read `get_editor_property('ref_skeleton')` bone transforms in Python;
`GetSectionClothingAsset(0,2)` already returns non-null so the same session has the mesh loaded.

`⛔ UNVERIFIED` also applies to: whether `spine_05` exists (the byte-scan pattern `spine\d*`
returned nothing; the scan is not reliable at 3-character granularity — **verify the spine chain
names before authoring**), and the current 2 bodies' existing shape types and radii, which are not
byte-readable from a 5 248 B asset.

### What breaks if they stay absent

With `FabricLayer = INDEX_NONE` (`GNClothCollectionAuthor.cpp:1502`) self-collision is off, so
there is no cloth-cloth repulsion. Everything preventing the cape from passing through the endoskeleton
is cloth-vs-body collision from those two bodies. Concretely:

1. **The cape falls through the chest.** Above `spine_03` there is no collider, so the front panels
   have nothing to drape over and hang straight through the ribcage.
2. **The cape clips the skull.** No `head` body and no hood geometry means the collar passes
   through the head mesh.
3. **No shoulder definition.** The cape's weight pools into the gap between `spine_03` and the
   arms instead of being carried by the shoulder line, so it hangs off one corner.
4. **Worst case is a solve hazard, not just a visual defect.** A particle driven inside a collider
   every frame by a penetration it cannot resolve is a standing source of constraint correction
   spikes — which is why §4's Arm 2a (`p.ChaosCloth.Solver.DisableCollision 1`) is a cheap first
   fork: if the `:988` count goes to zero with collision disabled, this section — not §3 — is the
   right place to spend the nights.

⛔ Order matters: **§4 Arm 2a first, then this.** Do not author seven bodies against an unproven
theory of the NaN. The bodies are worth adding on their own merits — the cape does not drape
correctly without them — but they are a *separate* change from the solver work and should be
measured separately so neither is credited with the other's effect.

---

## 7. Two symptoms that must not be merged

⛔ **The 0.00 % cloth-pixel A/B and the NaN are separate findings, and the plan does not assume one
explains the other.**

A second candidate cause of the 0.00 % is the render gate, and it is one line to check:

```cpp
// SkeletalMeshComponentPhysics.cpp:3833-3846
const bool bShouldTick = bClothPhysicsTickWithMontages ? … :
    (VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones ||
     VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPose || bRecentlyRendered);
if (bShouldTick) { UpdateClothStateAndSimulate(DeltaTime, ThisTickFunction); }
else             { ForceClothNextUpdateTeleportAndReset(); }
```

If `bShouldTick` is false the cloth does not simulate at all and is hard-reset every frame; and if
the sim data is empty the blend weight is zeroed (`SkeletalMeshComponentPhysics.cpp:3870-3873`),
which renders as 0.00 % cloth pixels regardless of solver health. The CDO default is
`AlwaysTickPoseAndRefreshBones` (`SkinnedMeshComponent.cpp:474`), so this is *not* expected to
fire — but `BP_Threat` is a Blueprint and may override `VisibilityBasedAnimTickOption`.

**Check it once, in Phase 0:** read `VisibilityBasedAnimTickOption` on `BP_Threat`'s mesh component.
`UNVERIFIED` here. If it is `OnlyTickPoseWhenRendered` and the A/B capture did not have the actor
on screen, then **the 0.00 % A/B measured a render gate, not a solver fault, and that measurement
should be withdrawn rather than treated as the symptom of this NaN.**

---

## 8. UNVERIFIED register

Everything this document did **not** measure. Per AGENTS.md §2.6, each is a hole in the register.

| # | Claim | Status |
|---|---|---|
| 1 | The actual `:988` CLOGF count in the existing PIE logs, i.e. the true `r0` | **`UNVERIFIED` — this is Phase 0 and it gates everything.** No editor run was permitted. |
| 2 | Tier C `Fabric*` and collection-solver values as shipped | ✅ **RESOLVED** — read from the authoring script `GNClothCollectionAuthor.cpp:133-153, 1493-1503`, which aliases `FDefaultFabric` and `FDefaultSolver` directly. See §2 Tier C. |
| 3 | Every Tier B per-component value on `BP_Threat` (esp. `ClothGeometryScale`, `bCollideWithEnvironment`, `TeleportDistanceThreshold`, `VisibilityBasedAnimTickOption`) | **`UNVERIFIED`** — needs the editor. **This also now carries the units question**, whose original pointer was phantom (§3). |
| 4 | That `p.ChaosCloth.Solver.DebugHitch*`'s blocking sleep propagates into the cloth tick's dt | **`UNVERIFIED`** — inferred from the `TG_LastDemotable` wait (`ClothSimulationProxy.cpp:429`, `SkeletalMeshComponentPhysics.cpp:3782-3788`). Arm 1a measures it. |
| 5 | Physics-body dimensions and offsets in §6 | **`UNVERIFIED` — reasoned, not measured.** Also `spine_05`'s existence. |
| 6 | Whether the NaN originates in the solver's particle positions or in the write-back transform at `:972`/`:981` | **`UNVERIFIED`.** Both are inside the checked region (`:944`, `:974`). Separating them needs a build; `p.Chaos.ClothGeometryScale` (§2 Tier B) is the cheap first probe because it scales only the write-back. |
| 7 | Whether a real hitch occurs at all in a night, and where | **`UNVERIFIED`** — and Arm 1a is the test. If a 40 ms hitch is rare, Arm 1b's every-frame injection is the only way to get a rate. |
| 8 | Night frame counts (21 600 assumed at 60 fps) | **`UNVERIFIED`** — always report the measured count; §5's table is keyed on frames, not on nights. |
| 9 | Whether the render gate caused the 0.00 % figure rather than the NaN | **`UNVERIFIED`** — §7. |
| 10 | That `SolverSubSteps`/`SolverAirDamping`/`SolverGravity`/`SolverTimeStep` on the collection are truly inert | **Strongly evidenced, not proven exhaustively** — every `GetSolver*` hit in both plugins is enumerated in §1 and none reaches the solver property collection. A Dataflow graph could in principle read them; none exists in this project (`UChaosClothComponent::SimulationAsset`, `ClothComponent.h:437`, is unverified and almost certainly unset). |

### What would make this plan wrong

- If `r0` is genuinely ≤ 2 per night, Phase 1's amplifiers are the only affordable instrument and
  §5's 24-nights-per-arm row applies. Stated rather than hidden.
- If Arm 2a (collision disabled) drives `:988` to zero, §3's Tier D arms are the wrong lever and
  §6 becomes the primary plan, not the appendix.
- If Arm 1b (hitch every frame) does **not** drive the rate toward 1.0, the dt/XPBD hypothesis is
  refuted and none of §3's arms should be run. **This is the cheap kill-switch the prior lane's
  refusal was implicitly asking for.**
- ⛔ **Finding 2 could be a coincidence.** `SolverSubSteps = 4` being inert is *proven*; that it
  is *why* the NaN appears is **inferred**. It is a 4× change to the integration budget on a
  stiffness-100 fabric at 1 iteration, which is exactly the regime where XPBD blows up — but a
  mechanism that predicts the symptom is not yet a demonstrated cause. Arm 3b tests it, and
  Arm 2a tests the competing explanation, and both are cheap. **Do not skip Phase 0 and declare
  victory on Finding 2 alone** — that would be exactly the "inherited pointer read as evidence"
  failure this lane already caught once (§3, the phantom `:2996`).
- The remaining plausible outcome is that Finding 2 is real, Arm 3b fixes the NaN, and the
  **0.00 % cloth pixels are a separate defect** (§7). Those are two bugs and the plan refuses to
  let the fix of one be counted as the fix of the other.
