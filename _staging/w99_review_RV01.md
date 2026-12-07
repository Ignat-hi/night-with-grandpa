# RV01 — Fresh-eyes review: `GNClothCollectionAuthor.cpp` / `.h`

Lane: RV01. READ-ONLY. No source file was edited. No build, no editor, no commit.
Files reviewed in full: `Source/GrandpaNight/GNClothCollectionAuthor.cpp` (7,483 lines),
`Source/GrandpaNight/GNClothCollectionAuthor.h` (676 lines).
UE API authority: `E:\fortnite\UE_5.9\Engine` (the file's own citations point at a
`C:\Users\Ignat\UE5.8` tree that is not on this machine — see RV01-13).
Date: 2026-12-06.

Severity scale: BLOCKER / HIGH / MEDIUM / LOW / NIT.
Every `file:line` below was re-read in this session (project file or engine source).

---

## RV01-01 — HIGH — The solver configuration writes an attribute group the runtime never reads

**Where.** `GNClothCollectionAuthor.cpp:495-572` (`ApplySolverConfiguration`), reached from
`:3070` (`ConfigureClothSolver`) and `:4057` (`AuthorClothAsset` stage [9]) through
`:760-833` (`ApplySolverToAsset`). The four writes are at `:514-517`; the "proof" read-back is
`:521-545`; the success return is `:571`.

**What is wrong.** `SetSolverGravity/AirDamping/TimeStep/SubSteps` write the **Solvers**
attribute group of the cloth collection. The runtime solver does not read that group — it reads
the **Property** group, which this function never writes. The file itself states the mechanism
at `:19-25` ("the typed `FCollectionClothFacade` setters … write the `Solver` attribute group,
and NOTHING in the simulation reads that group — the dataflow nodes convert it into a
`Property` group entry and `FChaosClothSimulationProperties::Initialize` copies only the
Property group"), yet the solver path at `:495-572` and its doc block at `:468-494` do exactly
what that comment warns against. Stage [9]'s comment at `:4052-4056` goes further and claims
"the values must be in the model" — the built `FChaosClothSimulationModel` carries no solver
settings at all.

**Engine evidence (all read this session).**
- `Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothComponent.cpp:27-45`
  — `FChaosClothSimulationProperties::Initialize` copies **only the Property group**
  (`FCollectionPropertyMutableFacade::Copy`); its own comment says so.
- `.../ClothAssetSKMClothingSimulation.cpp:151` — the properties are initialized from
  `ClothAsset->GetCollections(ModelIndex)`; `:408-413` returns those Property collections;
  `:475-489` returns the same object as the *solver* properties.
- `.../ClothSimulationProxy.cpp:176` and `:246` — the solver/cloth configs are constructed from
  `GetSolverPropertyCollections()` / `GetPropertyCollections(...)`.
- `Plugins/ChaosCloth/Source/ChaosCloth/Private/ChaosCloth/ChaosClothingSimulationSolver.cpp:1533-1536`
  — `GetNumSubsteps()` reads `NumSubsteps` from `Config->GetProperties(SolverLOD)`.
  `ChaosClothingSimulationSolver.h:517-522` declares the runtime keys `NumIterations`,
  `MaxNumIterations`, `NumSubsteps`, `DynamicSubstepDeltaTime`; `ChaosClothingSimulationCloth.h:180-182`
  declares `UseGravityOverride` / `GravityOverride` / `GravityScale`. There is **no**
  `TimeStep` key in the runtime solver at all.
- `.../ClothAsset.cpp:504-507` — `Build` re-appends the **Property** group only.
  `CollectionClothFacade.cpp:743-753` — `Initialize` copies the Solvers group, so the values
  survive Build and read back, but nothing consumes them. A grep of the whole plugin for
  `GetSolverGravity/GetSolverSubSteps/GetSolverTimeStep/GetSolverAirDamping` finds no consumer
  outside the facade/collection itself; the only other reader is the dataflow helper
  `SimulationBaseConfigNode.cpp:411-418`, which uses `GetSolverSubSteps()` to seed a Property
  key only when `bUseImportedValue` is set (the GN asset has no dataflow graph).
- Shipped-asset byte scan (this session): `Content/GN_Character/CA_GN_Cloak.uasset` contains
  `SolverGravity`, `SolverSubSteps`, `SolverTimeStep` once each and **`NumSubsteps` 0 times,
  `NumIterations` 0 times, `MaxNumIterations` 0 times**. The runtime therefore runs on
  `ClothingSimulationSolverDefault::NumSubsteps = 1` (`ChaosClothingSimulationSolver.cpp:102`).

**Concrete failure scenario.** Call `ConfigureClothSolver('/Game/GN_Character/CA_GN_Cloak')`.
The function returns `bPassed = true`, the receipt reads `dt=0.01667 substeps=4`
(`ApplySolverConfiguration:546-549`), the save succeeds — and the component still integrates
with one substep, because no `NumSubsteps` Property key exists. The header's own w214 note
(`GNClothCollectionAuthor.h:645-646`) records the symptom ("proven written, saved and re-read
as dt=0.01667 substeps=4 … while the blades are unchanged") without the cause. A future reader
will treat `ConfigureClothSolver` as the fix and re-measure the same defect.

**Fix direction.** Author the runtime-facing keys through `FCollectionPropertyMutableFacade`
(the same way `ApplySimulationConstraints` authors `MaxDistance`/`TetherStiffness`):
`NumSubsteps` (and `NumIterations`/`MaxNumIterations` where wanted), per-cloth
`GravityScale`/`UseGravityOverride`/`GravityOverride`; note there is no runtime `TimeStep`
key — the solver uses the frame `DeltaTime` and optionally `DynamicSubstepDeltaTime`. The
verification must gate on the Property group, or it will keep certifying a dead write.

**Confidence.** CERTAIN for the mechanism (engine source + full-plugin grep + asset byte scan);
the exact per-vertex runtime effect is the engine's own (1 substep), not a guess.

---

## RV01-02 — MEDIUM — `ConfigureClothSolver` indexes collection `[0]` with no empty check

**Where.** `GNClothCollectionAuthor.cpp:3055`:
`const FCollectionClothConstFacade C(ConstColls(Asset)[0]);`

**What is wrong.** The function loads the asset at `:3043-3051` and immediately reads element 0
of its collection array for the "before" receipt. `ApplySolverToAsset` (`:766-772`) and every
other entry point guard `Colls.IsEmpty()`; this one does not, and its guard runs *after* the
unchecked read.

**Concrete failure scenario.** Run `ConfigureClothSolver` on a newly created / empty
`UChaosClothAsset` (zero `ClothCollections`, a normal intermediate state in the editor). The
`TArray::operator[]` range check fires (assert in Development) or, in a Shipping/Test build,
reads out of bounds before the function can report the (already provided) "asset holds no
collections" failure. Crash/UB instead of a clean refusal.

**Spec evidence.** The function's own contract is fail-loud on unusable input
(`GNClothCollectionAuthor.h:356-370`); `ApplySolverToAsset:766-772` is the correct pattern in
the same file.

**Confidence.** CERTAIN (code path is unconditional).

---

## RV01-03 — MEDIUM — `ImportClothSimSheet` divides by an unvalidated JSON field; a corrupt sidecar crashes

**Where.** `GNClothCollectionAuthor.cpp:5430-5432`:
```
const int32 S = static_cast<int32>(
    (static_cast<double>(k) + 0.5) * static_cast<double>(JsonSeg) /
    static_cast<double>(NotchSegments)) % static_cast<int32>(JsonSeg);
```
`JsonSeg` is read at `:4832` by `SheetJsonInt` (`:4600-4609`), which accepts any `double`
(fractional, zero, negative, > 2^63) and casts it to `int64` without a range or positivity
check. `NotchSegments` is read the same way at `:4848`.

**What is wrong.** The `%` is an integer modulo whose divisor is the sidecar's
`counts.seg`. Nothing validates `seg > 0` before this line. If `counts.seg` is 0 (hand-edited
or truncated `pin.json`) and `tatter.notch_segments > 0`, the loop body executes and the
modulo is a division by zero — `STATUS_INTEGER_DIVIDE_BY_ZERO` on x64, i.e. an editor crash,
not a reported refusal. A negative `seg`, or `seg > INT32_MAX` whose `static_cast<int32>`
wraps to 0, does the same. The same accessor feeds `TBitArray(false, static_cast<int32>(JsonAuthored))`
at `:5334`, so an oversized `verts_authored` becomes a negative bit count.

**Concrete failure scenario.** `ImportClothSimSheet('…/pin.json', '…/sheet.fbx')` with a
`pin.json` whose `counts.seg` is missing-but-present-as-0 or hand-edited (all other fields
intact). The importer crashes instead of returning the "counts.seg" reason it already has
machinery for (`SheetReason`, `:4868-4880`).

**Spec evidence.** The decoder's own contract is "refuse with a reason" (`:5587-5592`), and
every neighbouring field is range-checked; `TBitArray`'s ctor order is correct
(`Core/Public/Containers/BitArray.h:403`, verified), so the only missing piece is the
validation.

**Confidence.** CERTAIN for the missing guard and the hardware exception; requires a corrupt
sidecar, hence MEDIUM rather than HIGH.

---

## RV01-04 — MEDIUM — Constraint verification classifies and measures with the raw weight ratio, not the range the engine resolves

**Where.** `GNClothCollectionAuthor.cpp:316` (`bKinematic = MaxD[i] < KinematicDistanceThreshold`),
`:340` (`MaxDistanceAtHemCm = Max(MaxDistanceAtHemCm, MaxD[i] * 100.0f)`), used by the gate at
`:418-426`.

**What is wrong.** `MaxD` is the MaxDistance **weight map** — a 0..1 ratio. The engine resolves
each vertex's budget as `Low + weight * (High - Low)` and pins as kinematic only values below
0.1 **cm** (`Plugins/ChaosClothAsset/Source/ChaosClothAsset/Private/ChaosClothAsset/ClothGeometryTools.cpp:1832`,
and `ClothEngineTools.cpp:198-211` for the offset/scale). The verification instead compares the
**raw ratio** against 0.1 and multiplies the raw ratio by a hard-coded 100 for the hem check.
With the project's own range (0..100) those two rules differ by 100×: a vertex with weight 0.05
is 5 cm from its animated position (therefore **dynamic** in the model) but is counted as
**kinematic** here.

**Consequences.**
1. The receipt's `kinematic` / `dynamic` / `untethered_dynamic` counts describe the tether
   generator's mask, not the model's kinematic set. The comment at `:2381-2383` calls this "the
   engine's own kinematic/dynamic split"; it is not (`ClothGeometryTools.cpp:1832` is).
2. `NumUntetheredDynamic` (`:324-328`) can therefore never see a vertex that the generator
   treated as an anchor but the model treats as dynamic and leaves un-tethered — the very
   defect the clause at `:404-410` exists to reject.
3. The hem check at `:418-426` compares `weight * 100` against `HemMaxDistanceCm`. After a
   legitimate retune to a different `High` (see RV01-05), the number is fabricated and the
   check can pass on a budget it did not measure.

**Concrete failure scenario.** `ApplyClothMaxDistance(asset, 0, 60)`: a hem vertex with weight
0.6 resolves to 36 cm in the engine, but `VerifySimulationConstraints` reports 60 cm and passes
against `HemMaxDistanceCm = 60`.

**Confidence.** CERTAIN (engine rule vs code comparison), MEDIUM severity — it is a gate that
certifies the wrong predicate in a tool whose whole value is its gates.

---

## RV01-05 — MEDIUM — `ApplySimulationConstraints` ignores its own range parameters and resets a retuned MaxDistance budget

**Where.** `GNClothCollectionAuthor.cpp:584-585` (`MaxDistanceLowCm = 0, MaxDistanceHighCm = 100`),
`:616-617` (`EnsureWeighted(TEXT("MaxDistance"), MaxDistanceLowCm, MaxDistanceHighCm, …)`),
call sites `:2957` and `:3660` (both pass four arguments, so the defaults always win).

**What is wrong.** The parameters exist so "the repair path can pass a tighter budget"
(`:582-583`), but no caller ever passes them, and `EnsureWeighted`'s existing-key branch calls
`Props.SetWeightedValue(Existing, Low, High)` (`:601-607`) — it **overwrites** the range. So
running `RepairClothSimConstraints` after `ApplyClothMaxDistance` silently restores 0..100 and
undoes the retune, and no gate notices because the verifier hard-codes ×100 (RV01-04). The two
repair entry points are not composable.

**Concrete failure scenario.** The workflow the receipts describe — retune with
`ApplyClothMaxDistance(0, 60)`, later re-run `RepairClothSimConstraints` to fix tethers — ends
with the asset back at a 100 cm budget while the receipt reports a successful repair.

**Spec evidence.** `GNClothCollectionAuthor.h:387-397` describes the retune as the fix for a
metre of hang; nothing documents that a later repair resets it. Either the parameters should be
plumbed through (and the verifier should read the property range), or the reset should be
refused when the existing range differs.

**Confidence.** CERTAIN (code semantics); LIKELY that the reset is unintended.

---

## RV01-06 — MEDIUM — The decisive skin-weight gate compares an influence count to a vertex count

**Where.** `GNClothCollectionAuthor.cpp:1304-1307` increments `SimSkinnedToNonZeroBone` once per
**influence**; `:4284-4289` gates `SimSkinnedToNonZeroBone < SimVerts` and reports it as
"only %d of %d reloaded simulation vertices carry a non-zero skin weight". `:1252-1253` walks
`SimStride = Min3(NumSim, SimIndices.Num(), SimWeights.Num())`, so a truncated array leaves the
tail unexamined — those vertices move no counter at all.

**What is wrong.** A vertex with 2-8 non-zero influences contributes 2-8 to the left-hand side.
The gate can therefore pass with a large fraction of vertices unskinned, and when it fails the
message prints numbers like "12000 of 5153". Combined with the `Min3` stride, a `SimBoneWeights`
array shorter than `NumSim` is invisible to both `IsClean()` and [7.7]: the tail is never
walked, and the earlier vertices' influence counts can still exceed `SimVerts`.

**Concrete failure scenario.** A reloaded asset whose `SimBoneWeights` lost its last third (a
serialization defect of exactly the class [7.7] exists to catch): the audit walks two thirds,
each vertex contributes ~4 influences, the count comfortably exceeds `SimVerts`, the render
half is intact, and `IsClean()` plus the [7.7] gate both report green.

**Spec evidence.** The function's own comment at `:1248-1251` says a mismatch "leaves
SimSkinnedToNonZeroBone at 0, which IsClean() already rejects" — true only when the mismatch is
total, not when it is partial.

**Confidence.** CERTAIN (semantics); the truncation scenario is the reachable one, the
"bone-0-only at weight != 1" case is narrower.

---

## RV01-07 — MEDIUM — A missing garment slot falls back to whole-body sampling, and only the reskin path has a limb gate

**Where.** `GNClothCollectionAuthor.cpp:1581-1595` (no material slot name contains "Cloth" →
append a note, then continue with the unfiltered body), `:3793-3795` (the note is surfaced as a
`Pass` in `AuthorClothAsset`), `:3218-3254` (the limb-prefix gate exists only in
`ReskinClothAssetToGarment`).

**What is wrong.** The doc block at `:1421-1427` says "a miss is REPORTED by the caller instead
of falling back to the whole body in silence, because that fallback IS the defect", and
`:1550-1577` calls the garment filter the root-cause fix for the foot/shin weights. In fact a
miss does fall back: the transfer samples the entire body again (the w226 defect), the note is a
`Pass`, and `AuthorClothAsset`'s final gates (`IsClean`, `[7.7]`) contain no limb-prefix check —
only `ReskinClothAssetToGarment` refuses on limb-bound vertices. A material rename (e.g.
`GN_Cloth` → `M_Cloak`, or a slot reorder that puts another "Cloth"-named material first)
reinstates the defect on the primary authoring path and the run still saves.

**Concrete failure scenario.** Rename the garment material, run `AuthorClothAsset`: the receipt
contains the `[w226 GARMENT NOT FOUND]` note inside a passing stage, foot/shin weights are
written, all gates pass, the asset is saved.

**Confidence.** LIKELY (the code deliberately reports; whether the fallback is intended is
ambiguous, but the saved result is the defect the fix exists to remove).

---

## RV01-08 — LOW — `VerifySimulationConstraints` returns a global verdict, not this collection's

**Where.** `GNClothCollectionAuthor.cpp:427` (`return R.Failures.IsEmpty();`), used at `:2986`
in the per-LOD read-back loop.

**What is wrong.** `R` is shared across stages and LODs. Once any earlier stage failed, every
later successful verification returns `false`; `NumVerified` under-counts and `:2996-3001`
attributes the failure to the wrong LODs. The final outcome is still a refusal (correct), but
the per-LOD receipt is wrong, and a caller that reads the return as "this collection verified"
(a natural reading of the name) gets a false negative.

**Confidence.** CERTAIN.

---

## RV01-09 — LOW — The ramp-ring "prediction" is computed and printed but never compared

**Where.** `GNClothCollectionAuthor.cpp:5269-5296` computes `RampRings` from
`counts.rings` / `bounds_m.z` / the pin band; `:5598-5604` prints it next to the measured
`ramp`. No gate compares them, unlike checks (a)-(d) and the notch/edge checks around it.

**What is wrong.** The block only fails when the prediction cannot be made (missing bounds or
`rings < 2`, `:5290-5295`). If the sidecar's ring count or Z bounds drift from the FBX, the
prediction and the measurement diverge and the import still passes — the exact "two files stop
describing the same surface" case the section claims to catch (`:5421-5427`).

**Confidence.** CERTAIN (no comparison exists in the file); LOW severity (the numbers are
printed side by side for a human).

---

## RV01-10 — LOW — Header and implementation disagree on the measurement's space and output name

**Where.** `GNClothCollectionAuthor.h:660-669` says `GetClothSimulatedPosition_GameThread`
returns the positions "in WORLD space" and promises a `local_span`; the implementation
(`GNClothCollectionAuthor.cpp:7420-7421`, `:7452-7465`) measured the buffer as **component**
space, takes no inverse transform on purpose, and emits `buf_span` / `world_center`
(`:7469-7480`).

**What is wrong.** A caller who trusts the header will transform the buffer again. The cpp
documents that this exact mistake produced a phantom 18 m offset (w215) and was corrected in
w217. The engine's own declaration also says "world space"
(`Engine/Source/Runtime/Engine/Classes/Components/SkeletalMeshComponent.h:2581-2582`), but the
ChaosClothAsset proxy writes reference/component space
(`Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/Private/ChaosClothAsset/ClothSimulationProxy.cpp:940-1000`);
the header should state the backend-dependent truth and the actual field names.

**Confidence.** CERTAIN (text vs code), LOW severity (documentation).

---

## RV01-11 — NIT — `CensusClothAsset` copies every vertex's weight array

**Where.** `GNClothCollectionAuthor.cpp:2356`:
`const TArray<float>& Wt = VertexIndex < SimBoneW.Num() ? SimBoneW[VertexIndex] : TArray<float>();`

**What is wrong.** The conditional's operands are an lvalue `const TArray<float>&` and a
prvalue `TArray<float>`, so the composite result is a prvalue: a temporary copy of the weight
array per vertex (heap allocation for every non-empty entry). Use a pointer or an empty static
array to keep the reference form.

**Confidence.** CERTAIN; NIT (offline authoring tool, small arrays).

---

## RV01-12 — NIT — Solver gravity read-back checks only Z

**Where.** `GNClothCollectionAuthor.cpp:527` (`FMath::IsNearlyEqual(GotGravity.Z, SolverGravity.Z, 0.01f)`).

**What is wrong.** X and Y are never compared, so a write that corrupted the horizontal
components would still pass `verified=1`. Latent (the authored vector is (0,0,-980.665)), but
the function's stated purpose is "a measurement that cannot tell a write from a silence".

**Confidence.** CERTAIN; NIT.

---

## RV01-13 — LOW — Engine citations point at a tree that is not on this machine, and several line numbers have already drifted

**Where.** `GNClothCollectionAuthor.cpp:10-12` says every engine citation was read from
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAsset\Source`; the project builds against
`E:\fortnite\UE_5.9` (`NightWithGrandpa.uproject` association 5.9; `Engine/Build/Build.version`
= 5.9.0, CL 60738873). Examples measured this session: `ClothTetherData.h:24-29` is cited at
cpp:28 and cpp:453, but the constant is at `ClothTetherData.h:32` (the file itself cites `:32`
correctly at cpp:842); `ClothAsset.cpp:428-500` is cited for `Build`, whose overload begins at
`:429`; `CollectionClothFacade.cpp:221-240` is cited for the const getters, which are at
`:226-243`.

**What is wrong.** The citations are the file's evidence standard; pointing them at an absent
tree means no future reader can re-verify them, and the drift is already visible in 5.9. This is
a documentation defect, not a behaviour defect.

**Confidence.** CERTAIN for the path and the line drift; LOW severity.

---

## What was examined and found clean (so the above is not a "did not look" list)

- `UChaosClothAsset::Build(InColls,…)` aliasing/Reset trap: the code's owned-array pattern
  (`:2898`, `:2996-3002`, `:3806-3811` comment) matches `ClothAsset.cpp:438-440`; verified.
- `Build(nullptr)` overload exists and rebuilds `ClothSimulationModel` from the asset's
  collections (`ClothAsset.cpp:587-650`); the code's use of it is valid.
- `FClothTetherData::GenerateTethers` 4-arg signature and `(Kinematic, Dynamic, RefLength)`
  tuple order (`Source/Runtime/ClothingSystemRuntimeCommon/Public/ClothTetherData.h:41-47`,
  `Private/ClothTetherData.cpp:57-86`); `KinematicDistanceThreshold = 0.1f` at header `:32`.
  The GN call at `:673-676` matches, and the engine's own dataflow path passes the raw weight
  map the same way (`ClothEngineTools.cpp:102`) — so that mask choice mirrors the engine.
- `TBitArray` ctor is `(bool bValue, int32 InNumBits)` as the comment claims
  (`Core/Public/Containers/BitArray.h:403`).
- `USkeletalMesh::GetMeshClothingAssets()` const overload returns
  `const TArray<UClothingAssetBase*>&` (`SkeletalMesh.h:2369`); the reads at `:7406` and the
  copy at `:5862` are consistent with the 5.9 declarations.
- `UChaosClothAssetBase::GetRefSkeleton()` exists (`ClothAssetBase.h:147-148`).
- `GetClothSimulatedPosition_GameThread` returns `ActorData->Positions[i]` verbatim
  (`SkeletalMeshComponentPhysics.cpp:3794-3818`), which the proxy fills in reference space
  (`ClothSimulationProxy.cpp:940-1000`) — the cpp's measured component-space claim is right;
  only the header text (RV01-10) is wrong.
- `IsRootBoneBinding` matches the literal `BindMeshToRootBone` body (`{0}` / `{1.0}`), and the
  degenerate-root clauses are correct.
- `PIE`/editor/UBT were not run (lane contract): no runtime behaviour was exercised.

## Not covered

- `Tests/GNClothAssetTests.cpp` was not reviewed comprehensively (owned by another lane); it
  was only consulted to understand the contract.
- The asset's actual `MaxDistance` Low/High values and per-vertex weight distribution were not
  decoded from the binary; the asset scan covers key **names** only. RV01-04's example uses the
  documented 0..100 range.
- Multi-LOD behaviour is inferred from code; the file's own receipts state
  `num_collections=1` for `CA_GN_Cloak`.
- Engine paths under `C:\Users\Ignat\UE5.8` do not exist on this machine, so old citations
  could only be checked against `E:\fortnite\UE_5.9`.
- No Blueprint/Python exposure, serialization-version, or DDC behaviour was tested.
