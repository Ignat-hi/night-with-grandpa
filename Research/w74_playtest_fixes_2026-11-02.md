# W74 — playtest fixes: camera-relative movement, and the cloak's material

**Date:** 2026-11-01 → 2026-11-02
**Trigger:** owner playtest of the packaged Beta 1 build, two reports:

1. *"движение сломано — каждая клавиша идёт назад, направление не следует за камерой"*,
   expected: **"Персонаж должен двигаться относительно камеры (W — вперёд, S — назад,
   A/D — влево/вправо)."**
2. *"текстура Деда неправильная"* — screenshot shows a dark brown/orange mass with no readable
   face; *"проверить и исправить текстуру"*.

Both are real. They are unrelated defects that happened to ship together.

---

## 1. Movement — TWO independent defects, and only one of them was visible as "backwards"

### 1.1 Defect A: all eight movement keys emitted the same input

Every movement mapping was bound to the `Axis2D` move action **with no modifiers**:

```cpp
IMC->MapKey(MoveAction, EKeys::W);   // Axis2D + no modifier => (1, 0)
IMC->MapKey(MoveAction, EKeys::S);   // Axis2D + no modifier => (1, 0)
IMC->MapKey(MoveAction, EKeys::A);   // Axis2D + no modifier => (1, 0)
```

An `Axis2D` action with a bare key emits `(1, 0)` — the same value for every key. W, S, A, D,
arrows: one direction. That is why the report reads as "every key walks backwards": there was
one walk direction and it was not the one the player expected.

**Fix** (`Source/GrandpaNight/Character/GNCharacter.cpp:232-290`): per-key modifiers on the
shared `MapMoveKey` helper —

| Key | Modifier | Emits |
|---|---|---|
| W / Up | `SwizzleAxis` YXZ | `(0, +1)` |
| S / Down | `SwizzleAxis` YXZ + `Negate` | `(0, -1)` |
| D / Right | *(none)* | `(+1, 0)` |
| A / Left | `Negate` | `(-1, 0)` |

The modifier objects are created with `CreateDefaultSubobject`, not `NewObject`: an
empty-named `NewObject` inside a `UObject` constructor is a hard fatal in UE 5.8.

### 1.2 Defect B: direction could never follow the camera

`HandleMove` applied the axis along **world** axes, so even a correct `(0, 1)` from W pushed the
pawn toward world +X regardless of where the player was looking.

**Fix:** `AGNCharacter::ComputeCameraRelativeMove(const FVector2D& Axis, float ControlYawDegrees)`
(`GNCharacter.cpp:1228`) rotates the axis by the **control (camera) yaw only** — not by pitch,
so looking up does not launch the player — and clamps the diagonal to unit length so
W+D is not 1.41× faster than W. `HandleMove` (`:1189`) now calls it at `:1225`.

### 1.3 The test, and the two reverts that prove it is load-bearing

`NightWithGrandpa.GNFearTools.Input.MovementFollowsTheCamera`
(`Source/GrandpaNight/Tests/GNFearToolsTests.cpp:1697`) is one test with two halves:

* the **mapping half** reads the real `IMC` mapping table and asserts what each key emits;
* the **call-site half** drives the *real* handler through
  `FGNCharacterTestAccessor::HandleMove` on a possessed pawn and asserts
  `GetPendingMovementInputVector()` — i.e. it asserts the value the engine will actually
  consume, not the value a helper returns.

Two load-bearing reverts, each with the exact red lines:

**(a) mapping reverted to no modifiers** — `_staging/testrun_w74lb_nullrhi.log`,
**245 found / 243 pass / 2 fail**, the extra red being exactly this test:

```
Expected 'W produces (0.0, 1.0), got (1.00, 0.00) - a key with no modifier on an Axis2D
action emits (1, 0), which is why every movement key used to mean the same direction'
  to be true. [E:\GNight\Source\GrandpaNight\Tests\GNFearToolsTests.cpp(1763)]
```
…and the same for S, A, Up, Down, Left.

**(b) `HandleMove` reverted to world axes, mapping kept fixed** — `_staging/testrun_w74lb2_nullrhi.log`,
**245 / 243 / 2**, and now only the four call-site assertions are red:

```
Expected 'W with the camera at yaw 0 pushes along +X (got V(Y=1.00))' to be true.
Expected 'W with the camera at yaw 180 pushes along -X (got V(Y=1.00))' to be true.
Expected 'D at yaw 0 pushes along +Y, i.e. to the right (got V(X=1.00))' to be true.
Expected 'S at yaw 0 pushes along -X, i.e. backwards (got V(Y=-1.00))' to be true.
  [E:\GNight\Source\GrandpaNight\Tests\GNFearToolsTests.cpp(1876)]
```

Two reverts, two different red sets: the halves are independently load-bearing, and neither can
pass on the old code.

### 1.4 Deliberately not touched

The `Look` action's `MouseX`/`MouseY` mappings. They were not reported and the movement fix does
not depend on them. Noted here as **latent risk, unverified** rather than changed blind.

---

## 2. Grandpa's cloak — the material was the engine's editor preview

### 2.1 Measured root cause

From the shipped asset object, before any change:

```
CA_GN_Cloak materials = 1 x /Engine/EditorMaterials/Cloth/CameraLitDoubleSided.CameraLitDoubleSided
```

That is the engine's cloth **editor preview** material. Two consequences, and the second is the
one that matters:

* it is untextured — a flat sheet with no base colour, normal or roughness;
* it is **editor-only**, so it **cannot cook**. In a packaged build the slot resolves to nothing.
  The playtest screenshot is the packaged build.

The cause was one hard-coded string: `DefaultClothRenderMaterialPath()` in
`Source/GrandpaNight/GNClothCollectionAuthor.cpp` returned the engine path, reasoning that "there
is no M_GNCloth in this project". That reasoning was half right and its conclusion was wrong:
the missing piece was the word *Cloth* in the name. `GN_Cloth.uasset` **is** a `UMaterial`, and it
is fully wired — `T_GNCloth_BaseColor_Dark` + `T_GNCloth_Normal` + `T_GNCloth_ORM` on `MSM_CLOTH`
— and it was already the material on the skeletal mesh's cloth slot.

Measured texture facts (`_staging/tex/T_GN_Cloth_BaseColor.png`,
`_staging/tex/T_GN_Metal_BaseColor.png`): cloth base colour is **near-black with brown grit**;
metal base colour is **light grey with heavy rust**. The rust patches on grey metal under the
park's amber lamps are exactly "a dark brown/orange mass".

### 2.2 The fix — three parts, because the obvious shortcut is a silent no-op

**(a) the default** — `DefaultClothRenderMaterialPath()` now returns
`/Game/GN_Character/GN_Cloth.GN_Cloth` (`GNClothCollectionAuthor.cpp:1026-1029`), with the
comment rewritten to record the measured correction instead of the wrong reasoning.

**(b) a durable setter** — `UGNClothAuthorLibrary::SetClothRenderMaterial(AssetPath, MaterialPath)`
(`GNClothCollectionAuthor.cpp:1445`, declared in `.h`). It exists because **Python cannot do
this**: writing the reflected `materials` property accepts the write, reads back the old value,
and reports no error —

```json
_staging/w74_cloth_mat_fix.json:
 "notes": ["method 1 (in-place + write back) applied",
           "material write DID NOT take; a C++ setter is required"],
 "before": ["/Engine/EditorMaterials/Cloth/CameraLitDoubleSided"],
 "after":  ["/Engine/EditorMaterials/Cloth/CameraLitDoubleSided"],
 "fixed": false
```

The reason is structural: `UChaosClothAsset::Build` (`ClothAsset.cpp:440-442`) **resets**
`GetMaterials()` and repopulates it at `:477-495` from each render pattern's stored
`RenderMaterialSoftObjectPathName` (`TryLoad` at `:487`). The asset's material array is Build's
*output*, not its input, so writing it is silently undone. The setter therefore does the two
halves Build actually needs: write the path on every render pattern of every collection, then
`Build()` from an **owned copy** of the collection array — the same self-aliasing trap documented
inside `AuthorClothAsset`, where `Build(ConstColls(Asset), …)` empties the array its own LOD loop
then iterates.

It refuses to save unless the material is verifiable on the far side of `Build`, because a path
that fails to load still yields a **count-correct NULL slot** (`ClothAsset.cpp:493`) and every
count-based check passes that.

**(c) the asset** — `Content/GN_Character/CA_GN_Cloak.uasset` re-saved through that setter.
1 241 042 B → **1 241 007 B** (−35 B: a long `/Engine/…` path replaced by a short `/Game/…` one),
SHA256 `88C56F1B65B9587C6A401637A963B216FAF7047A70B2B4E334D837B43E545123`.

### 2.3 Verification

Setter report, `_staging/w74_cloth_mat_probe.json`:

```
bPassed: true   Failures: ""
write             collections=1  collections_with_patterns=1  render_materials_written=1
material_readback num_materials=1  matching_target=1
save              saved=1  file_bytes_before=1241007  file_bytes_after=1241007
```

Read back **from the saved file in a fresh process** (not from the object that was poked):

```
materials_before  = ["/Game/GN_Character/GN_Cloth.GN_Cloth"]
materials_after   = ["/Game/GN_Character/GN_Cloth.GN_Cloth"]
```

and again inside the process that draws the frame (`_staging/w74_capture.json`,
`cloth_materials`), so the claim and the pixels come from one world state.

### 2.4 New regression test

`GrandpaNight.Cloth.RenderMaterialIsTheProjectsCloth`
(`Source/GrandpaNight/Tests/GNClothAssetTests.cpp:3426`) asserts the thing that reaches the
renderer — `UChaosClothAsset::GetMaterials()` — equals `GN_Cloth`, and names the two silent
shapes explicitly when it does not: an engine `/Engine/EditorMaterials/` path (uncookable), and a
NULL slot (correct count, nothing in it). No existing test pinned the material at all, which is
why the defect shipped. It cannot pass on the pre-fix state, because the pre-fix state *is* its
first clause.

---

## 3. Suite and build

| Population | Found | Success | Fail | Receipt |
|---|---|---|---|---|
| `-nullrhi` | **246** | **245** | **1** | `_staging/testrun_w74d_nullrhi.log` |
| RHI up | **253** | **252** | **1** | `_staging/testrun_w74d_rhi.log` |

`MISSING 0` in both (found == verdict == completed, so neither run was abandoned part-way). The
single red in each is the long-standing intentional
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.

Against the 2026-11-01 baseline of **245/244/1** and **252/251/1**, that is **+1 in each
population** — the new test — and **no regression**. The new test's own verdict line:

```
LogAutomationController: Display: Test Completed. Result={Success}
  Name={RenderMaterialIsTheProjectsCloth}
  Path={GrandpaNight.Cloth.RenderMaterialIsTheProjectsCloth}
```

Builds, via `_staging/w63_build_all.ps1` (`_staging/w63_build_editor.log`, `w63_build_game.log`,
`w63_build_ship.log`): editor `Result: Succeeded`, Development `Result: Succeeded`,
Shipping `Result: Succeeded`, `ALL BUILDS OK`.
Cook: `_staging/w63_cook_run.log` (Development → `_ship\Beta1Dev`, Shipping → `_ship\Beta1`).

---

## 4. What the images can and cannot show, and the tooling that failed

**Before** — `Research/evidence/w74_cloak_before_white.png`
(from `Saved/shots/v3_front_400.png`, committed so it survives `Saved/`): a **pure white** hooded
sheet over the whole body, no face, no surface detail. That is the editor preview material
rendering with nothing in it, and it matches the playtest symptom.

**After, in the editor viewport under park lighting:** the figure is light grey/blue rather than
blinding white — but it is **still not the near-black cloth**. The visible surface under that
frame is not the cloth material. Recording that honestly is more useful than a caption claiming
otherwise.

**The capture instruments in this build are not instruments, and this is a finding:**

* `take_high_res_screenshot` wrote **one** frame across two launches, then reported
  `shot … never appeared` for every later frame even with a re-entrancy guard
  (`_staging/w74_fixshot.json`). Re-entrancy was ruled out by measurement, not assumed.
* `SceneCapture2D` + `RenderingLibrary.export_render_target` wrote **no file at all** for all
  four shots (`_staging/w74_capture.json`: 4 × "PNG did not land").
* `set_fov_angle`, `get_component_transform`, `get_component_location`, `get_num_sections` and
  `EditorAssetLibrary.unload_asset` **do not exist** in this build's Python and each cost a run.
* The frames that did land came from photographing the real editor window, which cannot silently
  no-op — that is the only capture path this session could trust.

**And one open question that belongs to a different defect, recorded as UNVERIFIED rather than
as a finding.** Framing from the actor's own location was not reproducible: a 330 cm camera aimed
at it contained him near the edge of the view, while 150 cm and 220 cm cameras aimed at the same
datum contained either nothing or a small sliver. That is the shape of a body displaced from the
actor origin — but `get_component_transform()` and `get_component_location()` **do not exist** in
this build's Python, so I could not measure the component's world translation and **will not
state the offset as fact**. It may equally be the viewport-camera call landing on a different
viewport, which is the same instrument family that failed for every other capture above.
Confirming it needs one run that reads the mesh's world bounds by a path that exists.

**So the honest split of the second report:**

* **fixed and verified:** the cloak was rendering with an untextured, uncookable engine editor
  preview material. It now carries the project's own `GN_Cloth` (near-black cloth with normal and
  ORM), proven in the asset, from disk, in a fresh process, in the drawing process, and pinned by
  a test.
* **not fixed, separate lane:** the silhouette still reads as a hooded sheet with no visible face
  in the frames I could take. Whether the face is unreadable *in game* is not settled by these
  frames — the capture instruments above are the reason — and the one geometric candidate I could
  not measure (a body displaced from its capsule) is marked `UNVERIFIED` in §4. No material change
  can address a silhouette, which is geometry and skinning, not texture.

---

## 5. Files changed

| Path | Change |
|---|---|
| `Source/GrandpaNight/Character/GNCharacter.cpp` | per-key move modifiers; `HandleMove` → `ComputeCameraRelativeMove` |
| `Source/GrandpaNight/Character/GNCharacter.h` | `ComputeCameraRelativeMove` declaration |
| `Source/GrandpaNight/Tests/GNFearToolsTests.cpp` | `MovementFollowsTheCamera` (both halves) |
| `Source/GrandpaNight/Tests/GNTestAccessors.h` | `FGNCharacterTestAccessor::HandleMove` |
| `Source/GrandpaNight/GNClothCollectionAuthor.cpp` | default render material → `GN_Cloth`; new `SetClothRenderMaterial` |
| `Source/GrandpaNight/GNClothCollectionAuthor.h` | `SetClothRenderMaterial` declaration |
| `Source/GrandpaNight/Tests/GNClothAssetTests.cpp` | `RenderMaterialIsTheProjectsCloth` |
| `Content/GN_Character/CA_GN_Cloak.uasset` | render material written to `GN_Cloth` (1 241 042 → 1 241 007 B) |
| `Research/evidence/w74_cloak_before_white.png` | the before-frame, committed |

Not touched, on purpose: `Content/GN_Character/BP_Threat.uasset`, the four `.umap`s, the 44 voice
lines, `Config/`.
