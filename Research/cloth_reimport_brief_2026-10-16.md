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

## Flag experiment: settable, no effect (w34, this turn)

- `bConsiderClusterBeforePoseForMeshBindPose` lives on
  `UInterchangeFbxTranslatorSettings` (default false, NOT config-backed, NOT on
  FbxImportUI) and steers BOTH parsers (UFBX `UfbxScene.cpp:745`, FBXSDK via
  `FbxAPI.h:155`). The CDO is python-reachable:
  `get_default_object()` + `set_editor_property-exact-C++-name` + `save_settings()`
  flipped False→True with zero errors (`_staging/build/w34_flagflip.py`).
- Reimport with flag True: 25 bones, scales 1.0, bounds IDENTICALLY garbage
  (2254.8, 7751.4, 364.3), warnings persist (`_staging/w34_flagflip.json`).
  Two readings, undecided: (a) the flag didn't reach the parser instance, or
  (b) BOTH cluster and pose records are stale so either choice explodes.
- The warning text itself is emitted on mismatch regardless of flag value
  (`UfbxScene.cpp:766-770`), so warnings persisting proves nothing either way.
- Next lane: make cluster AND pose agree with nodes at the byte level (Pose
  4×4s + cluster TransformLinks recomputed from the verified node chain), OR
  prove the flag reaches the parser (e.g. a file where exactly one side is
  valid). Node data stays as-is — it is UE-verified good.

## Proper-parse verdicts (w34): file anatomy settled, corruption vector found

- PROPER parse (fbx2json + name-matched P-records — the ONLY trustworthy reader;
  all byte-hunting of Transl values is VOID on array-encoded records):
  - ORIGINAL Art file nodes: metre translations (pelvis 0.95), ALL scales 1.0.
    UE ADDS root-100 itself (unit compensation) — it is in NO file. Every
    "Lcl Scaling 100" byte-scan hit was a misparsed array header.
  - cm28 nodes: translations ×100 (pelvis 9500 — exporter did this, Blender data
    was 0.95); cm28 Pose: cm-clean (pelvis (0,0,95)) with UNIFORM-100 diagonals.
  - cm25 nodes: cm-sane (pelvis 95 — the Transl patches LANDED correctly despite
    the broken parser); cm25 Pose: garbage (950000-scale) — almost certainly MY
    byte-patches landing in Pose-adjacent bytes via misaligned offsets.
- CONSEQUENCE: cm25's bind warnings are self-inflicted corruption, not exporter
  behavior. Pristine Blender exports (cm28) draw ZERO warnings.
- NEXT (repair8, specified not executed): Blender cm-bake for BOTH bones and
  verts, direct-save no-tips, NO Transl byte-patches (verify via proper parse
  instead of patching); name-anchored unit/scale patches only (proven safe);
  UE import must show 25 bones, scales 1.0, translations ~95, NO warnings, sane
  bounds. Only then live replacement.
- Standing rules earned this turn: never byte-patch array-encoded records by
  pattern-hunting; fbx2json first, verify by re-parse, UE import decides.

## cm28: nodes ×100, Pose cm-clean (proper JSON parse, w34)

- `w34_nodeaudit.py` (proper `Properties70` parse, not byte-hunting) on cm28:
  node translations read ×100 (pelvis 9500) while its Pose reads cm-clean
  (pelvis (0,0,95), uniform-100 diagonals) and its mesh is cm-correct — the
  mismatch UE warns about, localized to node Transl records.
- My Transl byte-parser is RETIRED as unreliable (5.2 array encoding; it wrote
  to misparsed offsets on cm25/cm26 — cm25's Pose garbage is likely my own
  corruption, not the exporter's; cm25's NODES verify clean by proper parse).
- Next lane (small, decisive): divide ONLY cm28's node `Lcl Translation`
  triples by 100 using a JSON-structure-aware writer (never byte-hunting),
  leave Pose/mesh/scales/units alone, UE-import, check warnings + bounds +
  scales. If clean → live-replacement candidate. If Pose still mismatches, the
  Pose needs the same treatment via its own records (never by inference).

## Predictive model + recovery (w34, this turn)

- Import rule (all observations fit): `U_trans = B_file × D_declared`,
  `U_scale = S_file` (kept). Original (B=0.95, D=1.0): U_trans 0.95, U_scale 100
  (renders correct via root, cloth broken). cm25-good (B=95, D=1.0): U_trans 95,
  U_scale 1.0 (verified: 25 bones, MAX 1.0, zero errors, w33r27).
- Blender 5.2 exporter behavior (measured, do not assume otherwise): mesh verts
  pass through; bone translations get ×100 in cm scenes; node Lcl Scaling 100s
  written; tips added unless direct `save()` with `add_leaf_bones=False`. My
  Transl byte-scans of 5.2 array-encoded records are VOID (misparsed headers) —
  trust UE reads only.
- Recovery incident: a repair re-export clobbered the good cm25 on disk; the
  git-committed copy restored byte-different content and re-verified good
  (w33r27). Rule: never re-export over a verified file — always write a new
  filename (cm26/cm27/cm28 pattern), verify, then promote.
- Remaining defect on good-cm25: stale Pose/cluster bind records (UE warns
  cluster-vs-pose mismatch + invalid bindings → zero-time fallback → garbage
  skeletal bounds; mesh data verified good by static import). Next lane options:
  (1) find the `bConsiderClusterBeforePoseForMeshBindPose` surface
  (`CacheFbxTranslatorSettings`, NOT on FbxImportUI — engine source located at
  `Interchange/.../UfbxScene.cpp:745` + `InterchangeFbxTranslator.cpp:310`);
  (2) byte-consistent Pose fixup; (3) Pose-strip forcing node-built bind.

## READY FILE (w33r25): `_staging/blender/out/GN_Grandpa_v43_cm25.fbx`

- Temp import: **25 bones** (tip-free), **all scales 1.0 (MAX 1.0, GN_Endo
  included)**, cm-sane translations (pelvis -95, head -156.6, foot -42).
- Produced by: repair v4 (cm bake + direct `save()` with `add_leaf_bones=False`
  — the operator hides the flag, `export_fbx_bin.save()` honors it) +
  `w33_fbxfix.py` (26 translation triples ÷100, parametrized by path) +
  `w33_fbxscalex.py` (2 scale triples →1.0, parametrized) + unit doubles 1.0.
- Two exporter behaviors future lanes must know: `FBX_SCALE_ALL` scales bones
  ×100 while passing verts through; `use_armature_deform_only` does NOT drop
  generated tips (only `add_leaf_bones=False` via direct `save()` does).
- Execution lane (live .uasset writes, NOT done): verify mesh extents ~190 cm +
  weights on the temp import → replace live `GN_Grandpa_v43` (+ decide `GN_Grandpa`
  original: same disease, same recipe) → re-derive cloth (D4) → Test 9 green →
  PIE night zero write-backs → eyes-gate render. `Art/` + `BP_Threat` untouched.
- UPDATE w34: mesh extents on the skeletal temp import read 45×155×7 m garbage
  while the STATIC import of the same file reads the live magnitudes
  (`_staging/w34_bisect.json`) — vertex data GOOD, skeletal BIND broken. UE warns
  "invalid pose bindings; zero-time pose used". Next: valid bind pose from the
  Blender export (rest/pose audit pre-export; the ×100 edit is prime suspect).
- UPDATE w34 later: that bisect ran on the 30-bone cm file. The cm25 verdict
  above (25 bones, scales 1.0, cm translations, zero errors) SUPERSEDES the file
  half of it — but the mesh-extents check was NOT re-run on cm25. The execution
  lane's first act is the bisect pattern against cm25 (static bounds ≈ live
  magnitudes = GO; garbage = stop and re-derive bind).

## REPAIRED FILE PROVEN (w33r19, this turn) — execution lane starts here

`_staging/blender/out/GN_Grandpa_v43_cm.fbx` imports with **all 30 bones scale
1.0 (MAX 1.0, GN_Endo included)** and cm-sane translations (pelvis -95, head
-156.6, foot -42). Recipe (all committed, all re-runnable):

1. Blender 5.2 headless (`_staging/build/w33_blender_repair2.py`): fresh import
   of `Art/GN_Grandpa_v43.fbx` (clean metre rig) → delete junk (Camera/Light/
   Cube) → mesh verts ×100 → edit-bone head/tail ×100 (rolls preserved) → cm
   scene → export with `apply_scale_options="FBX_SCALE_NONE"`,
   `apply_unit_scale=False`, `bake_anim=False`. (SCALE_ALL variant scales bones
   ×100 while passing verts through — measured, do not use. Exporter adds 5 tip
   bones regardless — see 4.)
2. Byte-surgery (`_staging/build/w33_fbxfix.py`): divide ONLY `Lcl Translation`
   triples with max|v|>1000 by 100 (26 triples, offsets printed); set the two
   unit doubles (`UnitScaleFactor`, `OriginalUnitScaleFactor`, NAME-anchored) to
   1.0. NEVER blind-scan for 100.0 (a blind pass patched 79 doubles incl.
   legitimate data — caught by re-scan, file regenerated).
3. Zero the two `Lcl Scaling` (100,100,100) triples
   (`_staging/build/w33_fbxscalex.py`; exactly 2 exist, matching the original).
4. Verify by UE temp import + `AnimPose` dump (`w33_reimport_probe10.py`):
   MAX scale 1.0, translations cm-sane, mesh payload counts match source.
5. STILL OPEN for the execution lane: suppress the 5 exporter-added tip bones
   (`*_end`) for a 25-bone skeleton match (anims/physics/cloth bind target the
   shared 25-bone skeleton — a 30-bone import is a different skeleton and
   breaks all three); verify mesh extents ~190 cm + weights; then replace live
   assets, re-derive cloth (D4), Test 9 green, PIE night zero write-backs,
   eyes-gate render. `Art/` sources and `BP_Threat.uasset` untouched throughout.

## CORRECTION — "reimport with correct settings" is REFUTED, do not execute it

- Dry runs (w33r8 default + w33r9 `convert_scene_unit=True` + `use_t0_as_ref_pose=False`,
  `_staging/w33_reimport_probe[89].json`): the fresh import is IDENTICAL to live
  in every measured channel (`GN_Endo` s=100, 24 others s=1, translations
  metre-numbers). The FbxImportUI flags show NO effect — FBX goes through the
  Interchange pipeline (`LogInterchangeEngine`), which these flags do not steer.
- Blender reads its own file CLEAN (metre A-pose, all scales 1.0,
  `_staging/w33_blender_inspect.json`): pelvis head z=0.95, spine_02 z=1.18,
  mesh 1.92 m. The corruption (root ×100, axis-mangled ~zero translations) is
  introduced deterministically by UE's FBX→skeleton translation, not by a wrong
  checkbox and not by bad source data.
- THEREFORE the viable repair is Blender-side, not import-dialog-side: headless
  Blender 5.2 loads the FBX clean → bake cm + applied scale-1 throughout (bones,
  armature object, mesh) → re-export → UE import → verify (`rawall` all scales
  1.0, translations cm-sane, Test 9 green). Blender is installed and scripted
  import/export already works from this machine. Do NOT run a settings-only
  reimport — proven inert (and the default yields a 1.9 cm rig).

## Dry-run verdict (8 headless probe runs, w33r–w33r8, all save=False)

- Scripted import works: `AssetImportTask` + `FbxImportUI` imports v43 to a temp
  package in ~2 s (Interchange path: `LogInterchangeEngine` — FbxImportUI options
  may or may not apply under it, UNVERIFIED). Temp assets load via
  `EditorAssetLibrary.list_assets` + `load_asset(listed_path)`; constructed
  `/Game/TempW33.Probe...` paths do NOT resolve (missing asset-name segment).
  Bone reads: `mesh.skeleton` property works; `Skeleton.get_reference_pose()`
  returns `AnimPose` with `get_bone_names()` + `get_ref_bone_pose()`.
  (`get_composed_ref_pose_matrix`, `get_ref_skeleton`, `get_skeleton` are NOT
  exposed on the python SkeletalMesh. `save_actor` cannot persist level actors.)
- **A fresh DEFAULT-settings import reproduces the disease EXACTLY**: `GN_Endo`
  s=(100,100,100), 24 others scale-1, all translations ~0 (tmax 0.4). The 100 is
  FBX-side (Blender metre scene: bone translations are metre-numbers 0.1–0.4 =
  10–40 cm segments; root carries the ×100), NOT an importer-checkbox incident.
  No checkbox flips this — the file must be repaired Blender-side OR the
  centimeter conversion done as a post-import data fix with anims retargeted.
- **Live grenade**: the live meshes are cm-sane (spine_02 z=118), but the current
  importer default is `convert_scene_unit=False` — a naive reimport yields a
  1.9 cm figure AND keeps GN_Endo=100. Reimporting to "fix" without the
  Blender-side repair makes everything worse, not better.
- **Blender 5.2 IS installed**: `C:\Program Files\Blender Foundation\Blender
  5.2\blender.exe` (headless-capable). The lane is fully executable here; no
  external tool hunt needed. Whether a v43 `.blend` source exists in-repo is
  UNVERIFIED (`Art/WIP/GN_Endo_v*.blend` are endo WIPs, not proven v43 sources)
  — the lane may work from the FBX round-trip (import → apply scale → export).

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
