# Design — Grandpa endoskeleton PhysicsAsset rebuild and the `GN_Endoskeleton` profile

**Status:** read-only design lane, 2026-12-07, HEAD `b0cb55e` (working tree as measured this
session). This file is the only thing the lane wrote. It does not edit `Source/`, `Config/`,
`Content/`, does not build, and does not open the editor.

**Task sources:** `README.md:899` (O12 — "2 тела … Нужен профиль `GN_Endoskeleton` — правка
`Config/`"), `README.md:2241-2245` ("Пересобрать `GN_Grandpa_PhysicsAsset` … в ассете **2 тела**
(`pelvis`, `spine_03`, оба `KSphylElem`) на 24 кости"), `docs/ROADMAP.md:244` (P1-9),
`GDD.md:195-201` (§8 — the endoskeleton concept the collision must serve).

---

## 0. Premises in the brief that are wrong, and the corrected numbers

The brief says "mesh bounds 325.1 cm at scale 0.5906". **Both numbers are historical and neither
is the live state.** The v43 mesh was reimported at w94 (`626d964 w94: fix Grandpa 100x bone-scale
defect (cmanim3 reimport + materials/cloth rebind)`), and the suite of record measures the result
in its own process:

```
_staging/testrun_w99e1_nullrhi.log.copy:4800
[GNLog] threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00
:3939
refbone scale gate: max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25
```

So on the live asset: **raw mesh height 181.9 cm (exact 181.865 from the units lane's own
measurement), every bone scale = 1.0, component scale = 196 / 181.865 = 1.077722.** The capsule
is **44 r / 98 half-height = 196 cm**, not 192:

```cpp
// Source/GrandpaNight/GNThreat.cpp:891
GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);
```

`0.5906` is `192 / 325.1`; `0.60289` is `196 / 325.1`, which was the state before w94. Anything in
the old prose that divides by 325.1 is stale. The rest of the brief checks out: v43 is the live
mesh (`GNThreat.cpp:1171-1172`, `:1187`, `:1191`), the skeleton has 24 bones, the asset has 2
bodies, and `CharacterMesh` cannot block the player.

---

## 1. Measured current state

### 1.1 The asset on disk

`Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` — **5 183 B** (re-measured this session).

Byte scan (`rg -a -o -N` on the binary, the only instrument available without the editor):

| token | count | meaning |
|---|---|---|
| `SkeletalBodySetup` | 2 | class/FName reference; the **object** count is confirmed independently by the suite: `bodies=2` (`_staging/testrun_w99e1_nullrhi.log.copy:6067`, `:6069`) |
| `pelvis`, `spine_03` | 1 each | the only two bone names in the FName table |
| `SphylElems` / `KSphylElem` | 1 / 1 | capsule geometry, FName table entry (deduplicated — **not** an element count) |
| `ACM_Limited` | 1 | angular constraint mode limited |
| `ConeConstraint`, `TwistConstraint` | 1 each | one joint's limit sets |
| `GN_Grandpa.GN_Grandpa` | 1 | `PreviewSkeletalMesh` = the **old** mesh, not v43 |

⛔ **The per-body radii, lengths, centers and rotations are `UNVERIFIED`.** They are serialized
tagged-property floats; the byte scan reads the property *names* only. The instrument that reads
them is the editor or a C++ test, e.g. `USkeletalBodySetup::AggGeom` (the existing suite already
walks `SkeletalBodySetups` in `GNNThreatCollisionTests.cpp:1357-1391`). Do not quote a radius from
this file.

The asset's git history is the recovery baseline plus the 5.9 migration (`2857d31`, `ce1fa9e`) —
it has never been regenerated since the 2026-09-28 attempt failed (see §3.4).

### 1.2 The skeleton — 24 bones

Instrument: `rg -a -o -N "<explicit bone alternation>" GN_Grandpa_Skeleton.uasset` (11 642 B).
This is deliberate: a first pass in a prior session used `[ -~]{4,}` and **missed `jaw`**, which
is three characters — the count came out 23. The corrected scan returns:

```
root pelvis spine_01 spine_02 spine_03 neck head jaw
clavicle_L upperarm_L forearm_L hand_L fingers_L
clavicle_R upperarm_R forearm_R hand_R fingers_R
thigh_L shin_L foot_L
thigh_R shin_R foot_R
```

24 names. `jaw` is also present twice in `GN_Grandpa_v43.uasset`, i.e. the mesh binds it.

### 1.3 The live mesh and what it references

`Content\GN_Character\GN_Grandpa_v43.uasset` — **8 135 357 B**. Byte scan:
`GN_Grandpa_PhysicsAsset` ×6, `GN_Grandpa_Skeleton` ×6, `ChaosClothAsset` ×3, `SkeletalMesh` ×36.

The cloth binding that must survive any work here is on this mesh and was last measured at
`_staging/w11_RECEIPT.md:58`: `GN_Grandpa_v43` → `mesh_clothing_assets = 1`
(`ChaosClothAssetSKMClothingAsset_0`), and the E1 receipt re-proved the cloth is simulating and
seated (`_staging/testrun_w99e1_nullrhi.log.copy:3945`, `pin seats: n=1419 mean_err=0.0cm
max_err=0.0cm`).

The old `GN_Grandpa.uasset` (77 400 998 B) points at the same `GN_Grandpa_PhysicsAsset`. It is
legacy — the live mesh is swapped in at BeginPlay — but the suite still asserts **both** meshes
carry physics (`GNNThreatCollisionTests.cpp:1308`, `GrandpaMeshesCarryPhysics`).

### 1.4 The component's collision setup, as it is today

```cpp
// Source/GrandpaNight/GNThreat.cpp:1056
ThreatMesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);

// :1108-1113 — the narrowing that follows it
ThreatMesh->SetCollisionResponseToChannel(ECC_Pawn,        ECR_Block);
ThreatMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
ThreatMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
ThreatMesh->SetCollisionResponseToChannel(ECC_Visibility,  ECR_Ignore);
ThreatMesh->SetCollisionResponseToChannel(ECC_Camera,      ECR_Ignore);
ThreatMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
```

It is applied twice on purpose — the constructor, then BeginPlay (`:1332`), because a deferred
profile write in a constructor is discarded by `PostInitProperties` (the reason is spelled out at
`:1300-1332`). The rationale for the whole function is in `GNThreat.h:326-343`:

> `ACharacter` puts its mesh on "CharacterMesh" … `CollisionEnabled=QueryOnly` with
> `Pawn=ECR_Ignore` … So against the player's QueryAndPhysics capsule the limb bodies cannot
> produce a contact constraint at all: they are detectable and they cannot obstruct.

The measured result of the current code is in the suite log, not in a comment:

```
_staging/testrun_w99e1_nullrhi.log.copy:4801
[GNLog] threat collision profile=Custom enabled=3 objectType=5 pawn=2 worldStatic=0 physicsBody=0
```

`Custom` is **correct for the current code**: writing any response after
`SetCollisionProfileName` runs `FBodyInstance::SetResponseToChannel`, which calls
`InvalidateCollisionProfileName` and rewrites the name to `Custom` (`BodyInstance.cpp:567` in the
engine version the code cites; the test documents this at `GNNThreatCollisionTests.cpp:394-418`).
That is exactly why a **named** profile is the better end state: the name should say what the
table means.

### 1.5 Where the config stands — there is no profile section at all

```
rg -c "^\s*\+Profiles=|^\s*\+DefaultChannelResponses=|^\[/Script/Engine.CollisionProfile\]" Config/DefaultEngine.ini
→ 0 matches (exit 1)
```

The C++ comment says the same thing at `GNThreat.cpp:1039-1042`:

> This project has NO `[/Script/Engine.CollisionProfile]` section at all -
> `Config/DefaultEngine.ini` declares no `+Profiles` and no `+DefaultChannelResponses` — so a
> purpose-named profile would have to be added to `Config/` to exist at all.

`Config/DefaultEngine.ini` is **938 lines**; its last section is the navmesh block ending at
`:938`. The engine's own profiles, measured in **UE 5.9** (the code comments cite 5.8 lines and
are 2 lines off — `BaseEngine.ini:3113` in the comment is `:3115` here):

```
E:/fortnite/UE_5.9/Engine/Config/BaseEngine.ini:3112
+Profiles=(Name="Pawn",CollisionEnabled=QueryAndPhysics,ObjectTypeName="Pawn",CustomResponses=((Channel="Visibility",Response=ECR_Ignore)),HelpMessage="Pawn object. Can be used for capsule of any playerable character or AI. ",bCanModify=False)
:3114
+Profiles=(Name="CharacterMesh",CollisionEnabled=QueryOnly,ObjectTypeName="Pawn",CustomResponses=((Channel="Pawn",Response=ECR_Ignore),(Channel="Vehicle",Response=ECR_Ignore),(Channel="Visibility",Response=ECR_Ignore)),HelpMessage="Pawn object that is used for Character Mesh. All other channels will be set to default.",bCanModify=False)
:3115
+Profiles=(Name="PhysicsActor",CollisionEnabled=QueryAndPhysics,ObjectTypeName="PhysicsBody",CustomResponses=,HelpMessage="Simulating actors",bCanModify=False)
```

`PhysicsActor` is the right **base** — QueryAndPhysics, object type PhysicsBody, empty
CustomResponses ⇒ every channel defaults to `ECR_Block`. The design below keeps that base's
semantics and gives the narrowed table a name. `PhysicsActorIsTheRightBase`
(`GNNThreatCollisionTests.cpp:581-662`) stays valid and stays green: it tests the engine profile,
not the component's choice.

### 1.6 The scale chain: an authored capsule dimension is multiplied at body creation

This is the fact that most of the table below depends on, and it is engine source, not a guess:

```cpp
// Engine/Source/Runtime/Engine/Private/PhysicsEngine/BodyInstance.cpp:1520
Instance->Scale3D = Transform.GetScale3D();
// :1370 — the shapes are built with that scale
BodySetup->AddShapesToRigidActor_AssumesLocked(Instance, Instance->Scale3D, SimplePhysMat, ...);
```

and the transform handed to `InitBody` is the bone transform, on the **game path**:

```cpp
// Engine/Source/Runtime/Engine/Private/SkeletalMeshComponentPhysics.cpp
// :826  void USkeletalMeshComponent::InitArticulated(FPhysScene* PhysScene)
// :883  InstantiatePhysicsAsset(*PhysicsAsset, Scale3D, Bodies, Constraints, PhysScene, this, RootBodyIndex, Aggregate);
// :928  InstantiatePhysicsAsset_Internal(PhysAsset, Scale3D, OutBodies, OutConstraints, BoneTMCallable, ...)
// :925      return GetBoneTransform(BoneIndex);        // the BoneTMCallable
// :1072 FTransform BoneTransform = BoneTransformGetter(BoneIndex);
// :1084 BodyInst->InitBody(PhysicsAssetBodySetup, BoneTransform, OwningComponent, PhysScene, SpawnParams);
```

The `checkf` at `:924` is what makes this the path that runs: it asserts the bone transforms are
valid whenever the component is registered, so the `GetBoneTransform` "not valid → Identity"
fallback cannot silently apply here. (The `…RefPose` variants at `:941`/`:962` exist for editor
use and are not what `InitArticulated` calls.)

```cpp
// Engine/Source/Runtime/Engine/Private/Components/SkinnedMeshComponent.cpp:2552
return GetBoneTransform(BoneIdx, GetComponentTransform());
// :2615
return GetComponentSpaceTransforms()[BoneIdx] * LocalToWorld;
```

So **body scale = bone-space scale × component scale**. Today both factors are known: bone scale
= 1.0 (`:3939` above), component scale = 1.077722. Therefore:

> **An authored `FKSphylElem` radius `r` becomes `r × 1.077722` world cm.
> Author `r = R_world / 1.077722`.**

The same applies to `Length`. `Center` and `Rotation` are not scaled by `Scale3D` — they are the
element's placement in the bone's frame — so they must come from the generator's fit, not from a
hand-derived vector.

---

## 2. The target asset

### 2.1 Identity and ownership

**Recommendation: create a new asset, `Content\GN_Character\GN_Grandpa_v43_PhysicsAsset.uasset`,
owned by `GN_Grandpa_v43`, and leave `GN_Grandpa_PhysicsAsset` on the legacy mesh.**

- The two meshes no longer share a size (v43 was reimported at w94; the old mesh was not), so one
  asset cannot be correctly fitted to both.
- `SkeletalMeshEditorSubsystem::CreatePhysicsAsset` names the asset `<MeshName>_PhysicsAsset` in
  the mesh's own folder (`SkeletalMeshEditorSubsystem.cpp:1108`), so a call on v43 produces
  exactly `GN_Grandpa_v43_PhysicsAsset` — no name invention is needed.
- The legacy mesh keeps a valid asset, so `GrandpaMeshesCarryPhysics` (`GNNThreatCollisionTests.cpp:1308`)
  stays true for both meshes.

Rejected alternatives:

- **Regenerate `GN_Grandpa_PhysicsAsset` in place.** It silently changes the legacy mesh's
  collision, and Python cannot set `PreviewSkeletalMesh` through `get_editor_property` — measured
  in 5.8 (`_staging/build/v43_physassign.json`: `"skeletal_body_setups"` and
  `"preview_skeletal_mesh"` both "not python-visible"). The 5.9 declaration is still
  `UPROPERTY()` with no specifier (`PhysicsAsset.h:184`); whether attribute-style assignment
  (`pa.preview_skeletal_mesh = mesh`) would work is `UNVERIFIED`. It would be an editor-manual job
  with no Python receipt.
- **`AssetTools.create_asset` + `UPhysicsAssetFactory`.** Unusable headless: the factory requires
  a `TargetSkeletalMesh` that can only be set by an asset-picker dialog
  (`PhysicsAssetFactory.cpp:44-50`), and with none set it opens a modal
  `FMessageDialog::Open` (`:74-85`) — a hang, not an error. (The known "factory INSTANCE, not
  class" trap is real for `create_asset`, but fixing it does not make this factory scriptable.)

### 2.2 The body table

Source table: `_staging/blender/out/physics_table_24.md` (24 rows, generated from
`bone_rest_measurements.json` on the **177 cm** Blender basis). It is rescaled here to the
**196 cm** frame and then to **mesh space** by the measured factors:

```
k_world = 196 / 177            = 1.107345      (177-basis → 196 world frame)
S       = 196 / 181.865        = 1.077722      (world → authored mesh space; body scale)
k_asset = k_world / S = 181.865/177 = 1.027486
```

**`R_asset` and `L_asset` are the numbers to write into the asset.** `R_world` / `L_world` are the
acceptance values a runtime test multiplies `R_asset` by `S` to recover.

| bone | coll | R (177) | L (177) | R world (196) | L world (196) | **R asset** | **L asset** |
|---|---|---|---|---|---|---|---|
| `pelvis` | **QAP** | 8.50 | 0.00 | 9.412 | 0.000 | **8.734** | **0.000** |
| `spine_01` | **QAP** | 7.00 | 5.12 | 7.751 | 5.670 | **7.192** | **5.261** |
| `spine_02` | **QAP** | 7.00 | 5.12 | 7.751 | 5.670 | **7.192** | **5.261** |
| `spine_03` | **QAP** | 7.00 | 3.04 | 7.751 | 3.366 | **7.192** | **3.124** |
| `neck` | **QAP** | 6.00 | 1.05 | 6.644 | 1.163 | **6.165** | **1.079** |
| `head` | **QAP** | 8.00 | 9.09 | 8.859 | 10.066 | **8.220** | **9.340** |
| `clavicle_L` | **QAP** | 3.50 | 12.25 | 3.876 | 13.565 | **3.596** | **12.587** |
| `upperarm_L` | **QAP** | 3.20 | 26.68 | 3.544 | 29.544 | **3.288** | **27.413** |
| `forearm_L` | **QAP** | 2.80 | 25.51 | 3.101 | 28.248 | **2.877** | **26.211** |
| `hand_L` | **QAP** | 2.60 | 9.86 | 2.879 | 10.918 | **2.671** | **10.131** |
| `thigh_L` | **QAP** | 3.80 | 36.42 | 4.208 | 40.329 | **3.904** | **37.421** |
| `shin_L` | **QAP** | 3.20 | 38.61 | 3.544 | 42.755 | **3.288** | **39.671** |
| `clavicle_R` | **QAP** | 3.50 | 12.25 | 3.876 | 13.565 | **3.596** | **12.587** |
| `upperarm_R` | **QAP** | 3.20 | 26.68 | 3.544 | 29.544 | **3.288** | **27.413** |
| `forearm_R` | **QAP** | 2.80 | 25.51 | 3.101 | 28.248 | **2.877** | **26.211** |
| `hand_R` | **QAP** | 2.60 | 9.86 | 2.879 | 10.918 | **2.671** | **10.131** |
| `thigh_R` | **QAP** | 3.80 | 36.42 | 4.208 | 40.329 | **3.904** | **37.421** |
| `shin_R` | **QAP** | 3.20 | 38.61 | 3.544 | 42.755 | **3.288** | **39.671** |
| `root` | NC | — | — | — | — | — | — |
| `jaw` | NC | — | — | — | — | — | — |
| `fingers_L` | NC | — | — | — | — | — | — |
| `foot_L` | NC | — | — | — | — | — | — |
| `fingers_R` | NC | — | — | — | — | — | — |
| `foot_R` | NC | — | — | — | — | — | — |

Design rules carried from the table (its own "why" column, condensed):

- **QAP = 18 bones**: pelvis, the three spine segments, neck, head, both clavicles, both upper
  arms, forearms, hands, both thighs, both shins. The clavicles are in the list **for the cloth**:
  the cloak collar needs a shoulder to sit on, and the current 2-body asset has nothing above the
  pelvis for it.
- **NC = 6 bones**: `root` (a 95 cm scene offset — a capsule there is a phantom cylinder inside the
  body), `jaw` (inside the head capsule, and a shape would fight the whisper animation),
  `fingers_L/R` (10 cm rods at the tips of a Charge are the classic snag failure, for zero gameplay
  benefit), `foot_L/R` (18 cm rods at z 0.03-0.21 m are where every floor seam lives, and the R44
  movement capsule already owns the floor).

### 2.3 What the generator will actually produce

`CreatePhysicsAsset` uses default `FPhysAssetCreateParams` — it exposes no parameter argument
(`SkeletalMeshEditorSubsystem.h:325`, `.cpp:1100-1139`; the defaults are
`PhysicsAssetUtils.h:46-56`: `MinBoneSize=20`, `MinWeldSize≈0`, `GeomType=EFG_Sphyl`,
`bCreateConstraints=true`, `bBodyForAll=false`, `bDisableCollisionsByDefault=true`).

On this rig the outcome was measured on 2026-09-28 (`_staging/blender/out/physics_apply_report.json`):
**19 bodies generated**, and the run's own log records the absences:

```
actual absent    : fingers_L, fingers_R, jaw, neck, root
```

- `root`, `jaw`, `fingers_*` are skipped because their vertex span is below `MinBoneSize`;
- `neck` is **welded into its parent** — the engine's own comment: `MyMergedSize <
  Params.MinBoneSize` ⇒ "Too small to make a body for, so let's merge with parent bone"
  (`PhysicsAssetUtils.cpp:329-331`). Its merged vertex span is below the 20 cm threshold on this
  mesh, which is why the 2026-09-28 run has no `neck` body.
- `foot_L/R` **are** generated (their span passes the threshold) and must be emptied by the
  implementation.

So the Python path reaches **17 of the 18 QAP bodies** — everything except `neck`. Two ways to the
18th, neither required for the gameplay outcome:

1. **Plan B-C++ (scriptable, exact).** `FPhysicsAssetUtils::CreateNewBody(PhysAsset, TEXT("neck"),
   Params)` (`PhysicsAssetUtils.h:250`; implementation `PhysicsAssetUtils.cpp:1660-1674`) adds the
   body; then the same reshape code writes its capsule from the table. Needs a small editor-only
   helper in the project module (the project has precedent for editor-side test accessors).
2. **Editor-manual.** Open the asset → Preview Mesh = `GN_Grandpa_v43` → lower "Min Bone Size" →
   Generate Bodies. `PhysicsAssetEditorSharedData.cpp:2757-2767` shows Generate uses the preview
   mesh and `UPhysicsAssetGenerationSettings->CreateParams`. No Python receipt; not preferred.

**Phase-1 acceptance is 17 QAP bodies.** The neck capsule (13.4 cm total, R 6.2) is enclosed by
`spine_03` (R 7.2) and `head` (R 8.2) and adds nothing a player can touch; add it only if the
render gate or the cloth shows a gap at the collar.

> ⛔ **AMENDED BY MEASUREMENT 2026-12-09 — the reimported v43 mesh produces 15, not 17.**
> The E4W write run censused a fresh generator on the CURRENT mesh:
> `ROSTER bodies=15 constraints=14 neck=absent feet=none extra=none`
> (`logs/w18_e4_write_20261209-094023Z.log.copy:2822`), and the driver's required-body
> pre-check aborted on `hand_L,hand_R` before anything was saved. The hands' design
> length is 10.131 cm — under the same `MinBoneSize=20` threshold the neck falls to —
> so on this mesh **both hands are welded as well as the neck**. The 2026-09-28
> "19 bodies / absent neck only" reading above was a DIFFERENT mesh (pre-reimport).
> The accepted Phase-1 roster is now **measured**: 15 generator bodies + 3 Plan-B
> creations (`neck`, `hand_L`, `hand_R` via `ApplyBodyTable`'s `CreateIfMissing` path,
> which joints each to its parent and shapes the capsule from the table numbers) =
> **18 bodies / 17 constraints**. The table rows for the hands now carry
> `required=False, create_if_missing=True`; every capsule is still verified
> post-apply. The "17 of 18" claim and the 19-body prediction are history.

### 2.4 Constraints

Keep the generated constraints. `bCreateConstraints=true` and each body gets one joint to the
nearest ancestor that has a body — the engine walks up the tree
(`PhysicsAssetUtils.cpp:508-538`), so `head` will joint to `spine_03` when `neck` has no body.
`ACM_Limited` is already set on all three angular motions (`:532-534`).

**Predicted count: `ConstraintSetup.Num() == SkeletalBodySetups.Num() - 1`** (19 bodies → 18
constraints). Do not hand-author joints and do not pin the number before reading it from the run;
the tree walk is the authority.

### 2.5 Per-body switches and the target profile

Two separate switches, both must be right:

1. **Body participation** — `UBodySetupCore::CollisionReponse` (`BodySetupCore.h:40-41`,
   `EditAnywhere`, writable): leave QAP bodies at their default enabled, and for the two generated
   feet call `agg_geom.empty_elements()` **and** set `collision_enabled = NoCollision`. The shape
   removal is what removes the mass; the flag is what removes it from the simulation set (the
   distinction is the prior script's own comment, `physics_apply_ue_v2.py:459-466`).
2. **World filtering** — the component profile below. `CollisionTraceFlag` stays
   `CTF_UseSimpleAsComplex` (what the generator sets, `PhysicsAssetUtils.cpp:113`).

**The `GN_Endoskeleton` profile.** Append exactly this to `Config/DefaultEngine.ini` (the file has
no `[/Script/Engine.CollisionProfile]` section; append after the last line, `:938`):

```ini
[/Script/Engine.CollisionProfile]
; Grandpa's endoskeleton limb bodies. It is PhysicsActor with a name and the five ignores the
; code used to write by hand. Channels not listed (Vehicle, Destructible) keep the engine
; default, ECR_Block -- same as the current runtime table (GNThreat.cpp:1104-1107).
+Profiles=(Name="GN_Endoskeleton",CollisionEnabled=QueryAndPhysics,ObjectTypeName="PhysicsBody",CustomResponses=((Channel="Pawn",Response=ECR_Block),(Channel="WorldStatic",Response=ECR_Ignore),(Channel="WorldDynamic",Response=ECR_Ignore),(Channel="Visibility",Response=ECR_Ignore),(Channel="Camera",Response=ECR_Ignore),(Channel="PhysicsBody",Response=ECR_Ignore)),HelpMessage="Grandpa endoskeleton: limb bodies block the player Pawn only.")
```

Why a named profile and not the existing narrowing:

- **It is the contract.** `GetCollisionProfileName()` becomes `GN_Endoskeleton` instead of
  `Custom`; an artist sees the intent in the editor; a test can assert by name.
- **The current name lies.** `Custom` is indistinguishable from any other ad-hoc table; the
  measured log already prints `profile=Custom` (`:4801`).
- **No behaviour change is intended.** The six-channel table is exactly the current runtime table.
  Vehicle/Destructible stay at the profile default Block, preserving `GNThreat.cpp:1104-1107`.

**C++ change** in `AGNThreat::ApplyEndoskeletonCollision` (`GNThreat.cpp:1020-1114`). Replace
`:1056` + `:1108-1113` with a named-profile apply and an explicit, loud fallback:

```cpp
static const FName GNEndoskeletonProfileName(TEXT("GN_Endoskeleton"));
FCollisionResponseTemplate EndoTemplate;
if (UCollisionProfile::Get()->GetProfileTemplate(GNEndoskeletonProfileName, EndoTemplate))
{
    ThreatMesh->SetCollisionProfileName(GNEndoskeletonProfileName);
}
else
{
    // The config section is missing. Keep the measured behaviour and say which path ran;
    // a silent fallback would make a deleted ini line look like a working build.
    ThreatMesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
    ThreatMesh->SetCollisionResponseToChannel(ECC_Pawn,        ECR_Block);
    ThreatMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
    ThreatMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
    ThreatMesh->SetCollisionResponseToChannel(ECC_Visibility,  ECR_Ignore);
    ThreatMesh->SetCollisionResponseToChannel(ECC_Camera,      ECR_Ignore);
    ThreatMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
}
```

`UCollisionProfile::Get()` is safe from a constructor: it is
`GetMutableDefault<UCollisionProfile>()` plus a one-time `LoadProfileConfig()`
(`CollisionProfile.cpp:57-68`), and `GetProfileTemplate` is `CollisionProfile.h:219`. The
`[GNLog] threat collision profile=…` line (`:1353-1362`) then records which branch ran, because it
reads the component back instead of echoing the constants.

---

## 3. Procedure

### 3.1 Preconditions and order

1. **One editor lane, no other agent in `Content/`, `Config/`, or `Source/`.** The editor is a
   single shared resource and UBT refuses to run while it is open (AGENTS §2.1 rule 5, §2.3).
2. **Back up first:** `Content\GN_Character\GN_Grandpa_v43.uasset` and
   `GN_Grandpa_PhysicsAsset.uasset` → `_staging/roadmap/backup_physicsasset_<date>/`. Do not back
   up into `Content/`.
3. **Do not reimport, replace or resave the mesh's geometry.** The only permitted write to
   `GN_Grandpa_v43.uasset` is the `PhysicsAsset` pointer, and only if the asset-level assignment
   route is used (§3.5).
4. Build order is kill → build → launch. The launcher pattern that already works is
   `_staging/w99_e1_clothfix_go.ps1` (`-unattended -nopause -NoLiveCoding -nullrhi
   -ExecCmds="py <script>" -abslog=<log>`, `PackageRestoreData.json` re-armed, bounded deadline,
   kill by exact process).

### 3.2 Step 0 — measure `S` in the implementation's own process (do not inherit 1.077722)

Write a probe that loads `GN_Grandpa_v43`, reads `Mesh->GetBounds()` and prints
`2*BoxExtent.Z`, and — if a component is available — the derived scale from the same expression
the game uses:

```cpp
// GNThreat.cpp:1281-1285
const double MeshHeightCm  = 2.0 * MeshBounds.BoxExtent.Z;
const double TargetHeightCm = 2.0 * Capsule->GetScaledCapsuleHalfHeight();
const double Scale = TargetHeightCm / MeshHeightCm;
```

The probe must also read the number the table actually divides by — a body's **runtime**
`FBodyInstance::Scale3D` (`BodyInstance.h:570-572`). The suite's `MeshKeepsCollisionBodies`
already spawns a threat in a world (`GNNThreatCollisionTests.cpp:969`), so a one-line `AddInfo`
there prints it; do that first and remove it after the receipt.

Expected this session: mesh `181.865`, `Scale = 1.077722` (the log's `1.0777` is the 4-dp form),
body `Scale3D = (1.0777, 1.0777, 1.0777)`. If any of them differs, **stop** and re-derive:
`R_asset = R_world / K`, where `K` is the measured body scale and `R_world = R177 × 196/177` for
the shipped 196 cm capsule. When `K = 196 / mesh_height` this collapses to
`R_asset = R177 × mesh_height / 177`, which is the §2.2 column. Record the probe as
`_staging/roadmap/physicsasset_probe.json` — the receipt's first line.

### 3.3 Step 1 — create the asset (once)

```python
mesh = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_v43")
pa = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
```

This is the call proven by `_staging/blender/physics_apply_ue_v2.py:432`; it is a static
`BlueprintCallable` (`SkeletalMeshEditorSubsystem.h:325`) and Python calls it on the class. It:

- names the asset `GN_Grandpa_v43_PhysicsAsset` (`SkeletalMeshEditorSubsystem.cpp:1108`);
- reuses an existing object of that name rather than overwriting it (`:1115-1126`);
- regenerates the body set with `FPhysicsAssetUtils::CreateFromSkeletalMesh(..., bSetToMesh=True)`
  (`:1139`), which also empties `CollisionDisableTable` (`PhysicsAssetUtils.cpp:310`).

⛔ **Never call it twice on a populated asset.** `CreateNewBody` returns the existing body for a
bone name it already has (`PhysicsAssetUtils.cpp:1664-1668`) while `CreateNewConstraint` appends a
new joint every time (`:1648`) — a second run duplicates the constraint set and keeps stale
geometry for any body it does not re-fit. The implementation script must detect the existing asset
and **skip generation**, going straight to the reshape.

### 3.4 Step 2 — the reshape, and the trap that killed the 2026-09-28 attempt

The failed attempt mutated the element in place:

```python
# _staging/blender/physics_apply_ue_v2.py:482-498  — BROKEN
sphyl = sphyls[0]
sphyl.set_editor_property("radius", 8.5)
sphyl.set_editor_property("length", 0.0)
```

It read back `pelvis: radius wrote 8.500 reads 3.000` for **every** body
(`_staging/blender/out/physics_apply_report.json`, `mismatched`), and its own verdict was "NOT
SAVING". The cause is Python struct-copy semantics: the element fetched from `body.agg_geom` is a
copy; mutating it never reaches the asset.

The working shape is the whole-struct write (`_staging/build/rebuild_physics.py:578-597`):

```python
src = body.agg_geom.sphyl_elems[0]              # READ ONLY — a copy
elem = unreal.KSphylElem()
elem.set_editor_property("name", bone)
elem.set_editor_property("center", src.center)      # keep the generator's fit
elem.set_editor_property("rotation", src.rotation)  # keep the bone axis the generator solved
elem.set_editor_property("radius", R_asset)         # from the §2.2 table
elem.set_editor_property("length", L_asset)
elem.set_editor_property("contribute_to_mass", True)

geom = unreal.KAggregateGeom()
geom.set_editor_property("sphyl_elems", [elem])
geom.set_editor_property("box_elems", [])
geom.set_editor_property("sphere_elems", [])
geom.set_editor_property("convex_elems", [])
geom.set_editor_property("tapered_capsule_elems", [])
geom.set_editor_property("level_set_elems", [])
body.set_editor_property("agg_geom", geom)
body.set_editor_property("collision_trace_flag", CTF)          # resolve_enum(...), see below
body.default_instance.set_editor_property("collision_enabled", CE_QAP)
```

The three enum handles are resolved once, not typed literally: the proven script's
`resolve_enum("CollisionEnabled", ["QUERY_AND_PHYSICS", ...])` and
`resolve_enum("CollisionTraceFlag", ["USE_SIMPLE_AS_COMPLEX", ...])`
(`physics_apply_ue_v2.py:375-382`). A hard-coded `unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX`
is a guess; the probe prints which spelling the build actually has.

Rules for this step:

- **Read bodies by attribute, not by `get_editor_property`.** `pa.skeletal_body_setups` works
  (the prior script enumerated 19 bodies that way); `pa.get_editor_property("skeletal_body_setups")`
  raised "Failed to find property" (`_staging/build/v43_physassign.json`) because the array is
  declared `UPROPERTY(instanced)` with no specifier (`PhysicsAsset.h:212-213`).
  `bone_name` is `VisibleAnywhere` (`BodySetupCore.h:26-27`): read it, never write it.
- **Keep `center` and `rotation`.** `FKSphylElem`'s axis is its own +Z (`SphylElem.h:28-40`); the
  generator solved the bone axis from the mesh vertices. Forcing `Center=(0,0,L/2)` assumes the
  bone's frame equals the element's, which the measured bone matrix
  (`spine02mat: r0=(1,0,0) r1=(0,-0.34,-0.94) r2=(0,0.94,-0.34)`,
  `_staging/testrun_w99e1_nullrhi.log.copy:3925`) does not license.
- **Resolve enum spellings by probe, once, and fail loudly.** The prior script's
  `_resolve_pawn_enum` (`physics_apply_ue_v2.py:692-735`) is the pattern: try both
  `CollisionEnabled` / `ECollisionEnabled` and the `QUERY_AND_PHYSICS` / `ECR_*` spellings it
  needs, record what was found, and never guess.
- For the two generated feet: `body.agg_geom.empty_elements()` then
  `body.default_instance.set_editor_property("collision_enabled", CE_NC)`.

### 3.5 Step 3 — save, then prove the save in a **fresh process**

1. `unreal.EditorAssetLibrary.save_loaded_asset(pa)`.
2. If the asset-level assignment is used, also `save_loaded_asset(mesh)` — the `PhysicsAsset`
   pointer lives in the mesh package. **This is the only step that writes
   `GN_Grandpa_v43.uasset`**, and it is gated in §4 V4 (cloth binding + E1 cloth test).
   The fallback if that gate fails: assign at runtime in C++ exactly as the mesh swap already
   does (`GNThreat.cpp:1171-1200`), leaving the mesh asset untouched.
3. **Exit the editor. Re-open in a new process and read every body back.** A write that survives
   the session but not the save is the exact failure mode that has already burned this asset once
   (`physics_apply_report.json`: "NOT SAVING"). The read-back is the gate, not the write's return
   value.

### 3.6 Step 4 — config, then code, then build

1. Append the `[/Script/Engine.CollisionProfile]` block from §2.5 (append-only; the file currently
   has no such section, re-verify with the `rg` in §1.5 immediately before editing).
2. Apply the C++ change in §2.5 and update the tests (§4).
3. Kill the editor, build, relaunch (`_staging/rebuild_and_launch.ps1`).

### 3.7 Editor-manual route (fallback only, no receipt)

Open `GN_Grandpa_v43_PhysicsAsset` → Preview Mesh `GN_Grandpa_v43` → Generate Bodies → shape each
capsule by hand from §2.2. Use only if the Python write fails **and** Plan B-C++ is not available.
It is not reproducible and produces no machine receipt; the tests in §4 must still run.

---

## 4. Verification

### V1 — asset gate (headless suite, `-nullrhi`)

New test `NightWithGrandpa.GNThreat.Collision.EndoskeletonBodySetMatchesTheDesign`:

- loads `/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset` and the v43 mesh;
- derives `S = 196.0 / (2 * Mesh->GetBounds().BoxExtent.Z)` — the same expression as
  `GNThreat.cpp:1281-1285`, with `196.0` pinned by `CapsuleSizes` (`GNNThreatCollisionTests.cpp:668-750`);
- asserts, for each QAP bone in §2.2, exactly one sphyl and
  `|R_read − R_world/S| ≤ 0.10` and the same for `L`;
- asserts the shaped-bone **set** equals the QAP list — a count alone is not enough
  (`BodyCount >= 1` is the assertion the current test already calls insufficient,
  `GNNThreatCollisionTests.cpp:1031-1035`);
- asserts every non-QAP bone's `AggGeom.GetElementCount() == 0`;
- asserts `ConstraintSetup.Num() == SkeletalBodySetups.Num() - 1` and every constraint names an
  existing body;
- asserts `CollisionDisableTable.Num() == N*(N-1)/2` (predicted 171 for N=19; `DisableCollision`
  guards self-pairs, `PhysicsAsset.cpp:199-206`).

Sabotage receipts, each run:

| sabotage | expected failure |
|---|---|
| use the old mutate-in-place write (no whole-struct assignment) | radii read the generator's ≈3.0, all 17 fail |
| author `R_world` instead of `R_asset` | pelvis 9.412 vs 8.734 → 0.68 > 0.10; upperarm 3.544 vs 3.288 → 0.26 |
| drop one QAP body / empty one | shaped-set mismatch names the bone |
| add a shape to `foot_L` | NC assertion names `foot_L` |

### V2 — runtime body gate (world is already built by `MeshKeepsCollisionBodies`)

In the spawned-threat test (`GNNThreatCollisionTests.cpp:969`, world `World_45` in the suite log):
for every QAP body read `FBodyInstance::Scale3D` (`BodyInstance.h:572`, public) and
`GetBodyBounds()` (`:960`):

- `Scale3D.X ≈ S` — this is the assertion that catches a **bone-scale** regression (100× would
  make every capsule giant again);
- `|GetBodyBounds().GetCenter() − closest point on the bone segment| ≤ 3 cm` — catches a capsule
  written at the wrong center or with a forced frame.

Sabotage: zero `center`, or write `center = (L/2, 0, 0)`, moves the AABB center off the bone.

### V3 — the profile, at both levels

- Config test `NightWithGrandpa.GNThreat.Collision.EndoskeletonProfileIsDeclared`:
  `UCollisionProfile::Get()->GetProfileTemplate("GN_Endoskeleton", T)` is true; CollisionEnabled
  QueryAndPhysics; ObjectType PhysicsBody; Pawn Block; the five Ignores; Vehicle and Destructible
  Block (inherited default).
- Component assertion: `ExpectNarrowedEndoskeletonTable` (`:386-573`) changes its name assertion
  at `:416-418` from `CustomCollisionProfileName` to `TEXT("GN_Endoskeleton")`. The channel-table
  assertions in that helper stay as they are — the resolved table must be identical.
  `ProfileSurvivesBeginPlayReapply` (`:820-944`) follows automatically.
- Sabotage: delete the ini line → the config test fails **and** the component test fails with
  `Custom`, which is the fallback path doing its job.

### V4 — the two things this asset can break

1. **The cloth binding.** After the mesh save, re-open and assert
   `mesh_clothing_assets` is still 1 (the reading in `_staging/w11_RECEIPT.md`) and that
   `GrandpaNight.Cloth.SimConstraintsAreAuthored` is **Success** with `untethered=0`,
   `bad_anchor=0` — the E1 state (`_staging/testrun_w99e1_nullrhi.log.copy:3864-3866`). Then run
   `SimStaysFiniteAndSeated`: the span samples must stay in the measured band, 189.4-199.7 cm
   across T=0..450 (`:3940-3946`), with `pin seats max_err=0.0cm` (`:3945`). If any of these
   moves, revert the mesh save and use the runtime assignment.
2. **The night.** One 360 s PIE night on `L_ParkNight` with the threat live: expect
   `[GNLog] threat collision profile=GN_Endoskeleton enabled=3 objectType=5 pawn=2 worldStatic=0
   physicsBody=0`, the existing chase outcomes unchanged, and no new `LogPhysics` warnings from
   body creation. `show collision` with the arm bodies visible is the eyeball gate; walk into a
   forearm during a Charge and the player capsule must be stopped (the behaviour `GNThreat.cpp`
   §2.5 and `PHYSICS_REBUILD.md` §7 V2.3 ask for).

### V5 — suite accounting

Both new tests are `-nullrhi`-visible (no rendering), so both populations grow by the same amount.
The 2026-12-07 suite of record is **270 found / 269 Success / 1 Fail** (`-nullrhi`,
`_staging/testrun_w99e1_nullrhi.log.copy:2850`); the expected post-change count is **272 / 271 /
1** — do not quote it until the run prints it. The one red is the by-design
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
(`:4942`). The RHI population was not re-run this pass; never pair its count with the nullrhi one.

---

## 5. Tests to add or change, and the sabotage that proves them

| # | test | kind | assertion | sabotage that must fail it |
|---|---|---|---|---|
| T1 | `GNThreat.Collision.EndoskeletonBodySetMatchesTheDesign` | new, headless | §4 V1 | old in-place write; world-unit radii; one body removed; a shaped foot |
| T2 | `GNThreat.Collision.EndoskeletonBodiesHaveWorldScaleAndPlacement` | new, headless (spawned threat) | §4 V2 | zeroed center; forced element frame; 100× bone-scale regression |
| T3 | `GNThreat.Collision.EndoskeletonProfileIsDeclared` | new, headless | §4 V3 | delete the ini profile line |
| T4 | `ExpectNarrowedEndoskeletonTable` (shared helper, `:386-573`) | update | name = `GN_Endoskeleton`; the channel table identical | remove the ini line → the fallback resolves to `Custom` |
| T5 | `GNThreat.Collision.MeshBlocksPawnOnly` (`:755`) + `ProfileSurvivesBeginPlayReapply` (`:820`) | update via T4 | same helper after a real BeginPlay re-apply | T4's sabotage |
| T6 | `GNThreat.Collision.MeshKeepsCollisionBodies` (exists, `:969`) | update | body set/shape counts and world scale after the rebuild | point v43 at the old 2-body asset → body-set mismatch |
| T7 | `GNThreat.Collision.GrandpaMeshesCarryPhysics` (exists, `:1308`) | update message/expectation | v43's asset is `GN_Grandpa_v43_PhysicsAsset`; the old mesh still carries the 2-body asset | point v43 back at the old asset → message names the mismatch |

Also update the guidance message in `MeshBlocksPawnOnly` (`GNNThreatCollisionTests.cpp:802-808`),
which currently tells the next reader to run the old script and confirm "11": it must name this
design, the 17-body Phase-1 acceptance, and the receipt path.

Every test above must be proven by running the sabotage **before** the fix is called done — the
project's rule that a test which cannot fail is not a test (`known-false-claims.md` §42).

---

## 6. Risks, each with its gate

1. **The Python write may not persist (highest mechanical risk).** Proven once already: the
   2026-09-28 run wrote every radius and read back 3.000 (`physics_apply_report.json`). The
   whole-struct form in §3.4 has not itself been proven in 5.9. **Gate:** save → new process →
   read-back (§3.5). **Fallback:** Plan B-C++ helper writing `AggGeom` in-process, or the editor
   manual route (§3.7).
2. **`create_physics_asset` reuses bodies and appends constraints.** `CreateNewBody` returns the
   existing body for a known bone (`PhysicsAssetUtils.cpp:1664-1668`); `CreateNewConstraint`
   appends (`:1648`). A second run does not refresh what it thinks it already has. **Gate:**
   generate once into a fresh asset; the script skips generation when the asset exists; V1 asserts
   the constraint count.
3. **The mesh save.** Assigning the asset at the asset level requires saving
   `GN_Grandpa_v43.uasset` (8.1 MB). The cloth binding is a property in the same package and must
   survive. **Gate:** V4.1; revert to the runtime-assignment fallback on any movement. If the
   script aborts between `create_physics_asset` and the save, the mesh's **in-memory** pointer is
   the half-built asset: do not save the mesh in that state — reload the package from disk and
   start again.
4. **Space drift.** Every `R_asset` in §2.2 is `R_world / S`. A future mesh reimport or a capsule
   change moves `S` and silently rescales every body. **Gate:** V1 derives `S` at runtime from the
   mesh and the authored capsule, so the failure is loud, not a slow drift.
5. **Cloth vs `PhysicsBody=Ignore`.** The code itself records this as unsettled: whether the cloth
   simulation consults these body responses is `UNVERIFIED` (`GNThreat.cpp:1096-1102`). V4.1 is
   the measurement that would settle it; until then, do not cite the ignore table as "cloth-safe".
6. **Self-collision bookkeeping.** `bDisableCollisionsByDefault=true` disables **all** body pairs
   (`CreateNewBodyAtIndexInternal:124-131`, `DisableCollision` guards self-pairs), so 19 bodies
   produce 171 entries. That is expected, not a defect; the existing test already treats the table
   as "self-vs-self, NOT world collision" (`GNNThreatCollisionTests.cpp:1122`).
7. **Cost.** 17 kinematic bodies on the most AI-active actor. The narrowing keeps narrowphase to
   the Pawn channel only; WorldStatic/WorldDynamic/Visibility/Camera/PhysicsBody are ignored. No
   simulation, no ragdoll: mass is left at defaults and is not a gate (the 42 kg column in
   `physics_table_24.md` is a design target for a ragdoll that does not exist in this build).
8. **The legacy mesh.** `GN_Grandpa_PhysicsAsset` stays 2-body on the old mesh. If the old mesh is
   ever made live again, it needs its own rebuild — do not "fix" it by pointing it at the v43
   asset, whose capsules are fitted to a different mesh.

---

## 7. What this design does NOT do

- No ragdoll, no death physics, no mass tuning.
- No reimport, no mesh edit, no cloth edit, no material edit.
- No `Config/` edit by this lane — the profile block is specified, not applied.
- No change to the five existing collision ignores or the Pawn block; the named profile is their
  declaration, not a behaviour change.
- No `neck` body in Phase 1 (17 of 18 QAP); Plan B adds it if a render or cloth gap demands it.

## 8. Receipts

- **This design:** `_staging/roadmap/design_physicsasset.md`.
- **Implementation receipt (to be written by the implementing lane):**
  `_staging/roadmap/impl_physicsasset_receipt.md` — must contain the pre-flight probe, the write
  read-back from a fresh process, the suite line with the count, the PIE error line, the cloth
  gate results, and the sabotage table with each failing run's log line.
- **Probe JSON:** `_staging/roadmap/physicsasset_probe.json` (mesh height, S, per-body authored vs
  read-back values).
- **Suite logs of record:** `_staging/testrun_w99e1_nullrhi.log.copy` (current 270/269/1) and the
  implementation run's own log.
- **Supporting measurements cited here:** `_staging/blender/out/physics_table_24.md`,
  `_staging/blender/out/physics_apply_report.json`, `_staging/w30_CLOTH_NARROW.md`,
  `_staging/w11_RECEIPT.md`, `_staging/roadmap/blender_grandpa_units.md`.
