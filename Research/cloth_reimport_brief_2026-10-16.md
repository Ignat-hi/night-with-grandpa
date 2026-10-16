# Cloth reimport lane brief — 2026-10-16 (not started; this file is the brief)

## Objective

Reimport the Grandpa meshes with correct unit conversion so every bone carries
scale 1.0, then re-derive/re-bind the cloak, clearing Test 9
(`GrandpaNight.Cloth.SimStaysFiniteAndBounded`, red since `3ae8285`) and the
night write-back ensures (r0=6 park, 2 HomeDawn). This is outcome #9's fix and
the unblocker for the CS_03 re-shoot (the chrome masses are this defect).

## Diagnosis being acted on (do not re-derive; verify against it)

- `_staging/w30_CLOTH_NARROW.md` root-cause section + commit `b57b9e6`.
- Bind chain carries 100× rotation scale with cm translations (metre→cm baked as
  bone scale): composed spine_02 rows 100/100/100 both meshes, runtime
  `spine02 s=(100,100,100)`, `ClothGeometryScale=1.0`.
- Chaos strips refbone scale to 1 (`ChaosClothingSimulationCloth.cpp:1005-1006`,
  `FRigidTransform3`): 128 infinite-mass pins freeze 100× off-seat (predicted
  (0,-24.55,-5.08), measured (0,-23,-5)); sheet dragged apart 216→5934 cm.
- Companion anomaly in the same files: BOTH `RefBonePose` arrays all-identity
  (25/25 present) while the stored bind carries the real layout — import-side,
  same incident. Solver is cm-native; the 100 is ours, not the engine's.

## Sources (in repo, no hunt needed)

- `Art/GN_Grandpa.fbx`, `Art/GN_Grandpa_v43.fbx` (mesh reimport).
- `Art/WIP/GN_Endo_v*.blend` (rig history if the FBX needs re-export).
- `_staging/blender/out/GN_Cloak_Sim.fbx`, `Art/WIP/out/GN_Cloth_Source.fbx`
  (cloth side, if re-transfer is needed).

## File-side facts (binary scrape this turn, `_staging/build/w33_fbxunits.py`)

- BOTH FBX files are Blender exports (`Blender` ×6 in bytes, `Kaydara FBX Binary`),
  `UnitScaleFactor = 1.0` (bytes `D \x00\x00\x00\x00\x00\x00\xf0?` = LE double 1.0
  in both files at the same offsets — same exporter, same settings).
- Geometry is METRE-scale: max |coordinate| 1.892 (GN_Grandpa, 271127 verts) and
  1.896 (v43, 25999 verts) — a 1.9 m figure. The file declares NO unit beyond the
  1.0 factor, so the m→cm ×100 decision lives ENTIRELY in the UE import path.
- What the import did wrong is visible in-engine: translations converted correctly
  (spine_02 composed at z=118 ≈ 1.18 m × 100) while the scale channel ALSO took
  ×100 on exactly one bone (`GN_Endo`). Double application, scale channel only.
- Lane consequence: do not trust any "convert units" checkbox label — the file
  gives the importer nothing to convert FROM. Verify the RESULT in-engine with
  Test 9's own diagnostics (`rawall`: all bone scales 1.0; `composed` translations
  cm-sane; `pin seats` mean_err single cm) before touching the cloak derivation.

## Localization update (Test 9 `rawall`, suite w33, 2026-10-16)

- The 100× lives on EXACTLY ONE bone: raw index 0 `GN_Endo` =
  scale (100,100,100), translation 0. The other 24 bones read scale 1.0.
- AND every raw local translation is ~zero (`tmax=0.9`): the current raw locals
  are degenerate while the composed cache still carries the real layout
  (spine_02 at (0,2,118)) — so the cache/RefBases are import-time leftovers and
  the locals were zeroed afterwards (ref-pose handling at import is suspect #1).
- Consequence for the lane: a fresh reimport from FBX repairs locals, cache, and
  ref pose in one pass. Do NOT attempt a surgical single-bone scale edit — the
  runtime (skinning, anims) is self-consistent around the 100 and a partial edit
  breaks that consistency without fixing the zeroed translations.
- Suite at this commit: 2 reds, both expected (Test 9 + intentional chase test),
  `FAIL[1] COMPLETE` = real finished run.

## Prescription (lane fills in exact dialog values; guesses below are UNVERIFIED)

1. Reimport v43 (runtime mesh) with unit handling that yields scale-1 bones:
   composed rows 1.0, real (non-identity) ref pose. Suspect the previous import
   baked "convert units" as bone scale and/or zeroed the ref pose (T0AsRefPose
   shape) — confirm against the FBX, do not invert a guess.
2. Same treatment for `GN_Grandpa` if it shares the disease (it does today:
   `orig: r0=100.00`, same suite line). Both or neither; a split pair re-opens
   the mapping question the shared skeleton closed.
3. Re-run the D4 cloth derivation/transfer against the fixed bind (offsets change
   even though bone indices/names don't), re-bind section 2.
4. Blast radius to re-verify, not to fear: animation sequences (root tracks may
   carry the same 100 — replay Idle/Walk and confirm proportions), the 2-body
   physics asset (bodies placed against the old bind), sockets, the
   `BP_Threat` capsule match (44/192). **Do not modify `BP_Threat.uasset`**
   (SHA256 `109DEDAC…4D3D`) — reimport touches mesh assets only; the Blueprint
   follows by path reference.

## Verification (all must hold; no partial credit)

1. Test 9 diagnostics: `spine02mat` rows 1.0, `posecount` ref poses non-zero,
   `pin seats: n=128 mean_err` in single cm, `worst_span` < 400 cm all samples.
   Then Test 9 GREEN (it stays red until this lands — that is its job).
2. Full suite via `_staging/run_suite.ps1 -Tag <n> [-Rhi]`: 234/240 with the
   SOLE red being intentional `EscapeAndLoseGatesResolveAgainstRealLevels`.
3. One PIE night on the threat's map: zero `bSimDataIsFinite` write-backs.
4. Eyes-gate render: cloak drapes at collar-to-hem scale, no chrome masses;
   body proportions unchanged beside the 164 cm capsule. Commit the PNG.
5. C++ build green on the lane's session (reimport shouldn't touch code, but the
   rule is the rule: build → relaunch → verify from a fresh process).

## Order relative to CS_03

Cloth fix FIRST, containment second, one re-shoot night third
(`_staging/w32_CS03_DECISION.md`). The 500 cm station is dead; do not author it.
