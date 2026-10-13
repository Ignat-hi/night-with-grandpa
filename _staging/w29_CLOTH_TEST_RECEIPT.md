# Test 9 landed RED — the cloth defect reproduces in-suite (W29)

## Result
`GrandpaNight.Cloth.SimStaysFiniteAndBounded`: **FAIL in both populations**,
same digits: `samples=60/60 worst_span=5934.4cm moved=15.7cm nonfinite=0
overbounds=58 empty=0`. Suite: nullrhi 234/234 (232+2), RHI 240/240 (238+2);
the other fail is the intentional gates test. Both runs complete, no takedown.
- A 59-METER cloak on a 1.9 m figure, measured in seconds instead of a 420 s
  night. Finite this run (NaN is intermittent; the giant is consistent).
- Anti-vacuous gates all pass: data present every sample, centroid moving with
  the actor. Red FOR the defect, not for the fixture.

## Five measured rejections to get here (each is why the naive version fails)
1. Hook in legacy `sample()` never executes — sweep_tick is the live sampler
   (same lesson as the NOTHREAT probe).
2. `CreateWorld` hard-codes `ShouldSimulatePhysics(false)` (World.cpp) → set
   the public flag or RecreateClothingActors bails silently.
3. Recreate must come AFTER warmup ticks (physics scene must exist first).
4. `GetCurrentClothingData_GameThread` reads empty here — its write-back rides
   an end-tick that doesn't deliver in this fixture; instance
   `AppendSimulationData` reads the sim directly.
5. `bWaitForParallelClothTask=true` required by the reader (kept: harmless,
   documented).
6. `FillContextAndPrepareTick` + `Simulate()` driven explicitly per sample;
   `FillContext...` needed the `ClothingSystemRuntimeInterface` private dep
   (LNK2001 otherwise) — added to Build.cs with the house comment style.
7. `FSKMClothingSimulation` needs its full namespace; the interface's own
   `GetNumCloths()` made the cast unnecessary.

## What the red does NOT yet say
WHY the sim spans 59 m (solver props? tear? section frame?). The triage
unknowns (`w24_CLOTH_TRIAGE.md`) are now the fix lane's inputs, and this test
is its finish line: green when bounded, in both populations, via run_suite.
