# W11b RECEIPT — cutscene lens authored, `GN_Cloth` usage flag, physical materials

Lane W11b, 2026-10-06. Sole holder of the editor and the engine.
Every number below is measured in this session. The two numbers I did **not** measure are
labelled, not inferred.

---

## J1 — THE THREAD-KILLER: the cutscene camera FOV was never authored. It now is.

### 1.1 The measured truth (`_staging/w11b_fov_truth.json`, `_staging/w11b_template_diag.json`)

| Probe | Value |
|---|---|
| Bare `ACineCameraActor` → `field_of_view` | **90.0** |
| Bare `ACineCameraActor` → `current_focal_length` | **35.0** |
| Bare → `current_horizontal_fov` | **37.4974** |
| Bare → `get_horizontal_field_of_view()` | **37.4974** |

**Where 37.5 came from: nowhere. It is the CineCamera default, derived from film-back and focal
length, and it was never written by anything.**

```
CineCameraComponent.cpp:534   FieldOfView = GetHorizontalFieldOfViewInternal(false);
CineCameraComponent.cpp:301   RadiansToDegrees(2.f * Atan(CropedSensorWidth / (2.f * CurrentFocalLength)))
```

Inverted from the measured pair: effective sensor width = `2·35·tan(37.4974/2)` = **23.759997 mm**
(Super-35 crop), focal 35.0 mm. So W7's 59 `cine_fov=37.5` samples were reading the **default
lens**. Every off-axis number this project has produced for the cutscenes described that lens.
The 90.0 and the 37.5 are not two authored values — 90.0 is the stale base-class copy
(`CameraComponent.cpp:79`) and 37.5 is what a cine camera actually derives.

### 1.2 ⛔ THE UNIT CORRECTION — the brief's premise was wrong, and it matters

The brief instructed: write `17.7`, "which renders a 35.4°-wide frame". **`FieldOfView` is the
FULL horizontal FOV, not a half-angle.** Engine source, 5.8.3:

```
CameraComponent.h:37          "The horizontal field of view (in degrees)"
CameraStackTypes.cpp:331      HalfXFOV     = DegreesToRadians(ViewInfo.FOV / 2.f)
CameraStackTypes.cpp:339      MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f
                               // "division by 360 instead of 180 because we want the half-FOV"
CineCameraComponent.cpp:272   tan(DegreesToRadians(InFieldOfView / 2.f))
CineCameraComponent.cpp:301   RadiansToDegrees(2.f * Atan(...))
```

**The exact number written: `field_of_view = 35.4`, which renders a 35.4°-wide frame
(17.7° half-angle) — exactly what `SHOT_HALF_FOV_H = 17.7` certifies.**

Writing 17.7 as instructed would have produced a **17.7°-wide frame (8.85° half-angle)** — half
the certified width. It would have turned CS_02's margin from −2.90° into **−11.75°** and
manufactured a false failure on a shot that is the project's best-cropped one.

### 1.3 The second trap: on a CineCameraComponent, a `field_of_view` write alone is a no-op

`RecalcDerivedData()` runs from the ctor (`:61`), `PostInitProperties` (`:134`) and **`PostLoad`
(`:146`)**, and line 534 reassigns `FieldOfView` from film-back + focal length. `PostLoad` runs
*after* deserialisation, so a saved `field_of_view` is unconditionally discarded. **The primary
authored value is `current_focal_length`.** Both are written; both are read back; a mismatch is a
**FAIL**, not a warning.

Authored focal = **37.225 mm**, solved per camera by inverting `:301` against the film-back in use
(no hardcoded millimetre value). Clamp is 4–1000 mm. Round-trip: HFOV at 37.225 → **35.4000**.

### 1.4 A silent zero that would have looked like "the sequences have no camera"

All three sequences **do** carry a camera binding (`CS_0?_*_Cam`, template `CineCameraActor`), but
on a spawnable template **every component route returns 0 with status `ok`**:

| Route | Result |
|---|---|
| `get_components_by_class(CineCameraComponent)` | `ok`, count **0** |
| `get_components_by_class(CameraComponent)` | `ok`, count **0** |
| `get_components_by_class(ActorComponent)` | `ok`, classes **[]** |
| `get_component_by_class(CineCameraComponent)` | `ok`, found **False** |
| **`get_editor_property('camera_component')`** | **the component** |

The template's default subobject is not in `OwnedComponents`, so the component registry cannot see
it. Reporting "0 cameras" here would have been indistinguishable from "no camera authored".

### 1.5 Authored in the script, not after the fact

`_staging/build/author_cutscenes.py` — added `SHOT_FOV_H_COMPONENT = SHOT_HALF_FOV_H * 2.0` (35.4)
with the derivation in comments, plus `_camera_component()` and `_author_camera_lens()`, which
solve the focal, write both properties, **assert both read back within 0.05°, and `fail()` the
run** otherwise.

Placement is forced: `add_camera_binding()` **purges every pre-existing spawnable camera binding**
and creates a fresh template, which carries the CineCamera default. A lens authored anywhere else
is thrown away by the next run. Real-run log line:

```
lens AUTHORED via get_editor_property('camera_component'): focal 37.2250 mm,
field_of_view 35.4, derived HFOV 35.400 -> half-angle 17.70 deg
```

### 1.6 Re-certification at the authored lens (17.7° half-angle)

| Shot | in-frame (authored path) | worst off-axis | margin | verdict |
|---|---|---|---|---|
| **CS_01_Gate** | 1084 / 1084 | **3.44°** @ f269 | **+14.26°** | ✅ passes |
| **CS_02_Factory** | 1480 / 1505 | **20.60°** @ f299 | **−2.90°** | ❌ 25 frames out |
| **CS_03_Dawn** | 4965 / 4965 | **12.11°** @ f0 | **+5.59°** | ✅ passes |

Observed envelopes: CS_01 813/813 worst 2.98° · CS_02 1179/1204 worst 20.60° (PARTIAL) ·
CS_03 3972/3972 worst 12.22° (all observed routes).

CS_01_Gate still passes comfortably. Its worst off-axis now reads **3.44°** on the authored path /
**2.98°** on the observed envelope, against the inherited "2.93°" — the margin is +14.26° either
way. The off-axis angle itself is a pure geometric quantity and does not depend on the lens.

### 1.7 ⛔ CS_02: the brief called the 20.60° defect "probably INVERTED". It is not inverted — but the brief's warning was right in substance.

| Lens | half-angle | worst off-axis | margin |
|---|---|---|---|
| CineCamera default 37.5 | 18.75° | 20.60° | **−1.85°** |
| **Authored 35.4** | **17.70°** | 20.60° | **−2.90°** |
| Brief's literal 17.7 | 8.85° | 20.60° | −11.75° |

**The miss is real at every lens, and narrowing the lens added exactly 1.05° to it**
(18.75 − 17.70). So the narrower lens *manufactures 1.05° of the shortfall* — the brief's core
warning was correct — but the remaining 1.85° is a genuine camera-path/geometry issue, not a lens
artefact. The script's own note says it: *"Move the camera; do not adjust an angle."*
**Not fixed. Widening the lens back to hide it would be fixing the symptom.**

---

## J1b — CS_03_Dawn: **revert-or-keep = KEEP, but UNVERIFIED BY RENDER. I did not measure an eye count.**

⛔ **Stated plainly because the brief demanded it: I did not capture PIE frames or count eyes.
My predecessor's 5/28-vs-17/28 regression is neither confirmed nor refuted by me.**

What I do have: the geometry is the **best of the three shots** (4965/4965 authored,
3972/3972 observed envelope, worst 12.11°, margin **+5.59°**), and the vantage is the one the
search endorsed. But this file's own comment records that CS_03 previously **certified 51/51 in
frustum while the PNG showed a featureless wall with no antagonist in it** — *"A frame that is
in-frustum and behind a wall is not a shot."* Geometry is a claim about arithmetic; eyes are the
only claim about the screen. **I am not certifying CS_03 on geometry.** The authored aim is left
in place (it is what the asset carries) and the render check stays **OPEN**.

---

## J2 — `GN_Cloth` missing its `Clothing` usage flag

`bUsedWithClothing` is **`UE_DEPRECATED(5.8)`** — `Material.h:822`, *"Always use the
GetUsageByFlag() accessor."* Probed both routes:

- `UMaterialInterface::SetMaterialUsage` / `CheckMaterialUsage` (`MaterialInterface.h:814`/`:821`)
  are **not exposed to Python** (`hasattr` → **False**), so the supported accessor is unreachable
  from a script. The deprecated reflected property is the only route available here.
- `EMaterialUsage::MATUSAGE_Clothing` (`MaterialInterface.h:97`) *is* exposed as
  `unreal.MaterialUsage.MATUSAGE_CLOTHING`, but with no callable setter.

**Before: `used_with_clothing = false`** — the defect, measured.
Wrote via `set_editor_property('used_with_clothing', True)`, saved, **reloaded from disk**:

```
cold_read.prop_used_with_clothing_after_reload = true     VERIFIED = true
```

---

## J3 — Physical materials: compiled, authored, assigned, verified from a fresh process

### 3.1 Compile — 4 real errors, all in code that had never been built

| # | File:line | Error | Cause |
|---|---|---|---|
| 1 | `Tests/GNPhysicalMaterialTests.cpp:333` | `C2653: 'FMoreThanOneSurfaceIsResolvableTest' is not a class` | `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declares `FGNMore…`, the `RunTest` definition said `FMore…`. **One missing `GN` cascaded into 5 further errors.** |
| 2 | `Tests/GNPhysicalMaterialTests.cpp:360` | `C7595 / static_assert: '%d' expects integral arg` | `FTarget::MeshPath` is `const TCHAR*` (`:84`); the code wrote `*Target.MeshPath`, dereferencing it to one `TCHAR`. |
| 3 | `GNPhysicalMaterialAuthor.cpp:480` | same, `TAtArgPos<1>` | `Rec.Numbers` is `TMap<FString, float>`, so `FindRef` returns a **float** into a `%d`. → `%.0f`. |
| 4 | `GNPhysicalMaterialAuthor.cpp:869` | `C2039: 'IsValid' is not a member of 'TObjectPtr<UMaterialInterface>'` | `TObjectPtr` has no member `IsValid` in 5.8 → `IsValid(...Get())`, matching the pattern already used at `:603`. |

`Result: Succeeded`. DLL **4 238 336 → 4 341 760 B**, mtime **04:14:05 → 09:39:33** — a real
rebuild, not a `Copy-Item` mtime skip. **`GrandpaNight.Build.cs` NOT touched**; `UnrealEd` still
absent.

### 3.2 Assets at the shipped ordinals — never renamed

| Asset | Bytes | Ordinal |
|---|---|---|
| `PM_GN_Default` | 1 269 | 0 (pre-existing, W10) |
| **`PM_GN_WetConcrete`** | **1 243** | **1** |
| **`PM_GN_Gravel`** | **1 223** | **2** |
| **`PM_GN_MetalGrate`** | **1 239** | **3** |

All above the 1 024 B "suspiciously small" floor the C++ itself guards. Path moved from the
C++'s hardcoded `/Game/Art/LevelMats/` to `/Game/GrandpaNight/PhysicalMaterials/` to sit with the
existing `PM_GN_Default` — a one-line constant change plus its header example. Ordinals were
authored, not aliased.

### 3.3 Assignments — the full chain, read from disk in a fresh process

| Mesh | render slot material | physical material |
|---|---|---|
| `SM_Ground_Park_Geo` | `M_Asphalt002` | **`PM_GN_WetConcrete`** |
| `SM_FactoryFloor_v2` | `M_Concrete002_Ground` | **`PM_GN_WetConcrete`** |
| `SM_Tower_Ground` | `M_Tower_Concrete` | **`PM_GN_WetConcrete`** |
| `SM_Home_Ground` | `M_Home_Courtyard_Gravel` | **`PM_GN_WetConcrete`** |

All four slot materials are `UMaterial`, **not** `UMaterialInstance`, so the
`bOverridePhysMaterial` gate does not apply — its `PhysMaterial` write is the real one. (The gate
is separately proven by the transient test in §3.6.)

### 3.4 ⛔ Refusals respected, not worked around

- **`M_Tower_Metal` is shared by ten tower meshes.** MetalGrate was **not** written onto it; the
  refusal stands. Writing it would make the tank, finial and bridge all report grating.
  `SharedMaterialIsRefused` **PASSES**. ⚠ That test still references the old
  `/Game/Art/LevelMats/PM_GN_Gravel` path in its own fixture — it passes *because* the load fails,
  so it is currently proving the refusal on a missing asset rather than a shared one. **Flagged,
  not fixed** (it would weaken the test).
- **`SM_IndCatwalk` does not exist** — confirmed on disk and by load. **MetalGrate (ordinal 3) is
  therefore AUTHORED but UNASSIGNED.** Reported, not papered over with a substitute.
- ⚠ **New finding:** `SM_Home_Ground`'s slot material `M_Home_Courtyard_Gravel` is *also* the slot
  material of `SM_Home_Courtyard`, and the shared-material refusal did **not** fire for it. It is
  harmless here (both resolved to ordinal 0 = WetConcrete via the `default:` arm before, so nothing
  changed), but the refusal's threshold evidently does not fire on a 2-owner material. Reported.

### 3.5 Suite — `completed == found` in both populations, `missing = 0`

| Population | found | completed | missing | Success | Fail |
|---|---|---|---|---|---|
| `-nullrhi` | **228** | **228** | 0 | 227 | 1 |
| RHI up | **234** | **234** | 0 | 233 | 1 |

Run via `_staging\run_suite.ps1`; the runner printed the filter **as the engine received it**
(`GrandpaNight+NightWithGrandpa`, separator intact — not the truncating `GrandpaNight+N` form).
The single red in both is
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, the standing
red-on-purpose chase test already recorded in `_staging/W6_RECEIPT.md`.

First run was **228/228 with 3 fails**; two were mine and both were **test defects, not product
defects** — the brief's warning was the right warning:

### 3.6 ⛔ Two tests asserted the opposite of their own stated design

**(a) `MoreThanOneSurfaceIsResolvable` — an unsatisfiable assertion.** It asserted
`DistinctOrdinals.Num() > 1`, but **all four meshes have exactly one render slot** (measured:
`slots=1 distinct_ordinals=1 [WetConcrete]` on each), so `> 1` is false for them whatever surface
is authored. It could never have gone green. Its own error text said it:

> *"SM_Ground_Park_Geo resolves EVERY render slot to ordinal 1 … **Expected ordinal 1**"*
> — observed **equals** expected, reported as a failure.

This is AGENTS.md §3 trap 8, the same species as the recorded `340 > 400` case. Corrected to
assert what its message always claimed: *this slot resolves to its own authored ordinal*.
Cross-mesh discrimination was already asserted separately. **AGENTS.md §4.1's caution applies
directly — a rule copied from the brief ("expect these to move off RED") was wrong, and the
instrument was checked before the product was.**

**(b) `MaterialInstanceNeedsTheOverrideFlag` — an invalid fixture.** It called
`NewObject<UMaterialInstance>(GetTransientPackage())`, but `UMaterialInstance` is
`UCLASS(abstract, BlueprintType, MinimalAPI)` (`MaterialInstance.h`), so the engine fired
`UObjectGlobals.cpp:3295 Ensure condition failed: false — "Class which was marked abstract was
trying to be loaded in Outer /Engine/Transient. None MaterialInstance"` from `…Tests.cpp:492`.
A handled ensure counts as a failure, which made a broken fixture look like a product defect —
the same shape as the fall-death contract fixed in `3771bca`. Fixture changed to the concrete
`UMaterialInstanceConstant`; `bOverridePhysMaterial` and `PhysMaterial` are both declared on the
base, so it is the same gate. It now passes, and the engine behaviour it claims is reproduced:

```
bOverridePhysMaterial=0 -> reads ordinal 0      (parent fallback, MaterialInstance.cpp:2169-2171)
bOverridePhysMaterial=1 -> reads ordinal 1      (WetConcrete,  :2157-2161)
```

**No product code was changed to make a test pass.**

---

## Final gate — `BP_Threat.uasset`

| | Hash | Bytes |
|---|---|---|
| Start | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D` | 77 735 |
| **End** | **`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`** | **77 735** |

**Unchanged.** Never opened for write.

## Cold-read receipts

| File | What |
|---|---|
| `_staging/w11b_fov_truth.json` | bare spawn 90.0 / 37.4974 / focal 35.0 |
| `_staging/w11b_template_diag.json` | sensor width inversion, focal 37.225, component-route matrix |
| `_staging/w11b_lens2.json` | lens authored, cold read PASS ×3 |
| `_staging/w11b_cloth_physmat.json` | cloth flag, assets authored, assignments |
| `_staging/w11b_verify_fresh.json` | fresh-process chain |
| `_staging/w11b_final.json` | final cold read: lens ×3 PASS, cloth true, surfaces |
| `_staging/testrun_w11_nullrhi.log.copy` · `testrun_w11b_nullrhi.log.copy` · `testrun_w11b_rhi.log.copy` | suite arithmetic |

## Open

1. **CS_03_Dawn render check** — the only item in this lane with no measurement behind it. Needs a
   PIE capture per candidate at the authored lens and an eye count against the 17/28 incumbent.
2. **CS_02_Factory** 25 frames 2.90° outside the cone — a camera-path problem, deliberately not
   masked by the lens.
3. `SharedMaterialIsRefused` proves its refusal against a **missing** asset path, not a shared one.
4. `SetMaterialUsage` is unreachable from Python on 5.8, so the cloth flag went on via the
   deprecated property. It verified, but a future 5.x could remove it.