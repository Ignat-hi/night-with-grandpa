# Cloth runtime sim test — implementation spec (no engine touched this turn)

## Why a test, not another night
Three PIE nights proved the WHAT (giant pawn-attached chrome, 6+2+2
non-finite write-backs). Nights cannot see particle state, and the 8 existing
`GNClothAssetTests` are all static (asset census, pins, skin weights) — the
divergence is entirely outside suite coverage. A test that ticks the sim and
reads particle data fails today, passes after the binding/solver fix, and
runs in both suite populations.

## Call chain (all read from engine source on this machine, 2026-10-13)
1. `USkeletalMeshComponent::GetClothingSimulationInstances()` — non-deprecated,
   returns `const TArray<FClothingSimulationInstance>&`
   (`Engine/.../SkeletalMeshComponent.h`, ~:76675-76938).
2. `FClothingSimulationInstance::GetClothingSimulation()` → non-const
   `IClothingSimulationInterface*`
   (`ClothingSystemRuntimeInterface/Public/ClothingSimulationInstance.h:86-88`).
3. `IClothingSimulationInterface::AppendSimulationData(TMap<int32,
   FClothSimulData>& InOutData, const USkeletalMeshComponent* OwnerComponent,
   ...)` — virtual, implemented by `FSKMClothingSimulation`
   (`ChaosClothAssetEngine/Public/ChaosClothAsset/ClothAssetSKMClothingSimulation.h:97`).
4. `FClothSimulData` = `{ Positions, Normals, ... }` (TArray<FVector3f>)
   (`ClothingSystemRuntimeTypes.h`). This is the SAME struct the ensure at
   `ClothSimulationProxy.cpp:986-989` validates — the test reads what the
   engine blames.
5. House fixture model: `UWorld::CreateWorld(EWorldType::Game, ...)` per
   `GNThreatPerceptionTests.cpp:136`, spawn `BP_Threat`, tick, sample.

## Linkage (why no new dependency)
`FClothSimulData` + the interface live in `ClothingSystemRuntimeInterface`,
already reachable by include path through the chain documented at
`GNClothCollectionAuthor.cpp:28-37` (GrandpaNight → ChaosClothAssetEngine →
ClothingSystemRuntimeCommon → PublicIncludePath `ClothingSystemRuntimeInterface`).
`AppendSimulationData` is virtual on the interface — call, don't link.

## Test sketch (lane fills in; reviewer checks each line against the headers)
- Fixture: game world, spawn threat at a floor point, confirm
  `GetClothingSimulationInstances().Num() > 0` (proves the binding exists in
  the test world — fails loudly otherwise, never vacuously).
- Tick N=120 frames (2 s at 60 Hz): each tick, for each instance, fresh map,
  `AppendSimulationData`, assert EVERY `Positions[i].IsFinite()` and bbox
  within ±3 m of the pawn (generous: the cloak is 1.9 m; giant = 8 m+).
- FIRST checkpoint for the lane: does the sim tick in a headless `-nullrhi`
  created world (CPU Pan physics should; pixels are never read). If not, the
  test requires RHI and says so — it must not silently pass on unticked data:
  gate on `GetNumDynamicParticles() > 0` AND positions changing between ticks.
- Expected today: FAIL (non-finite and/or giant bbox) — reproduces `e407be4`
  in-suite. After the fix: PASS in both populations via `run_suite.ps1`.
- Thread note (from the interface docstring): methods may be called while the
  simulation runs — sample between ticks, never hold the map across one.

## CORRECTION 2026-10-13 — call the INSTANCE method, not the interface
Step 3 as written is wrong in one precise way: `IClothingSimulationInterface::
AppendSimulationData` is PROTECTED (`friend struct FClothingSimulationInstance`).
Test code cannot call it. The PUBLIC method is
`FClothingSimulationInstance::AppendSimulationData(TMap<int32,FClothSimulData>&,
const USkeletalMeshComponent*, const USkinnedMeshComponent*) const`
(`ClothingSimulationInstance.h:157-164`), which forwards internally. The
engine's own call site passes `OverrideComponent` (nullptr without leader
pose) at `SkeletalMeshComponent.cpp:2794`, inside
`WritebackClothingSimulationData()` (:2767-2795) — the test mirrors that call
with its OWN map, since `CurrentSimulationData` is protected and has no getter.
- Sync caveat (from the member's own docstring): reads belong on the game
  thread after the parallel cloth task completes. `HandleExistingParallelClothSimulation`
  is not public; mitigation is tick-driven sync (the component tick completes
  its own task at :2763) plus the gross failure mode — a frame-lag artifact
  cannot fake a finite-and-bounded pass on exploding data, nor hide one.
- Includes: `ClothingSimulationInstance.h` + `ClothingSystemRuntimeTypes.h`
  (Interface module, same documented chain — still no new dependency).

## Out of scope for the lane
Solver-prop readback, tear behavior, section-2 identity (`w24_CLOTH_TRIAGE.md`
§Unknowns) — diagnostics, not this test. This test is the gate; the unknowns
are the fix's inputs.
