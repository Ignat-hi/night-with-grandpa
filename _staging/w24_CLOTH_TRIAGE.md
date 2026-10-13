# Cloth triage — static audit is exhausted; the divergence is runtime-only

## What this turn eliminated (all re-measured, not inherited)
1. **Sim sheet source is clean.** `_staging/geo/GN_CloakCloth_sim.pin.json`:
   4586 verts / 9000 tris, metres-authored with `fbx_unit_scale_factor=100`
   (Interchange converts), bounds z 3.2–144 cm, **min edge 8.2 mm**,
   0 nonmanifold edges, 128 pinned. No degenerate triangles, no unit error —
   the "sick input" hypothesis is dead.
2. **Authored asset is fully green.** `cloth_author_receipt.json`: all 3 weight
   maps present at 4586 (Pin/MaxDistance/Tear), 128 hard pins, tethers to
   60 cm at the hem, sim+render valid. The MaxDistance silent-no-op called out
   in `GNClothCollectionAuthor.cpp:147-160` is NOT the current state — the map
   exists and is sized. The audit's own trapdoor does not apply.
3. **Divergence is cut-independent.** Park r0 logged 6 non-finite write-backs
   in a 360 s night with NO cutscene on that map. AFTER2/NOTHREAT2 logged 2+2
   on HomeDawn with the cut. The sim goes non-finite in pure gameplay
   wandering — no camera, no Sequencer, no hold involved.

## What remains (all runtime, all need the editor)
- Per-frame sim state: particle bounds, first-NaN frame, constraint residuals.
- Solver-prop readback on the live asset (gravity actually -980.665, not 0 or
  100x; substeps/timestep as authored).
- TearMask runtime behavior (tearing into free particles fits the streaks).
- Section-2 identity (which body part mat=2 is; whether the cloak follows the
  right frame).
None of these is visible to another screenshot night. The next cloth lane must
be a C++ or Python sim-state probe in PIE, not a camera.

## Standing film
- NOTHREAT (`e407be4`) proved the giant chrome is pawn-attached and the body
  is arithmetically excluded — the cloak is the defect. This note does not
  re-argue that; it narrows WHERE in the cloak pipeline: not the sheet, not
  the maps, not the binding records — the running sim.
