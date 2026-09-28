# PHYSICS_REBUILD — Grandpa's PhysicsAsset, 24-bone endoskeleton

**Target asset:** `E:\GNight\Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` (5 248 B, 14.09.2026 23:04:56)
**Target mesh:** `E:\GNight\Content\GN_Character\GN_Grandpa.uasset` (77 400 936 B, 14.09.2026 23:04:55)
**Engine:** UE 5.8.3, CL 58210709, `++UE5+Release-5.8`
**Companion script:** `E:\GNight\_staging\build\rebuild_physics.py`
**Date:** 2026-09-27. Offline pass — the editor was **not** opened, no build was run, no `.uasset` was written.

---

## 1. The verified bone list, and where it came from

**This list is ASSET-VERIFIED, not documentation-derived.** I did not take it from `AGENTS.md` or any `Research\*.md`; I read the `FName` table out of the skeleton package itself.

```powershell
$b = [IO.File]::ReadAllBytes("E:\GNight\Content\GN_Character\GN_Grandpa_Skeleton.uasset")
[regex]::Matches([Text.Encoding]::ASCII.GetString($b), '[\x20-\x7E]{3,}') |
  ForEach-Object { $_.Value }
```

The tail of the `FName` table is the reference-skeleton bone list, in order, terminated by the `EBoneTranslationRetargetingMode::Animation` marker and the `SoftObjectProperty` import of `PreviewSkeletalMesh`:

| # | Bone | # | Bone |
|---|---|---|---|
| 0 | `root` | 12 | `fingers_R` |
| 1 | `pelvis` | 13 | `thigh_L` |
| 2 | `spine_01` | 14 | `shin_L` |
| 3 | `spine_02` | 15 | `foot_L` |
| 4 | `spine_03` | 16 | `thigh_R` |
| 5 | `neck` | 17 | `shin_R` |
| 6 | `head` | 18 | `foot_R` |
| 7 | `jaw` | | |
| 8 | `clavicle_L` | | |
| 9 | `upperarm_L` | | |
| 10 | `forearm_L` | | |
| 11 | `hand_L` | | |

**24 bones, exactly.** The earlier "25 bones" claim is confirmed refuted. `GN_Endo` also appears in the table — that is the Blender armature name carried in as the `PreviewSkeletalMesh` display string, **not** a 25th bone.

The same scan on `GN_Grandpa_PhysicsAsset.uasset` is what proves the blocker. Its `FName` table contains:

- body names: **`pelvis`**, **`spine_03`** — and nothing else
- geometry: `KSphylElem`, `SphylElems`, `Radius`, `Length`, `Center`, `Rotation` — **no** `KSphereElem`, `FKBoxElem`, `BoxElems`, `TaperedCapsuleElems`
- settings: `CollisionEnabled` → `ECollisionEnabled::QueryAndPhysics`, `CollisionTraceFlag` → `CTF_UseSimpleAsComplex`, `PreviewSkeletalMesh` → `/Game/GN_Character/GN_Grandpa`

**Verdict: 2 bodies, both `KSphylElem`, on `pelvis` and `spine_03`.** No head, no arm, no forearm, no thigh, no shin. This confirms the brief from the primary artefact rather than from a second-hand note.

### 1.1 The stature figure is contested — and the script resolves it

| Figure | Source | Claimed as measured? |
|---|---|---|
| **189 cm** | `Research\aaa_detail_execution_plan.md:9` — "189 cm tall (import scale 1:1 verified)" | **yes** |
| 190 cm | `Research\DOCS_TRUTH_AUDIT.md` §G6 | no, and it resolves to 189 |
| 182 cm | `AGENTS.md` §3.2, `GDD.md`, `Research\chaos_cloth_setup_spec_2026-09-27.md:400` | no |

189 cm is the only figure anyone claims to have measured, so the radii in §3 are derived against it. **But the script does not hardcode it.** `USkeletalMesh::GetBounds()` is `UFUNCTION(BlueprintCallable)` (`SkeletalMesh.h:841-842`), so the script measures the real stature at runtime and prints a `STATURE DIVERGENCE` warning plus a scale factor if it differs from 189 by more than 6 cm. That closes the 182-vs-189 conflict with data instead of another opinion.

---

## 2. Why 2 bodies is a real blocker, not a cosmetic gap

1. **Cloth (todo #9) has nothing to rest on.** `Research\chaos_cloth_setup_spec_2026-09-27.md:623-641` establishes that the *only* collision source for Chaos Cloth in 5.8 is the PhysicsAsset — `ClothLODData.h:40-42` carries `UE_DEPRECATED(all, "This property is no longer supported. Use a Physics Asset instead.") FClothCollisionData CollisionData_DEPRECATED;`. That same file, §6.2, already flagged the consequence: *"the collision shapes that matter for a cloak are the pelvis/spine capsule, the two upper-arm capsules, and the head… If the cloak's collar (at ~1.45 m) sits above the spine capsule's top, the upper cloak will have nothing to rest on and will collapse inward."* With only `pelvis` and `spine_03` present, the arms and head are uncovered and the collar has no arm to sit on.
2. **The arms pass through walls and through the player.** A `USkeletalMeshComponent` with a PhysicsAsset derives its collision bodies from that asset. With no arm bodies, the limbs generate no collision at all. The ragdoll is also degenerate — two bodies and one constraint is not a ragdoll.

---

## 3. The body table

### 3.1 Rules, not hardcoded coordinates

`FKSphylElem` is a **cylinder of `Length` capped by two hemispheres of `Radius`**, so total height = `Length + 2 × Radius` (`SphylElem.h:35-40`). The axis is bone-local **+Z**.

Two rules generate every number:

- **`Center`** = the midpoint between the covered chain's first bone origin and its far joint, expressed in the body's own parent space. `USceneComponent::GetSocketTransform` is `UFUNCTION(BlueprintCallable)` (`SceneComponent.h:800-801`) and `USkinnedMeshComponent` overrides it (`SkinnedMeshComponent.h:1360`), so `get_socket_transform(bone, TransformSpace.PARENT)` is exactly the space `AggGeom.Center` lives in.
- **`Length`** = the measured distance between those same two points, so the hemispherical caps land **on** the joints rather than inside them.

**Only `Radius` is a design constant.** Everything else is measured at runtime. No coordinate in this document is a magic number, and the script prints the measured `Center` and `Length` for every body so the numbers are auditable after the first run.

⚠ Chains that end at a **leaf** bone (`head`, `jaw`, `fingers_*`, `foot_*`) have no far joint to measure to. The script uses the bone-origin span, which **under-reports**, logs a `log_warning` naming the bone, and the table below flags those rows. Add the overhang by hand for those three.

### 3.2 The table

Design target: a **tall thin trunk capsule plus thin limb rods** — a 1.82 m metal endoskeleton, not a fat humanoid. 11 bodies.

| # | Body (`BoneName`) | Bones absorbed | Prim | **R (cm)** | Expected L (cm) | Expected total H (cm) | % of 189 |
|---|---|---|---|---|---|---|---|
| 1 | `pelvis` | `pelvis`, `spine_01`, `spine_02`, `spine_03`, `neck` | `KSphylElem` | **9.0** | ~64 | ~82 | 43 % |
| 2 | `head` | `head` | `KSphylElem` | **9.0** | ~9 ⚠ leaf | ~27 | 14 % |
| 3 | `jaw` | `jaw` | `KSphylElem` | **5.0** | ~0 ⚠ leaf | ~10 | 5 % |
| 4 | `upperarm_L` | `clavicle_L`, `upperarm_L` | `KSphylElem` | **3.5** | ~38 | ~45 | 24 % |
| 5 | `upperarm_R` | `clavicle_R`, `upperarm_R` | `KSphylElem` | **3.5** | ~38 | ~45 | 24 % |
| 6 | `forearm_L` | `forearm_L`, `hand_L`, `fingers_L` | `KSphylElem` | **3.0** | ~42 | ~48 | 25 % |
| 7 | `forearm_R` | `forearm_R`, `hand_R`, `fingers_R` | `KSphylElem` | **3.0** | ~42 | ~48 | 25 % |
| 8 | `thigh_L` | `thigh_L` | `KSphylElem` | **4.0** | ~46 | ~54 | 29 % |
| 9 | `thigh_R` | `thigh_R` | `KSphylElem` | **4.0** | ~46 | ~54 | 29 % |
| 10 | `shin_L` | `shin_L`, `foot_L` | `KSphylElem` | **3.5** | ~46 | ~53 | 28 % |
| 11 | `shin_R` | `shin_R`, `foot_R` | `KSphylElem` | **3.5** | ~46 | ~53 | 28 % |

`KSphylElem` for all 11 — deliberately, and not only because it is what the generator makes (`EFG_Sphyl` is the `FPhysAssetCreateParams` default, `PhysicsAssetUtils.h:48`). A capsule is the only primitive that gives a free hemispherical cap at each joint, which is exactly the ball a ragdoll constraint wants, and it is rotatable via `FKSphylElem::Rotation` if a chain is not axis-aligned. `KBoxElem` is the wrong tool for a body with a spherical joint; `KCapsuleElem` in UE is the *same* primitive as `KSphylElem` (`SphylElem` is UE's internal name for a capsule), so there is no third option to choose between.

### 3.3 Where every radius comes from

Anthropometric fractions of stature, applied at H = 189 cm. Girth fractions are Drillis & Contini (the standard body-measurement reference); each is converted to a diameter by ÷π, then scaled to the frame.

**Trunk, R 9.0 → Ø 18.0 cm.** Flesh chest girth ≈ 0.245 H = 46.3 cm → Ø 14.7 cm. Waist 0.199 H = 37.6 → Ø 12.0. Hip 0.217 H = 41.0 → Ø 13.1. Ø 18.0 is **1.22 × the flesh chest** — inflated over flesh because the collision body has to carry the rib rings and the cloak, not just the spine. A 5.3:1 length-to-diameter ratio (64 : 12 cylinder) is what "tall thin capsule" means numerically.

**Head, R 9.0 → Ø 18.0 cm.** `AGENTS.md` §3.2 records the head reduced to "**~7 голов фигуры**" — 189 / 7 = **27.0 cm** head height, so `Length` = 27.0 − 18.0 = 9.0. Head breadth of 18.0 cm is **1.16 ×** the 15.5 cm anthropometric head breadth, because the frame carries the stretched face (the 30×38 MediaPipe mask grid, `AGENTS.md` §3.2) and the hood rim.

⚠ **This is the one dimension I expect LO to argue with.** The head capsule is exactly as wide as the trunk capsule. That is correct for a Stitchwraith — a face wider than its own ribcage is the whole read — but it is not what a human ragdoll looks like. It is called out here rather than buried.

**Arms, R 3.5 / 3.0.** Flesh upper-arm girth 0.111 H = 21.0 cm → Ø 6.7. Forearm 0.093 H = 17.6 → Ø 5.6. Wrist 0.055 H = 10.4 → Ø 3.3. So R 3.5 is **1.05 ×** the flesh upper arm and R 3.0 is **1.07 ×** the flesh forearm — the rods are *thinner than the hands they end in*, which is the skeletal read. The arm chain is the documented **0.80 m** (`AGENTS.md` §3.2, "руки 0.80м"), split as clavicle 0.10 / upperarm 0.28 / forearm 0.25 / hand 0.13 / fingers 0.04. Note 0.80 m is *shorter* than the 0.91 m anthropometric shoulder-to-wrist — correct for a stooped old man, and it is why the arms are grouped as they are.

**Legs, R 4.0 / 3.5.** Flesh thigh girth 0.164 H = 31.0 → Ø 9.9. Calf 0.126 H = 23.8 → Ø 7.6. R 4.0 is **0.81 ×** the flesh thigh, R 3.5 is **0.92 ×** the flesh calf. Bone spans: hip joint 0.530 H = 100.2 → knee 0.285 H = 53.9 = 46.3 cm; knee 53.9 → ankle 0.040 H = 7.6 = 46.3 cm. With the caps, consecutive leg capsules overlap by ~10 cm at the knee, and thigh-to-trunk by ~11 cm at the hip — no gaps.

**`jaw`, R 5.0, `bContributeToMass = false`.** The jaw articulates for the "тс-с-с" whisper, but a *collision* body for it adds nothing — it sits inside the head capsule. It is kept (it costs one shape, and it keeps the auto-generated body rather than deleting it) but excluded from mass so a ragdoll does not develop a phantom 3 kg chin.

### 3.4 How this compares to what already exists

| | Old asset | New | Note |
|---|---|---|---|
| Bodies | 2 | 11 | |
| `pelvis` radius | *(unread without opening the asset — `UNVERIFIED`)* | 9.0 | the script prints the old value before overwriting it |
| Trunk coverage | `pelvis` + `spine_03` as **two** bodies | one capsule `pelvis`→`neck` | 2 bodies → 1 removes one self-collision pair and gives the cloak one continuous convex |
| Head / arms / legs | none | 9 bodies | the actual blocker |

⚠ **`UNVERIFIED`:** the old `pelvis` / `spine_03` radii and lengths are binary in the asset and were not decoded — the script prints both on the way in, so the first run settles it.

---

## 4. Python vs C++ — the verdict

### 4.1 The brief's premise is right, its reason is wrong

The cloth audit recorded that `USkeletalBodySetup` declares no `BoneName` UPROPERTY. **`USkeletalBodySetup` genuinely does not declare one** — `SkeletalBodySetup.h` (74 lines, read in full) contains only `FindPhysicalAnimationProfile` ×2, `GetPhysicalAnimationProfiles`, `PostEditChangeProperty`, `AddPhysicalAnimationProfile`, `RemovePhysicalAnimationProfile`, `UpdatePhysicalAnimationProfiles`, `DuplicatePhysicalAnimationProfile`, `RenamePhysicalAnimationProfile`, `CurrentPhysicalAnimationProfile`, `bSkipScaleFromAnimation`, and the private `PhysicalAnimationData`.

**But `BoneName` exists two levels up**, and the audit read the wrong two headers:

```cpp
// Engine\Source\Runtime\PhysicsCore\Public\BodySetupCore.h:25-27
/** Used in the PhysicsAsset case. Associates this Body with Bone in a skeletal mesh. */
UPROPERTY(Category=BodySetup,VisibleAnywhere)
FName BoneName;
```

`UPhysicsAssetFactory` / `UBodySetup` / **`USkeletalBodySetup` : `UBodySetup` : `UBodySetupCore`**. The `FName` table of the 2-body asset contains the literal string `BoneName`, which is the serialisation-side confirmation.

### 4.2 …and it is still not writable from Python

`VisibleAnywhere` expands to `CPF_Edit | CPF_EditConst`. The PythonScriptPlugin refuses `CPF_EditConst` on **both** write paths:

```cpp
// PropertyAccessUtil.h:101
static const uint64 RuntimeReadOnlyFlags = CPF_EditConst | CPF_BlueprintReadOnly;
// PropertyAccessUtil.h:104
static const uint64 EditorReadOnlyFlags = CPF_EditConst;
```

- `set_editor_property(name, value)` → `EditorReadOnlyFlags` (`PyWrapperObject.cpp:906`)
- attribute assignment `body.bone_name = "pelvis"` → `RuntimeReadOnlyFlags` (`PyWrapperObject.h`, `SetPropertyValue` default)

Both are hard refusals, not warnings. **So the audit's conclusion survives, for a reason one level deeper than the one it gave.**

### 4.3 …but the *association* is still reachable from Python

Reading the headers was not enough. `USkeletalMeshEditorSubsystem` has a **non-modal, `UFUNCTION(BlueprintCallable)`** asset creator:

```cpp
// Editor\SkeletalMeshEditor\Public\SkeletalMeshEditorSubsystem.h:317-325
/**
 * This function creates a PhysicsAsset for the given SkeletalMesh with the same settings as if it were created through FBX import
 * @Param SkeletalMesh: The SkeletalMesh we want to create the PhysicsAsset for
 * @Param bSetToMesh: If true the created physics asset will be used by the skeletal mesh.
 * @Param LodIndex: Use the specified LOD to create the physics asset.
 */
UFUNCTION(BlueprintCallable, Category = "Editor Scripting | SkeletalMesh")
static UE_API UPhysicsAsset* CreatePhysicsAsset(USkeletalMesh* SkeletalMesh, bool bSetToMesh = true, int32 LodIndex = 0);
```

Its implementation calls the generator **directly, with no dialog**:

```cpp
// Editor\SkeletalMeshEditor\Private\SkeletalMeshEditorSubsystem.cpp:1096
FString ObjectName = FString::Printf(TEXT("%s_PhysicsAsset"), *SkeletalMesh->GetName());
// :1103-1119  reuses an existing UPhysicsAsset of that name
// :1124-1127
FPhysAssetCreateParams NewBodyData;
NewBodyData.LodIndex = LodIndex;
bool bSuccess = FPhysicsAssetUtils::CreateFromSkeletalMesh(NewPhysicsAsset, SkeletalMesh, NewBodyData, CreationErrorMessage, bSetToMesh);
```

and C++ then does the assignment Python cannot:

```cpp
// Developer\PhysicsUtilities\Private\PhysicsAssetUtils.cpp:109-122
void CreateNewBodyAtIndexInternal(UPhysicsAsset* const PhysAsset, const FName InBodyName, const FPhysAssetCreateParams& Params, const int32 BodyIndex)
{
    USkeletalBodySetup* NewBodySetup = NewObject<USkeletalBodySetup>(PhysAsset, NAME_None, RF_Transactional);
    NewBodySetup->CollisionTraceFlag = CTF_UseSimpleAsComplex;
    NewBodySetup->PhysicsType = PhysType_Default;
    NewBodySetup->BoneName = InBodyName;                       // <-- line 117, the C++-only line
    PhysAsset->SkeletalBodySetups[BodyIndex] = NewBodySetup;
    PhysAsset->UpdateBodySetupIndexMap();                      // <-- line 121
    PhysAsset->UpdateBoundsBodiesArray();                      // <-- line 122
    ...
}
```

Note also `CreateNewBody` (`PhysicsAssetUtils.cpp:1660-1674`) is **idempotent per bone name** — `if (BodyIndex != INDEX_NONE) return BodyIndex;`. Re-running the rebuild is safe, and the existing `pelvis` / `spine_03` body objects are reused rather than duplicated.

**The object name is `<MeshName>_PhysicsAsset` = `GN_Grandpa_PhysicsAsset`** — the *same package the mesh already points at*. This is an in-place rebuild, not a second asset.

### 4.4 VERDICT

| Operation | From Python? | Evidence |
|---|---|---|
| Create/regenerate the `UPhysicsAsset` in place | **YES** | `SkeletalMeshEditorSubsystem.h:324-325` BlueprintCallable; `cpp:1096,1127` |
| Set `BoneName` on a body directly | **NO** | `BodySetupCore.h:26-27` `VisibleAnywhere` → `CPF_EditConst`; `PropertyAccessUtil.h:101,104` |
| Write `AggGeom` / `FKSphylElem` / `FKBoxElem` | **YES** | `BodySetup.h:158`, `AggregateGeom.h:30-34`, `SphylElem.h:27-40`, `BoxElem.h:27-42` — all `EditAnywhere`, no `EditConst` |
| Set `DefaultInstance` collision fields | **YES** | `BodySetup.h:287-288`, `BodyInstance.h:376-377, 391-392, 567-568` — all `EditAnywhere` |
| Read bone transforms + mesh bounds | **YES** | `SceneComponent.h:800-801`, `SkinnedMeshComponent.h:1360`, `SkeletalMesh.h:841-846` |
| Walk the bone hierarchy | **YES** | `SkeletalMeshEditorSubsystem.h:233-234, 241-242` BlueprintCallable statics |
| **Add a body for a bone the generator skipped** | **NO** | would require `BoneName` — needs the C++ below, or the Physics Asset Editor UI |
| Set per-channel collision responses that reach the runtime | **NO** | see §6 |

**What the script therefore does, and does not claim:** it calls `create_physics_asset` to get correctly-bound bodies, then reshapes every one of them to the §3 design. If the generator produces a body the design does not list, the script reports it rather than deleting it. If the design lists a body the generator did not produce, the script reports a **GAP** and stops short of pretending.

⚠ **Which bones the generator actually produces is `UNVERIFIED`.** It depends on `CalcBoneInfoLength` over the real 271 k-vertex mesh (`PhysicsAssetUtils.cpp:325-353`) with `MinBoneSize = 20 cm`, so small bones get welded into their parent. `clavicle_*`, `fingers_*` and `foot_*` are the likely casualties — which is harmless, because §3 absorbs them anyway. The script prints the full generated list, so one run settles it.

⚠ `CreatePhysicsAsset` uses a **default-constructed** `FPhysAssetCreateParams` (`cpp:1124`), *not* `UPhysicsAssetGenerationSettings`. Seeding those editor settings from Python changes nothing here; they only affect the manual "Create Bodies" dialog. The effective, unchangeable settings are `PhysicsAssetUtils.h:44-63`: `MinBoneSize 20`, `GeomType EFG_Sphyl`, `VertWeight EVW_DominantWeight`, `bAlwaysUseVertices true`, `bIncludeChildBones true`, `bAutoOrientToBone true`, `bCreateConstraints true`, `bWalkPastSmall true`, `bBodyForAll false`, `bDisableCollisionsByDefault true`, `AngularConstraintMode ACM_Limited`. `EFG_Sphyl` is exactly the primitive §3 wants, and `bDisableCollisionsByDefault = true` is right for thin rods.

### 4.5 The C++ for any GAP

If the run reports gaps, this `FPhysicsAssetUtils` call from a C++ editor commandlet adds the missing bodies. **It cannot be a Python script** — that is the finding, not a workaround.

```cpp
// UGNPhysicsFixCommandlet.h  -- add to GrandpaNightEditor
#pragma once
#include "Commandlets/Commandlet.h"
#include "UGNPhysicsFixCommandlet.generated.h"

UCLASS()
class UGNPhysicsFixCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    UGNPhysicsFixCommandlet();
    virtual int32 Main(const FString& Params) override;
};
```

```cpp
// UGNPhysicsFixCommandlet.cpp
// GrandpaNightEditor.Build.cs must add:
//   PrivateDependencyModuleNames.Add("PhysicsUtilities");
// Run:
//   UnrealEditor-Cmd.exe E:\GNight\NightWithGrandpa.uproject -run=GNPhysicsFix -unattended -nop4
#include "UGNPhysicsFixCommandlet.h"

#include "PhysicsAssetUtils.h"                       // Developer\PhysicsUtilities\Public
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PhysicsEngine/SphylElem.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/Package.h"

namespace
{
    // One capsule, written the way FKAggregateGeom actually stores it.
    // There is NO combined Elems array: FKAggregateGeom has only the typed
    // members SphereElems / BoxElems / SphylElems / ConvexElems /
    // TaperedCapsuleElems / LevelSetElems / SkinnedLevelSetElems /
    // MLLevelSetElems / SkinnedTriangleMeshElems (AggregateGeom.h:27-52), and
    // GetElementCount() sums them (AggregateGeom.h:72-75). So a capsule goes
    // into SphylElems specifically.
    void SetCapsule(USkeletalBodySetup& Body, const FName ElemName,
                    const FVector& Center, float Radius, float Length,
                    bool bContributeMass)
    {
        Body.AggGeom.EmptyElements();   // clears ALL nine typed arrays, AggregateGeom.h:547-558

        FKSphylElem Sphyl;
        Sphyl.Center            = Center;
        Sphyl.Rotation          = FRotator::ZeroRotator;   // bone-local +Z, see section 3.1
        Sphyl.Radius            = Radius;
        Sphyl.Length            = Length;
        Sphyl.Name              = ElemName;
        Sphyl.bContributeToMass = bContributeMass;
        Body.AggGeom.SphylElems.Add(Sphyl);

        Body.CollisionTraceFlag = CTF_UseSimpleAsComplex;

        // This is the line Python cannot make. SetCollisionProfileName is a real
        // C++ method (BodyInstance.h:1298) and it RESOLVES the per-channel
        // responses via LoadProfileData (BodyInstance.cpp:698-716), which is
        // exactly the step section 6.3 shows is unreachable from Python.
        Body.DefaultInstance.SetCollisionProfileName(FName(TEXT("PhysicsActor")));

        Body.InvalidatePhysicsData();
    }
}

int32 UGNPhysicsFixCommandlet::Main(const FString& Params)
{
    static const FString MeshPath(TEXT("/Game/GN_Character/GN_Grandpa.GN_Grandpa"));
    USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath);
    if (!Mesh) { UE_LOG(LogTemp, Error, TEXT("no mesh at %s"), *MeshPath); return 1; }

    UPhysicsAsset* Phys = Mesh->GetPhysicsAsset();
    if (!Phys) { UE_LOG(LogTemp, Error, TEXT("mesh has no PhysicsAsset")); return 1; }

    // Same defaults USkeletalMeshEditorSubsystem::CreatePhysicsAsset uses
    // (PhysicsAssetUtils.h:44-63) -- it default-constructs FPhysAssetCreateParams
    // and only overrides LodIndex (SkeletalMeshEditorSubsystem.cpp:1124-1125).
    FPhysAssetCreateParams GenParams;
    GenParams.GeomType    = EFG_Sphyl;
    GenParams.MinBoneSize = 20.0f;

    // CreateNewBody(PhysicsAssetUtils.h:250) is the exported wrapper. It is
    // idempotent per bone name (PhysicsAssetUtils.cpp:1664-1668) and delegates
    // to CreateNewBodyAtIndexInternal, which is the ONLY place BoneName is set
    // (PhysicsAssetUtils.cpp:117) and which also maintains BodySetupIndexMap and
    // BoundsBodies (:121-122).
    const int32 HeadIdx = FPhysicsAssetUtils::CreateNewBody(Phys, FName(TEXT("head")), GenParams);
    const int32 JawIdx  = FPhysicsAssetUtils::CreateNewBody(Phys, FName(TEXT("jaw")),  GenParams);
    if (!Phys->SkeletalBodySetups.IsValidIndex(HeadIdx) ||
        !Phys->SkeletalBodySetups.IsValidIndex(JawIdx))
    {
        UE_LOG(LogTemp, Error, TEXT("CreateNewBody returned a bad index"));
        return 1;
    }

    // Centers and lengths from the section 3.1 rule, MEASURED IN BONE-PARENT
    // SPACE. Copy the real values out of the Python script's log -- the
    // comments below are the expected magnitudes, not the shipped numbers.
    //   head: head-bone origin + (0, 0, ~4.5)   R 9.0  L 9.0
    //   jaw : jaw-bone  origin + (0, 0,  0.0)   R 5.0  L 6.0
    // The head/jaw rows are the two flagged leaf bones in section 3.2: their
    // true length cannot be measured, so LENGTH HERE IS A DESIGN DECISION and
    // the offset must come from the measurement log.
    SetCapsule(*Phys->SkeletalBodySetups[HeadIdx], TEXT("head"),
               FVector(0.0, 0.0, 4.5), 9.0f, 9.0f, true);
    SetCapsule(*Phys->SkeletalBodySetups[JawIdx],  TEXT("jaw"),
               FVector(0.0, 0.0, 0.0), 5.0f, 6.0f, false);

    // Redundant after CreateNewBody, but harmless and it makes the intent
    // explicit: BodySetupIndexMap is ONLY rebuilt by PostLoad
    // (PhysicsAsset.cpp:120-128) and PostEditUndo (:619-620), so an in-memory
    // edit leaves it stale. This is why the Python path ends save-then-reopen.
    Phys->UpdateBodySetupIndexMap();
    Phys->UpdateBoundsBodiesArray();
    Phys->MarkPackageDirty();
    Mesh->MarkPackageDirty();

    // UPackage::SavePackage(UPackage*, UObject*, const TCHAR*, const FSavePackageArgs&)
    // -- Package.h:1204. Passing nullptr for the filename lets the engine derive it.
    const bool bPhys = UPackage::SavePackage(Phys->GetOutermost(), Phys,  nullptr, FSavePackageArgs());
    const bool bMesh = UPackage::SavePackage(Mesh->GetOutermost(),  Mesh,  nullptr, FSavePackageArgs());
    UE_LOG(LogTemp, Display, TEXT("saved physasset=%d mesh=%d"), bPhys, bMesh);
    return (bPhys && bMesh) ? 0 : 1;
}
```

**Verified for this snippet:** `FPhysicsAssetUtils::CreateNewBody(UPhysicsAsset* const, const FName, const FPhysAssetCreateParams&)` → `int32` (`PhysicsAssetUtils.h:250`); `FKAggregateGeom` has no `Elems` member and `EmptyElements()` clears all nine typed arrays (`AggregateGeom.h:27-52`, `:547-558`); `FKSphylElem::bContributeToMass` is inherited from `FKShapeElem` (`ShapeElem.h:157-158`) and defaults to `true` (`:44`, `:55`); `FBodyInstance::SetCollisionProfileName(FName)` (`BodyInstance.h:1298`); `UPackage::SavePackage` 4-arg form (`Package.h:1204`).

**Still `UNVERIFIED` in this snippet:** the `head` and `jaw` `Center` offsets and the `jaw` `Length` — they depend on the measurement log, which does not exist yet. Everything else is header-verified.


---

## 5. Exact run order (main thread)

0. **Back up** `Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` and `GN_Grandpa.uasset`. The script overwrites both.
1. **Do not** start PIE. Do **not** run a build.
2. Open the project, wait for full load. Prefer an **empty / untitled map** — the measurement pass spawns a helper `ASkeletalMeshActor` (destroyed again, but the level stays dirty) and the script never saves a level.
3. `Tools ▸ Execute Python Script…` → `E:\GNight\_staging\build\rebuild_physics.py`. Or add `--dry-run` first to check preconditions, the bone tree and the stature without writing.
4. Read the **whole** log. Four things decide whether you go on:
   - `3. STATURE MEASUREMENT` → `RESULT: OK`, not `STATURE DIVERGENCE`
   - `2. BONE HIERARCHY` → `RESULT: MATCH`
   - `5. WHAT THE GENERATOR ACTUALLY PRODUCED` → more than 2 bodies
   - `8. GAP REPORT` → **must be empty.** A gap means §4.5.
5. If and only if all four pass: **close and reopen the editor.** `UPhysicsAsset::PostLoad` (`PhysicsAsset.cpp:120-128`) rebuilds `BodySetupIndexMap` and `BoundsBodies` from disk. `CreateNewBodyAtIndexInternal` does maintain them in memory (`:121-122`), but the save/reload makes the on-disk asset authoritative and clears any stale in-memory map — the generator's own `MarkPackageDirty` path is the one Epic relies on.
6. Run the §7 tests.

---

## 6. The collision-behaviour risk

### 6.1 Both shipping levels change

`GN_Grandpa.uasset` is the mesh `BP_Threat` uses in `L_ParkNight` and `L_FactoryNight`, and `chaos_cloth_setup_spec_2026-09-27.md:634-636` already confirmed that `GN_Grandpa` — not `GN_Grandpa_v43` — is the one carrying the PhysicsAsset reference. So this rebuild lands in **both** levels simultaneously. There is no per-level opt-out.

### 6.2 The specific ways existing behaviour changes

| Change | Blast radius |
|---|---|
| `pelvis` + `spine_03` → **one** `pelvis` capsule spanning `pelvis`→`neck` | `spine_03` disappears as a body. Anything that looked up a body by that name, or traced against that bone specifically, changes. `FindControllingBodyIndex` / `GetBodyIndicesBelow` (`PhysicsAsset.h:299-311`) now resolve `spine_03` and its descendants to the `pelvis` body. |
| 9 new bodies on arms and legs | **New colliders that did not exist.** Grandpa's arms and legs now stop the player's capsule. If any level has a corridor, doorway or navmesh gap narrower than his arm span (~45 cm each side), he can no longer fit through it. Check `L_TowerNight` deck geometry when that `.umap` exists — it does not yet, so this is a future risk, not a present one. |
| `CollisionTraceFlag = CTF_UseSimpleAsComplex` on all 11 | Simple collision stays authoritative, matching the generator (`:113`). Line traces against the mesh hit the rods, not the 241 654 render triangles — a large and intended perf win, but it changes trace hit positions. |
| `bContributeToMass = false` on `jaw` | Ragdoll mass distribution shifts. Only matters if ragdoll is ever simulated. |
| `BoundsBodies` grows from 2 to 11 | `USkeletalMeshComponent` bounds grow to enclose the arms and legs. `CalcAABB` (`PhysicsAsset.h:313`) and `CanCalculateValidAABB` (`:323`) will report a different AABB, which changes **culling** and any `Component Bounds` query. Grandpa may stop being culled at distances where he previously was. |
| Skeletal-mesh collision profile | see below — this is the one that does not work from the script. |

### 6.3 Why the arms will still pass through the player after the rebuild

This is the finding that matters most, and it is **not** a physics-asset problem.

`ACharacter` sets its own mesh's collision profile in its constructor:

```cpp
// Runtime\Engine\Private\Character.cpp:130-132
static FName MeshCollisionProfileName("CharacterMesh");
Mesh->SetCollisionProfileName(MeshCollisionProfileName);
Mesh->SetGenerateOverlapEvents(false);
```

and that profile **ignores the Pawn channel**:

```ini
# Engine\Config\BaseEngine.ini:3112
+Profiles=(Name="CharacterMesh",CollisionEnabled=QueryOnly,ObjectTypeName="Pawn",
  CustomResponses=((Channel="Pawn",Response=ECR_Ignore),(Channel="Vehicle",Response=ECR_Ignore),
  (Channel="Visibility",Response=ECR_Ignore)),bCanModify=False)
```

while the player's capsule is:

```ini
# Engine\Config\BaseEngine.ini:3110
+Profiles=(Name="Pawn",CollisionEnabled=QueryAndPhysics,ObjectTypeName="Pawn",...)
```

`Pawn` **ignores** `Pawn`, and it is only `QueryOnly` besides. **So even with 11 perfect bodies, Grandpa's mesh will not block the player** — the component-level profile overrides the per-body template. The two `InitCapsuleSize` calls that *do* work today are the movement capsules, and they are what currently stops the player:

```cpp
// Character\GNCharacter.cpp:23   (player)
GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);   // R 34, half-height 82 -> 164 cm total
// GNThreat.cpp:24              (Grandpa)
GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f);   // R 44, half-height 96 -> 192 cm total
```

`InitCapsuleSize(Radius, HalfHeight)`, so `192` is the **full** capsule height and `96` is the half-height — the earlier audit's "radius 44 / height 192" was right, and reading `192` as a half-height would have been wrong by 2×.

⚠ **Writing `DefaultInstance.CollisionProfileName` from Python does not fix this, and the script says so.** Resolution happens in `FBodyInstance::SetCollisionProfileName` (`BodyInstance.cpp:698`), which only runs for a *deferred* profile (`SetCollisionProfileNameDeferred`, `:691-695`) or from `ApplyDeferredCollisionProfileName` (`:682`) — and the only caller in the engine is `UPrimitiveComponent::PostInitProperties` (`PrimitiveComponent.cpp:1802-1808`), i.e. the **component's** instance, not the `UBodySetup` template. The per-channel array (`FCollisionResponse::ResponseArray`, `BodyInstance.h:306-307`) reaches the runtime container only via `FCollisionResponse::UpdateResponseContainerFromArray` (`:279`), plain C++. So the script's `10. COLLISION REACHABILITY CHECK` will report `Pawn != BLOCK` and says so in as many words.

**The durable fix, for the main thread — I did not touch `Config/`:**

```ini
; Config\DefaultEngine.ini, add to the [/Script/Engine.CollisionProfile] section
+Profiles=(Name="GN_Endoskeleton",CollisionEnabled=QueryAndPhysics,ObjectTypeName="PhysicsBody",
  CustomResponses=((Channel="WorldStatic",Response=ECR_Block),(Channel="Pawn",Response=ECR_Block),
  (Channel="PhysicsBody",Response=ECR_Block),(Channel="Camera",Response=ECR_Ignore)),
  HelpMessage="GN thin endoskeleton: must block Pawn, unlike CharacterMesh",bCanModify=False)
```

then in `BP_Threat`, on the Skeletal Mesh component: **Collision Preset = `GN_Endoskeleton`**, and **Set Generate Overlap Events = true** (`Character.cpp:132` sets it false).

Do **not** instead change `CharacterMesh` in `BaseEngine.ini` — that is engine-wide and would give every character in every project the same wrong behaviour.

---

## 7. Verification

Every step below needs a real PIE run with eyes on it. Nothing here is verifiable from a log alone.

### V1 — Asset-level, before PIE

- [ ] `GN_Grandpa_PhysicsAsset` reports **11 bodies**, all `KSphylElem`, no `KSphereElem` / `FKBoxElem` leftovers.
- [ ] Every body's `BoneName` is non-empty and resolves to a real skeleton bone.
- [ ] `BoundsBodies` is 11 entries, not 2.
- [ ] `GN_Grandpa.uasset` still points at `GN_Grandpa_PhysicsAsset`.
- [ ] The script log's `8. GAP REPORT` is empty.

### V2 — The blocker this was filed for: the player cannot walk through his arms

The test that matters, and the one that is **not** satisfied by the physics asset alone (§6.3).

1. Open `L_ParkNight`, PIE, New Game.
2. Console: `showdebug capsules`. You should see **two** capsules — the player (R 34) and Grandpa (R 44). Their extents are unchanged by this work; that is the baseline.
3. Walk into Grandpa's **extended arm** during a Charge. Expected: the player capsule is stopped by a *visible* arm, roughly shoulder-width away from the visual mesh.
   - **If the player stops short of the arm** → the `GN_Endoskeleton` profile from §6.3 is not applied. Stop here; the physics asset is fine, the component profile is not.
   - **If the player stops well before the arm** → the body is too fat. Re-derive the radius from the script log.
4. Repeat against a **leg** while he walks. The legs are the easiest read because the movement capsule's R 44 does not reach them laterally.
5. Walk into his **torso**. Expect no change from today's behaviour — the R 44 movement capsule already handled that, and the trunk body is *thinner* than it. If the torso feels different, something is wrong.
6. **Regression:** confirm he still paths through the level. If he sticks on railings or fence posts, a limb rod is too fat — reduce that body only.

### V3 — Cloth collides (todo #9)

Per `chaos_cloth_setup_spec_2026-09-27.md` §6.2, with `bCollideWithEnvironment` **off** and `bUseSphylsOnly` **true**:

- [ ] The cloak collar rests on the **trunk** capsule instead of collapsing inward. This is the specific failure the spec predicted from the 2-body asset (`:654-657`).
- [ ] The cloak drapes over an **upper arm** when he raises it in `GN_Grab`. There was no arm body before; if this does not happen, the arm body is missing or misplaced.
- [ ] Self-collision (`SelfCollisionThickness 1.4`) does **not** fight the rods. `bDisableCollisionsByDefault = true` (`PhysicsAssetUtils.h:56`) should prevent it; if the cloak shudders against his chest, the collision-disable table needs attention.
- [ ] Turn `bCollideWithEnvironment` on only after the art pass — the spec is explicit (`:666-669`) that against the current greybox checkerboard floor it is noise.

### V4 — The body-count side effect

- [ ] `showdebug` / the viewport's `stat` panel shows no new culling popping. `BoundsBodies` growing 2 → 11 legitimately enlarges the component AABB (§6.2).
- [ ] A line trace at Grandpa's chest still hits him, and now hits a *rod* rather than render triangles. Confirm the hit `BoneName` is `pelvis`, not `spine_03` — `spine_03` is no longer a body.

### V5 — Editor state

- [ ] No stray `ASkeletalMeshActor` left in the level outliner. If there is one, the script's destroy failed and it logged why.
- [ ] The level was **not** saved by the script. If the level shows as dirty, that is the measurement helper; discard it.

---

## 8. What is settled vs what is not

**Asset-verified on this pass:**
- 24 bones, names and order, from `GN_Grandpa_Skeleton.uasset`'s `FName` table.
- The physics asset has exactly 2 bodies (`pelvis`, `spine_03`), both `KSphylElem`, `QueryAndPhysics`, `CTF_UseSimpleAsComplex`.
- `USkeletalBodySetup` declares no `BoneName`; `UBodySetupCore` does, as `VisibleAnywhere` / `CPF_EditConst`.
- `USkeletalMeshEditorSubsystem::CreatePhysicsAsset` is BlueprintCallable and non-modal; it produces exactly `GN_Grandpa_PhysicsAsset`.
- Player capsule R 34 / half-height 82; Grandpa R 44 / half-height 96.
- `CharacterMesh` ignores the `Pawn` channel; `PhysicsActor` blocks everything.

**Open, and honestly open:**
- ⛔ **Which bones the generator produces.** Needs one run. The script prints it.
- ⛔ **The old `pelvis` / `spine_03` radii.** Binary, not decoded. The script prints them before overwriting.
- ⛔ **True stature.** 182 / 189 / 190 all on disk. The script measures it and warns.
- ⛔ **Whether the per-channel responses can be made to stick from Python at all.** §6.3 argues they cannot; the reachability check will confirm or refute on the first run.
- ⛔ **Whether the 3 leaf-bone rows** (`head`, `jaw`, feet) need hand-added overhang after measurement.
- ⛔ **The `head` / `jaw` `Center` and the `jaw` `Length` in the §4.5 snippet.** Placeholders until a measurement run produces them; they are called out inline in the code.

**Refuted along the way:**
- ~~`USkeletalBodySetup` has no `BoneName` anywhere~~ → inherited from `UBodySetupCore`.
- ~~A PhysicsAsset cannot be built from Python~~ → it can, via `SkeletalMeshEditorSubsystem::CreatePhysicsAsset`.
- ~~`UPhysicsAssetFactory` is the way in~~ → it opens a modal `OpenNewBodyDlg` (`PhysicsAssetFactory.cpp:122`) and returns `nullptr` unless a human clicks OK. Unusable headless.
- ~~"GN_Grandpa.h:~24 radius 44 / height 192"~~ → `GNThreat.h` has no capsule declaration at all; the numbers are at `GNThreat.cpp:24`, and 192 is the *total* height, not the half-height.
- ~~`GNCharacter.h`/`.cpp` are at `Source\GrandpaNight\`~~ → they are at `Source\GrandpaNight\Character\`.
