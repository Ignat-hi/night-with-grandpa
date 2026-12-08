# Units-fix import — editor runbook

**Target artifact:** `E:\GNight\Art\GN_Grandpa_v43_unitsfix.fbx`
**Candidate sha256:** `6ADC7B5EE0CFA9DC742133B4CC94570FB2A0B232FB36C6E4C72ADB4B6393FD0A` (2,422,588 B)
**Evidence base:** `E:\GNight\_staging\roadmap\blender_grandpa_unitsfix_receipt.md` §2-§5. This
runbook **cross-references** that receipt and does not re-derive its numbers. The file-side facts
(24 bones, root local 100 shipped / 1.0 candidate, composed 100 / 1.0, mesh height 181.8651 cm)
were measured in Blender and by a stdlib FBX parser; **every UE-side number below is UNVERIFIED
until this runbook has been executed.**

**Lane limits for the lane that executes this:** this document is read-only input. The executor
owns `Content/GN_Character/` for the duration of the run, `_staging/unitsfix_*`, and nothing else.
No `Source/`, no `Config/`, no `Art/` writes, no commit unless the orchestrator asks.

---

## 0. What this run proves

The shipped FBX stores the metre→cm conversion as a scale on the armature root instead of baking
it into cm data. UE reads the bind `Pose` matrices nearly verbatim, so the imported **skeleton**
carries a **root-local scale of 100** and a **composed scale of 100 on all 24 bones**; the Chaos
cloth then strips the reference-bone scale to 1 while the pins were authored against 100, which is
the measured cloth defect (`_staging/w30_CLOTH_NARROW.md`). The candidate bakes the conversion into
the data: root local 1.0, composed 1.0 on every bone, geometry unchanged at 181.8651 cm.

**Success = all of:**

| Probe | Gate |
|---|---|
| P1 | Skeleton asset `root` local scale ≈ `(1,1,1)` |
| P2 | All 24 skeleton ref-pose bones: local ≈ 1.0 **and** composed ≈ 1.0 |
| P3 | Mesh asset `GetBounds()` height = 181.8651 cm ± 0.1 |
| P4 | Runtime log `threat mesh scale 1.0777` (196 / 181.8651), not 1.0 and not 0.59/0.60 |
| P5 | Suite diagnostic `runtime spine02: s=(1.00,1.00,1.00)` |
| G1-G5 | §6 non-regression gates |

**Stop-and-roll-back conditions** (do not improvise past any of these):

1. The pre-import probe does **not** show `root` local ≈ `(100,100,100)`. The premise of the lane
   is then wrong (the skeleton has already been refreshed, or a different asset is loaded) — stop
   and report; do not import.
2. `mesh.update_skeleton_reference_pose` is reported `refused:` by the import script. Without it
   the mesh is fixed and the **shared skeleton stays at 100**, which is the exact divergence the
   cloth author reads from both (`GNClothCollectionAuthor.cpp:7262`, `:7339`). Stop and report —
   the fallback is the Skeleton Editor command in §3.4, not a blind import.
3. A modal dialog appears (e.g. "FAILED TO MERGE BONES"). The hierarchy is unchanged, so the
   merge must succeed silently; a dialog means the file or the skeleton is not what this runbook
   assumes. Kill the editor and roll back.
4. Any rename/delete in §3.3 returns false, or a new animation asset is not found.
5. Any probe or gate fails after an import.

---

## 1. Preconditions

1. **Build green.** The editor must be opened only on a build whose `Result: Succeeded` is on
   record for the exact source tree (`AGENTS.md` §2.3). UBT must not run while an editor is open.
2. **No editor running.** Kill `UnrealEditor` / `UnrealEditor-Cmd`, wait 6 s.
3. **Autosave restore disarmed.** `Saved\Autosaves\PackageRestoreData.json` — rewrite
   `"RestoreEnabled": true` to `false`, exactly as `_staging/w99_e1_clothfix_go.ps1:16-21` does.
   The editor's restore dialog steals the first ticks and has wedged scripted boots.
4. **Candidate hash.** `Get-FileHash 'E:\GNight\Art\GN_Grandpa_v43_unitsfix.fbx' -Algorithm SHA256`
   must be `6ADC7B5E…3FD0A`. Do not proceed on any other bytes.
5. **Shipped FBX untouched.** `Art\GN_Grandpa_v43.fbx` is read-only input for this lane; its
   sha256 is `83D00CB7…FF203` and it is the rollback source of last resort (§4.3). It must not be
   moved, renamed, or re-exported.
6. **Backups + hash manifest** (§4.1) are on disk **before** the first import. This is not
   optional: the working tree carries an uncommitted repair (§4.2).

---

## 2. Exact import settings

These are the UE 5.9 defaults (re-read from engine source), **plus one non-default that this lane
adds and the prior receipt did not list** because it is an asset-side option rather than a
file-side one. Do not change anything else; in particular `Import Uniform Scale` is the only
control that would rescale the whole rig and it must stay 1.0.

| Option | Value | 5.9 source |
|---|---|---|
| **Import Uniform Scale** | **1.0** | `FbxAssetImportData.cpp:22` |
| Convert Scene | **ON** (default) | `FbxAssetImportData.cpp:23` |
| Convert Scene Unit | default (`false`); a **no-op** for this file — the unit conversion block is skipped when the file's system unit is already cm (`UnitScaleFactor = 1.0`) | `FbxAssetImportData.cpp:25`; `FbxMainImport.cpp:1573-1576` |
| Force Front X Axis | **OFF** (default) | `FbxAssetImportData.cpp:24` |
| Use T0 As Ref Pose | **OFF** — so the bind `Pose` matrices are used, which is the path the receipt measured | `FbxSkeletalMeshImportData.cpp:11-20`; `.h:71-73`; `FbxSkeletalMeshImport.cpp:1449,1453` |
| Transform Vertex To Absolute | irrelevant for a non-scene skeletal import (only used in the scene-import branch) | `FbxSkeletalMeshImportData.cpp:15`; `FbxSkeletalMeshImport.cpp:1395` |
| Bake Pivot In Vertex | **OFF** (default) | `FbxSkeletalMeshImportData.cpp:16` |
| **Update Skeleton Reference Pose** | **TRUE — set explicitly, do not trust the default** | declared `FbxSkeletalMeshImportData.h:67-69`; not initialized in the constructor `FbxSkeletalMeshImportData.cpp:11-20`; copied into the importer at `FbxMainImport.cpp:492`; **gates the shared-skeleton refresh at `FbxSkeletalMeshImport.cpp:2285-2287`** |

Why the last row is load-bearing, in one paragraph: the skeletal importer **always** rebuilds the
**mesh asset's** own reference pose, but it updates the **shared Skeleton asset's** reference pose
only inside the `else` branch of the merge at `FbxSkeletalMeshImport.cpp:2282-2289`, and only when
`ImportOptions->SkeletonForAnimation && ImportOptions->bUpdateSkeletonReferencePose`. The merge
itself (`USkeleton::MergeBonesToBoneTree`, `Skeleton.cpp:917-1118`) **adds missing bones, fixes
parents and case-only renames — it does not refresh an existing bone's transform**. So without this
flag the run produces a 1.0 mesh skeleton and a still-100 shared skeleton, i.e. it looks fixed in
the mesh viewer and fails in the cloth. `USkeleton::UpdateReferencePoseFromMesh`
(`Skeleton.cpp:883-900`) is the call that copies every same-named bone's ref pose across.

Task-level settings (all measured in this project):

| `AssetImportTask` field | Value | Precedent |
|---|---|---|
| `filename` | `E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx` | — |
| `destination_path` | `/Game/GN_Character` | `w116_reimport.py:38` |
| `destination_name` | `GN_Grandpa_v43` — **same name is what makes this a reimport of the existing asset rather than a new one** | `w116_reimport.py:111-114` |
| `replace_existing` | `True` | `w116_reimport.py:113` |
| `replace_existing_settings` | `True` | `w94_anims.py:56` |
| `automated` | `True` | `w116_reimport.py:110` |
| `save` | `True` | `w116_reimport.py:114` |
| `options.skeleton` | the **existing** `/Game/GN_Character/GN_Grandpa_Skeleton` | `w116_reimport.py:128` |
| `options.create_physics_asset` | `False` | `w116_reimport.py:129` |

`RestoreExistingSkelMeshData` (`FbxSkeletalMeshImport.cpp:2174-2179`) restores the existing asset's
materials and physics pointer across a reimport; the scripts still verify and re-assign them from
the recorded pre-state (§3.3), because w94 measured them being dropped on its import.

---

## 3. Reimport order and exact asset paths

### 3.0 Asset paths (all under `Content/GN_Character/`)

| Asset | Object path | File |
|---|---|---|
| Skeletal mesh | `/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43` | `GN_Grandpa_v43.uasset` |
| Shared skeleton | `/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton` | `GN_Grandpa_Skeleton.uasset` |
| AnimSequence ×4 | `/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge` / `…_Grab` / `…_Idle` / `…_Walk` | matching `.uasset` |
| Chaos cloak | `/Game/GN_Character/CA_GN_Cloak` | `CA_GN_Cloak.uasset` |
| Physics asset | `/Game/GN_Character/GN_Grandpa_PhysicsAsset` | `GN_Grandpa_PhysicsAsset.uasset` |
| Materials | `/Game/GN_Character/GN_Face`, `…/GN_Metal`, `…/GN_Cloth` | matching `.uasset` |

The C++ hard-codes the mesh path at `GNThreat.cpp:1171-1172`
(`/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43`) and the authoring tool defaults the skeleton
at `GNClothCollectionAuthor.h:642` (`/Game/GN_Character/GN_Grandpa_Skeleton`). **Never import to a
new asset name**: `w115` did, and the asset came out on a fresh `GN_Grandpa_v43b_Skeleton` that
cannot play the existing animations or satisfy the cloak (`w116_reimport.py:1-13`).

### 3.1 Step 0 — preflight: backups, hash manifest, baseline probe

Run the read-only probe **before** touching anything (§7.1). It must report:

- 24 bones, `root` local scale ≈ `(100,100,100)`, composed `spine_02` ≈ `(100,100,100)` —
  **this is the instrument's own positive control**; if the root is already ≈1.0, stop (§0).
- Current mesh `GetBounds()` height (record it; the HEAD receipt expects ≈181.9 cm — the probe's
  own number is the record, not this sentence).
- The pre-state `materials`, `physics_asset`, `mesh_clothing_assets`, skeleton path, and the four
  animation play lengths. Save as `_staging/unitsfix_probe_before.json`.

Then run the backup block (§4.1) and write the manifest.

### 3.2 Step 1 — skeletal mesh, in place

Driver: §7.2 `unitsfix_import_mesh.py`, launched with the E1 wrapper shape (§3.5). It:

1. records `before` via the same `describe()` as the probe;
2. runs one `AssetImportTask` with the §2 options, `import_mesh=True`, `import_animations=False`,
   and **`update_skeleton_reference_pose=True`**;
3. records `after`, saves the mesh, and **saves the shared skeleton explicitly** — the import marks
   it dirty (`MarkPackageDirty` + `SkeletonNeedsToBeSaved`) but does not write it to disk;
4. writes `_staging/unitsfix_import_mesh.json`.

Gate before Step 2: run the probe again and require **P1, P2, P6** (§5). If P1/P2 fail, roll back.

### 3.3 Step 2 — the four AnimSequences, from the same FBX

Driver: §7.3 `unitsfix_import_anims.py`. The order inside this step is forced by measurement:

1. **Record** the four play lengths (already in `unitsfix_probe_before.json`).
2. **Delete** the four stale AnimSequence assets (`w94_anims.py:35-42`). Their translation curves
   are metres and their `GN_Endo` scale curves are 100 — they are wrong against the new ref pose
   by construction (receipt §2, last two rows). If any `delete_asset` returns false, stop.
3. **Import mesh + animations in ONE task.** `import_mesh=False, import_animations=True` creates
   **nothing, silently** (measured, `w35_probe10.py:3-9`); the task must carry `import_mesh=True`
   as well. This re-imports the mesh from the same candidate (idempotent) and creates four new
   sequences named `<destination_name><stack label>`, i.e. `GN_Grandpa_v43GN_Endo_GN_Charge` etc.
   (measured, `w94_anims.py:66-72`).
4. **Rename** each created asset onto its canonical path:
   `GN_Grandpa_v43GN_Endo_GN_Charge` → `GN_Grandpa_Anim_GN_Endo_GN_Charge` (and `_Grab`, `_Idle`,
   `_Walk`). Verify each source exists **before** renaming and each rename returns true; a failed
   rename is a stop condition, never something to improvise around. Renaming onto a path whose
   asset was `delete_asset`'d works even while the old file is still on disk (`w35_probe10.py`
   Q4; the w94 procedure relies on it).
5. **Restore** the three material slots and the `physics_asset` pointer **exactly as recorded in
   the pre-state** (`None` stays `None`), then save the mesh and each animation.
6. Re-run the probe. Require P1-P3, P6, and G5 (four assets, play lengths within one frame of the
   pre-state).

### 3.4 Step 3 — cloak: verify, bind only if needed, repair only if red

1. **Census first** — do not re-bind blind. `BindClothAssetToSection` **grows the clothing array on
   every call** (`GNClothCollectionAuthor.h:516`), and a reimport may or may not have preserved the
   section link. Call, for section 2 and the two negative controls:
   `unreal.GNClothAuthorLibrary.census_cloth_binding("/Game/GN_Character/GN_Grandpa_v43", 0, S)`
   for `S = 0, 1, 2` (signature measured: `w116_reimport.py:168`; required args are
   `skeletal_mesh_path, mesh_lod_index, section_index`, measured by `pyscript_w9bind.log.copy:3157`).
2. **If section 2 already resolves** — the census's binding stage notes name `CA_GN_Cloak` and
   report `resolved_is_wrapper=1`, `inner_asset_is_chaos=1`, `inner_sim_models=1` — **skip the
   bind** and record the census. This is the desired end state and avoids array growth.
3. **If it does not resolve**, bind once:
   `unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section("/Game/GN_Character/CA_GN_Cloak",
   "/Game/GN_Character/GN_Grandpa_v43", 0, 2, 0)`
   — **five arguments, not six** (`Failures` is an out-param; the six-argument call was measured
   raising, `w116_reimport.py:27-29`). The call saves the mesh; verify with a fresh census.
4. **If the skeleton ref pose still reads 100** after Step 1 (P1/P2 failed but the lane did not
   roll back because the mesh is otherwise correct), the fallback refresh is the Skeleton Editor's
   own command: open `/Game/GN_Character/GN_Grandpa_Skeleton`, and use **"Update Skeleton RefPose"**
   from the Skeleton menu (`SkeletonEditorCommands.cpp:21`; menu entries `SkeletonEditor.cpp:128`,
   `:307`; handler `:397-403` → `FEditableSkeleton::UpdateSkeletonReferencePose` →
   `USkeleton::UpdateReferencePoseFromMesh`). **Do not use "Recreate Bone Tree"**: it regenerates
   the skeleton GUID (`Skeleton.cpp:902-915`) and forces anim recompression — a different, riskier
   operation.
5. **Constraint repair only if G2 is red.** `GNClothCollectionAuthor::ApplySimulationConstraints`
   is the authoring routine; the entry the E1 lane used is
   `unreal.GNClothAuthorLibrary.repair_cloth_sim_constraints("/Game/GN_Character/CA_GN_Cloak",
   HEM_CM)` (`GNClothCollectionAuthor.h:357-359`; invocation `_staging/w99_e1_clothfix.py:52-64`).
   `HEM_CM` is the failing suite line's own `hem_max_distance=` value — E1 used **7.2** because
   that was the asset's resolved value, not because 7.2 is a constant. Run it twice (E1's
   logical-idempotence check), then re-census and re-run the suite. Do not touch the cloth asset
   unless the test is red.

### 3.5 Launch shape (data-side steps)

Use the E1 wrapper shape — `_staging/w99_e1_clothfix_go.ps1:36-41` — changing only the driver path
and the log:

```
UnrealEditor.exe "E:\GNight\NightWithGrandpa.uproject" -nosplash
    -unattended -nopause -NoLiveCoding -nullrhi
    -ExecCmds="py E:/GNight/_staging/<driver>.py"
    -abslog=E:\GNight\_staging\<driver>.log
```

`-unattended` is load-bearing: without it the editor can stop at a modal "Target Upgrade Required"
and exit before any ExecCmds run (`w99_e1_clothfix_go.ps1:27-31`; the block is gated by
`!FApp::IsUnattended()` at `LaunchEngineLoop.cpp:6743`). `-nullrhi` matches the data-side nature of
steps 1-3 and avoids the ~9-minute shader compile that killed E1's first RHI attempt. Poll the log
for the driver's own DONE marker with a deadline; kill by exact process name afterwards.

---

## 4. Rollback

### 4.1 Backup block (run before the first import)

```powershell
$bk = 'E:\GNight\_staging\backup\unitsfix_2026-12-07'
New-Item -ItemType Directory -Force -Path $bk | Out-Null
$files = @(
  'Content\GN_Character\GN_Grandpa_v43.uasset',
  'Content\GN_Character\GN_Grandpa_Skeleton.uasset',
  'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset',
  'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset',
  'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset',
  'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset',
  'Content\GN_Character\CA_GN_Cloak.uasset',
  'Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset'
)
foreach ($f in $files) { Copy-Item "E:\GNight\$f" (Join-Path $bk (Split-Path $f -Leaf)) -Force }
foreach ($f in $files) {
  Get-FileHash "E:\GNight\$f" -Algorithm SHA256 |
    Select-Object @{n='File';e={$f}}, Hash
} | Export-Csv (Join-Path $bk 'manifest_before.csv') -NoTypeInformation
```

The manifest is the rollback's proof: a restore is only complete when every file's sha256 matches
the `manifest_before.csv` row again.

### 4.2 Rollback procedure (preferred — byte restore)

1. Kill the editor: `Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue |
   Stop-Process -Force`, wait 6 s. An asset that was never saved is not on disk, so a crashed
   import needs no rollback.
2. Copy each backup back over its original path.
3. Re-hash and compare against `manifest_before.csv`; report any mismatch.
4. Relaunch and re-run the probe plus the three gates: census (G1), suite (G2/G3), PIE night (G4).
   Pre-state hashes + the suite are the rollback's own receipt.

⛔ **Do NOT roll back with `git restore` / `git checkout` on `Content/`.** The working tree is
dirty by design:
`Content/GN_Character/CA_GN_Cloak.uasset` carries the **uncommitted E1 constraint repair**
(1,406,888 B, sha256 `d4dfdbc7b6294e87a092af3f57b7d44ddde09dd7d8fa5233bf86ee0442332a54`); the
committed blob is the **pre-E1 1,401,344 B** (`_staging/roadmap/e1_cloth_receipt.md:40-50`,
`AGENTS.md` §4). A `git checkout` here would silently discard a repair the suite currently proves
green. The byte backups in §4.1 are the only correct rollback source.

### 4.3 Last-resort rollback (backups lost)

Reimport the **shipped** FBX in place with the same script, changing only `FBX` to
`E:/GNight/Art/GN_Grandpa_v43.fbx` (sha256 `83D00CB7…FF203`, untouched by this lane), and keep
`update_skeleton_reference_pose=True`: the shipped file carries the 100× root, so the refresh puts
the **old** 100× ref pose back on the shared skeleton as well. Then re-census/rebind the cloak
(§3.4) and, if G2 is red, run the E1 repair. This restore is **approximate** — it is not
byte-identical to the pre-state and must be verified by the probe (root local returns to ≈100),
the census, the suite, and a PIE night. Report it as approximate; do not present it as the byte
rollback.

---

## 5. Acceptance probes

All Python below runs inside the editor (the probe driver in §7.1) and writes
`_staging/unitsfix_probe_<tag>.json`. Run it **before** the first import (tag `before`) and after
each step.

### P1 — root local scale

```python
skel = unreal.EditorAssetLibrary.load_asset(
    "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton")
rp = skel.get_reference_pose()
root = rp.get_ref_bone_pose("root")
print("root local scale:", root.scale3d)          # expected pre: (100,100,100)
                                                  # expected post: (1,1,1) ± 1e-3
```

Exact API precedent: `_staging/w94_anims.py:104-113` (`get_reference_pose()` →
`get_bone_names()` → `get_ref_bone_pose(name).scale3d`).

### P2 — composed scale, all 24 bones

`get_ref_bone_pose()` returns each bone's **local** ref transform. Composed scale is the running
product along the parent chain; for this rig (diagonal scales, no shear) that equals the
component-space scale The probe script embeds the 24-bone parent map measured from both FBX
(`probe_my_candidate.json` / `probe_orig.json`, identical maps) and asserts the bone **set** first,
so a changed rig fails loudly instead of composing nonsense.

```python
PARENT = {"root": None, "pelvis": "root", "spine_01": "pelvis", "spine_02": "spine_01",
          "spine_03": "spine_02", "neck": "spine_03", "head": "neck", "jaw": "head",
          "clavicle.L": "spine_03", "upperarm.L": "clavicle.L", "forearm.L": "upperarm.L",
          "hand.L": "forearm.L", "fingers.L": "hand.L",
          "clavicle.R": "spine_03", "upperarm.R": "clavicle.R", "forearm.R": "upperarm.R",
          "hand.R": "forearm.R", "fingers.R": "hand.R",
          "thigh.L": "pelvis", "shin.L": "thigh.L", "foot.L": "shin.L",
          "thigh.R": "pelvis", "shin.R": "thigh.R", "foot.R": "shin.R"}
assert set(names) == set(PARENT), (len(names), sorted(set(names) ^ set(PARENT)))

def composed(name, local):
    s = [1.0, 1.0, 1.0]
    while name is not None:
        v = local[name]
        s = [s[i] * v[i] for i in range(3)]
        name = PARENT[name]
    return s
```

Gate: `max(|local-1|) <= 1e-3` over all 24 bones **and** `max(|composed-1|) <= 1e-3` over all 24.
Pre-import the same code must give `root local ≈ 100` and `spine_02 composed ≈ 100` — the
instrument's positive control. Also record every bone's `translation`; diff before vs after and
require `|Δ| <= 0.01 cm` (the file-side maximum was 0.000000000 cm, receipt §2).

### P3 — mesh height

```python
mesh = unreal.EditorAssetLibrary.load_asset(
    "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")
b = mesh.get_bounds()
height_cm = b.box_extent.z * 2.0
origin_z  = b.origin.z
```

Gate: `abs(height_cm - 181.8651) <= 0.1`. Record `origin_z` (it feeds P4's `rel_z`). Do **not**
chase 1.0 component scale: 181.8651 cm is the authored height, and the derived factor is
196 / 181.8651 = **1.07772**.

### P4 — derived component scale, runtime

`GNThreat.cpp:1274-1298` derives the component scale from the asset's own bounds against the
196 cm capsule (`InitCapsuleSize(44, 98)`), then logs:

```
[GNLog] threat mesh scale %.4f: mesh %.1f cm -> capsule %.1f cm, origin_z %.2f -> rel_z %.2f
```

(`GNThreat.cpp:1292-1295`.) In any PIE night log:

```powershell
Select-String -Path <pie log> -Pattern 'threat mesh scale' | Select-Object -Last 5
```

Gate: a line reading **`threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm`** (accept
1.0775-1.0779 for bounds rounding). A `1.0000`, `0.5906` or `0.6029` is a fail. Corroborating
suite test: `NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule`.

### P5 — runtime component-space `spine02` (corroboration)

`GrandpaNight.Cloth.SimStaysFiniteAndSeated` (`GNClothAssetTests.cpp:2613-2615`) prints, from the
live component after warmup:

```
runtime spine02: s=(%.2f,%.2f,%.2f) t=(%.1f,%.1f,%.1f)
```

(`GNClothAssetTests.cpp:3040-3047`.) Gate: `s=(1.00,1.00,1.00)`; `s=(100.00,100.00,100.00)` is
the defect. ⚠ This test's span clause is a documented **non-gating diagnostic**, so this line is
corroboration, not the gate — P1/P2 are the gates.

### P6 — the mesh points at the shared skeleton

```python
mesh.get_editor_property("skeleton").get_path_name()
```

Gate: `/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton`. A `GN_Grandpa_v43_Skeleton`
(or `v43b_Skeleton`) is the w115 failure mode; stop.

---

## 6. Non-regression gates

### G1 — cloth binding count = 1

Exactly one of the three LOD 0 sections is bound, and it is LOD 0 section 2 → wrapper → `CA_GN_Cloak`:

- `census_cloth_binding(mesh, 0, 2)`: `passed=True`; numbers `section_resolves=1`,
  `resolved_is_wrapper=1`, `inner_asset_is_chaos=1`, `inner_sim_models=1`,
  `sections_already_bound=1`; binding-stage notes name `CA_GN_Cloak`.
- `census_cloth_binding(mesh, 0, 0)` and `(mesh, 0, 1)`: `section_resolves=0`, or the census's own
  explicit "no active clothing" failure. A resolved wrapper on either is a fail.
- The engine's own lookup was proven non-null on this asset before: `GetSectionClothingAsset(0,2) ->
  ChaosClothAssetSKMClothingAsset_0` (`_staging/pyscript_w9bind5.log.copy:3177`); the census is the
  Python-accessible equivalent (`get_section_clothing_asset` is not exposed — `_staging/w204_clothapi.json:278`).

### G2 — `Cloth.SimConstraintsAreAuthored` green

```
pwsh -File E:\GNight\_staging\run_suite.ps1 -Tag unitsfix
```

(Usage from `_staging/run_suite.ps1:70-71`; `-nullrhi` is the default population.) Read the run's
own lines:

- `Result={Success} Name={SimConstraintsAreAuthored} Path={GrandpaNight.Cloth.SimConstraintsAreAuthored}`;
- its `lod 0:` line with `untethered=0 bad_anchor=0` and a plausible `max_tether=` (E1 measured
  `tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm hem_max_distance=7.2cm`,
  `_staging/roadmap/e1_cloth_receipt.md:76-77`).

If red: run the E1 repair per §3.4.5, then re-run. Do not relax the test.

### G3 — full suite, no new reds

Baseline at the receipt of record: **287 found / 286 Success / 1 Fail**, `-nullrhi`, MISSING 0;
the only red is the by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
(`AGENTS.md` §4 Tests row; `_staging/testrun_w9_final2_nullrhi.log.copy:2844`, `:5287`). Gate: the
post-run arithmetic matches that shape (or, if the tree has legitimately gained tests since, the
counts moved only by the recorded additions); **no new red**, MISSING 0, and the cloth test Success.
Report the run's own `Found N` / verdict / `Result={Fail}` lines, never an inherited number.

### G4 — a full PIE night

```
pwsh -File E:\GNight\_staging\run_level_pie.ps1 -MapName L_ParkNight -NightSeconds 400
```

(Usage line `_staging/run_level_pie.ps1:50-52`; 400 s so the 360 s night resolves.) Gate:

- a real pawn (`player=(…)` at the authored start, not `(0,0,0)`);
- a terminal `night survived` or `night failed` line — either is a played night; winning is not the gate;
- P4's `threat mesh scale 1.0777` present in the same log;
- a captured frame judged with the **native `Read` gate** (AGENTS §4.1), committed under
  `Research/evidence/` — the silhouette must read as the 196 cm capsule, not the old 1.7× figure.

### G5 — the four animations are real

- All four canonical assets exist and load.
- Each `get_play_length()` is within **one frame** of its pre-state value recorded in
  `unitsfix_probe_before.json` (at 30 fps, 0.033 s). A length that moved by ~100× or collapsed to
  a stub is the metres-vs-cm failure.
- The animation-related suite tests are green (`GNNThreatCollisionTests.cpp`'s
  `GrandpaNight.GNThreat.Mesh.*` and the anim-hysteresis tests are part of G3's population).

---

## 7. Scripts and drivers

These are written by the executing lane under `_staging/` (the runbook's author does not write
them). All follow the project's measured recipes; the inline comments say which measurement each
line depends on.

### 7.1 `_staging/unitsfix_probe.py` (read-only)

```python
import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)

TAG  = "before"                       # overwritten per run: before / after_mesh / after_anims
MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton"
OUT  = r"E:/GNight/_staging/unitsfix_probe_%s.json" % TAG
ANIMS = ["/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle",
         "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk"]
PARENT = {"root": None, "pelvis": "root", "spine_01": "pelvis", "spine_02": "spine_01",
          "spine_03": "spine_02", "neck": "spine_03", "head": "neck", "jaw": "head",
          "clavicle.L": "spine_03", "upperarm.L": "clavicle.L", "forearm.L": "upperarm.L",
          "hand.L": "forearm.L", "fingers.L": "hand.L",
          "clavicle.R": "spine_03", "upperarm.R": "clavicle.R", "forearm.R": "upperarm.R",
          "hand.R": "forearm.R", "fingers.R": "hand.R",
          "thigh.L": "pelvis", "shin.L": "thigh.L", "foot.L": "shin.L",
          "thigh.R": "pelvis", "shin.R": "thigh.R", "foot.R": "shin.R"}
EAL = unreal.EditorAssetLibrary
R = {"tag": TAG, "phase": "run", "errors": [], "data": {}}

def L(m): unreal.log("[UFX] " + str(m))

def vec(v): return [round(v.x, 6), round(v.y, 6), round(v.z, 6)]

try:
    mesh = EAL.load_asset(MESH)
    b = mesh.get_bounds()
    d = R["data"]
    d["mesh_height_cm"] = round(b.box_extent.z * 2.0, 4)
    d["mesh_origin_z_cm"] = round(b.origin.z, 4)
    d["mesh_skeleton"] = (mesh.get_editor_property("skeleton").get_path_name()
                          if mesh.get_editor_property("skeleton") else None)
    d["materials"] = [s.material_interface.get_path_name() if s.material_interface else None
                      for s in mesh.get_editor_property("materials")]
    try:
        pa = mesh.get_editor_property("physics_asset")
        d["physics_asset"] = pa.get_path_name() if pa else None
    except Exception as exc:
        d["physics_asset"] = "read error: " + str(exc)[:120]
    d["clothing"] = [c.get_path_name()
                     for c in (mesh.get_editor_property("mesh_clothing_assets") or [])]

    skel = EAL.load_asset(SKEL)
    rp = skel.get_reference_pose()
    names = [str(n) for n in rp.get_bone_names()]
    d["bone_count"] = len(names)
    d["bone_names"] = sorted(names)
    d["parent_map_matches"] = (set(names) == set(PARENT))
    local, trans = {}, {}
    for n in names:
        t = rp.get_ref_bone_pose(n)
        local[n] = vec(t.scale3d)
        trans[n] = vec(t.translation)
    d["local_scale"] = local
    d["local_translation_cm"] = trans

    def composed(name):
        s = [1.0, 1.0, 1.0]
        while name is not None:
            v = local[name]
            s = [s[i] * v[i] for i in range(3)]
            name = PARENT[name]
        return [round(x, 6) for x in s]

    if d["parent_map_matches"]:
        d["composed_scale"] = {n: composed(n) for n in names}
        d["worst_local_dev"] = max(abs(c - 1.0) for s in local.values() for c in s)
        d["worst_composed_dev"] = max(abs(c - 1.0)
                                      for s in d["composed_scale"].values() for c in s)
        d["root_local"] = local["root"]
        d["spine02_composed"] = d["composed_scale"]["spine_02"]

    d["anim_lengths"] = {}
    for p in ANIMS:
        try:
            a = EAL.load_asset(p)
            d["anim_lengths"][p] = (round(a.get_play_length(), 6) if a else None)
        except Exception as exc:
            d["anim_lengths"][p] = "error: " + str(exc)[:120]

    d["census"] = {}
    for sec in (0, 1, 2):
        try:
            r = unreal.GNClothAuthorLibrary.census_cloth_binding(
                "/Game/GN_Character/GN_Grandpa_v43", 0, sec)
            d["census"]["s%d" % sec] = repr(r)
        except Exception as exc:
            d["census"]["s%d" % sec] = "EXC " + str(exc)[:300]
    L("DATA " + json.dumps(d, default=str)[:3000])
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-800:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
```

### 7.2 `_staging/unitsfix_import_mesh.py`

```python
import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)
FBX  = r"E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx"
DEST, NAME = "/Game/GN_Character", "GN_Grandpa_v43"
PATH = DEST + "/" + NAME
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
OUT  = r"E:/GNight/_staging/unitsfix_import_mesh.json"
EAL  = unreal.EditorAssetLibrary
R = {"phase": "run", "errors": [], "steps": {}}

def L(m): unreal.log("[UFX] " + str(m))

def describe():
    mesh = EAL.load_asset(PATH + "." + NAME)
    if mesh is None:
        return {"mesh": None}
    b = mesh.get_bounds()
    out = {"height_cm": round(b.box_extent.z * 2.0, 4),
           "origin_z_cm": round(b.origin.z, 4),
           "skeleton": (mesh.get_editor_property("skeleton").get_path_name()
                        if mesh.get_editor_property("skeleton") else None),
           "materials": [s.material_interface.get_path_name() if s.material_interface else None
                         for s in mesh.get_editor_property("materials")],
           "clothing": [c.get_path_name()
                        for c in (mesh.get_editor_property("mesh_clothing_assets") or [])]}
    try:
        pa = mesh.get_editor_property("physics_asset")
        out["physics_asset"] = pa.get_path_name() if pa else None
    except Exception as exc:
        out["physics_asset_error"] = str(exc)[:120]
    return out

try:
    R["steps"]["before"] = describe()
    L("BEFORE " + json.dumps(R["steps"]["before"], default=str))

    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True

    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_animations = False
    ui.import_materials = True
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH

    opts = {}
    def setp(obj, key, label, val):
        try:
            setattr(obj, key, val)
            opts[label] = "set"
        except Exception as exc:
            opts[label] = "refused: " + str(exc)[:130]

    setp(ui, "skeleton", "ui.skeleton", EAL.load_asset(SKEL))
    setp(ui, "create_physics_asset", "ui.create_physics_asset", False)
    setp(ui.skeletal_mesh_import_data, "import_uniform_scale",
         "mesh.import_uniform_scale", 1.0)
    setp(ui.skeletal_mesh_import_data, "update_skeleton_reference_pose",
         "mesh.update_skeleton_reference_pose", True)
    R["steps"]["options"] = opts
    L("OPTIONS " + json.dumps(opts))
    if opts.get("mesh.update_skeleton_reference_pose") != "set":
        raise RuntimeError("update_skeleton_reference_pose was refused; the shared skeleton "
                           "would keep the 100x ref pose. Refusing to import.")

    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    R["steps"]["imported"] = True
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-1200:]
    R["errors"].append("import")

try:
    R["steps"]["after"] = describe()
    L("AFTER " + json.dumps(R["steps"]["after"], default=str))
    R["steps"]["skeleton_saved"] = bool(EAL.save_asset(SKEL, only_if_is_dirty=False))
    EAL.save_asset(PATH, only_if_is_dirty=False)
except Exception:
    import traceback
    R["errors"].append("after: " + traceback.format_exc()[-500:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
```

### 7.3 `_staging/unitsfix_import_anims.py`

```python
import io, json, sys, unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)
FBX  = r"E:/GNight/Art/GN_Grandpa_v43_unitsfix.fbx"
DEST, NAME = "/Game/GN_Character", "GN_Grandpa_v43"
PATH = DEST + "/" + NAME
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
PRE  = r"E:/GNight/_staging/unitsfix_probe_before.json"
OUT  = r"E:/GNight/_staging/unitsfix_import_anims.json"
EAL  = unreal.EditorAssetLibrary
R = {"phase": "run", "errors": [], "steps": {}}

def L(m): unreal.log("[UFX] " + str(m))

STALE = [DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Charge",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Grab",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Idle",
         DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Walk"]
NEW = {"GN_Grandpa_Anim_GN_Endo_GN_Charge": NAME + "GN_Endo_GN_Charge",
       "GN_Grandpa_Anim_GN_Endo_GN_Grab":   NAME + "GN_Endo_GN_Grab",
       "GN_Grandpa_Anim_GN_Endo_GN_Idle":   NAME + "GN_Endo_GN_Idle",
       "GN_Grandpa_Anim_GN_Endo_GN_Walk":   NAME + "GN_Endo_GN_Walk"}

try:
    for p in STALE:
        ok = EAL.delete_asset(p)
        R["steps"].setdefault("delete", {})[p] = bool(ok)
        if not ok:
            raise RuntimeError("delete_asset failed: " + p)

    task = unreal.AssetImportTask()
    task.filename = FBX
    task.destination_path = DEST
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True

    ui = unreal.FbxImportUI()
    ui.import_mesh = True          # required: import_mesh=False + animations=True creates NOTHING
    ui.import_as_skeletal = True
    ui.import_animations = True
    ui.import_materials = True
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH

    opts = {}
    def setp(obj, key, label, val):
        try:
            setattr(obj, key, val)
            opts[label] = "set"
        except Exception as exc:
            opts[label] = "refused: " + str(exc)[:130]

    setp(ui, "skeleton", "ui.skeleton", EAL.load_asset(SKEL))
    setp(ui, "create_physics_asset", "ui.create_physics_asset", False)
    setp(ui.skeletal_mesh_import_data, "import_uniform_scale",
         "mesh.import_uniform_scale", 1.0)
    setp(ui.skeletal_mesh_import_data, "update_skeleton_reference_pose",
         "mesh.update_skeleton_reference_pose", True)
    R["steps"]["options"] = opts
    if opts.get("mesh.update_skeleton_reference_pose") != "set":
        raise RuntimeError("update_skeleton_reference_pose refused")
    task.options = ui
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    for final, imported in NEW.items():
        src = DEST + "/" + imported
        R["steps"].setdefault("found", {})[src] = bool(EAL.does_asset_exist(src))
        if not R["steps"]["found"][src]:
            raise RuntimeError("expected imported sequence not found: " + src)
    for final, imported in NEW.items():
        ok = EAL.rename_asset(DEST + "/" + imported, final)
        R["steps"].setdefault("rename", {})[final] = bool(ok)
        if not ok:
            raise RuntimeError("rename_asset failed: " + final)

    pre = json.load(open(PRE, encoding="utf-8"))["data"]
    mesh = EAL.load_asset(PATH + "." + NAME)
    mats = [EAL.load_asset(m) for m in pre.get("materials", []) if m]
    slots = mesh.get_editor_property("materials")
    for i, m in enumerate(mats[:len(slots)]):
        slots[i].set_editor_property("material_interface", m)
    mesh.set_editor_property("materials", slots)
    if pre.get("physics_asset"):
        mesh.set_editor_property("physics_asset", EAL.load_asset(pre["physics_asset"]))
    EAL.save_asset(PATH, only_if_is_dirty=False)
    for final in NEW:
        EAL.save_asset(final, only_if_is_dirty=False)
        R["steps"].setdefault("play_length", {})[final] = round(
            EAL.load_asset(final).get_play_length(), 6)
    R["steps"]["saved"] = True
except Exception:
    import traceback
    R["steps"]["fatal"] = traceback.format_exc()[-1200:]
    R["errors"].append("anims")

try:
    R["steps"]["census"] = {}
    for sec in (0, 1, 2):
        r = unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, sec)
        R["steps"]["census"]["s%d" % sec] = repr(r)
        L("CENSUS s%d %s" % (sec, repr(r)[:800]))
    bound = "CA_GN_Cloak" in R["steps"]["census"]["s2"]
    R["steps"]["section2_bound"] = bound
    if not bound:
        res = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(CLOTH, PATH, 0, 2, 0)
        R["steps"]["bind"] = repr(res)[:1500]
        r2 = unreal.GNClothAuthorLibrary.census_cloth_binding(PATH, 0, 2)
        R["steps"]["census_after_bind"] = repr(r2)
        R["steps"]["section2_bound_after_bind"] = "CA_GN_Cloak" in repr(r2)
    EAL.save_asset(PATH, only_if_is_dirty=False)
except Exception:
    import traceback
    R["errors"].append("census: " + traceback.format_exc()[-600:])

R["phase"] = "done"
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=1, default=str)
L("WROTE " + OUT)
```

The `"CA_GN_Cloak" in repr(census)` test is a **string gate over the census's own notes**, not a
reimplementation of the binding check: the authoritative fields (`section_resolves`,
`resolved_is_wrapper`, `inner_asset_is_chaos`) are in the recorded repr and must agree. If the
string and the numbers disagree, stop and report — do not bind twice.

---

## 8. UNVERIFIED / residual

| Item | Status |
|---|---|
| UE 5.9 imports the candidate with root-local 1.0 and composed 1.0 on all 24 | **UNVERIFIED** — engine-source reasoning + raw-file simulation; this runbook is the test |
| The shared skeleton's ref pose is refreshed by the import when `update_skeleton_reference_pose=True` | **UNVERIFIED in-editor** — the code path is `FbxSkeletalMeshImport.cpp:2285-2287` → `Skeleton.cpp:883-900`; the probe's pre/post is the proof |
| Python property name `update_skeleton_reference_pose` is accepted on `skeletal_mesh_import_data` | **UNVERIFIED** — the script records `set`/`refused`; a refusal is a stop condition |
| Imported `GetBounds()` height ≈181.9 cm and derived factor ≈1.0777 | **UNVERIFIED** — probe P3/P4 |
| The four sequences rebake with cm translation curves and 1.0 `GN_Endo` scale curves | **UNVERIFIED** — G5 |
| `CA_GN_Cloak` survives the skeleton ref-pose change; the section binding survives the reimport | **UNVERIFIED** — the census decides, and `BindClothAssetToSection` is the fallback |
| Whether any project-side value compensated for the ×100 skeleton (a hand-typed scale) | **UNVERIFIED** — the derived component scale in `GNThreat.cpp` recomputes from bounds, so it self-corrects; any other typed scale must be found by the suite/PIE |
| RHI population after the change | not covered by this runbook; G3 uses `-nullrhi`. For the RHI population run `run_suite.ps1 -Tag unitsfix -Rhi` and compare against the separate RHI receipt of record |

---

## 9. References

| Fact | Source |
|---|---|
| File-side fix, candidate, per-bone table, import settings | `_staging/roadmap/blender_grandpa_unitsfix_receipt.md` §2-§5 |
| Cloth failure mechanism (composed 100, Chaos strips ref scale) | `_staging/w30_CLOTH_NARROW.md:79-97` |
| In-place reimport recipe + 5-arg bind + census | `_staging/w116_reimport.py:1-45`, `:104-175` |
| Anim delete/import/rename recipe; `import_mesh=False` creates nothing | `_staging/w94_anims.py:1-117`; `_staging/build/w35_probe10.py:1-16` |
| E1 constraint repair invocation + acceptance lines | `_staging/roadmap/e1_cloth_receipt.md` §2-§6; `_staging/w99_e1_clothfix.py:52-80` |
| Import defaults | `FbxAssetImportData.cpp:22-25`; `FbxSkeletalMeshImportData.cpp:11-20` |
| Skeleton-refresh gate | `FbxSkeletalMeshImportData.h:67-69`; `FbxMainImport.cpp:492`; `FbxSkeletalMeshImport.cpp:2282-2289` |
| Merge does not refresh existing bones | `Skeleton.cpp:917-1118`; `UpdateReferencePoseFromMesh` `:883-900` |
| Skeleton Editor fallback command | `SkeletonEditorCommands.cpp:21`; `SkeletonEditor.cpp:128,307,397-403` |
| Derived component scale + log format | `GNThreat.cpp:1274-1298` (line `:1292-1295`) |
| Suite runner / PIE runner | `_staging/run_suite.ps1:70-71`; `_staging/run_level_pie.ps1:50-52` |
| Suite baseline 287/286/1 | `AGENTS.md` §4 Tests row; `_staging/testrun_w9_final2_nullrhi.log.copy:2844`, `:5287` |
| E1 cloth asset hashes / git warning | `_staging/roadmap/e1_cloth_receipt.md:40-50`; `AGENTS.md` §4 Chaos Cloth row |
