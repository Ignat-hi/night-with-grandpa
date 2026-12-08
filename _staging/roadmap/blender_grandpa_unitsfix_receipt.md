# Grandpa FBX units fix — independent re-verification and candidate (2026-12-07)

**Lane:** Blender-only (no UE editor, no UBT, no Content/ writes, no git writes).
**Mission:** determine by measurement whether `Art/GN_Grandpa_v43.fbx` can be re-exported so a
UE 5.9 import yields **bone scales of 1.0** at the current world height (~181.9 cm); produce a
candidate and the exact import settings, or prove it cannot be done.

**Verdict up front:**

1. **Yes — file-side, and the factor is exactly where the prior receipt said.** The shipped file
   declares centimetres (`GlobalSettings.UnitScaleFactor = 1.0`) while the model is authored in
   metres and converted by an explicit `Lcl Scaling = (100,100,100)` on `GN_Endo`; the bind
   `Pose` and cluster `TransformLink` matrices carry the ×100 in their 3×3 part with translations
   already in cm. UE 5.9's skeletal importer builds bone globals straight from the bind `Pose`
   (`FbxSkeletalMeshImport.cpp:1246-1258`), takes `local = parent⁻¹·link` and `GetS()` as the bone
   scale (`:1307-1317`). No import checkbox removes it: unit conversion is skipped when the file's
   system unit is already cm (`FbxMainImport.cpp:1573-1576`).
2. **The candidate was rebuilt from the original in this lane and is byte-identical to the prior
   candidate** — sha256 `6adc7b5e…` for both. The mutation is deterministic; the prior artifact is
   exactly the shipped file plus the documented unit bake, nothing else.
3. **Correction to the prior receipt's wording (affects the UE acceptance check): only the root
   bone's *local* scale is 100. Every child bone's local scale is already 1.0; it is the
   *composed* (component-space) scale that is 100 everywhere, via inheritance.** That is exactly
   what the runtime log `spine02 s=(100,100,100)` measures. So the UE-side gate must read the
   **component-space transform** (or the root bone's local scale), not a child bone's local scale —
   a child's local scale reads 1.0 even in the broken asset.
4. **UE-side import result is UNVERIFIED by this lane** (engine-source reasoning plus raw-file
   measurement only). The candidate, the import recipe, and the acceptance criteria are below.

---

## 1. Environment

| | |
|---|---|
| Blender | **5.2.1 LTS**, hash `9e2066aef7ef`, built 2026-08-25 — `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --version` |
| Headless runs | `blender.exe -b --factory-startup --python-exit-code 2 --python <script>` |
| Raw-FBX scripts | run with Blender's bundled Python (`…\5.2\python\bin\python.exe -I`) for consistency |
| Work dir | `_staging/art/grandpa_unitsfix/` (all scripts, logs, candidate) |
| Shipped file | `Art/GN_Grandpa_v43.fbx`, 2,393,500 B, sha256 `83d00cb78aa7e600d12984fd2505c3fc415ba0a7955812b6c7b0a34007cff203`, git blob `8e1d86a0…` == `HEAD:Art/GN_Grandpa_v43.fbx` — **untouched** (verified before and after) |

Two independent instruments:

- `fbxprobe2.py` — **written in this lane**, a minimal binary-FBX reader (stdlib only, no Blender
  addon code, no numpy). It extracts the raw facts and **simulates UE's reference-skeleton
  algorithm** on the file: `global = Pose matrix`; `local = parent_global⁻¹ · child_global`
  (root: `local = global`); bone scale = row lengths of the 3×3 part (`FbxAMatrix::GetS()`).
- Blender's own FBX importer — a second, independent consumer. Re-imports both files into fresh
  scenes and compares world-space results.

Reproduce:

```
cd E:\GNight\_staging\art\grandpa_unitsfix
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I fbxprobe2.py E:/GNight/Art/GN_Grandpa_v43.fbx probe_orig.json
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I fbxprobe2.py E:/GNight/_staging/art/grandpa_unitsfix/GN_Grandpa_v43_unitsfix.fbx probe_my_candidate.json
"C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -I make_unitsfix.py
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 2 --python blender_validate.py
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python-exit-code 2 --python blender_globalscale.py
```

---

## 2. Raw measurements, original vs candidate

All numbers below from `fbxprobe2.py` (`probe_orig.json`, `probe_my_candidate.json`); the two files
were parsed by the same instrument in the same session.

| Measurement | Original | Candidate |
|---|---|---|
| Size / sha256 | 2,393,500 B / `83d00cb7…` | 2,422,588 B / `6adc7b5e…` |
| `UnitScaleFactor` / `OriginalUnitScaleFactor` | 1.0 / 1.0 (declares **cm**) | 1.0 / 1.0 |
| `GN_Endo` (Null) `Lcl Scaling` | **(100, 100, 100)** | **(1, 1, 1)** |
| `GN_Grandpa` (Mesh) `Lcl Scaling` | (100, 99.999985, 100) | (1, 0.99999985, 1) |
| Pose nodes / entries | 26 / 26 | 26 / 26 |
| Pose 3×3 max-abs element set | **98.651 … 100** (a 100×rotation) | **0.987 … 1.0** (a rotation) |
| UE-sim **root** bone local scale | **100.000, 100.000, 100.000** | **1.000, 1.000, 1.000** |
| UE-sim child bones local scale | 1.000 on all 23 | 1.000 on all 23 |
| UE-sim **spine_02 composed** scale | **100.000, 100.000, 100.000** | **1.000, 1.000, 1.000** |
| Max local-translation delta, all 24 bones | — | **0.000000000 cm** |
| Geometry vertices / polygon indices | 26,273 / 133,797 | 26,273 / 133,797 |
| Raw vertex bbox (Z) | [0, 1.818651] **m** | [0, 181.865132] **cm** |
| Mesh world dims through the Lcl chain | (108.512151, 181.865150, 64.970499) | (108.512151, 181.865150, 64.970499) |
| Cluster `TransformLink` 3×3 max-abs | 98.651 … 100 | 0.987 … 1.0 |
| Cluster `Transform` 3×3 max-abs | 0.987 … 0.997 (rotation) | 0.987 … 0.997 |
| Cluster `TransformAssociateModel` 3×3 | 100.0 | 1.0 |
| Animation stacks / layers / curve nodes / curves | 4 / 4 / 300 / 900 | 4 / 4 / 300 / 900 |
| Pelvis `Lcl Translation` first key `d|Y` | 0.949999988 (**m**) | 95.0 (**cm**) |
| `GN_Endo` animated `Lcl Scaling` defaults | 100.0 ×12 | 1.0 ×12 |

**Armature and root transform (Blender import, measured for both files):** scene units `METRIC`,
`scale_length=1.0`; armature object location `(0,0,0)`, rotation `(0,0,0)` (the file's −90° X on
`GN_Endo` is folded into the imported data), object scale `(1,1,1)` for the original vs
`(0.01,0.01,0.01)` for the candidate (a cm-declared file in a metre DCC — both give the same world
geometry). Root bone local: head `(0,0,0)`, rotation `+90° X`, scale `(1,1,1)` in both files.

**Factor location, one line:** a ×100 carried as node scale on `GN_Endo`/`GN_Grandpa` plus the
already-cm translations in the bind `Pose` and cluster `TransformLink` 3×3 parts, in a file whose
header declares cm (`UnitScaleFactor = 1.0`) — i.e. the metre→cm conversion is stored as scale
instead of being baked into cm data.

**The composition, stated exactly** (this is the correction in point 3):

- root bone: `local = Pose(root)` → 3×3 row lengths = **100**.
- every child: `local = Pose(parent)⁻¹ · Pose(child)`; the ×100 cancels between parent and child,
  so the **local** scale is **1.0** and the transcription into UE's `RefBonePose` is 1.0.
- every bone's **composed** transform inherits the root's 100 → **100 for all**, which is what the
  runtime measured as `spine02 s=(100,100,100)` (`_staging/w30_CLOTH_NARROW.md:79-97`).
- The candidate removes it at the root (Pose 3×3 ÷100 for all 26 nodes; node scale → 1), keeps all
  translations in cm, so root local = 1 and every composed scale = 1.

**Per-bone scale table** — the bone-scale answer, from `fbxprobe2.py` implementing UE's documented
algorithm (`GetS()` of `parent⁻¹·link` for the local, `GetS()` of the Pose global for the composed):

| Bone | shipped local | candidate local | shipped composed | candidate composed |
|---|---|---|---|---|
| `clavicle.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `clavicle.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `fingers.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `fingers.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `foot.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `foot.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `forearm.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `forearm.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `hand.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `hand.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `head` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `jaw` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `neck` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `pelvis` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `root` (**root**) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `shin.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `shin.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `spine_01` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `spine_02` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `spine_03` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `thigh.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `thigh.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `upperarm.L` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |
| `upperarm.R` | (1.000, 1.000, 1.000) | (1.000, 1.000, 1.000) | (100.000, 100.000, 100.000) | (1.000, 1.000, 1.000) |

Worst deviations: shipped composed from 100 = **0.000240** (float noise in the stored 100 matrices);
candidate composed from 1 = **0.000002401**; shipped child-bone local from 1 = **0.000002** (the root
is the only local 100); candidate all-bone local from 1 = **0.000002254**. Plainly: the shipped file
gives **100 at the root's local rest pose and 100 composed on every bone**; the candidate gives
**1.0 everywhere, local and composed** — the 100× bone TRS is gone, not merely moved.

### 2.1 Importer-level uniform scale cannot remove it

`blender_globalscale.py` imported the shipped file with `global_scale` 1.0, 0.01 and 100.0
(`globalscale_run.log`). Scene units `METRIC`, `scale_length=1.0` in all three; the armature world
scale and mesh world height scale **linearly** with the option — 181.865133 / 1.818651 /
18186.512845 cm — while every bone's rest scale stays 1.0 in Blender at all three settings
(non-discriminating, because Blender folds the node scale into the object scale). This is the
Blender-side confirmation of the UE source read in §5: a uniform import scale changes the world
size, not the per-bone data in the bind matrices, so no import option can substitute for the file
fix. `Import Uniform Scale` must stay at 1.0.

---

## 3. Candidate

| | |
|---|---|
| Path | `E:\GNight\_staging\art\grandpa_unitsfix\GN_Grandpa_v43_unitsfix.fbx` |
| Size / sha256 | **2,422,588 B** / **`6adc7b5ee0cfa9dc742133b4cc94570fb2a0b232fb36c6e4c72adb4b6393fd0a`** |
| Reproducibility | rebuilt from `Art/GN_Grandpa_v43.fbx` this session using a copy of the prior lane's surgery script with only the output paths changed (`make_unitsfix.py:80-82`); output is **byte-identical** to the prior `Art/GN_Grandpa_v43_unitsfix.fbx` (same sha256) |
| World height | **181.8651 cm**, identical to the shipped file (max corner delta **0.000000 cm** in the raw invariant check) |
| Structure | 24 bones, same names; 26,273 verts; 41,166 polys; `UVMap`; 23 vertex groups; `ARMATURE` modifier; 4 actions — all identical |

Surgery (unchanged from the prior lane, re-run and re-verified here): `GN_Endo`/`GN_Grandpa`
`Lcl Scaling` ÷100; 24 bone `Lcl Translation` ×100; `Geometry.Vertices` ×100; 26 `Pose` matrices
3×3 ÷100 (translations untouched); 24 clusters `Transform` translation ×100, `TransformLink` 3×3
÷100, `TransformAssociateModel` 3×3 ÷100; 100 animation translation curve nodes + defaults ×100;
4 `GN_Endo` scale curve nodes ÷100. `UnitScaleFactor` stays 1.0 — data and declaration now agree.
Build checks: **0 failed** (`unitsfix_run.log`: convention agreement 0.000029 cm on unposed bones,
bone world heads 0.000000 cm, node scales all 1, pose/cluster basis 1.000000, pelvis key 95.0 cm,
Endo animated scale 1.0 ×12, element-id sequence identical).

---

## 4. Blender re-import verification (independent consumer)

`blender_validate.py` imported ORIGINAL and CANDIDATE into fresh default scenes and compared
world-space results (`validate_run.log`, `validate_report.json`). **0 checks failed.** The same
comparator was then run against the **exact `Art/GN_Grandpa_v43_unitsfix.fbx`** file
(`blender_validate_artcand.py`, `validate_artcand_run.log`, `validate_report_artcand.json`) and
reproduced every number below identically — it is byte-identical to the candidate in
`_staging/art/grandpa_unitsfix/` (same sha256).

| Check | Result |
|---|---|
| bone count / names / verts / polys / UV / vertex groups | identical (24 / same / 26,273 / 41,166 / `UVMap` / 23) |
| max bone-head delta, all 24 bones | **0.000036 cm** (head) |
| raw mesh bbox dim delta | **0.000012 cm** |
| evaluated (post-modifier) bbox dim delta | **0.000053 cm** |
| action names + sampled frame sets | identical |
| worst skinned-vertex delta, all 4 actions × 3 frames | **0.000133 cm** (Charge frame 45) |
| every action moves the mesh (non-vacuous) | yes — Charge 51.286 cm, Grab 101.846, Idle 13.554, Walk 77.971 |
| candidate bone rest scale in Blender | 1.0, worst `|s−1| = 1.19e-06` — **non-discriminating**: Blender normalises both files |

Mesh height, both files: **181.8651 cm** (dims `(108.5122, 64.9704, 181.8651)` cm).

Blender object scales differ as expected and are **not** a defect: the original imports with
armature object scale 1.0 (node 100 × cm→m 0.01) and the candidate with 0.01 (node 1 × 0.01).
Both produce the same world geometry; UE has no such object-scale layer — it reads cm natively
and the skeleton's root bone scale is the discriminator (point 3).

---

## 5. Exact UE 5.9 import settings

Import `GN_Grandpa_v43_unitsfix.fbx` as a **Skeletal Mesh**. Use the dialog defaults — the values
below are the 5.9 constructor defaults, re-read in this session:

| Option | Value | Source |
|---|---|---|
| **Import Uniform Scale** | **1.0** — do not change; this is the only option that would rescale the rig | `FbxAssetImportData.cpp:22` |
| Convert Scene | **ON** (default) | `FbxAssetImportData.cpp:23` |
| Convert Scene Unit | default (`false`); **either value is a no-op for this file** | `FbxAssetImportData.cpp:25`; `FbxMainImport.cpp:1573-1576` (skipped when system unit is cm; `UnitScaleFactor = 1.0`) |
| Force Front X Axis | **OFF** (default) | `FbxAssetImportData.cpp:24` |
| Use T0 As Ref Pose | **OFF** (not set in the skeletal constructor → false), so the bind `Pose` matrices are used — the path measured here | `FbxSkeletalMeshImportData.cpp:11-20`; `FbxSkeletalMeshImportData.h:71-73`; `FbxSkeletalMeshImport.cpp:1449,1453` |
| Transform Vertex To Absolute | irrelevant for a non-scene skeletal import | `FbxSkeletalMeshImportData.cpp:15` (default true), used only in the scene-import branch `FbxSkeletalMeshImport.cpp:1395` |
| Bake Pivot In Vertex | **OFF** (default) | `FbxSkeletalMeshImportData.cpp:16` |

Then **reimport the four animation sequences from the same FBX** — their translation curves are now
cm (100× the old metres) and the `GN_Endo` scale curves are 1.0; keeping the old sequences against
the new skeleton is untested. Then re-bind/re-derive the cloak (the cloth reference-bone transform
changes with the skeleton).

**Acceptance gate (corrected):** the readout that proves the fix is the **component-space/composed**
transform — `spine02` composed scale `(1,1,1)` — or equivalently the **root bone's local scale**
`(1,1,1)`. A child bone's *local* scale reads 1.0 even in the broken asset and cannot discriminate.
Mesh rendered height should be ≈181.9 cm and the derived component scale from
`GNThreat.cpp:1275-1296` should become `196 / 181.865 = 1.0777` (using the rounded 181.9 gives the
"1.0775" in the brief). That is correct by construction — the mesh is 181.9 cm, not 196; do not
chase a component scale of 1.0.

---

## 6. Brief step 6 — the optional second candidate

**Not produced, by design, and here is why.** The primary candidate already has `GN_Endo` at
object/node scale **1.0**; the 1.0777 in UE is **not a units residue** — it is the capsule-vs-mesh
ratio (196 cm capsule / 181.9 cm mesh) that `GNThreat.cpp` derives at runtime and applies. A
"second candidate" could only make that factor 1.0 by pre-scaling the whole rig to 196 cm, which is
a pure uniform scale of the same data (functionally identical at runtime, since the component scale
multiplies the same mesh). It would also move the authoring height away from the source asset and
the cloak sim mesh authored against it. If the UE lane explicitly wants component scale 1.0, the
same surgery with every position-like value (vertices, bone Lcl translations, Pose translations,
cluster translations, animation translation curves) multiplied by 1.07772 produces it; say so and
it can be built and verified the same way.

---

## 7. UNVERIFIED (only a UE import can prove these)

| Item | Status |
|---|---|
| UE 5.9 actually imports the candidate with root local bone scale 1 and composed scales 1 | **UNVERIFIED** — engine-source reasoning + raw-file simulation; needs the reimport and the component-space `spine02` reading |
| Imported mesh `GetBounds()` height (~181.9 cm) and the derived component scale (~1.0777) | **UNVERIFIED** — editor-lane measurement |
| The four animation sequences rebake cleanly from the candidate | **UNVERIFIED** |
| `CA_GN_Cloak` survives / needs re-authoring after the skeleton ref-pose change | **UNVERIFIED** |
| Origin of the 325.1 cm `GetBounds()` figure in the current Content asset | **UNVERIFIED** — not reproducible from either FBX on disk (w294 backup measures 189.565 cm; shipped 181.865 cm) |
| Whether the project has any hand-typed compensating scale that assumed the ×100 skeleton | **UNVERIFIED** — must be re-checked when the skeleton arrives at scale 1 |

---

## 8. What this lane did NOT touch

- `Art/GN_Grandpa_v43.fbx` — read only; sha256 and git blob unchanged (verified before and after).
- `Art/GN_Grandpa_v43_unitsfix.fbx` — read only; not written by this lane (mtime still 15:11).
- No UE editor, UBT, cook, Content/, Config/, or git writes. Outputs are confined to
  `_staging/art/grandpa_unitsfix/` and this receipt in `_staging/roadmap/`.
