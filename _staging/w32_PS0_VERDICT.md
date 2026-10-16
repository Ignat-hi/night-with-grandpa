# W32 PlayerStart_0 verdict — 2026-10-16: CLOSED by live measurement

## Verdict

`playerstart SELECTED label=PS_Ignat name=PlayerStart_0 ... pawn_fits=1`
(`_staging/w32_ps0_night.json`, engine log lines 7737–7739, PIE 2026-10-16 18:38).
The centroid rule now picks the authored apron start; `engine_would_have_picked`
is still `PlayerStart_1`, which is the designed divergence (our rule prefers the
centroid-nearest SPAWNABLE marker; the engine prefers the gate). Step 3 is done.
No marker was moved, no actor edited, no map saved by this lane.

## Why it failed before, and what changed (no fix was applied to the start)

- 10-07 (`pie_L_ParkNight_102539.log:3171`) and 10-13 (`w18_ps0_night.json`):
  `pawn_fits=0`. The GameMode comment (GrandpaNightGameMode.cpp:335-343) names the
  then-blockers from the 10-07 census: `AAA_Treeline_05` (AABB X[935,2310] covering
  x=2100) and `AAA_ApronTree_07` (X[1547,2259]).
- Live census this turn (`_staging/w32_ps0_census.json`, 321 actors, 0 errors):
  `AAA_Treeline_05` now sits at (-1900,-3000) and `AAA_ApronTree_07` at (3200,-2095)
  — later art passes moved both rows off the marker. No lane "fixed the start";
  the trees walked away from it.
- Suspect-of-the-day `AAA_Treeline_18` (the only current AABB touching the capsule
  box, 6 cm sliver) is EXONERATED by exact geometry: its trunk convex hull
  (BodySetup AgGeom, 32 verts, transformed with the engine's own pitch matrix from
  RotationTranslationMatrix.h) reaches min-x 2164.2 against capsule edge 2134 —
  30 cm clear, and 260 cm above it. AABB overlap was render foliage, not collision.
  (`_staging/w32_bodysetup.json`, `_staging/build/w32_hull.py`.)
- The test itself (`CanPawnFitAt`, GameMode.cpp:359-404): `OverlapMultiByObjectType`,
  capsule from the pawn CDO (34/82 — matches the 34.0/82.0 in GNCharacter.cpp, so no
  silent disagreement), channel WorldStatic, complex=false. Simple collision is the
  right geometry to audit, which is what the hull math used.

## Standing corrections from this lane

- `CollisionEnabled` / `CollisionProfileName` are NOT readable component properties
  on this bridge (empty-text fail, all-or-nothing batch poison). Read `BodyInstance`
  instead — it carries `objectType`, `collisionEnabled`, `collisionProfileName`.
  (`AAA_Treeline_18`: WorldStatic / QueryAndPhysics / BlockAll — WOULD block, had it
  touched, which it does not.)
- `CanEverAffectNavigation` is not readable either (same empty-text fail).
- Asset properties ARE readable (`SM_ParkTree_Broad:BodySetup_0` → `AggGeom` with
  full convex vertexData). The collision-audit path is: component `BodyInstance` for
  profile + mesh `BodySetup.AggGeom` for shapes + engine rotation matrix for placement.
