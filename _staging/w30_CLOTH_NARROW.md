# Cloth narrowing (W30): intrinsic divergence from tick 0, collision prime suspect

Test 9 keeps failing FOR the defect while getting more precise. All numbers
below are measured in-suite this turn (nullrhi; RHI identical to the digit).

## Eliminated this turn
- **Static metre/cm slip: DEAD.** Authored sim bbox off the asset:
  ±46.8/±38.9 cm, z 3.2–144, span 186 cm; tethers 512, max 41.7. Correct cm
  scale, sane tethers. Runtime sample 1 (post-warmup) is already 216.6 cm and
  grows every sample (306 → 408 → … → 5934). The explosion happens at runtime
  from a sane start.
- **Torn/untethered subset: DEAD.** beyond3m worst = 4586/4586 — every particle
  leaves, uniformly, all axes (worst box ±20 m isotropic, not a -Z streak, so
  not free-fall-through-the-world either).
- **Fixture walk/teleport artifact: DEAD.** Stationary phase alone reaches
  3212 cm. The 1 cm/tick walk is innocent.
- **Bone-follow breakage: DEAD.** 3971 particles track the +150 cm walk;
  exactly the 256 non-dynamic (= kinematic) particles stay frozen in sim space.
  Binding, pins, follow all work.

## What survives
A solver that explodes monotonically from tick 0 with sane sheet, sane
gravity/damping/substeps (receipt-verified), working follow, no wind, no
input. Authored params exhausted (again). Never recorded anywhere in the
authoring: **collision** (0 hits in the author receipt) — against a 2-body
physics asset. A sheet with no effective body/world collision and 128 pins is
being asked to drape on nothing; whether the blow-up is collision-response or
unconstrained dynamics is the next read, and it is a sim-side read, not
another static audit.

## dt-sweep: monotonic in timestep (measured, reset between passes)
Stationary actor, hard reset per pass (`HardResetSimulation`, public inline),
teleport home, 300 ticks each:
- dt=1/120 → worst 3841 cm; dt=1/60 → 5934 cm; dt=1/30 → 12387 cm.
Monotonic and strong: the blow-up scales with step size. This is NUMERICAL
INSTABILITY, not a wrong force or frame — a wrong unit/pressure/gravity would
not care about dt. (First sweep attempt without reset was confounded by pass
order; teleport alone does not clear the sim. Recorded so the next sweep
doesn't re-learn it.)
Fix lives in solver-side params (substeps/timestep/stiffness/damping retune);
the test gate shows it as shrinking worst-spans. Nights are the same
instability on a longer timescale, not a second defect.

## Fabric fully read in-suite: balloon hypothesis DEAD
`fabric 0: stretch=(100,100,100) bend=(100,100,100) buckle=0.50 density=0.350
damping=0.100 friction=0.80 pressure=0.000 layer=-1 thickness=1.000`.
Pressure 0 kills pressure-ballooning. Thickness 1.0 cm vs 0.82 cm min edge is
marginal but self-collision needs to be ON to matter (unstated). Triangle
quality clean (9000 tris, min 0.847 cm^2, 0 degenerate) kills slivers.
Authored solver numbers (gravity -980.66, substeps 4, damping) were already
receipt-green. Every static number the solver eats is now verified sane --
twice (author receipt + live read).

## What is left (runtime-only, narrowed)
- Wind at runtime (no solver-prop read exists yet; `FSKMClothingSimulation::
  GetSolverProperties()` at ClothAssetSKMClothingSimulation.h:147 is the
  pointer — returns `FChaosClothSimulationProperties`, wind presumably among
  them).
- Self-collision on/off + effective thickness behavior.
- Why 512 tethers for 4586 verts holds nothing (tether enforcement at runtime).
- Pin frame: the 256 frozen particles' location (never logged; tells whether
  the kinematic frame sits on the body).

## Kinematic frame dislocated ~148 cm (measured both ends, this turn)
- Authored pins (MaxDistance==0, n=128): centroid **(0, 0, 143.1)** — collar.
- Runtime frozen (n=256, never move while the actor walks): centroid
  **(0, -23, -5)** — under the feet, 23 back.
- Same skeleton everywhere (`GN_Grandpa_Skeleton` byte-confirmed in
  GN_Grandpa, v43, AND the cloak asset), so bone order/names cannot explain
  it. The pins the sim holds are ~1.5 m from the seats they were authored
  for; every tether/constraint starts violated, which is a complete
  mechanical account of a monotonic explosion from a sane sheet with sane
  params. Static audit stays green because the authored seats ARE correct --
  the runtime frame is not.
- Next read (runtime-only): the cloth's reference bone index + its transform
  composition (the sim frame definition). Not publicly reachable; needs the
  proxy/cloth object or a night-side probe, not another static audit.

## ROOT CAUSE (engine source + in-suite numbers, this turn)
- The Chaos cloth sim frame is explicitly RIGID: `ChaosClothingSimulationCloth.cpp:1005-1006`
  `ReferenceSpaceTransform = Mesh->GetReferenceBoneTransform(); ReferenceSpaceTransform.SetScale3D(FVec3(1.f));`
  (same at `:1296-1297`; type is `FRigidTransform3` -- scale cannot exist there). The engine
  ASSUMES scale-1 bones, true for every healthy asset.
- Our bone chain carries scale 100 with cm translations (metre->cm unit conversion baked as
  bone scale at FBX import): composed spine_02 rows magnitude 100/100/100, origin (0,2,118);
  BOTH meshes (v43 AND original GN_Grandpa); runtime component-space spine_02 scale
  (100,100,100) (`runtime spine02` line); `ClothGeometryScale=1.0` so no compensation anywhere.
- Init maps authored pins through the stripped frame: R^-1(A-T) with NO /100. Predicted pin
  seats: (0,-24.55,-5.08). Measured frozen: (0,-23,-5). Match within rounding -- the 128
  MaxDistance==0 pins are infinite-mass (Cloth.cpp:296-300, threshold 0.1) frozen at WRONG
  initial seats, 100x too far from the refbone. Constraints drag the sane-initialized dynamics
  (sample-1 span 216cm) toward them: monotonic 216->5934cm, dt-scaling, NaN by ~21s in nights.
- Companion artifact in the same files: BOTH RefBonePose arrays (skeleton asset AND mesh)
  all-identity (25/25 present, max 0.95) while the stored composed cache/RefBases carry the
  real layout -- consistent with a broken FBX import (unit-as-scale + ref-pose handling).
- Solver is CM-native (Solver.cpp:1605-1606 "convert to kg/cm^3 for solver"); no /100 exists
  on the position path for anyone. The 100 is purely ours (bones), not the engine's (units).
- FIX (asset-side, no engine/C++ change): reimport with correct unit conversion so bone
  scales are 1.0, then re-derive/re-bind the cloak (D4 recipe); Test 9 goes green as proof.
  SOURCES IN REPO: `Art/GN_Grandpa.fbx`, `Art/GN_Grandpa_v43.fbx` (+ `GN_Cloth_Source.fbx`,
  `_staging/blender/out/GN_Cloak_Sim.fbx`). NOT this turn: reimport touches the working
  render AND the anim root tracks (likely carry the same 100) AND the 2-body physics asset --
  it needs its own eyes-gated lane. Test 9 stays RED until then, correctly.

## Fixture notes (for the lane that continues)
- Read path that works: instance FillContext+Simulate+Append into own map.
- Component `GetCurrentClothingData_GameThread` reads EMPTY here (its
  write-back rides an end-tick that doesn't deliver); `bWaitForParallelClothTask`
  kills its warning but not the emptiness. Both measured, both kept as comments.
- `CreateWorld` physics flag + post-warmup `RecreateClothingActors` + explicit
  `RunTest` declarator form are all load-bearing; each cost a cycle to learn.
