# The 100× bone scale in `Art/GN_Grandpa_v43.fbx` — diagnosis and a corrected export

**Lane:** Blender-only investigation. **Date:** 2026-12-07. **HEAD:** `b0cb55e`.
**Verdict up front:**

1. **The 100 is stored in the file, not introduced by UE's importer.** It is an explicit
   `Lcl Scaling = (100,100,100)` on the two root nodes (`GN_Endo`, `GN_Grandpa`) with every bone
   and vertex value authored in **metres**, while `GlobalSettings.UnitScaleFactor = 1.0` declares
   **centimetres**. UE's skeletal importer builds each bone's global straight from the file's
   `Pose` (bind) element (`FbxSkeletalMeshImport.cpp:1246-1258`), applies only the joint
   orientation (`:1303`), and takes `GetS()` of `parent⁻¹·link` as the bone scale (`:1307-1317`).
   With the pose matrices carrying basis 98.65–100, every imported bone lands at scale ≈100.
   **A corrected FBX is therefore the right route; no import-option change removes it.**
   `Convert Scene Unit` is a no-op for this file: with `UnitScaleFactor = 1.0` the system unit is
   already cm, so `ConvertScene` is never called (`FbxMainImport.cpp:1567-1578`).
2. **The candidate `Art/GN_Grandpa_v43_unitsfix.fbx` was produced and passes every validation
   check run** — raw-file invariants (17/17) and Blender re-import of both files (structure, bone
   world heads, mesh bbox, and all four animations): worst world-space deviation **0.000133 cm**.
3. **The shipped `Art/GN_Grandpa_v43.fbx` is untouched** — git blob `8e1d86a0…`, identical to
   `HEAD:Art/GN_Grandpa_v43.fbx`; mtime still 2026-11-22 17:02.
4. **What is NOT verified here:** the UE-side reimport, the runtime bone scale, the re-bound
   cloth. Those are the editor lane's jobs (section 7). Nothing below claims them.

All numbers in this file were produced by commands run this session; log names are cited so each
number can be re-read.

---

## 1. Environment and how Blender was driven

| | |
|---|---|
| Blender | **5.2.1 LTS**, hash `9e2066aef7ef`, built 2026-08-25 02:38:20 (`run_validate.log:1`) |
| Launch | `blender.exe -b --factory-startup --python-exit-code 2 --python <script>`, stdout/stderr redirected to a log, bounded timeout |
| Raw-FBX scripts | run with Blender's bundled Python (`…\Blender 5.2\5.2\python\bin\python.exe -I`) because the addon's `encode_bin` needs numpy and the system Python 3.13 does not have it |
| Parser | Blender's own `io_scene_fbx` `parse_fbx.py` — the same reader Blender's importer consumes, so the raw numbers and the import agree by construction |
| Scene units after import | `METRIC`, `scale_length=1.0` (`measure_orig.log`) |

Scripts (all under `_staging/blender_grandpa_units/`):

| Script | What it does | Output |
|---|---|---|
| `probe_fbx.py [src] [out]` | raw binary FBX element dump (models, pose, clusters, geometry, globals, connections) | `raw_probe.json` (original), `raw_probe_fixed.json` + `probe_fixed.log` (candidate) |
| `probe2.py` | connection graph, animation stacks/curve nodes/curves, pose targets | `probe2.json` |
| `make_unitsfix.py` | performs the surgery on a mutable parse tree, verifies, writes the candidate | `unitsfix_report.json`, `run_unitsfix2.log` |
| `blender_validate.py` | imports ORIGINAL and CANDIDATE into fresh scenes, compares rest skeleton, rest mesh, and all four animations | `validate_report.json`, `run_validate.log` |
| `blender_measure.py -- <fbx>` | imports one file and prints object scales, every bone's `matrix_local` scale + world head, mesh bbox, actions | `measure_orig.log`, `measure_cand.log`, `measure_w294bak.log` |

---

## 2. The shipped file, measured

`Art/GN_Grandpa_v43.fbx` — **2,393,500 B**, sha256 `83d00cb78aa7e600d12984fd2505c3fc415ba0a7955812b6c7b0a34007cff203`,
FBX version 7400 (`probe_fbx.py`, `raw_probe.json`).

### 2.1 Raw file facts

| What | Value |
|---|---|
| `GlobalSettings.UnitScaleFactor` | **1.0** (with `OriginalUnitScaleFactor = 1.0`); `UpAxis = Y` |
| `GN_Endo` (Null, the armature) | `Lcl Scaling = (100, 100, 100)`, `Lcl Rotation = (-90.000016, 0, 0)`, translation 0 |
| `GN_Grandpa` (Mesh) | `Lcl Scaling = (100, 99.999985, 100)`, `Lcl Rotation = (-90.000016, 0, 0)`, translation ≈0 |
| Bone `Lcl Translation` | **metres**: pelvis `(0, 0.95, 0)`, spine_01 `0.07`, spine_02 `0.161245`, hand.L `0.281114`, foot.L `0.420119` |
| `Geometry.Vertices` | 26,273 verts, `PolygonVertexIndex` 133,797 entries, bbox **z ∈ [0, 1.818651] m** |
| `Pose` (bind) | **26 nodes**, 3×3 basis **98.65–100**, translations already in cm: pelvis `(0,95,0)`, spine_01 `(0,102,0)`, spine_02 `(0,118,2)`, neck `(0,148,5)`, head `(0,158,6)`, hand.L `(22,90,-0.5)`, foot.L `(10,10,3)` |
| Clusters (24) | `TransformLink` basis **98.65–100** with cm translations; `Transform` basis ≈1 with metre translations; `TransformAssociateModel` (24) basis 100, translation 0 |
| Animation | 4 stacks / 4 layers / **300 curve nodes / 900 curves**; `Lcl Translation` curves in **metres** (pelvis `d|Y` first key **0.9499**); the four `GN_Endo` `Lcl Scaling` curve nodes are **constant 100** |

### 2.2 Blender import of the shipped file (default options)

`measure_orig.log`, `run_validate.log`:

| Measure | Value |
|---|---|
| Armature object `GN_Endo` world scale | `(1.00000000, 1.00000000, 1.00000000)` |
| Bone rest scale (`matrix_local` decompose) | **1.0 on every one of the 24 bones**; worst `|scale−1| = 8.94e-07` |
| Bone world heads (cm) | pelvis `(0, 0.000027, 95.000000)` · spine_01 · **spine_02 `(0, −1.999964, 117.999947)`** · head `(0, −5.999960, 158.000064)` · hand.L `(21.999994, 0.500030, 89.999980)` · hand.R `(−21.999994, …)` · foot.L `(10.000000, −2.999997, 9.999994)` · foot.R `(−10.000000, …)` |
| Mesh | 26,273 verts · 41,166 polys · `UVMap` · 23 vertex groups · `ARMATURE` modifier |
| Mesh world bbox | dims **(108.512151, 64.970446, 181.865133) cm**, Z height **181.865133 cm** |
| Actions imported | 4: `GN_Endo|GN_Endo|GN_Charge`, `…|GN_Grab`, `…|GN_Idle`, `…|GN_Walk` |

**The consistent unit interpretation.** The file is a **metres-authored rig wearing a ×100 node
scale, labelled centimetres**: the raw geometry is `z ∈ [0, 1.818651]` m, the node scale ×100
turns each value into the file's declared unit, and the resulting world is 181.87 **cm** tall —
the right size. What is wrong is that the conversion is carried as *node/bone scale*: the bind
`Pose` and cluster `TransformLink` matrices store the ×100 product (basis 100, translations
already in cm), so a consumer that reads them literally gets a correct-sized world on a
**scale-100 skeleton**. Blender hides this by folding the node scale into the object scale:
object scale = node scale × unit conversion = `100 × 0.01 = 1` for the original and `1 × 0.01 =
0.01` for the candidate (`measure_orig.log` vs `measure_cand.log`) — which is why both files
look identical in Blender and only the raw file shows the defect.

### 2.3 One measured discrepancy worth recording

The **w294 backup** (`Art/GN_Grandpa_v43.fbx.w294bak`, 2026-11-11) measures **189.564790 cm**
tall, not 181.865133 cm (`measure_w294bak.log`). The mesh geometry changed between 11-11 and the
shipped 11-22 file. Anything quoted from the w94/w98 era about the mesh's height has to be
re-checked against the file that is actually on disk today.

---

## 3. Mechanism: in the file, and how UE turns it into a scale-100 skeleton

**Not the importer.** UE 5.9's skeletal path:

- `FbxSkeletalMeshImport.cpp:1246-1258` — for every link, the global transform is taken from the
  `Pose` (bind pose) element: `PoseArray[PoseIndex]->GetMatrix(PoseLinkIndex)` →
  `GlobalsPerLink[LinkIndex]`. Fallbacks are the cluster `TransformLink` (`:1278`) and the node's
  evaluated global (`:1288`). All three carry the ~100 basis in this file.
- `FbxSkeletalMeshImport.cpp:1303` — the only post-multiply is
  `FFbxDataConverter::GetJointPostConversionMatrix()`; `FbxMainImport.cpp:1524-1566` shows that is
  the identity unless `bForceFrontXAxis` is set (then a −90/−90 rotation, no scale).
- `FbxSkeletalMeshImport.cpp:1307-1317` — local = `parent⁻¹ · link`; `GetT()/GetQ()/GetS()` of
  that local matrix become the bone's translation/rotation/scale. Basis 100 in, scale 100 out.
- `FbxMainImport.cpp:1573-1578` — unit conversion (`ConvertScene`) runs **only** when
  `bConvertSceneUnit && SystemUnit != cm`. `UnitScaleFactor = 1.0` means the system unit *is* cm,
  so the branch is skipped for this file no matter what the checkbox says. The code's own comment
  (`:1567-1571`): *"The base unit used in both FBX and Unreal is centimeters. So unless the units
  are already in centimeters (ie: scalefactor 1.0) then it needs to be converted."*

So the importer faithfully imports the number the file gives it. The runtime consequence is the
documented Chaos cloth failure: `ChaosClothingSimulationCloth.cpp:1004-1006` (re-measured in
`E:\fortnite\UE_5.9\Engine\Plugins\ChaosCloth\…`) does
`ReferenceSpaceTransform = Mesh->GetReferenceBoneTransform(); … SetScale3D(FVec3(1.f));` — and the
cached path repeats it at `:1294-1297`. The sim frame is rigid while the skeleton is scale 100, so
the 128 infinite-mass pins initialise 100× off-seat (`_staging/w30_CLOTH_NARROW.md:84-97`).

**Answer to the route question:** a corrected FBX is the right and only file-side fix. An
import-option change cannot remove the 100, because the 100 is in the `Pose` matrices, not in any
importer scaling step.

---

## 4. The candidate: `Art/GN_Grandpa_v43_unitsfix.fbx`

**2,422,588 B** (+29,088 B, +1.2 %), sha256
`6adc7b5ee0cfa9dc742133b4cc94570fb2a0b232fb36c6e4c72adb4b6393fd0a`, FBX version 7400.
The array inventory is identical in both files — **4,653 arrays, 4,817,936 decompressed bytes,
same typecodes (`d` 1.945 · `l` 2.322 · `q` 0.358 · `f` 0.194 MB)** — so the size delta is the
zlib compression ratio of the modified values, not a structural change (both files store these
arrays compressed; 4.82 MB of arrays in a ~2.4 MB file).

`make_unitsfix.py` mutates a parsed copy of the tree in place — nothing is regenerated from
scratch, so element order, element count, weights, UVs, polygon indices, normals, tangents,
materials and rotations are carried through untouched. The surgery, with the values it produced
(`run_unitsfix2.log`, `probe_fixed.log`):

| # | What | Original → candidate |
|---|---|---|
| 1 | `GN_Endo` `Lcl Scaling` | `(100,100,100)` → `(1,1,1)` |
| 1 | `GN_Grandpa` `Lcl Scaling` | `(100, 99.999985, 100)` → `(1, 0.99999985, 1)` |
| 2 | 24 bone `Lcl Translation` **×100** | pelvis `(0,0.95,0)` → `(0,95,0)` · spine_02 `(0,0.161245,0)` → `(0,16.1245,2e-06)` · hand.L → `(0,28.111386,0)` · foot.L → `(0,42.011884,0)` |
| 3 | `Geometry.Vertices` **×100** | 26,273 verts, bbox `z ∈ [0, 181.865132]` **cm** |
| 4 | 26 `Pose` matrices: 3×3 **÷100**, translation unchanged | worst candidate `|basis| = 1.000000` |
| 5 | 24 clusters: `Transform` translation **×100** (3×3 unchanged); `TransformLink` 3×3 **÷100**; `TransformAssociateModel` 3×3 **÷100** | candidate `TransformLink` worst `|basis| = 1.000000`; `Transform` basis still unit |
| 6 | Animation: 100 `Lcl Translation` curve nodes + their defaults **×100**; 4 `GN_Endo` `Lcl Scaling` nodes **÷100** | pelvis first `d|Y` = **95.0**; Endo scale values `[1.0 ×12]` |
| — | Rotations, key times, weights, UVs, polygon indices, element order/count | untouched by construction, verified by element-id sequence equality |

`UnitScaleFactor` stays **1.0** — the candidate is honest centimetres, so the declared unit and
the authored data now agree.

---

## 5. Validation

### 5.1 Raw-file checks (`make_unitsfix.py`, `unitsfix_report.json`, `run_unitsfix2.log`)

**17 checks, 17 pass, 0 fail.** The load-bearing ones and their margins:

| Check | Pass | Measured |
|---|---|---|
| `chain_convention_matches_bind_pose_where_unposed` | ✅ | max **0.000029 cm** over root, pelvis, spine_01 and both thighs (the bones that are demonstrably at rest in both the bind `Pose` and the posed `Lcl` set — this also proves the composition convention) |
| `bone_world_heads_match` | ✅ | max `|delta|` **0.000000 cm** over all 24 bones |
| `every_rest_scale_is_1` | ✅ | 0 offenders |
| `pose_matrices_are_orig_with_basis_divided` | ✅ | 0 bad |
| `cluster_matrices_match_planned_transform` | ✅ | 0 bad |
| `mesh_world_bbox_matches` | ✅ | max corner delta **0.000000 cm** |
| `reparse_version` / `model_count` / `vertex_count` | ✅ | 7400; 26 vs 26; 26,273 |
| `no_node_scale_above_10` | ✅ | `[]` |
| `bone_translations_are_cm` | ✅ | max `|Lcl Translation|` = **95.000** |
| `pose_basis_scale_1` | ✅ | worst `|basis|` = **1.000000** |
| `cluster_transformlink_scale_1` | ✅ | worst `|basis|` = **1.000000** |
| `cluster_transform_basis_still_unit` | ✅ | worst `|basis|` = **1.000000** |
| `animation_pelvis_Y_is_cm` | ✅ | **95.0** |
| `endo_animated_scale_is_1` | ✅ | `[1.0 ×12]` |
| `element_id_sequence_identical` | ✅ | the whole element id sequence matches the original |

### 5.2 Blender re-import of ORIGINAL vs CANDIDATE (`blender_validate.py`, `validate_report.json`, `run_validate.log`)

Both files imported into fresh scenes with default options; everything compared in world space.

**Structure** — all pass: 24 bones with identical names; 26,273 verts; 41,166 polys; `UVMap`;
23 vertex groups; `ARMATURE` modifier present; the same 4 action names.

**Rest skeleton** (the task's landmark requirement, in cm):

| Landmark | Original | Candidate | Delta |
|---|---|---|---|
| pelvis | `(0.0000, 0.0000, 95.0000)` | `(0.0000, 0.0000, 95.0000)` | 0.000000 |
| spine_02 | `(0.0000, −2.0000, 117.9999)` | `(0.0000, −2.0000, 118.0000)` | 0.000024 |
| head | `(0.0000, −6.0000, 158.0001)` | `(0.0000, −6.0000, 158.0000)` | 0.000036 |
| hand.L | `(22.0000, 0.5000, 90.0000)` | `(22.0000, 0.5000, 90.0000)` | 0.000006 |
| hand.R | `(−22.0000, 0.5000, 90.0000)` | `(−22.0000, 0.5000, 90.0000)` | 0.000006 |
| foot.L | `(10.0000, −3.0000, 10.0000)` | `(10.0000, −3.0000, 10.0000)` | 0.000009 |
| foot.R | `(−10.0000, −3.0000, 10.0000)` | `(−10.0000, −3.0000, 10.0000)` | 0.000009 |

`landmark_heads_match_0.01cm` — **max 0.000036 cm**; `all_bone_heads_match_0.01cm` — same.
Candidate bone rest scale 1.0, worst `|scale−1| = 1.19e-06`. ⚠ Blender normalises the node scale
for *both* files, so that row is **non-discriminating** — the discriminating evidence is the raw
file (5.1) and the UE source path (3). It is recorded because the task asked for it.

**Mesh** — `mesh_raw_bbox_dims_match_0.01cm` **0.000012 cm**; `mesh_evaluated_bbox_dims_match_0.01cm`
**0.000053 cm**. Both files: dims `(108.5122, 64.9704, 181.8651)` cm, Z height 181.8651 cm.

**Animation** — `action_names_equal`; per-action frame sets equal (`[1,45]` Charge, `[1,24]` Grab,
`[1,90]` Idle, `[1,40]` Walk, sampled at start/mid/end). The evaluated (skinned) mesh was compared
vertex-by-vertex at every sampled frame:

| Action | Mesh motion in the clip | Worst frame delta |
|---|---|---|
| `GN_Charge` | 51.286 cm | **0.000133 cm** |
| `GN_Grab` | 101.846 cm | 0.000111 cm |
| `GN_Idle` | 13.554 cm | 0.000103 cm |
| `GN_Walk` | 77.971 cm | 0.000109 cm |

`every_action_moves_the_mesh` passes — each action genuinely deforms the mesh in both files, so
the comparison is not vacuous.

**Bottom line: the candidate is a faithful world-space equivalent of the shipped file with every
node/bone/Pose/cluster scale at 1 and every translation in centimetres.**

---

## 6. Is the candidate the right route?

Yes, for the reason in section 3: the 100 is file content — two `Lcl Scaling` records, a body of
metre-authored data under a cm declaration, and pose/cluster matrices carrying the product — and
UE reads the pose matrices nearly verbatim. Nothing in the import dialog can subtract it; a
project-side workaround (compensating component scale, as the code's derived mesh scale does
today) treats the symptom and leaves the cloth reference frame wrong.

What the candidate does **not** do: it does not change any world-space geometry. If some other
pipeline has been silently compensating for the 100 (e.g. a hand-typed scale somewhere in an
asset), that compensation must be re-checked when the skeleton arrives at scale 1.

---

## 7. What the editor lane must do next (UE side — all UNVERIFIED by this lane)

1. **Back up** the current `/Game/GN_Character/GN_Grandpa_v43` skeletal mesh, its skeleton, the
   four animation sequences and `CA_GN_Cloak` before touching them.
2. **Import `Art/GN_Grandpa_v43_unitsfix.fbx`** in UE 5.9. Keep the import dialog at its defaults:
   - `Convert Scene` **ON**, `Convert Scene Unit` **ON** (both are no-ops for a file that declares
     cm — section 3),
   - `Import Uniform Scale` **1.0** (this is the one value that *would* rescale everything; do not
     use it to "fix" anything),
   - `Force Front X Axis` **OFF** unless the previous import had it on (it changes joint
     orientation, not scale),
   - `Transform Vertex to Absolute` **OFF**, `Bake Pivot in Vertex` **OFF** (defaults).
   Replace the existing asset, or import fresh and repoint the one hard-coded path
   `GNThreat.cpp:1171-1172` (`/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43`, re-measured at
   HEAD this session) plus the `SetSkeletalMesh` call at `:1191`.
3. **Verify the imported skeleton before anything else:** bone local scale should be **1.0**
   (previously 100), bone positions unchanged (pelvis 95 cm, spine_02 118 cm, head 158 cm). The
   runtime receipt to demand from a PIE run is `spine02 s=(1,1,1)` (w30 recorded
   `s=(100,100,100)`).
4. **Reimport the four animation sequences from the same corrected FBX.** Their translation curves
   changed ×100 and the `GN_Endo` scale curves ÷100; keeping the old sequences against the new
   skeleton is untested and unnecessary.
5. **Re-bind / re-derive the cloak.** `CA_GN_Cloak`'s reference-bone transform changes with the
   skeleton. Re-run the constraint authoring
   (`GNClothCollectionAuthor::ApplySimulationConstraints`, the E1 repair) if the asset must be
   rebuilt, and keep `GrandpaNight.Cloth.SimConstraintsAreAuthored` green. Whether the existing
   cloth asset survives a skeleton ref-pose change is **UNVERIFIED**.
6. **Check the derived mesh scale line.** `GNThreat.cpp:1275-1296` derives the component scale
   from `GetBounds()` and the capsule (now 196 cm, `InitCapsuleSize(44, 98)`). The old asset
   measured 325.1 cm (w98 receipt line 57-58), giving 196/325.1 = 0.60289. The candidate's
   geometry is **181.865 cm** in Blender, so a successful reimport should log a mesh height near
   **181.9 cm** and derive a factor near **1.0775**, not 1.0. That is still correct by
   construction — the gate is rendered height 180–205 cm and `|rendered − capsule| ≤ 1.0 cm`
   (`Tests/GNNThreatCollisionTests.cpp:1510`, re-measured at HEAD; the w98 pointer `:1421` is
   stale) — but **w98's "a correct reimport yields 1.0" does not hold for this file**, because
   the mesh itself is 181.87 cm, not 192/196. Do not chase 1.0.
7. **Why the old asset measures 325.1 cm is UNVERIFIED and cannot be explained by the file on
   disk.** Neither the shipped FBX (181.865 cm) nor its 11-11 backup (189.565 cm) is 325.1 cm in
   Blender; the ratio to either is ~1.7–1.8, and the asset may have been imported from a
   different file or with non-default options. Re-measure after the reimport; do not inherit the
   number.
8. **Then the usual gates:** full suite via `_staging/run_suite.ps1`, the eyes-bar framing test,
   and the cloth span diagnostic.

---

## 8. UNVERIFIED / open items

| Item | Status |
|---|---|
| UE 5.9 actually imports the candidate with bone scale 1 and the same world positions | **UNVERIFIED** — engine-source reasoning only (section 3); needs the reimport + PIE `spine02 s=(1,1,1)` |
| The reimported skeletal mesh's `GetBounds()` height (~181.9 cm expected) and the derived component scale (~1.0775 expected) | **UNVERIFIED** — editor-lane measurement |
| `CA_GN_Cloak` survives / needs re-authoring after the skeleton change | **UNVERIFIED** |
| The four animation sequences rebake cleanly from the candidate | **UNVERIFIED** |
| Origin of the 325.1 cm `GetBounds()` figure in the current Content asset | **UNVERIFIED** — not reproducible from either FBX on disk by geometry alone |
| w98's "correct reimport yields 1.0" | **Refuted for this file by measurement** — the mesh is 181.865 cm (section 2.2 / 5.2); the derivation will land ≈1.0775 and still hit the 196 cm capsule exactly |

---

## 9. Reproduce

```
cd E:\GNight\_staging\blender_grandpa_units
# raw facts
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I probe_fbx.py
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I probe_fbx.py E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx raw_probe_fixed.json
# build + raw verification (writes Art/GN_Grandpa_v43_unitsfix.fbx)
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I make_unitsfix.py
# Blender re-import validation
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 2 --python blender_validate.py
# before/after measurement
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 2 --python blender_measure.py -- E:/GNight/Art/GN_Grandpa_v43.fbx
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 2 --python blender_measure.py -- E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx
```

Engine sources read for section 3 (UE 5.9, `E:\fortnite\UE_5.9`):

- `Engine/Source/Editor/UnrealEd/Private/Fbx/FbxSkeletalMeshImport.cpp` — `:1246-1258` (Pose →
  bone globals), `:1278` (TransformLink fallback), `:1303` (joint post-conversion), `:1307-1317`
  (local = parent⁻¹·link, `GetS()`), `:320`/`:565` (vertex path, `MeshMatrix`),
  `Engine/Source/Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp:2057-2096` (`ComputeTotalMatrix`).
- `Engine/Source/Editor/UnrealEd/Private/Fbx/FbxMainImport.cpp` — `:1524-1566`
  (`JointOrientationMatrix` identity unless `bForceFrontXAxis`), `:1567-1578` (unit conversion
  skipped when the system unit is already cm), `:2738` (`ImportUniformScale`).
- `Engine/Plugins/ChaosCloth/Source/ChaosCloth/Private/ChaosCloth/ChaosClothingSimulationCloth.cpp`
  — `:1004-1006` and `:1294-1297` (`ReferenceSpaceTransform.SetScale3D(FVec3(1.f))`).
- `Source/GrandpaNight/GNThreat.cpp` — `:871-889` (capsule + derivation comment), `:1275-1296`
  (derived component scale and Z origin).
