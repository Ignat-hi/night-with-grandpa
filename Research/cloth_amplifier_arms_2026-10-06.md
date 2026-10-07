# Cloth amplifier arms — 2026-10-06

> **Lane W12-5, READ-ONLY.** This file is the *design*. Nothing in it has been run.
> Every engine citation below was read from source at
> `C:\Users\Ignat\UE5.8\UE_5.8` in this session — no line number is inherited from a brief.
> Paths are abbreviated: `CLOTH=` `Engine\Plugins\ChaosCloth\Source\ChaosCloth`,
> `ASSET=` `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine`,
> `ASSETC=` `Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset`,
> `NODES=` `Engine\Plugins\ChaosClothAssetDataflowNodes\Source\ChaosClothAssetDataflowNodes`,
> `ENGINE=` `Engine\Source\Runtime`.

---

## 0. The instrument, restated from source

The headline of this lane is that **the counting instrument was wrong**, and the wrongness is
now confirmed against the engine rather than argued:

| What | Where | What it actually does |
|---|---|---|
| `ensure(bSimDataIsFinite)` | `ASSET\Private\ChaosClothAsset\ClothSimulationProxy.cpp:989` | Fires **at most once per session**. `AssertionMacros.cpp:950-953`: `if (bExecuted.exchange(GEnsureResetState, ...) == GEnsureResetState && !bAlways) return false;` — the second and later failures return before logging anything. |
| `UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, ...)` | `ClothSimulationProxy.cpp:988` | **Not deduplicated.** `LogMacros.h:330-334` expands `UE_CLOGF` to `UE_PRIVATE_LOG(if (Condition), constexpr, ...)` → plain `UE_LOG`. Every non-finite frame logs. |

Both sit inside the per-cloth loop at `ClothSimulationProxy.cpp:880`, inside
`FClothSimulationProxy::WriteSimulationData`, gated on `bSimulationDataCheckFinite`
(`ClothSimulationProxy.cpp:55-56`, cvar `p.ChaosClothAsset.SimulationDataCheckFinite`, default **true**).

**Rule: count `:988`. Never `:989`.** The `:989` count is an arithmetic floor of 0–2 per
session and carries no rate information. The prior lane's refusal to attribute a cause
"across one run" was correct as a method and is now unnecessary as a limitation — the rate
is directly countable.

**What `:988` already says on disk (measured this session, all `_staging\*.log` >100 kB):**

```
pie_w9reverb_045626.log          :988-like = 1
w7_camcut_L_HomeDawn_081227.log  :988-like = 2
TOTAL across all large logs      = 3
```

⛔ **This is not a usable `r0`.** Neither log is a 360 s night — both contain
`nights_survived = 0` and exactly one `Creating play world` line each. They are ~48 s and
~133 s PIE sessions. And the two `:988` hits in the W7 log are on the **same component
(`CharacterMesh0`) at 03.13.49 and 03.14.01**, 12 s apart, with the `:989` ensure only on
the first — which is exactly the dedup behaviour above, and is direct evidence for it
(`w7_camcut_L_HomeDawn_081227.log:4809`, `:4817`, `:4882`).

⇒ **`r0` remains UNVERIFIED. It has never been measured with a correct instrument over a
full night.** §4 gives the command.

---

## 1. Arm 1b — the dt/XPBD kill-switch

### 1.1 Why the arm is worth running at all

The live iteration formula is genuinely fragile at 1 substep / 1 iteration:

- `ChaosClothingSimulationSolver.cpp:2211-2217` — `ConfigNumSubsteps` from the property
  collection, `NumUsedSubsteps = ConfigDynamicSubstepDeltaTime > 0 ? clamp(...) : ConfigNumSubsteps`.
- `:2252` — `SubstepDeltaTime = DeltaTime / NumUsedSubsteps`. At `NumUsedSubsteps == 1` the
  substep **is** the frame.
- `SoftsEvolution.cpp:413-417` — `TimeDependentNumIterations = Clamp(Round(SolverFrequency * Dt * TimeDependentIterationMultiplier * NumIterations), MinNumIterations=1, MaxNumIterations)`.

The project runs `NumSubsteps = 1` and `NumIterations = 1` (§3), so `Round(60 * Dt * 1 * 1)`.
At the nominal 1/60 s that is 1 iteration; at a hitched 1/30 s it is 2. **The cloak is one
PBD iteration from diverging on any frame where dt doubles.** That is a real mechanism, and
it is the cheapest one to kill.

### 1.2 The cvars, and the trap inside them

Both are declared **inside `#if !UE_BUILD_SHIPPING`** (`ChaosClothingSimulationSolver.cpp:69-81`),
so they exist in Editor and Development but **are compiled out of Shipping**. Every arm below
is therefore Editor/Development-only, which is fine for attribution and means the fix must
eventually be asset-side.

```
p.ChaosCloth.Solver.DebugHitchLength   <ms>     default 0 = off   (declared :70, registered :78)
p.ChaosCloth.Solver.DebugHitchInterval <frames> default 0 = off   (declared :71, registered :79)
```

Consumption — `ChaosClothingSimulationSolver.cpp:2121-2133`, at the **top of
`FClothingSimulationSolver::Update`**, i.e. *before* `DeltaTime = InDeltaTime` at `:2136`:

```cpp
#if !UE_BUILD_SHIPPING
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
#endif
```

Three consequences, all of which change the arm design:

1. **It logs.** `UE_LOGF(LogChaosCloth, Warning, "Hitching for %dms", ...)` at `:2128` is
   plain `UE_LOG`, not `UE_CLOG` and not an ensure — so it is **not** deduplicated and it
   gives a countable denominator for the arm. This is the "countable line" the brief asked
   for, and it is a *different* line from the one being counted (`:2128` = hitches injected,
   `ClothSimulationProxy.cpp:988` = non-finite frames).
2. **Both must be non-zero.** `Interval = 1` gives a hitch on *every* frame. `Length = 0`
   disables silently and reads exactly like "the arm did nothing".
3. ⛔ **It does not feed the solver dt directly — it makes the *engine frame* long, and the
   solver dt is derived from the real frame delta through two clamps.** This is the trap
   that would silently void the whole arm:

   - `ClothSimulationProxy.cpp:131` — `MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)`.
     `PhysicsSettings.cpp:22` — `MaxPhysicsDeltaTime(1.f / 30.f)`, i.e. **33.33 ms**, and
     `Config\DefaultEngine.ini` contains **no** override (grep for
     `MaxPhysicsDeltaTime` → 0 hits). So the project's live clamp is 1/30 s.
   - `ClothSimulationContext.cpp:20` — `DeltaTime = FMath::Min(InDeltaTime, MaxDeltaTime)`.
     **The solver dt can never exceed 33.33 ms, no matter how long the hitch.**
   - `ClothSimulationContext.cpp:40` — `bTeleport = (InDeltaTime > MaxDeltaTime * 1.5f)`, i.e.
     **InDeltaTime > 50 ms flips the frame to a teleport.** `p.Cloth.MaxDeltaTimeTeleportMultiplier`
     default 1.5 (`:35-36`). A teleport resets the cloth (`ClothSimulationProxy.cpp:605-606`,
     `bNeedsTeleport`) — which is a *recovery*, and would mask the instability the arm is
     trying to expose.
   - `ClothSimulationProxy.cpp:596-600` — `SmoothedDeltaTime = Prev + (DeltaTime - Prev) * DeltaTimeDecay`,
     with `p.ChaosClothAsset.DeltaTimeDecay` default **0.03** (`ClothSimulationProxy.cpp:47-48`).
     The solver dt is therefore an EMA with a ~33-frame time constant.

⇒ **A hitch length above ~50 ms does not test dt instability — it tests teleport.** The
arm's usable window is `frame dt < 50 ms`, and its ceiling is `33.33 ms`.

### 1.3 Arm 1b as specified

| | |
|---|---|
| **Hypothesis under test** | The non-finite frames at `:988` are produced by dt-driven XPBD divergence at `NumSubsteps=1`. |
| **Kill condition** | If a hitch on **every** frame does not drive the `:988` rate materially above baseline, **dt/XPBD instability is refuted** and the whole solver-tuning track (`NumSubsteps`, `NumIterations`, `DynamicSubstepDeltaTime`) is the wrong road. |
| **Duration** | 1 full 360 s night on `L_ParkNight` (the level with a proven pawn and a proven night receipt). |

**Arm 1b values — the discriminating setting.** Nominal frame dt is 1/60 s = 16.67 ms, and
`MaxPhysicsDeltaTime` clamps at 33.33 ms, teleport at 50 ms:

```
p.ChaosCloth.Solver.DebugHitchLength   25      ; 25 ms sleep -> frame dt ~41.7 ms, ABOVE the 33.33 clamp
p.ChaosCloth.Solver.DebugHitchInterval 1       ; hitch every frame
```

⚠ **Correction to the brief's premise, and it changes the setting.** The brief said "a hitch
on **every** frame". `Interval = 1` is *not* every frame — read `:2126`, `--HitchCounter < 0`
with `HitchCounter` re-armed to `1` means the hitch fires on **every second** frame. With
`25 ms` sleep on alternate frames the mean frame dt is ≈ 29 ms (under the clamp), not 41.7 ms.
Two honest settings, and they discriminate differently:

| Setting | Mean frame dt | Peak frame dt | Reaches the 33.33 ms clamp? | Tests |
|---|---|---|---|---|
| `Length 25, Interval 1` (every 2nd frame) | ≈ 29 ms | ≈ 42 ms (raw) → **33.33 ms** after `Min` | **Yes, on hitched frames** | Clamp-bound dt doubling — the strongest *legal* dt excursion |
| `Length 16, Interval 1` | ≈ 24 ms | ≈ 33 ms | Marginal | Just-under-clamp dt; a null control for the above |

⛔ **`Length ≥ 34` must NOT be used as the primary arm.** A 34 ms sleep on alternate frames
gives a raw frame dt of ~50 ms, which crosses `bTeleport` (`ClothSimulationContext.cpp:40`)
and converts the test into a teleport-reset test. If a reviewer proposes it, that is the
reason to refuse.

**Predicted discriminating outcomes.** Let `r0` = `:988` lines per 360 s night (UNVERIFIED,
§4) and `r1b` = the same under Arm 1b.

| Outcome | Reading | Consequence |
|---|---|---|
| `r1b ≥ 10·r0`, Poisson-tight | dt/XPBD divergence is load-bearing | Proceed to §3 (author `NumSubsteps`) — it is now a justified fix, not a guess |
| `r1b ≈ r0` (ratio within Poisson noise) | **dt/XPBD refuted** | Stop the solver-tuning track. Move to §2 collision, then to write-back / reset-loop causes |
| `r1b < r0` | dt is *protective* | The clamp + teleport + `ResetOnNonFinite` are masking a fault; look upstream at what sets a large `DeltaTime` in the first place |
| `r1b = 0` and `r0 = 0` | uninformative | Both arms are null; the night did not exercise cloth (§7). Fix the harness before reading anything into it |

⛔ **Read the `:2128` hitch count before believing any of the four.** If
`Hitching for 25ms` lines ≈ 0.5 × frames, the arm ran. If the count is 0 while cvars read
non-zero, the arm silently did nothing and every row above is void. **An amplifier that did
not fire is not a null result — it is a broken instrument**, and that is the same trap this
whole lane exists to correct.

### 1.4 The second harness — and why it is a trap, not a tool

`p.ChaosCloth.DebugStep [Pause|Step|Resume]` (`ChaosClothingSimulation.cpp:180-183`) with
`MustStep` (`:201-206`) is a genuine fixed-timestep gate. ⛔ **But it is unreachable on this
project's code path.** `MustStep` is consumed at exactly one place:
`ChaosClothingSimulation.cpp:568`, inside `FClothingSimulation::Simulate_AnyThread` — the
**legacy** `ChaosCloth` module class. This project runs the **new** asset path:
`FSKMClothingSimulation::Simulate_AnyThread` (`ASSET\Private\ChaosClothAsset\ClothAssetSKMClothingSimulation.cpp:189-198`)
calls `ClothSimulationProxy->Tick()` and never consults `ClothingSimulationConsole`.

Verified: a recursive grep for `MustStep|MustReset|ClothingSimulationConsole|DebugStep|p\.ChaosCloth\.Reset`
across the entire `Engine\Plugins\ChaosClothAsset` tree returns **0 hits**. The console
objects are registered by the legacy module's `FCommand` ctor and simply never called on the
asset path.

⛔ **Do not design an arm around `p.ChaosCloth.DebugStep`. It will look like it works — the
commands exist, they are not `Cheat`-gated in Development, and they log
`"Cloth simulations are now pausing..."` (`ChaosClothingSimulation.cpp:226`) — while changing
nothing about `CA_GN_Cloak`.** That is a clean-looking log and an untouched product, which is
the exact failure shape of §3 trap 5 ("a green run is a statement about the tests that were
*found*"). Likewise `p.ChaosCloth.Reset` (`:186-190`) bumps a counter only
`MustReset` consumes, so **`p.ChaosCloth.Solver.DisableCollision`'s own help text is
instructing the user to press a command that does nothing on this path** (see §2).

The real reset levers on the asset path are
`FSKMClothingSimulation::HardResetSimulation` (`:205-212`) →
`ClothSimulationProxy->HardResetSimulation_GameThread` (`ClothSimulationProxy.cpp:311`),
and `USkeletalMeshComponent::ForceClothNextUpdateTeleportAndReset()`
(`SkeletalMeshComponentPhysics.cpp:4019-4022`, sets `ClothTeleportMode = TeleportAndReset`).

---

## 2. Phase 2a — the collision fork

### 2.1 What `DisableCollision` actually disables

```
p.ChaosCloth.Solver.DisableCollision  <0|1>   default false   (declared :72, registered :80)
```

Consumed in **one** place — `ChaosClothingSimulationSolver.cpp:883-893`:

```cpp
void FClothingSimulationSolver::EnableCollisionParticles(int32 Offset, bool bEnable)
{
#if !UE_BUILD_SHIPPING
    const bool bFilteredEnable = bClothSolverDisableCollision ? false : bEnable;
#else
    const bool bFilteredEnable = bEnable;
#endif
    if (Evolution) { Evolution->ActivateCollisionParticleRange(Offset, bFilteredEnable); }
```

So it is a **hard filter on the enable call**, forcing every collision particle range
inactive. It is `#if !UE_BUILD_SHIPPING` only, again Editor/Development.

### 2.2 Which collision remains — the precise statement

The brief asked for this exactly, and the answer has two parts:

**Self-collision is ALREADY OFF and this arm does not change that.** `FFabric::Layer =
INDEX_NONE` is authored at `GNClothCollectionAuthor.cpp:1502`. Self-collision is a *fabric
layer* concept, gated by which fabric layer a constraint belongs to; `INDEX_NONE` means there
is no layer assignment, so the cloak has no self-collision at all. `DisableCollision` acts on
*collision particle ranges* — the external rigid/triangle collision set fed by the
`PhysicsAsset` — and never touches the self-collision layer. **Setting it to 1 removes the
last remaining collision input; it does not "also disable" self-collision, because there was
none.**

**What remains after the arm is enabled:** gravity, the animatable (bone-driven) constraint
group, edge/bending/long-range constraints, damping, wind, and every constraint projection.
That is the correct residual for the fork — a solver with **zero** collision inputs still
produces a physically sensible hanging sheet, so if `:988` persists with collision fully
off, **collision is exonerated** and the fault is in the constraint solve or in the
write-back path, not in the collider set.

### 2.3 The required sequencing, and the trap in the cvar's own help text

The cvar help says *"Needs reset of the simulation (p.ChaosCloth.Reset)."* ⛔ **On this
project that instruction does not work** — see §1.4: `p.ChaosCloth.Reset` only bumps a
counter read by the legacy path. The filter is applied at
`EnableCollisionParticles` call time, and `ChaosClothingSimulationSolver.cpp:876-877` shows
that a newly created range starts with particles disabled and only enables when something
asks. So the arm must be ordered:

```
1. p.ChaosCloth.Solver.DisableCollision 1
2. force a real reset on the ASSET path:
     - a teleport+reset (ClothTeleportMode = TeleportAndReset, or
       any EClothingTeleportMode::Teleport* on the component), or
     - FSKMClothingSimulation::HardResetSimulation  (proxy recreate), or
     - USkeletalMeshComponent::RecreateClothSimulation if already bound
3. THEN run the night, counting :988
```

**Verification that the arm actually took, before believing a null result.** The arm must
positively show collision particles dropped. The proxy's own stats are the witness:
`NumKinematicParticles` / `NumDynamicParticles` are recomputed every tick
(`ChaosClothingSimulationSolver.cpp:658-660`) and read back via
`FClothSimulationProxy::GetNumKinematicParticles()`. If they do not fall, the arm is
inert. ⛔ **Report both numbers; a bare `DisableCollision 1` in a receipt is a claim, not a
measurement.**

### 2.4 Predicted outcomes

| Outcome | Reading |
|---|---|
| `:988` → 0, particle counts drop | **Collision is the source.** Next: is it the *shortfall* (2 bodies, per the W11 receipt) or the *contacts* (deep penetration from a bad bind pose)? Answer with a capture, not a guess |
| `:988` unchanged, particle counts dropped | **Collision exonerated.** The fault is in the constraint solve or the write-back. §3 becomes a diagnostic rather than a fix |
| `:988` unchanged, particle counts unchanged | **The arm is inert** — reset did not take. Broken instrument; fix §2.3 before reading anything |

⛔ A fourth possibility that must be named: if the `:988` hits are in `L_HomeDawn`
specifically (both on-disk occurrences are `L_HomeDawn` / a park reverb run, §0), a
collision-free result may be level-dependent and one night is not enough. See §4.

---

## 3. The 1-substep finding, turned into a concrete arm

### 3.1 What was measured, restated

`GNClothCollectionAuthor.cpp:145` — `static constexpr int32 SolverSubSteps = 4;` — written at
`:1476` via `Cloth.SetSolverSubSteps(SolverSubSteps)` (`CollectionClothFacade.h:324`) and
echoed into the receipt at `:1481`.

### 3.2 ⛔ THE MISTAKE, and it is a field-confusion, not a typo

**`SetSolverSubSteps` writes the wrong field for this purpose.** From source:

- `CollectionClothFacade.h:324` `SetSolverSubSteps` → `CollectionClothFacade.cpp:1070-1077`:
  `(*GetClothCollection()->GetSolverSubSteps())[0] = SolverSubSteps;` after
  `DefineSchema(EClothCollectionExtendedSchemas::Solvers)`. This is an **attribute of the
  `Solvers` schema group** — a legacy solver-settings block hanging off the collection.
- Its **only** consumer in the entire engine is `CollectionClothFacade.cpp:71`, inside
  `FCollectionClothConstFacade::CalculateTypeHash`:
  `ResultHash = HashCombineFast(ResultHash, GetTypeHash(GetSolverSubSteps()));`
  **A type hash.** Confirmed by reading `CalculateTypeHash` in full (`:57-95+`) — the
  `Solvers` group appears nowhere else.

- The runtime field the solver actually reads is a **collection property named
  `NumSubsteps`**, declared at `ChaosClothingSimulationSolver.h:519` via
  `UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME(NumSubsteps, int32)`, which expands
  (in `CollectionPropertyFacade.h`) to `inline static const FName NumSubstepsName = TEXT("NumSubsteps")`
  plus `GetValue<int32>(InPropertyCollection.GetValue<int32>("NumSubsteps", Default))`.

**So there are two different fields with confusingly similar names, and the project wrote
the one whose only consumer is a hash.** `SolverSubSteps` (collection `Solvers` group) ≠
`NumSubsteps` (property-collection key). This is the whole finding.

**Independent confirmation from the asset bytes** (`Content\GN_Character\CA_GN_Cloak.uasset`,
1 241 042 B, ASCII scan this session):

```
SolverSubSteps                 1   <- written by our author, read only by a hash
SubSteps                       1
NumSubsteps                    0   <- the field the solver reads: ABSENT
NumIterations                  0
MaxNumIterations               0
DynamicSubstepDeltaTime        0
SimulationSolverConfig         0   <- the Dataflow node is not in the asset's graph
```

All four runtime keys are absent. `GetValue<Type>(Key, Default)` therefore returns the
default every time.

### 3.3 ⛔ Where they are ACTUALLY read at runtime — the single highest-value unknown, now resolved

The chain, read end to end in source:

1. **`ChaosClothingSimulationSolver.cpp:2211-2217`** — the only live read:
   ```cpp
   const int32 ConfigNumSubsteps = FMath::Max(GetNumSubsteps(Properties,
                                        ClothingSimulationSolverDefault::NumSubsteps),
                                        ClothingSimulationSolverDefault::MinNumSubsteps);
   const Softs::FSolverReal ConfigDynamicSubstepDeltaTime =
       GetDynamicSubstepDeltaTime(Properties, ClothingSimulationSolverDefault::DynamicSubstepDeltaTime);
   NumUsedSubsteps = ConfigDynamicSubstepDeltaTime > 0
       ? FMath::Clamp(FMath::RoundToInt32(DeltaTime * 1000.f / ConfigDynamicSubstepDeltaTime), 1, ConfigNumSubsteps)
       : ConfigNumSubsteps;
   ```
   `Properties` is `const Softs::FCollectionPropertyConstFacade&` = `Config->GetProperties(SolverLOD)`
   (`ChaosClothingSimulationConfig.cpp:292-295`, indexed by LOD). Public accessors:
   `GetNumSubsteps()` `:1530-1534`, `GetNumIterations()` `:1517-1521`, `GetMaxNumIterations()` `:1523-1527`.

2. **Defaults when the key is absent** — `ChaosClothingSimulationSolver.cpp:98-107`:
   `NumIterations = 1`, `MinNumIterations = 1`, `MaxNumIterations = 10`, **`NumSubsteps = 1`**,
   `MinNumSubsteps = 1`, `DynamicSubstepDeltaTime = 0.f`, `SolverFrequency = 60.f`.
   Mirrored in `SoftsEvolution.cpp:12-15` (`NumIterations = 1`, `MinNumIterations = 1`, `MaxNumIterations = 10`).

3. **Where `Properties` comes from — and why Project Settings cannot reach it.**
   `ClothSimulationProxy.cpp:176`:
   `Configs.Emplace(MakeUnique<FClothingSimulationConfig>(ClothComponentAdapter.GetSolverPropertyCollections()))`.
   → `FClothingSimulationConfig::Initialize(InPropertyCollections, bForceDirty)`
   (`ChaosClothingSimulationConfig.cpp:26-30`) → per-LOD `Property->Copy(*InPropertyCollection)`
   (`:287`). ⛔ **A pure copy. No defaulting, no injection, no Project-Settings merge.**
   Refreshed at `:1065` with `bForceDirty = false`, so it only re-copies when the source is
   dirty (`:278`).

   The one place `UChaosClothSharedSimConfig` values are injected —
   `ChaosClothingSimulationConfig.cpp:53-58`, mapping `ClothSharedConfig->SubdivisionCount`
   → `NumSubstepsName` and `IterationCount` → `NumIterationsName` — lives in the **overload
   `Initialize(const UChaosClothConfig*, const UChaosClothSharedSimConfig*, bool bUseLegacyConfig)`
   at `:34`**. The proxy calls the *other* overload (`:26`). The three-argument legacy
   overload is therefore **not on this path**, which confirms the brief's finding that
   `SubdivisionCount` / `IterationCount` are no-ops here.

4. **⚠ `NumIterations` and `MaxNumIterations` have a SECOND, live read that `NumSubsteps`
   does not.** In the non-Evolution (PBD) branch,
   `ChaosClothingSimulationSolver.cpp:2232-2248` reads `GetMaxNumIterations` and
   `GetNumIterations` from `Properties` and calls `PBDEvolution->SetIterations(...)`. This
   project is on the Evolution branch — `ClothSimulationProxy.cpp:178-180`:
   `constexpr bool bUseLegacySolver = false; Solver = MakeUnique<FClothingSimulationSolver>(..., bUseLegacySolver);`
   — so `:2227-2228` runs `Evolution->SetSolverProperties(Properties)` instead.
   In the Evolution branch `NumIterations` is read inside `SoftsEvolution.cpp:399`
   (`GetNumIterations(Properties, Default)`), also from the same property collection.
   **Either way the source is the property collection; the branch only changes who reads it.**

⇒ **CONCLUSION: `NumSubsteps` / `NumIterations` / `MaxNumIterations` / `DynamicSubstepDeltaTime`
are read at runtime ONLY from the cloth asset's property collection, keyed by the literal
strings `NumSubsteps`, `NumIterations`, `MaxNumIterations`, `DynamicSubstepDeltaTime`.
Project Settings, console variables and `UChaosClothSharedSimConfig` cannot reach them on
this path.**

### 3.4 Which asset property must be populated — and how

The property is populated by the **cloth asset's Dataflow graph**, by the node
`FChaosClothAssetSimulationSolverConfigNode` (`NODES\...\SimulationSolverConfigNode.h/.cpp`,
`DATAFLOW_NODE_DEFINE_INTERNAL(..., "SimulationSolverConfig", "Cloth", "Cloth Simulation Solver Config")`):

`SimulationSolverConfigNode.cpp:14-28`:
```cpp
PropertyHelper.SetProperty(this, &NumIterations);
PropertyHelper.SetProperty(this, &MaxNumIterations);
PropertyHelper.SetProperty(TEXT("DynamicSubstepDeltaTime"),
    bEnableDynamicSubstepping ? DynamicSubstepDeltaTime : 0.f);
PropertyHelper.SetPropertyBool(this, &bEnableNumSelfCollisionSubsteps);
PropertyHelper.SetProperty(this, &NumSelfCollisionSubsteps);
PropertyHelper.SetSolverProperty(FName(TEXT("NumSubsteps")), NumSubstepsImported,
    [](FCollectionClothFacade& ClothFacade) -> int32 { return ClothFacade.GetSolverSubSteps(); }, {});
```

Two details that matter and are easy to get backwards:

- `NumSubsteps` goes through **`SetSolverProperty`, not `SetProperty`.**
  `SimulationBaseConfigNode.cpp:408-419`:
  ```cpp
  FCollectionClothFacade ClothFacade(GetClothCollection());
  if (PropertyValue.bUseImportedValue && ClothFacade.IsValid(Solvers) && ClothFacade.HasSolverElement())
      PropertyValue.ImportedValue = SolverValueFunction(ClothFacade);   // <- reads SolverSubSteps!
  SetProperty(PropertyName, PropertyValue.ImportedValue, SimilarPropertyNames, PropertyFlags);
  ```
  **`SetSolverProperty` still ends in `SetProperty` — it writes the ordinary
  `NumSubsteps` property.** The "solver" in the name means only "this value's *default* may
  be imported from the `Solvers` group". And `bUseImportedValue` defaults to **false**
  (`ImportedValue.h:44`, `FChaosClothAssetImportedIntValue::bUseImportedValue = false`), so
  by default the node writes its own literal value and **ignores `SolverSubSteps` entirely.**
  ⛔ So even the one path that reads `SolverSubSteps` would only use it if that flag were
  ticked. Our `4` had no route to `NumSubsteps` from either end.
- The asset byte-scan shows `SimulationSolverConfig` = **0 hits**, i.e. **this Dataflow node
  is not in `CA_GN_Cloak`'s graph at all** (the asset has 4 `Dataflow` hits, so a graph exists
  — just not this node, or not a serialized one). The collection was authored directly via
  `FCollectionClothFacade` from C++ (`GNClothCollectionAuthor.cpp`), which populates the
  **collection attributes** (LOD, Solvers, SeamStitches, SimPatterns, RenderPatterns,
  Fabrics) but **not the property-collection keys** the solver reads.

**Arm 3 — the concrete change.** Two options, and the choice matters:

| Option | Mechanism | Cost | Risk |
|---|---|---|---|
| **3a. Populate the property from C++** | Call `FSKMClothingSimulation::SetNumSubsteps(N)` (`ClothAssetSKMClothingSimulation.cpp:270-279`), which writes `SolverPropertyFacade->SetValue(FClothingSimulationSolver::NumSubstepsName, N)` into the facade; or set it on the asset's collection before `GetSolverPropertyCollections()` snapshots it | Small, in `GNClothCollectionAuthor.cpp` — **out of scope for this read-only lane** | `SetSolverProperties` runs each tick from the *copied* collection (`ChaosClothingSimulationConfig.cpp:287`), so the write must land in the **asset collection**, not a transient facade — otherwise `:1065` with `bForceDirty=false` may never re-copy it |
| **3b. Author the Dataflow node** | Add a `SimulationSolverConfig` node to `CA_GN_Cloak`'s graph and set `Num Substeps` = 4, `NumIterations` = 4, `MaxNumIterations` = 8 | Editor-side, no code | Requires the asset's graph to be authored in the editor; the collection was authored in C++, so the graph may be vestigial. ⛔ Verify the graph is actually evaluated before assuming 3b works |

**3a is the better bet and it is also the only one that yields a measurable receipt.**
`FSKMClothingSimulation::SetNumSubsteps` is `private` with
`friend UChaosClothAssetSKMClothingSimulationInteractor;` (`ClothAssetSKMClothingSimulation.h:69-73`),
so the public route is
`UChaosClothAssetSKMClothingSimulationInteractor::SetNumSubsteps(int32)`
(`ClothAssetSKMClothingSimulationInteractor.cpp:119-129`) — it queues an `FCommand` executed
on `Sync` (`:45-49`).

⚠ **Predicted value, and it is not 4.** With `NumIterations` also raised, the live formula
at `SoftsEvolution.cpp:413-417` gives `Clamp(Round(60 · Dt · NumSubsteps · NumIterations), 1, MaxNumIterations)`.
At the nominal `Dt = 1/60` and `NumSubsteps = 4, NumIterations = 4` that is `Round(16)`,
clamped to `MaxNumIterations`. **Setting `NumIterations = 4` alone would give 16 solver
iterations per substep — a 64× CPU increase over the shipped 1.** The arm should therefore
raise **`NumSubsteps` only** (1 → 4), leaving `NumIterations = 1`: that gives
`Round(60 · Dt · 4 · 1) = 4` iterations at nominal dt, i.e. the stability the brief wants at
4× cost, not 64×. `DynamicSubstepDeltaTime` should stay **0** (adaptation off) so that
`NumUsedSubsteps` is the literal `ConfigNumSubsteps` rather than a dt-derived value
(`ChaosClothingSimulationSolver.cpp:2217`) — turning it on would make the substep count vary
with hitch, which is precisely the variable Arm 1b is trying to hold fixed.

**Verification for Arm 3 (and it must be run, or the arm is a claim):**
`FClothSimulationProxy` records `NumSubsteps = Solver->GetNumUsedSubsteps()` and
`NumIterations = Solver->GetNumUsedIterations()` every tick
(`ClothSimulationProxy.cpp:646-647`). ⛔ **Confirm those read back as 4 and 4 — not 1 and 1.**
A setting that appears to apply and does not is the same class of defect as this entire
finding, and only the read-back distinguishes them.

⛔ **Arm 3 is only worth running if Arm 1b does NOT refute dt/XPBD.** If 1b drives the rate
up, 3 is the fix. If 1b is null, 3 is unjustified work on a wrong theory, and §2's collision
result should be read first.

---

## 4. The acceptance criterion, re-derived now that the instrument is fixed

### 4.1 ⛔ `r0` is UNVERIFIED

The prior proposal was "zero `:988` lines across N consecutive 360 s nights". With a correct
instrument that is a **Poisson** test: under a null of constant rate `r0` per night, the
probability of observing zero hits in N nights is

```
P(0 in N) = exp(-r0 · N)
```

Nights required for a given confidence:

```
N >= ln(0.05) / (-r0)     for 95 % confidence of "clean"
N >= ln(0.001) / (-r0)    for 99.9 %
```

**`r0` has never been measured with a correct instrument over a full night.** The three
`:988` lines on disk (§0) come from two partial PIE sessions with
`nights_survived = 0`. Dividing 3 by an unknown number of nights — over logs of unknown
length, on levels of unknown mix, with the cloak sometimes not ticking at all (§7) — produces
a number with no error bar and no denominator. **Any table keyed on a specific `r0` is
therefore presented below as a function, not as a schedule.**

### 4.2 Nights-per-arm, as a function of `r0`

`P(zero hits in N nights)`, α = 0.05:

| `r0` (hits/night) | N=3 | N=5 | N=10 | N=20 | **N for 95 %** | **N for 99.9 %** |
|---|---|---|---|---|---|---|
| 0.1 | 0.741 | 0.607 | 0.368 | 0.135 | **30** | 70 |
| 0.5 | 0.223 | 0.082 | 0.007 | 0.00003 | **6** | 14 |
| 1.0 | 0.050 | 0.007 | 0.000045 | ~0 | **3** | 7 |
| 2.0 | 0.0025 | ~0 | ~0 | ~0 | **2** | 4 |
| 5.0 | ~0 | ~0 | ~0 | ~0 | **1** | 2 |
| 10.0 | ~0 | ~0 | ~0 | ~0 | **1** | 1 |

**Read the top rows first.** If `r0` is genuinely low — and it may well be, since the fault
has been present for many sessions with only 3 hits ever logged — then **even 20 clean
nights proves very little**, and the honest statement is *"no hit observed in 20 nights,
which is consistent with any `r0` ≤ 0.15"*, not *"fixed"*. ⛔ A 3-night run against
`r0 = 0.1` has a **74 %** chance of passing while the defect is entirely unchanged.

### 4.3 ⛔ The command that measures `r0`

Reuse the project's proven full-night PIE harness rather than inventing one
(`_staging\soakpie_arm1_*.log` already produce 4 clean 360 s nights; see
`Research\rt_soak_arm1_2026-10-02.md`). The measurement is a **count over preserved logs**:

```powershell
# W12-5 : measure r0 = (:988 lines) / (completed 360 s nights)
# Rule: count :988 (ClothSimulationProxy.cpp:988, UE_CLOGF, NOT deduped).
#       NEVER count :989 (ensure, deduped to <=1/session -- AssertionMacros.cpp:950-953).
# Rule: read a COPY of each log with a bounded retry; the engine holds -abslog open until
#       fully dead, and a swallowed copy failure yields a count of 0 from a null array.
$Tag = 'w12_r0'
$logs = Get-ChildItem 'E:\GNight\_staging' -Filter "$Tag*.log"
$rows = foreach ($f in $logs) {
    $copy = "$($f.FullName).copy"
    $ok = $false
    for ($i = 0; $i -lt 10 -and -not $ok; $i++) {
        try { Copy-Item -LiteralPath $f.FullName -Destination $copy -Force -ErrorAction Stop; $ok = $true }
        catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $ok) { Write-Output "COPY FAILED $($f.Name) -- treat as UNVERIFIED, not as 0"; continue }
    $L = [System.IO.File]::ReadAllLines($copy)      # never Get-Content | Measure-Object
    $hits = @($L | Where-Object { $_ -match 'Failed to write back clothing simulation data' }).Count   # == :988
    $ens  = @($L | Where-Object { $_ -match 'Ensure condition failed: bSimDataIsFinite' }).Count          # == :989
    # a night counts only if it actually COMPLETED 360 s
    $nights = @($L | Where-Object { $_ -match 'night survived state=Win .*elapsed_s=3[0-9][0-9]\.' }).Count
    [pscustomobject]@{ Log = $f.Name; Hits988 = $hits; Ensures989 = $ens; Nights360 = $nights }
}
$rows | Format-Table -AutoSize
$T = ($rows | Measure-Object Hits988 -Sum).Sum
$N = ($rows | Measure-Object Nights360 -Sum).Sum
if ($N -gt 0) {
    $r0 = $T / $N
    "r0 = $T / $N = {0:N4} hits per 360 s night" -f $r0
    "N for 95%% confidence of a clean arm  = {0}" -f [math]::Ceiling([math]::Log(0.05) / -$r0)
    "N for 99.9%%                        = {0}" -f [math]::Ceiling([math]::Log(0.001) / -$r0)
} else { "NO COMPLETED 360 s NIGHTS -- r0 is UNMEASURABLE from this set" }
```

Two gates on the result, both load-bearing:

1. **`Nights360` must be > 0** or the division is meaningless — the current on-disk logs all
   fail this (§0). A run that produced no completed night measures nothing, and reporting
   `r0 = 0` from it would be reporting the harness's failure as the product's health.
2. **`Ensures989 ≤ 1` per log is the dedup control.** If any log shows more than one, the
   counting premise is wrong and the whole method needs re-derivation.

### 4.4 ⛔ What counts as "done", restated honestly

The prior criterion ("zero `:988` across N nights") is **only valid once `r0` is known**,
because `N` is a function of `r0`. Stated properly:

> **Fix accepted when:** `:988` count is **0** across `N` consecutive 360 s nights, where
> `N = ceil(ln(0.05) / -r0_arm)` and `r0_arm` is the arm's own measured baseline rate — **and**
> `r0_arm` was measured with this instrument beforehand (§4.3), **and** `N ≥ 3` regardless of
> what the table says (a 1-night "pass" against `r0 = 5` is a coin flip dressed as a result),
> **and** every arm reports its own `:2128` hitch count and its
> `NumKinematicParticles`/`NumDynamicParticles` so a silently-inert arm cannot be mistaken
> for a null result.

⛔ **A fix that reduces the rate but does not reach zero is not a fix** under this criterion,
and neither is a fix whose only evidence is a clean `ensure`. The `ensure` was never the
instrument; it is one bit per session.

---

## 5. ⛔ NOTHING in this plan silences the ensure — explicit ledger

Every mechanism that would remove or mask the `:988` / `:989` signals, and why each is
excluded:

| Mechanism | Where | Why it is **excluded** |
|---|---|---|
| `p.ChaosClothAsset.SimulationDataCheckFinite 0` | `ClothSimulationProxy.cpp:55-56`, gate at `:986` | ⛔ **The single most direct silencer.** Setting it to 0 skips the whole block: no `:988`, no `ensure`, no `ResetOnNonFinite`. Makes the log clean by making the check absent. **Banned from every arm, including baselines.** A baseline measured with it off is not a baseline |
| Removing / downgrading `ensure(bSimDataIsFinite)` in engine source | `ClothSimulationProxy.cpp:989` | ⛔ **Banned.** This is the exact failure this project keeps paying for (AGENTS.md §3 trap 8: a test or check that no longer asserts). It also requires an engine edit — out of scope for a read-only lane |
| `GEnsureAlwaysEnabled` / ensure-suppression globals | `AssertionMacros.cpp:948` | ⛔ **Banned.** Silences `:989` only, leaving `:988` — which would make the log *look* fixed while the rate is unchanged, the worst possible outcome |
| `p.ChaosClothAsset.SimulationDataResetOnNonFinite 0` | `ClothSimulationProxy.cpp:57-58`, used at `:990-993` | ⚠ **The one variation permitted, and only inside one clearly labelled diagnostic arm.** It does **not** silence anything: `:988` still logs every frame and the `ensure` still fires. It only stops `bNeedResetClothFromNanCheck` from resetting the cloth, which removes the *recovery* and is therefore a genuine diagnostic (does the fault persist without the reset masking it?). It must be labelled, single-arm, and reverted |
| Console-log suppression (`LogChaosClothAsset` off) | — | ⛔ **Banned.** Would remove `:988` from the log without touching behaviour. Silent, and reads as a fix |
| `p.ChaosCloth.Solver.EnableResetIfExtremeEdgeDeformation 0` | `:91-92` | ⚠ Not a silencer (no log removed) and not part of any arm here. Noted only so it is not mistaken for one later |
| `p.ChaosCloth.Solver.DisableCollision 1` | `:72`, `:80`, `:886` | ✅ **Not a silencer.** It changes physics, not logging. Both `:988` and the `ensure` continue to fire exactly as before |
| `p.ChaosCloth.Solver.DebugHitchLength/Interval` | `:70-71`, `:78-79` | ✅ **Not a silencer.** It *adds* a log line (`:2128`). It cannot hide `:988` |

**Standing constraint, restated for the record: `SimulationDataCheckFinite` stays at its
default `true` in every single arm and every baseline in this document, and the `:989`
`ensure` is left untouched in engine source.** The only permitted variation is
`SimulationDataResetOnNonFinite`, confined to one labelled diagnostic arm (§5, row 4).

---

## 6. The separate open item — `bShouldTick`, and the 0.00 % cloth pixels

Carried forward because it bears directly on whether `:988` counts mean anything.

### 6.1 The measurement

`Research\evidence\cloth_w9\` + `_staging\W9_RECEIPT.md:196-206`: a bound-vs-unbound A/B at
six matched poses, identical camera/light/settle, full PNG decode, per-pixel diff:

| pose | differing px (>8) | in subject box | **strong (>40) in box** | outside |
|---|---|---|---|---|
| T1_front | 0.38 % | 0.97 % | **0.00 %** | 0.12 % |
| T2_3q | 0.00 % | 0.00 % | **0.00 %** | 0.00 % |
| T3_side | 0.00 % | 0.01 % | **0.00 %** | 0.00 % |
| T4_back | 0.00 % | 0.00 % | **0.00 %** | 0.00 % |
| T6_torso | 0.02 % | 0.03 % | **0.00 %** | 0.02 % |

**Verdict recorded there: "bound and unbound are the same picture. The cloak does not
appear."** Actor bounds are also identical bound vs unbound: 290.7 × 160 × 225.8 cm.

### 6.2 The mechanism, read from source

`USkeletalMeshComponent::TickClothing` — `SkeletalMeshComponentPhysics.cpp:3820-3847`:

```cpp
static const bool bClothPhysicsTickWithMontages = (CVarClothPhysicsTickWithMontages.GetValueOnAnyThread() != 0);
const bool bShouldTick = bClothPhysicsTickWithMontages ?
    ((VisibilityBasedAnimTickOption < EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered) || bRecentlyRendered) :
    (VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones ||
     VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::AlwaysTickPose ||
     bRecentlyRendered);

if (bShouldTick) { UpdateClothStateAndSimulate(DeltaTime, ThisTickFunction); }
else             { ForceClothNextUpdateTeleportAndReset(); }
```

⛔ **The `else` branch is the finding, and it is worse than "not simulated."**
`ForceClothNextUpdateTeleportAndReset()` (`:4019-4022`) sets
`ClothTeleportMode = EClothingTeleportMode::TeleportAndReset`, which propagates through
`ClothSimulationContext.cpp:42` (`bReset`) to `ClothSimulationProxy.cpp:605` (`bNeedsReset`)
→ `Cloth->Reset()`. So an unrendered frame does not freeze the cloak — **it resets it to
the animation pose.** A component that is intermittently rendered therefore alternates
simulate/reset every frame, and never accumulates simulated state.

### 6.3 Is the project safe? — measured, and the answer is "probably, but UNVERIFIED"

- `p.ClothPhysics.TickWithMontages` default **0** (`SkeletalMeshComponentPhysics.cpp:65`),
  so the `else`-of-the-ternary branch applies: tick if
  `AlwaysTickPoseAndRefreshBones || AlwaysTickPose || bRecentlyRendered`.
- The CDO default is **safe**:
  `VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones`
  at **both** `SkeletalMeshComponent.cpp:446` and `SkinnedMeshComponent.cpp:474`. Under
  `AlwaysTickPoseAndRefreshBones` the third term is true unconditionally, so `bShouldTick`
  is true regardless of rendering.

⛔ **But `BP_Threat` is a Blueprint, and this is UNVERIFIED.** A Blueprint can override a
component's `VisibilityBasedAnimTickOption`, and nothing in the project's evidence records
the authored value on `BP_Threat`'s skeletal mesh component. Two further unknowns compound it:
(a) the level-viewport A/B ran in the **editor viewport**, where `bRecentlyRendered` and
visibility differ from PIE; (b) `_staging\w11_cloth_diag.txt` shows the Python census could
not even read `skeletal_body_setups` (`ERR:PhysicsAsset: Failed to find property`), so this
project's Python probes are not a reliable instrument for component-level properties.

**How to settle it (no build, no editor needed beyond a read):** query
`VisibilityBasedAnimTickOption` on `BP_Threat`'s `CharacterMesh0` in PIE and compare against
`EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones`. ⛔ **Until that value is on
record, every cloth measurement in this thread — including `r0` — carries an unquantified
confounder:** if the cloak resets every frame in the measured configuration, the fault may
never have had the chance to accumulate, and conversely a `:988` count may be an artefact of
the reset loop rather than of the solve.

This also **disqualifies a 0-hit night as evidence of health** (§4.3 gate 1): *"no hits"*
and *"cloth never ticked"* are indistinguishable in the log.

---

## 7. Execution order, and what each arm is worth

Single-owner lanes, Editor/Development only, one editor lane per wave (AGENTS.md §2.1),
kill → build → relaunch per `_staging\rebuild_and_launch.ps1` (§2.3). **No `Config/**`
edits** — `MaxPhysicsDeltaTime` is *read* from `UPhysicsSettings` but the arms never change
it, they work within it.

| # | Arm | Answers | Cost | Blocks |
|---|---|---|---|---|
| **0** | **Settle `bShouldTick`** (§6) + measure `r0` (§4.3) | Is the cloak ticking at all, and what is the real rate? | 1 PIE read + N nights | **Everything.** A null reading from a never-ticking cloak is not data |
| **1b** | `DebugHitchLength 25, Interval 1` (§1.3) | Is dt/XPBD divergence the cause? | 1 night | Gates 3 |
| **2a** | `DisableCollision 1` + real reset + particle-count read-back (§2) | Is collision the cause? | 1 night | — |
| **3** | Populate `NumSubsteps = 4` via `SetNumSubsteps` (§3.4) | Does 4× substeps fix it? | 1 code edit + re-author + 1 night | **Only if 1b is positive** |

**Arm 0 is not optional and it is first for a reason.** The three `:988` lines on disk come
from two partial sessions on two different levels, the cloak's visibility is unverified, and
the project has never produced a measured rate. Spending a night on 1b before knowing the
instrument works repeats exactly the mistake this lane was opened to correct.

---

## 8. Citation ledger (all read this session from `C:\Users\Ignat\UE5.8\UE_5.8`)

**The instrument**
- `ASSET\Private\ChaosClothAsset\ClothSimulationProxy.cpp` — file is **1 109 lines**.
  `:55-58` the four cvars; `:880` the per-cloth loop; `:986` the gate;
  **`:988` `UE_CLOGF` (not deduped)**; **`:989` `ensure`**; `:990-993` `ResetOnNonFinite`;
  `:605-606` reset/teleport; `:646-647` `NumIterations`/`NumSubsteps` read-back;
  `:578-616` `Tick()` incl. `:596-600` EMA smoothing; `:1053-1084` `InitializeConfigs`;
  `:311` `HardResetSimulation_GameThread`; `:535` `ForcePendingReset_GameThread`.
  **⛔ Confirms the brief's stale-pointer correction: `:2996` does not exist in this file.**
- `Engine\Source\Runtime\Core\Private\Misc\AssertionMacros.cpp:946-958` — `CheckEnsureFailed`,
  early-return on the 2nd+ failure.
- `Engine\Source\Runtime\Core\Public\Logging\LogMacros.h:330-334`, `:337-360` — `UE_CLOGF` →
  `UE_PRIVATE_LOG` → plain `BasicLog`; no dedup state.

**The solvers**
- `CLOTH\Private\ChaosCloth\ChaosClothingSimulationSolver.cpp` — **2 564 lines**.
  `:69-81` `#if !UE_BUILD_SHIPPING` block; `:70-72` the three cvar statics;
  `:74-80` registrations incl. `:78`/`:79` hitch, `:80` `DisableCollision`;
  `:83-92` non-shipping-independent cvars; `:94-110` `ClothingSimulationSolverDefault`
  (`NumSubsteps = 1` at `:101`, `DynamicSubstepDeltaTime = 0.f` at `:103`);
  `:296` PBD init iterations; `:883-893` `EnableCollisionParticles` (the only
  `DisableCollision` consumer, `:886`); `:1517-1534` the three public getters;
  `:2121-2133` the hitch block (`:2128` the countable log); `:2211-2223` substep resolution;
  `:2226-2249` Evolution vs PBD iteration branches; `:2252-2259` the substep loop;
  `:2358-2360` `GetNumUsedIterations`.
- `CLOTH\Public\ChaosCloth\ChaosClothingSimulationSolver.h:86-88`, `:517-520` — the
  `UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME` declarations. **`:519` is `NumSubsteps`.**
- `CLOTH\Private\ChaosCloth\ChaosClothingSimulationConfig.cpp` — **301 lines**.
  `:26-30` the collection ctor (the one the proxy uses); `:34` the **legacy 3-arg overload**;
  `:53-58` the `UChaosClothSharedSimConfig` injection (`SubdivisionCount` → `NumSubsteps`);
  `:270-290` the copy loop, **`:287` `Property->Copy(*InPropertyCollection)`**;
  `:292-300` `GetProperties(LODIndex)`.
- `CLOTH\Private\ChaosCloth\ChaosClothingSimulation.cpp` — **934 lines**.
  `:114` `namespace ClothingSimulationConsole`; `:169` `#if !UE_BUILD_TEST`;
  `:180-183` `p.ChaosCloth.DebugStep`; `:186-190` `p.ChaosCloth.Reset`;
  `:201-206` `MustStep`; `:208-213` `MustReset`; `:216-258` `DebugStep` body;
  `:260-264` `Reset` body; `:268-270` atomics; `:568` **the only `MustStep` call site**;
  `:590` the only `MustReset` call site.
- `Engine\Source\Runtime\Experimental\Chaos\Private\Chaos\SoftsEvolution.cpp` — 641 lines.
  `:12-15` defaults; `:395-404` `SetSolverProperties` (`:399` reads `NumIterations`);
  `:406-426` `AdvanceOneTimeStep`, **`:413-417` the live iteration formula**.
- `Engine\Source\Runtime\Experimental\Chaos\Public\Chaos\CollectionPropertyFacade.h` — the
  `UE_CHAOS_DECLARE_INDEXLESS_PROPERTYCOLLECTION_NAME` expansion (`FName` from the token).

**The asset / property plumbing**
- `ASSETC\Private\ChaosClothAsset\CollectionClothFacade.cpp` — 1 688 lines.
  `:57-95+` `CalculateTypeHash`, **`:71` the ONLY consumer of `GetSolverSubSteps`**;
  `:236-238` `GetSolverSubSteps`; `:241-243` `GetSolverTimeStep`;
  `:1045-1077` `DefineSchema(Solvers)` + `SetSolverSubSteps`; `:1672-1678` schema init.
- `ASSETC\Public\ChaosClothAsset\CollectionClothFacade.h:96-102` (getters),
  `:318-324` (setters incl. `SetSolverSubSteps`).
- `ASSET\Private\ChaosClothAsset\ClothAssetSKMClothingSimulation.cpp` —
  `:125-159` `CreateActor` + `:151` `Initialize(ClothAsset->GetCollections(...))`;
  `:189-198` **`Simulate_AnyThread` → `ClothSimulationProxy->Tick()`**;
  `:205-212` `HardResetSimulation`; `:240-246` `ClearExternalCollisions`;
  `:248-257` `SetNumIterations`; `:259-268` `SetMaxNumIterations`;
  **`:270-279` `SetNumSubsteps` → `SetValue(NumSubstepsName, N)`**;
  `:408-413` `GetPropertyCollections`; `:415-423` `GetSolverPropertyCollections`;
  `:425-440` `ClearPropertyCollectionsDirtyFlags`; `:475-488` `GetSolverProperties`
  (returns the **first valid asset's** properties — the comment at `:483` admits this is
  provisional); `:490-498` `GetSolverPropertyFacades`.
- `ASSET\Private\ChaosClothAsset\ClothAssetSKMClothingSimulationInteractor.cpp` — 141 lines.
  `:18-53` `Sync` + `:45-49` command drain; `:95-129` `SetNumIterations` / `SetMaxNumIterations`
  / **`SetNumSubsteps`**; `:85-93` gravity-override **not implemented** (warns).
- `ASSET\Public\ChaosClothAsset\ClothAssetSKMClothingSimulation.h:69-73` — `friend` +
  private setters; `:137` `GetSolverPropertyCollections`; `:148` `GetSolverPropertyFacades`.
- `ASSET\Public\ChaosClothAsset\ClothAsset.h:153-160` `GetDataflowTerminal` (deprecated);
  `:177-180` `GetCollections` → `GetClothCollections`; `:185-189` `CacheDerivedData`.
- `ASSET\Private\ChaosClothAsset\ClothAsset.cpp:69-155` collection serialization;
  `:169` `DataflowInstance.SetDataflowTerminal(TEXT("ClothAssetTerminal"))`;
  `:350-399` `BeginPostLoadAssetImpl` (`:358-365` empty-collection warning,
  `:370-383` invalid-schema replacement).
- `ASSET\Private\ChaosClothAsset\ClothSimulationContext.cpp` — 187 lines.
  `:16` `Fill`; **`:20` `DeltaTime = Min(InDeltaTime, MaxDeltaTime)`**;
  `:23` `LodIndex`; `:34-36` `p.Cloth.MaxDeltaTimeTeleportMultiplier` default 1.5;
  **`:40` `bTeleport` when `InDeltaTime > MaxDeltaTime * 1.5`**; `:42` `bReset`;
  `:50-52` `VelocityScale`.
- `ASSET\Private\ClothSimulationProxy.cpp:131` — `MaxDeltaTime(UPhysicsSettings::Get()->MaxPhysicsDeltaTime)`.

**The Dataflow node**
- `NODES\Private\ChaosClothAsset\SimulationSolverConfigNode.cpp` — 43 lines. **`:14-28`
  `AddProperties`**; `:16`/`:17` `NumIterations`/`MaxNumIterations`; `:18-19`
  `DynamicSubstepDeltaTime`; `:23-27` `SetSolverProperty("NumSubsteps", …)`;
  `:30-43` `Serialize` + `NumSubsteps_DEPRECATED` migration.
- `NODES\Public\ChaosClothAsset\SimulationSolverConfigNode.h` — the node's authored defaults:
  `NumIterations = 1`; `MaxNumIterations = 6`; `NumSubstepsImported` initialised to
  `FDefaultSolver::SubSteps`; `bEnableDynamicSubstepping = false`; `DynamicSubstepDeltaTime = 16.67f`;
  `bEnableNumSelfCollisionSubsteps = false`; `NumSelfCollisionSubsteps = 1`.
- `NODES\Private\ChaosClothAsset\SimulationBaseConfigNode.cpp:180-199` `Evaluate`;
  `:200-232` `AddPropertyHelper` (`:219` always sets `Enabled`); `:234-241` `FPropertyHelper` ctor;
  **`:408-419` `SetSolverProperty`**; `:421-441` `SetFabricProperty`;
  `:530-545` `SetSolverPropertyWeighted`.
- `NODES\Public\ChaosClothAsset\SimulationBaseConfigNode.h:41-136` `FPropertyHelper`
  (`:94-98` the `SetSolverProperty` doc — *"Set an imported solver value onto the property"*);
  `:179-189` `SetProperty` → `AddPropertyHelper` + `Properties.SetValue`.
- `NODES\Public\ChaosClothAsset\ImportedValue.h:28-46` `FChaosClothAssetImportedIntValue`
  — **`:44` `bUseImportedValue = false`**.

**The component gate**
- `Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp` — **4 070 lines**.
  `:59` `p.ClothPhysics` default 1; `:62` `p.ClothPhysics.UseTaskThread`;
  `:65` `p.ClothPhysics.TickWithMontages` default **0**; `:3153`/`:3697`/`:3762` other gates;
  **`:3820-3847` `TickClothing`**, `:3833-3837` `bShouldTick`, `:3839-3842` simulate,
  **`:3843-3846` the `else` → `ForceClothNextUpdateTeleportAndReset()`**;
  **`:4019-4022` `ForceClothNextUpdateTeleportAndReset`**.
- `Engine\Source\Runtime\Engine\Private\SkeletalMeshComponent.cpp:446` and
  `Engine\Source\Runtime\Engine\Private\Components\SkinnedMeshComponent.cpp:474` —
  `VisibilityBasedAnimTickOption = AlwaysTickPoseAndRefreshBones` (**the safe CDO default**).
- `Engine\Source\Runtime\Engine\Private\PhysicsEngine\PhysicsSettings.cpp:22` —
  `MaxPhysicsDeltaTime(1.f / 30.f)`.
- `Config\DefaultEngine.ini` — grep `MaxPhysicsDeltaTime|MaxSubsteps|Substepping` → **0 hits**,
  so the 1/30 s engine default is the project's live clamp.

**Project-side**
- `Source\GrandpaNight\GNClothCollectionAuthor.cpp:142-145` — the authored solver block
  (`Gravity` `-980.665`, `AirDamping` 0.035, `TimeStep` 1/60, **`SolverSubSteps = 4`**);
  `:1467-1470` mesh/physics-asset/refbone; **`:1473-1484` the `SetSolver*` calls and the
  `sub_steps` receipt entry**; `:1491-1510` `Fabric.Initialize` incl. **`:1502`
  `FFabric::Layer = INDEX_NONE`** (self-collision off).
- `Content\GN_Character\CA_GN_Cloak.uasset` (1 241 042 B) — ASCII scan: `NumSubsteps` 0,
  `NumIterations` 0, `MaxNumIterations` 0, `DynamicSubstepDeltaTime` 0,
  `SimulationSolverConfig` 0, `Dataflow` 4, `SolverSubSteps` 1, `SubSteps` 1.
- `_staging\w11_cloth_diag.txt` — cloth bound to `GN_Grandpa_v43` (1 section);
  `GN_Grandpa` has 0; both cvars at their defaults `true`; and the cvars the diag tried to
  read — `p.ChaosCloth.Solver.Iterations`, `.SubstepCount`, `.PositionIterations`,
  `.VelocityIterations`, `.Dt`, `.CollisionMargin`, `.FrictionCoefficient` — all return
  **empty**. ⛔ **Seven of the cvar names a reader would guess do not exist.** The real ones
  are the `…Solver.DebugHitch*` / `DisableCollision` pair, and `p.ChaosClothAsset.*` for the
  proxy. Recording this because a lane that trusted that list would conclude the solver is
  unconfigurable at runtime — which is *true in substance and wrong in mechanism*.
- `_staging\W9_RECEIPT.md:196-206` — the 0.00 % cloth-pixel table (§6.1).
- `_staging\w11_RECEIPT.md:57-59` — the already-refuted causes (nonmanifold 0 / min edge
  8.24 mm; `bone transforms are invalid` = 0; self-collision off ⇒ 2 bodies is a collision
  *shortfall*, not a NaN source).
- `_staging\w7_coth_run.ps1`, `_staging\soakpie_arm1_*.log` — the reusable full-night PIE
  harness and its four-night receipt.

---

## 9. Retractions and corrections carried by this lane

1. ⛔ **`ClothSimulationProxy.cpp:2996` does not exist.** The file is **1 109 lines**
   (`ASSET\Private\ChaosClothAsset\ClothSimulationProxy.cpp`). The brief's stale-pointer
   count now makes **three** in this thread (`GNThreat` pointers, `GNClothCollectionAuthor.cpp:145`,
   and this one). **A wrong `file:line` is worse than a wrong number, because it reads as
   evidence.**
2. ⛔ **`p.ChaosCloth.DebugStep` and `p.ChaosCloth.Reset` are inert on this project.** Both
   commands exist, both log, and neither reaches `CA_GN_Cloak` — `MustStep`/`MustReset` have
   exactly one call site each, both inside the **legacy** `FClothingSimulation::Simulate_AnyThread`
   (`ChaosClothingSimulation.cpp:568`, `:590`), while this project runs
   `FSKMClothingSimulation::Simulate_AnyThread` → `ClothSimulationProxy->Tick()`. **Zero**
   references to either anywhere under `Engine\Plugins\ChaosClothAsset`. The
   `DisableCollision` help text points users at a dead command.
3. ⛔ **`Interval = 1` is not "every frame."** `ChaosClothingSimulationSolver.cpp:2126-2130`
   re-arms `HitchCounter` to `Interval` and tests `--HitchCounter < 0`, so `Interval = 1`
   hitches every **second** frame. Max achievable duty is 50 %.
4. ⛔ **The dt amplifier has a hard ceiling and a cliff.** Solver dt is clamped to
   `MaxPhysicsDeltaTime` = 1/30 s (`ClothSimulationProxy.cpp:131` + `PhysicsSettings.cpp:22`),
   and a raw frame dt above `1.5 ×` that flips to **teleport** (`ClothSimulationContext.cpp:40`).
   `DebugHitchLength ≥ 34` therefore tests teleport-reset, not XPBD.
5. ⛔ **`SolverSubSteps` and `NumSubsteps` are different fields.** The project's `4` went into
   the collection `Solvers` group whose only consumer is a **type hash**
   (`CollectionClothFacade.cpp:71`). The solver reads a **property-collection key** named
   `NumSubsteps` (`ChaosClothingSimulationSolver.h:519`, consumed `:2211`), which is **absent
   from the asset** (0 byte hits). Setting `NumSubsteps` requires the Dataflow
   `SimulationSolverConfig` node (also absent) or
   `FSKMClothingSimulation::SetNumSubsteps`, which writes the *property*.
6. ⛔ **`r0` is UNMEASURABLE from current evidence.** 3 `:988` lines, all from two partial
   PIE sessions with `nights_survived = 0`. Any "N nights for 95 %" number is a function of
   `r0`, not a schedule.
7. ✅ **The dedup claim is confirmed, with a witness.** `w7_camcut_L_HomeDawn_081227.log`
   has `:988` at `:4809` **and** `:4882` (12 s apart, same component) but `:989` only once,
   at `:4817` — `AssertionMacros.cpp:950-953` returning early. **The instrument's own
   behaviour is visible in the project's logs.**
8. ⚠ **`r0` may be very low, which makes the acceptance criterion harder than it looks.** If
   `r0 ≈ 0.1`, a 3-night run passes with **74 %** probability while the defect is unchanged.
   See §4.2.

---

*End of design. No code, no assets, no config, no engine source and no existing Research
file was modified by this lane. The only artefact is this file.*