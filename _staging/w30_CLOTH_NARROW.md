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

## Fixture notes (for the lane that continues)
- Read path that works: instance FillContext+Simulate+Append into own map.
- Component `GetCurrentClothingData_GameThread` reads EMPTY here (its
  write-back rides an end-tick that doesn't deliver); `bWaitForParallelClothTask`
  kills its warning but not the emptiness. Both measured, both kept as comments.
- `CreateWorld` physics flag + post-warmup `RecreateClothingActors` + explicit
  `RunTest` declarator form are all load-bearing; each cost a cycle to learn.
