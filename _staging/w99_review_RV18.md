# w99 RV18 — fresh-eyes review: `Tests/GNClothAssetTests.cpp`

Lane RV18. **Read-only**: no source file was edited, no build was run, the editor was not launched,
nothing was committed. Every `file:line` below was re-read in this session on this working tree.

**Lane file, read completely (4075 lines):**

- `Source/GrandpaNight/Tests/GNClothAssetTests.cpp` — 11 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`s:
  `AssetIsAClothAssetNotAMaterial` (:331), `AssetHasSimulationData` (:411), `PinMaskRoundTrips`
  (:509), `SuspensionFlagRoundTrips` (:675), `CensusFailsLoudlyOnAMaterial` (:799),
  `SimSheetProvenance` (:873), `SimMeshIsSkinnedToRealBones` (:1248),
  `RenderMeshIsPopulatedAndSkinned` (:1747), `SimStaysFiniteAndBounded` (:2397),
  `RenderMaterialIsTheProjectsCloth` (:3707), `SimConstraintsAreAuthored` (:3817).

**Cross-checked as needed:** `Source/GrandpaNight/GNClothCollectionAuthor.cpp`
(`ApplySimulationConstraints` :574-716, `ApplyMaxDistanceToAsset` :857-940, `ApplyClothMaxDistance`
:3295-3385, stage [5] :3580-3630, stage [6] :3660), `Source/GrandpaNight/GNThreat.cpp:1146`.

**Data read:** `_staging/geo/GN_CloakCloth_sim.pin.json` (v4 garment, `verts_used=5198`,
`tris=9258`, `fully_pinned=1419`, `z_weight0_below=1.2951`, `z_weight1_above=1.3`,
`hem_max_distance_cm=60.0`, `bounds_cm_predicted`, `frame_signs=[1,-1,1]`, `az_open_deg=90.25`);
`_staging/build/CLOTH_SETUP.md:651`; `_staging/w164_author.py:48`.

**Engine authority read under `E:\fortnite\UE_5.9`:** `ReferenceSkeleton.h:315-343`;
`ChaosCloth/Private/ChaosCloth/ChaosClothingSimulationCloth.cpp:280-300, 386-400`;
`Chaos/PBDFlatWeightMap.h:40-69`; `ClothingSystemRuntimeCommon/Private/ClothTetherData.cpp:50-170`;
`ChaosClothAsset/Private/ChaosClothAsset/ClothGeometryTools.cpp:1812-1845`;
`ChaosClothAssetEngine/Private/ChaosClothAsset/ClothEngineTools.cpp:74-110`;
`ChaosClothAssetEngine/Private/ChaosClothAsset/ClothAsset.cpp:189-232, 540-562, 778-791`;
`ChaosClothAssetEngine/Public/ChaosClothAsset/ClothAsset.h:240-252`;
`ChaosClothAssetEngine/Public/ChaosClothAsset/ClothAssetBase.h:147-148, 458-502`;
`ChaosClothAssetEngine/Private/ChaosClothAsset/ClothComponent.cpp:105-121`;
`ChaosClothAssetEngine/Public/ChaosClothAsset/ClothComponent.h:145-163`;
`ChaosClothAsset/Public/ChaosClothAsset/CollectionClothFacade.h:113-120, 238`;
`Engine/Classes/Engine/World.h:3965-3980`; `Engine/Private/World.cpp:6238`.

**Receipts read, not inherited:** `_staging/testrun_w99_nullrhi.log` (2026-12-06, today's run —
262 completed; the three failures are `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
plus two settings/CVar tests outside this lane, and **all 11 cloth tests are green**),
`_staging/testrun_w299_nullrhi.log` (2026-11-22, 262 found / 1 intentional fail; byte-identical
cloth lines), `_staging/testrun_beta1_nullrhi.log` (2026-10-26, the demoted-span receipt), and the
2026-11-05/07/08 runs.

**Method.** Static reading of the whole lane file, then each engine claim re-derived from the
installed 5.9 tree, then the test's own counters compared against the engine's own counters in the
same run's log. No build or test was run by me; runtime claims are labelled as such.

---

## Verdict summary

| # | Severity | Finding |
|---|---|---|
| F1 | **HIGH** | Every kinematic classification in tests 3/10 resolves the MaxDistance weight map the WRONG way: raw weight `< 0.1` instead of `Low + w*(High-Low) < 0.1` cm. The same run prints 2175/3023 while the engine's own sim object prints 3716 dynamic. |
| F2 | MEDIUM | `ResolveCloakBones` treats `INDEX_NONE` as "found" and raw index 0 as "missing": the promised per-bone error never fires and the `AllowedIndices.IsEmpty()` guard is dead. |
| F3 | MEDIUM | Test 7's `OutOfSkeleton` is declared, printed and gated but **never incremented** — the receipt says `out-of-skeleton=0` on a measurement that never happens. |
| F4 | MEDIUM | Test 2's `TotalTethers` counts per-vertex tether **array slots**, not tethers. Same asset: test 2 prints `tethers=5198`, test 11 prints `tethers=3023`. The `< 8` gate cannot fail inside the 4 000-6 000 vertex budget. |
| F5 | MEDIUM | The span bound is demoted to a diagnostic while the test is still named `SimStaysFiniteAndBounded`; a green receipt exists with `worst_span=627.7cm`, `BadBounds=21/60`. |
| F6 | MEDIUM | Tests 7/8 validate influence indices against `GN_Grandpa`, but the shipped cloth asset was authored from `GN_Grandpa_v43` (the mesh the runtime uses). Nothing asserts the two skeletons agree. |
| F7 | MEDIUM | Test 9's follow diagnostic measures the stationary half and prints "(actor +150cm by T=150)"; the actor only moves from `T >= 300`. |
| F8 | MEDIUM-LOW | Test 12 passes when **any** material slot matches; a second, wrong `/Game/` material slot is silently accepted. |
| F9 | LOW-MEDIUM | Test 4's round trip is vacuously passable if `bBefore` is true (read, never asserted), its "demonstrated" `p.ClothPhysics` counter-test demonstrates nothing, and the component is never destroyed/unregistered. |
| F10 | LOW-MEDIUM | Test 9's world teardown never calls `World->EndPlay`, so every run logs `CleanupWorld … missing call to EndPlay (World_0)`. |
| F11 | LOW | Four dead locals/fields: `FString Failures` (:807), `FString MissingFailures` (:853), `bool bAllValidIndex` (:1846), `bool bAnyResolved` (:232). |
| F12 | LOW | Stale facts in comments **and failure messages**: "128 pins" where n=1419; "nine tests" where 11; "AUTHORED RED ON PURPOSE" where green; tube `chi` arithmetic and 4586/9000 figures in live messages; "712 of 4586" where 2304/5198. |
| F13 | LOW | Wrong evidence pointers: `ClothAsset.h:245/:249` (actual :244/:248), `ReferenceSkeleton.h:337` (actual :331), `ClothAsset.cpp:53/:59` (actual :54/:60), sidecar `:16-17/:19/:31/:32/:34` (actual :13-15/:27/:28/:31). |
| F14 | LOW | Test 1's claim that `Skeleton`/`PhysicsAsset` are "the ONLY two editable UPROPERTYs on the whole asset" is false against `ClothAssetBase.h`. |
| F15 | LOW | Test 8's "dominant bone" histogram counts inclusive per-influence membership, not dominance, and reports it as a percentage share. |
| F16 | INFO | No in-suite idempotency / duplicate-property-key / asset-size coverage, though the author's contract depends on all three. |

---

## F1 — HIGH — the kinematic/dynamic split is computed from the RAW weight, but the solver resolves it through Low/High

**What the tests do (re-read this session):**

- `GNClothAssetTests.cpp:3994` — `const bool bKinematic = MaxD[i] < FClothTetherData::KinematicDistanceThreshold;`
- `:4011-4012` — `if (!MaxD.IsValidIndex(Anchor) || MaxD[Anchor] >= FClothTetherData::KinematicDistanceThreshold) ++BadAnchor;`
- `:589-590` — test 3: `MaxDist[i] < FClothTetherData::KinematicDistanceThreshold` → `++HardPins`.
- `:616-617` — test 3: `MaxDist[i] >= …` for the ramp-tether counter.
- `:4018` — the **only** place the test resolves: `MaxDistanceAtHemCm = max(MaxD[i] * UsedHighCm)`.

`MaxD` is the raw weight map (0..0.6 on the shipped asset). `KinematicDistanceThreshold` is in
**centimetres** (`ClothTetherData.h:32`, `0.1f`), and the engine never compares it to a weight.

**What the engine does:**

- `ChaosClothingSimulationCloth.cpp:288-300` builds `FPBDFlatWeightMapView MaxDistances(
  GetWeightedFloatMaxDistance(ConfigProperties, FVector2f(0,1)), WeightMap, NumParticles)` and the
  mass predicate is `MaxDistances.GetValue(Index) < 0.1f`.
- `PBDFlatWeightMap.h:52-69` — `GetValue` = `OffsetRange[0] + OffsetRange[1]*MapValues[Index]`,
  i.e. `Low + w*(High-Low)`.
- `ClothGeometryTools.cpp:1812-1845` — `GenerateKinematicVertices3D` resolves the same way
  (`offset + weight*range < KinematicDistanceThreshold`).
- `ClothEngineTools.cpp:99-107` — the engine's own tether generator resolves **only when
  Low/High != (0,1)** and then passes a `TSet<int32>` of kinematic vertices; the raw float array
  overload applies the 0.1 threshold directly to the floats (`ClothTetherData.cpp:88-115`).

Shipped value: `MaxDistance` is `0..12 cm` (test 11 reads it; the same run's receipt prints
`hem_max_distance=7.2cm` = 0.6×12). The engine's kinematic cutoff is therefore **raw weight <
0.00833**, not `< 0.1`.

**The receipt proves the divergence in one run, and the file does not notice:**

- `_staging/testrun_w99_nullrhi.log:3870` — test 11: `verts=5198 kinematic=2175 dynamic=3023
  tethers=3023 untethered=0 bad_anchor=0`.
- `_staging/testrun_w99_nullrhi.log:3944` — the same test, same run, reading
  `IClothingSimulationInterface::GetNumDynamicParticles()`: `cloth sim object: has_sim=1 cloths=1
  dynamic=3716`.
- Corroborated byte-for-byte by the 2026-11-22 run: `testrun_w299_nullrhi.log:3554` and `:3628`.
- `ChaosClothingSimulationCloth.cpp:386-400` — that number is counted from
  `InvMasses[Index] == 0`, i.e. the solver's **actual** kinematic split after the predicate above.
- 3716 − 3023 = **693** vertices that the solver treats as dynamic and the test calls kinematic.
  They match the sidecar's band `0.00833 <= G < 0.1` exactly (5198 − 1482 = 3716).

**Concrete failure scenario (what still passes today):**

1. `UntetheredDynamic` cannot see the 693. The author's `GenerateTethers` was handed the same raw
   map (`GNClothCollectionAuthor.cpp:660-664`), so those vertices were classified kinematic at
   authoring time too and received **no tether**. At runtime they are dynamic and untethered —
   the exact state test 11's own error text calls "exactly what stretched into a sail" — and
   `untethered=0` is printed instead.
2. `BadAnchor` accepts a tether whose anchor has raw weight in `[0.00833, 0.1)`: the anchor is
   dynamic to the solver, so the attachment moves with the thing it is meant to hold.
3. `Kinematic == 0` (`:4027-4032`) can pass on an asset with **zero** solver-kinematic vertices:
   anything with a raw map whose maximum is below 0.1 is counted kinematic here.

**Spec evidence:** engine lines above; `AGENTS.md` §4 tests row ("a green test that says … is not
evidence"), §3 trap 6 (a default/unit read as a property of the world). Test 11's own comment at
`:3845-3856` states the resolution formula correctly — and then `:3994` does not use it.

**Confidence:** high on the mismatch and the 693 (two independent counters in one log plus the
sidecar distribution). The *practical* visual impact is bounded by the max-distance clamp those
vertices still receive (0.6-1.2 cm at their weights), so this is not a metre-scale sail today; the
defect is that the gate reports a coverage number the engine contradicts.

**Fix direction (implementer wave):** classify with `Low + MaxD[i]*(High-Low) < 0.1f` in tests 3
and 10/11, and pass the resolved distances (or the kinematic `TSet`) to `GenerateTethers` in
`ApplySimulationConstraints`. Note the test will go red on the shipped asset at 693 untethered
vertices — that is the correct verdict, and the author fix is what makes it green.

---

## F2 — MEDIUM — `ResolveCloakBones`: `INDEX_NONE` is truthy, raw index 0 is falsy

**Evidence (re-read this session):**

- `GNClothAssetTests.cpp:267` — `if (const int32 BoneIndex = RefSkel.FindRawBoneIndex(FName(BoneName)))`
- `:284` — the same for the leg list.
- `:275-279` / `:292-295` — the `AddError("GN_Grandpa has no bone '%s' …")` branch.

`FindRawBoneIndex` returns `INDEX_NONE` (−1) when the name is absent
(`ReferenceSkeleton.h:331-343`: `int32 BoneIndex = INDEX_NONE; … return BoneIndex;`). −1 is truthy,
so the `else` never runs for a missing bone: **−1 is inserted into `Out.Torso`/`Out.Leg`,
`bAnyResolved` is set, and no error is emitted.** Conversely a bone legitimately at raw index 0
takes the `else` and is reported as missing.

**Concrete failure scenario:** rename `clavicle_L` in a reimport (the exact class of defect the
comment at `:253-255` says must be diagnosed by name). The test then reports every real bone as
"outside BOTH cloak classes" (`:1640-1647`) — a message that blames the **sampler** — instead of
the promised "the SKELETON has no bone 'clavicle_L'" message. The `AllowedIndices.IsEmpty()`
vacuity guard at `:1302-1307` can never fire, because the set always contains −1.

**Spec evidence:** `ReferenceSkeleton.h:331-343`; `GNClothAssetTests.cpp:253-255` (its own stated
contract); `AGENTS.md` §2.4 ("never report a zero without proving the instrument").

**Confidence:** high. This is a one-token bug (`!= INDEX_NONE`) with a dead guard as its
consequence.

---

## F3 — MEDIUM — test 7's `OutOfSkeleton` is a counter that is never incremented

**Evidence (re-read this session):**

- `:1384` — `int32 OutOfSkeleton = 0;`
- `:1499-1505` — `if (!RefSkel.IsValidIndex(BoneIndex)) { AddError(…); bAllExpected = false; continue; }`
  — no `++OutOfSkeleton`.
- `:1595-1600` — the receipt prints `out-of-skeleton=%d`.
- `:1640` — `if (OutOfSkeleton > 0 || OutOfInfluenceSet > 0)` — half the gate is dead.
- Contrast test 8, which does it correctly: `:1969` `++OutOfSkeleton;` and `:2329-2334`.

**Concrete failure scenario:** an asset with invalid bone indices produces the per-influence
`AddError` (uncapped, unlike `BadWeightSum` at `:1575` and `LegBoneAbovePinBand` at `:1514`, so it
can flood thousands of lines) and then prints `out-of-skeleton=0` in the receipt. Every future
reader of that receipt sees a measured zero that was never measured — the `AGENTS.md` §2.4
"zero from a dead instrument" pattern.

**Spec evidence:** `ReferenceSkeleton.h:315-343` (`IsValidIndex` semantics); test 8's own correct
implementation at `:1969`.

**Confidence:** high.

---

## F4 — MEDIUM — test 2's "tethers" are array slots, not tethers

**Evidence (re-read this session):**

- `:464` — `TotalTethers += F.GetTetherReferenceLength().Num();`
- `:471-472` — prints `tethers=%d`.
- `:492-495` — `if (TotalTethers < 8) AddError("only %d tethers. The cloak is unpinned …")`.

`GetTetherKinematicIndex()`/`GetTetherReferenceLength()` are `TConstArrayView<TArray<…>>` with one
entry **per sim 3D vertex** (`CollectionClothFacade.h:119-120`; the attributes are added to the
`SimVertices3D` group with `SimVertices3DDependency`, `ClothCollection.cpp:717-718`). `.Num()` is
therefore the vertex count, not the tether count.

**Concrete failure scenario:** the shipped asset has 5198 sim vertices and 3023 real tethers.
Test 2 prints `tethers=5198` (`testrun_w99_nullrhi.log:3807`, and `testrun_w299_nullrhi.log:3491`);
test 11 prints `tethers=3023` for the same asset (`testrun_w99_nullrhi.log:3870`). An asset whose
outer arrays are correctly sized but whose every entry is
empty (`TetherIdx[i].Num()==0` everywhere) still reports ≥ 4000 > 8 and passes, while its message
claims it would catch "unpinned and will collapse". Only test 11's `Tethers` counter (`:4007`,
`:4033-4037`) measures the real thing.

**Spec evidence:** `CollectionClothFacade.h:119-120`; `ClothCollection.cpp:717-718`.

**Confidence:** high. The gate does catch a *missing* tether attribute (`.Num()==0`); it cannot
catch an empty one, which is the failure the message names.

---

## F5 — MEDIUM — a test named "Bounded" has no bound, and a green receipt exists at 6 m

**Evidence (re-read this session):**

- `:2397` — `FGNClothSimStaysFiniteAndBoundedTest`, name `GrandpaNight.Cloth.SimStaysFiniteAndBounded`.
- `:3128-3131` — `if (Span > 400.f) ++BadBounds;`
- `:3654-3677` — the span is explicitly demoted: `AddInfo("span diagnostic (NOT a gate, see
  comment): BadBounds=%d/%d worst_span=… bar=400cm")`; `bOk` is not touched.
- `:3628-3652` — the gates that remain are sample count, `MovedCm > 1`, finiteness, bone scale and
  pin seats.

**Measured proof that a 6 m sail is green:** `testrun_beta1_nullrhi.log:3527` —
`Test Completed. Result={Success} Name={SimStaysFiniteAndBounded}`; the same run at `:3594` —
`BadBounds=21/60 worst_span=627.7cm still=306.3cm walk=627.7cm bar=400cm`. `AGENTS.md` §6.8 and
§4 say this out loud: "a green test that says 'NOT a gate' in its own output is not evidence of a
fix." The demotion comment's reasons (the hand-driven stepper) are sound; the **name and the
suite's claim** are not. `MovedCm > 1` is also weak: the pre-fix 627 cm sail printed
`moved=10.3cm`, today's healthy asset prints `moved=5.2cm`, so the gate cannot distinguish a
frozen read from a tearing one.

**Spec evidence:** receipts above; `AGENTS.md` §4/§6.8; the project's own rule that a test's name
is a claim.

**Confidence:** high (measured, in-repo).

---

## F6 — MEDIUM — the influence tests certify `GN_Grandpa`, but the cloth asset and the runtime use `GN_Grandpa_v43`

**Evidence (re-read this session):**

- `:128` — `kSkeletonMeshPath = "/Game/GN_Character/GN_Grandpa"`.
- `:1262-1274` — test 7 loads that mesh and uses `Mesh->GetRefSkeleton()` as the authority.
- `:1786-1790` — test 8 loads the same path.
- `_staging/w164_author.py:48` — `SKM = "/Game/GN_Character/GN_Grandpa_v43"`, the mesh the current
  asset was authored from; `GNThreat.cpp:1146` hard-codes v43 as the runtime mesh.
- `ClothAsset.cpp:540-553` and `:778-791` — `UChaosClothAsset` builds its **own** reference
  skeleton from the `SkeletalMeshSoftObjectPathName` stored in the collection (v43), and
  `HasValidSkinweights`/`BindMeshToRootBone` use that skeleton's indices.
- Test 9 acknowledges the split for the sim (`:2615-2618`) and prints `bindmap`/`meshmap`
  per-bone maps, but no assertion compares them.

**Concrete failure scenario:** a v43 reimport that reorders or renames bones (this mesh has already
been reimported once with a 100× bind-chain anomaly). The cloth asset's bone indices are
v43-relative; tests 7/8 resolve the allow-list against GN_Grandpa. Depending on which names moved,
the suite either goes red with a sampler accusation or stays green while the shipped cloak drives
from the wrong bones. The authoritative skeleton is available in-process:
`ClothAssetBase.h:147-148` (`GetRefSkeleton()`), so the tests can use the asset's own skeleton and
additionally assert name→index equality with the runtime mesh.

**Spec evidence:** engine lines above; `AGENTS.md` §4 ("test certifies a field while the shipped
behavior is elsewhere" is the listed failure class).

**Confidence:** high that the gap exists and that the current two skeletons are index-identical
(the green suite plus the identical `bindmap`/`meshmap` receipt lines are the evidence); medium on
the engine's exact behaviour if they diverged, because the component may remap by name somewhere I
did not read. Reported as a coverage gap, not as a proven wrong binding today.

---

## F7 — MEDIUM — test 9's "follow" diagnostic measures the wrong interval and prints a false claim

**Evidence (re-read this session):**

- `:2950-2961` — the actor only moves when `T >= 300` (`Step = ±1 cm` per tick, reversing every
  150 ticks).
- `:3019-3022` — comment: "T==150 is peak excursion of leg 0 (+150 cm actor motion); sample 1 is
  the baseline."
- `:3024-3028` — `FirstPositions` is filled at `Samples == 1` (T=0).
- `:3032-3047` — `PeakPositions`/`PeakFlat` are filled at `T == 150`.
- `:3199-3201` — `AddInfo("follow: tracked=%d frozen=%d of %d (actor +150cm by T=150)")`.
- Today's receipt: `follow: tracked=0 frozen=5198 of 5198 (actor +150cm by T=150)`
  (`testrun_w99_nullrhi.log:3955`) — the actor was **stationary** between the two samples.

So `tracked`/`frozen` measure cloth settling over the first 150 stationary ticks, not following,
and the parenthetical states a motion that did not happen. This is a diagnostic, not a gate, but it
is the kind of receipt `AGENTS.md` §2.4 is about. Either move `PeakPositions` to `T == 449` (the
actual +150 cm peak) or delete the claim and rename the counters.

**Confidence:** high (code + same-run receipt).

---

## F8 — MEDIUM-LOW — test 12 passes on a partially wrong material array

**Evidence (re-read this session):**

- `:3742-3774` — for each slot: null → error; `== Expected` → `++Matches; continue;`; only
  `/Engine/EditorMaterials/` produces an error; **any other wrong material produces nothing**.
- `:3777-3784` — `if (Matches == 0) AddError(…)`.

**Concrete failure scenario:** a two-slot render mesh with `[GN_Cloth, WorldGridMaterial]` passes
(`Matches == 1`), and half the cloak renders with the engine grid while the test reports success.
The test's own message at `:3780-3782` claims "the cloak is not rendering with the project's cloth
material" only when *none* match. The gate should be `Matches == Mats.Num()` (or error on every
non-Expected, non-null slot). Today's asset has one slot, so the hole is latent.

**Confidence:** high (logic is unambiguous).

---

## F9 — LOW-MEDIUM — test 4: read-but-unasserted precondition, a "demonstrated" counter-test that demonstrates nothing, and a leaked component

**Evidence (re-read this session):**

- `:682-715` — `NewObject<UChaosClothComponent>(GetTransientPackage())`, `SetAsset`, then
  `Comp->RegisterComponentWithWorld(GWorld)`; no `DestroyComponent`/unregister anywhere.
- `:742` — `const bool bBefore = Comp->IsSimulationSuspended();` — used only in the final `AddInfo`
  (`:758-761`), never asserted.
- `:745` / `:752` — `bSuspended != true` and `bSuspended == bResumed`.
- `:763-774` — the comment says the `p.ClothPhysics` counter-test is "demonstrated rather than
  described", but the code only checks that the CVar exists and prints "set it to 0 and this
  predicate reports suspended"; it never sets it and never re-reads the predicate.

**Concrete failure scenario:** if `bSuspendSimulation` ever defaults to true (or a previous test
leaves it true on a shared component), `bBefore == true`; a regression that makes
`SuspendSimulation()` a no-op then still yields `bSuspended == true` (pass) and
`ResumeSimulation()` yields false (pass) — the round trip is green with one of the two setters
dead. Asserting `bBefore == false` closes it. The engine gate is exactly the quoted
`ClothComponent.cpp:111-121`; `ClothComponent.h:149/:153` are the one-bit setters.

The live CVar could also actually be set and restored: `IConsoleVariable::Set(0)` then re-read
`IsSimulationSuspended()`, then `Set(1)`. That would make the comment true.

The undisposed registered component leaves a cloth simulation proxy and a cloth tick attached to
the **editor world** for the rest of the automation session — shared state between tests, which is
how order-dependent failures start. `DestroyComponent()` (or `UnregisterComponent()`) at the end of
the test is the missing line.

**Confidence:** high on the dead precondition and the undisposed component; medium on the leak's
observable impact (no failure was seen in the logs I read).

---

## F10 — LOW-MEDIUM — test 9 destroys a begun world without `EndPlay`, so every run warns

**Evidence (re-read this session):**

- `:2575-2611` — `FLocalWorldCleanup` routes `RouteEndPlay` per actor, then
  `World->DestroyWorld(false)`, `SetPhysicsScene(nullptr)`, `DestroyWorldContext`.
- `World.cpp:6234-6240` — `CleanupWorld` warns when `HasBegunPlay()` is still true.
- `testrun_w99_nullrhi.log:3917` (and `:3988`, plus `:4429` for `World_2`, another test copied
  from the same fixture) — `Warning: LogWorld: UWorld::CleanupWorld called on a world that has
  begun play, missing call to EndPlay (World_0)`; same warning in `testrun_w299_nullrhi.log:3672`.

`UWorld::EndPlay(EEndPlayReason::Type)` is public (`World.h:3980`) and both ends actor EndPlay and
clears `HasBegunPlay`. Calling it before `DestroyWorld` removes the warning and the duplicated
manual actor loop (`:2585-2594`).

**Concrete failure scenario:** a warning is not a failure, but a suite that emits a known bogus
warning on every run trains readers to ignore the warning channel — the same argument the file
itself makes about deprecation warnings at `:434-438`. It also means a *new* real warning is
indistinguishable from the fixture's own noise.

**Confidence:** high.

---

## F11 — LOW — four dead locals/fields

Re-read this session:

- `:807` — `FString Failures;` never read (the result's own `Failures` is used at `:814`).
- `:853` — `FString MissingFailures;` never read.
- `:1846` — `bool bAllValidIndex = true;` never used in test 8 (the per-vertex flag there is
  `bAllReal`, `:1960`).
- `:232` — `bool bAnyResolved = false;` is written at `:271` and `:288` and never read anywhere
  (grep: 3 hits, two writes).

These are exactly the "dead code dressed up with a comment" the lane brief asks to remove. They are
harmless at runtime, but `bAnyResolved` in particular looks like the vacuity guard and is not one —
the real guard (`:1302`) is the dead one from F2.

**Confidence:** high.

---

## F12 — LOW — stale numbers in comments **and in the failure messages that will be read when it breaks**

Re-read this session, each against the current sidecar/asset/receipt:

| Where | Says | Measured |
|---|---|---|
| `:588`, `:3048`, `:3649` | "128 fully-pinned / 128 authored pins / 128 infinite-mass pins" | `pin seats: n=1419` (`testrun_w99_nullrhi.log:3949`), `fully pinned=1419` (`:3836`) |
| `:3`, `:47` | "THERE ARE NOW NINE" / "WHY THESE NINE" | 11 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`s (`:331` … `:3817`) |
| `:28-34`, `:1244-1246`, `:1740-1745` | "CA_GN_Cloak does not exist … Test 7 will be authored RED" / "AUTHORED RED ON PURPOSE" | asset exists (1 401 344 B, 2026-11-22) and all 11 tests are green |
| `:1289`, `:1339` | "pin band tops at 141.02 cm", "129.5-141.0 cm" | `z_weight1_above = 1.3` m = 130.00 cm (sidecar `:14`) |
| `:1360-1363` | "live sheet bounds … y -21.9269..25.2996 … 1 369 of 5 153" | v4: y `-35.3557..28.3854`, `fully_pinned 1419` of 5198 |
| `:1727-1732`, `:2214-2218`, `:2233` | "172 boundary edges … chi = 4586 - 13586 + 9000 = 0, the sheet is a cylinder" / "4,586 verts, 9,000 faces" | `boundary_edges 1142`, 5198/9258, and the sheet is not a cylinder |
| `:2273`, `:2310` | "12 distinct bones, dominant spine_02 at 84.47%" / "712 of 4586 (15.53%)" | `6 distinct bones; dominant pelvis 2894 of 5198 (55.68%); 2304 (44.32%) off` (`testrun_w99_nullrhi.log:3862`) |
| `:3848-3849` | "55.7 % of its vertices skinned and 44.3 % following" | that was the *pre-fix* description; the sentence now reads as the shipped state |

The failure-message rows are the serious ones: they fire only when something is already wrong, and
they name geometry that no longer exists. The comment rows are the `AGENTS.md` "a wrong pointer is
worse than a wrong number" class.

**Confidence:** high (all values measured above).

---

## F13 — LOW — evidence pointers that no longer land on their subject

Re-read this session, both halves:

- `:385` — "ClothAsset.h:245 Skeleton and :249 PhysicsAsset" → actual `:244` and `:248`
  (`ClothAsset.h`).
- `:262-264`, `:1277` — "ReferenceSkeleton.h:337" → `FindRawBoneIndex` is at `:331`.
- `:1502`, `:2332` — "ClothAsset.cpp:59 checks exactly this" → the `IsValidIndex` check is `:60`.
- `:1627`, `:2326` — "ClothAsset.cpp:53 returns false on `!BoneIndices[i].Num()`" → the stride/empty
  check is `:54`.
- `:178` and repeated messages — "pin.json:17 z_weight0_below" → now `:13`.
- `:1319-1321` — "pin.json:16-17 … :19" → now `:13-15`.
- `:1720-1732`, `:2215-2226` — "pin.json:31 verts_used / :32 tris / :34 boundary_edges" → now
  `:27`, `:28`, `:31`.

The sidecar was regenerated for the v4 garment and the file's own paragraph at `:963-995` records
that the table was re-pinned — but the line numbers were not. Given the project's explicit citation
rule (`AGENTS.md` §2.4), these should be re-pointed or dropped.

**Confidence:** high.

---

## F14 — LOW — test 1's "only two editable UPROPERTYs" claim is false

**Evidence (re-read this session):**

- `:385-386` — "ClothAsset.h:245 Skeleton and :249 PhysicsAsset are the ONLY two editable UPROPERTYs
  on the whole asset."
- `ClothAssetBase.h:458-502` — `Dataflow` (:458), `Materials` (:462), `LODSettings` (:466-477),
  several `RayTracing` properties (:481-485), `ShadowPhysicsAsset` (:492), and Rendering properties
  (:497-506) are all `UPROPERTY(EditAnywhere, …)`.

The assertion that follows (Skeleton/PhysicsAsset non-null) is fine; the authority claim is wrong
and is the same inherited-prose defect the file spends hundreds of lines criticising. It matters
because it tells the next reader there is nothing else to configure, while test 12 in the same file
asserts `Materials`.

**Confidence:** high.

---

## F15 — LOW — the "dominant bone" histogram counts inclusive membership

**Evidence (re-read this session):**

- `:2012` — `BoneVertCount.FindOrAdd(BoneIndex)++;` runs **once per influence**, inside the
  per-influence loop.
- `:2107-2119` — `RenderDominantCount` is the largest such count, printed as "dominant '%s' = %d of
  %d verts (%.2f%%)" and "… NOT on the dominant bone".
- Today's receipt: `dominant 'pelvis' = 2894 of 5198 verts (55.68%)`.

A vertex whose influence set merely *contains* pelvis (possibly at weight 0.01) is counted "on
pelvis". The percentage is therefore not a weight share or a dominance share, and "NOT on the
dominant bone" is 5198 minus a membership count. The flat-fill gate at `:2296` is unaffected (it
still catches "every vertex contains the same bone"), so this is a receipt/name defect, not a gate
defect. Either count the top influence per vertex or rename the quantity.

**Confidence:** high.

---

## F16 — INFO — no in-suite idempotency, duplicate-key or size coverage

The author's contract depends on three things no test asserts:

- **Idempotency.** `GNClothCollectionAuthor.cpp:2867-2870` claims "the mutation is idempotent";
  `_staging/W6_RECEIPT.md`/w98 receipts claim a second run is byte-identical. No test re-runs an
  author entry point or compares file bytes.
- **No duplicate property keys.** `ApplySimulationConstraints` comments at `:606-611` and
  `ApplyMaxDistanceToAsset` at `:880-890` warn that `AddProperty` always appends and that a second
  `MaxDistance` key would be "bound by name" with the first winning. `GetKeyNameIndex` cannot see a
  duplicate, so `SimConstraintsAreAuthored` (which uses it at `:3875`, `:3928`) would remain green
  on a doubly-keyed asset if the first key is correct.
- **Asset size.** No test asserts a size band; the 1 401 344 B figure lives only in receipts. This
  may be deliberate (a legitimate re-author moves it), but the lane brief asked, so it is recorded.

A cheap idempotency test would be: run the author twice into a scratch path, compare file sizes and
`GetKeyNameIndex`/key-count, and assert no `MaxDistance` duplicate. The risk of not having it is a
silent double-key asset that "reads back fine and configures nothing" — the exact failure the
author's own comments describe.

**Confidence:** high that the coverage is absent; the severity is INFO because no current defect is
demonstrated.

---

## What I checked and found sound (so the report is not only a list of defects)

- **Test 1** — class assertion and the material negative assertion are real and can fail; only its
  UPROPERTY claim is wrong (F14).
- **Test 2** — `GetNumClothSimulationModels()==0`, empty collections, `HasValidSimulationData`,
  `HasValidRenderData`, and the 4 000-6 000 vertex budget are all genuine gates; the budget pointer
  `CLOTH_SETUP.md:651` is correct (verified in the document). Only the tether counter is wrong (F4).
- **Test 3** — the `FullyPinned == 0`, `HardPins == 0` and ramp logic is structurally right; the raw
  threshold is wrong (F1), and the step-mask handling (no ramp vertices) is documented and
  correctly treats "no ramp" as a report rather than a silent pass.
- **Test 5** — every clause is falsifiable: `bPassed`, non-empty failures, non-empty stages, named
  stages, failed-stage notes, and the nonexistent-path case. The dead locals are F11 only.
- **Test 6** — this is the strongest test in the file. It now parses JSON, compares the **asset's**
  sim bounds against the sidecar's prediction (tolerance 0.5 cm), asserts `frame_signs` and
  `az_open_deg` (the two values a mirror moves), rejects a cloth-asset flag in the sidecar, requires
  the licence line and `fully_pinned`, and its layout tripwire is layout-only (it no longer
  reconstructs the string from stale bounds). The `nonmanifold_edges` check (`:1197`) is still a
  raw substring, so a reformatted-but-correct sidecar would be reported as a manifold error; LOW,
  folded into F12/F13 rather than given its own number.
- **Test 7** — the empty-entry, degenerate-root (bone 0 at weight 1.0), weight-sum, over-8 and
  influence-set gates are all real and load-bearing; F2/F3 are the holes in the allow-list path.
- **Test 8** — the render contract (`render verts == sim2d`, faces equal, one pattern), the
  `DegenerateRootVertices` gate, the flat-fill gates (`RenderDistinctBones < 2`,
  `RenderOffDominant <= 0`), the stride/empty/out-of-skeleton/out-of-influence gates are real. The
  histogram wording is F15; the extra-material hole is in test 12 (F8).
- **Test 9** — the finiteness, bone-scale, 1 419-pin seat and instance gates are real and
  falsifiable; the tickonly/enginestep/engstep2/dt-sweep/still600 diagnostics are clearly labelled
  and their reasons are in-file. F5/F7/F10 are its defects.
- **Test 10/11** — every property-presence, `IsEnabled`, `GetStringValue`, Low/High and tether-length
  gate is real; `MaxTetherCm > 300` is a genuine structural bound; the `hem_max_distance` gate is
  correctly seeded so a missing property cannot default it green. F1 is the classification hole.
- **Test 12** — null-slot and engine-editor-material detection are real and were the actual shipped
  defect; F8 is the multi-slot hole.

## Not verified (stated, not guessed)

- No build, suite run or editor session (lane contract). The 2026-11-22 `w299` run and the
  2026-12-06 line are receipts I read, not runs I performed.
- Whether the engine remaps cloth bone indices by name at bind time. F6 is reported as a coverage
  gap: the tests resolve against a different mesh than the one the asset was authored from, and no
  assertion ties them. The current two skeletons are index-identical per the receipts.
- The number of tether **anchors** whose raw weight falls in `[0.00833, 0.1)` is not logged; F1
  proves the class exists (693 vertices) and the gate's criterion is wrong, but the exact count of
  bad anchors today would need the asset's tether arrays read from the editor.
- `_staging/build/CLOTH_SETUP.md:651` was verified as the budget source; its other cloth claims were
  not audited (out of lane).

---

Found 16 issue(s). Report: `E:\GNight\_staging\w99_review_RV18.md`
