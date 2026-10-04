# v43 swap — decision

> **Lane:** read-only analysis. One new file written, nothing else touched. No build, no test
> run, no editor, no `.uasset` written. `BP_Threat.uasset` was read as bytes only and its hash
> re-confirmed (`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B).
>
> **Recommendation, up front: SWAP AFTER the PhysicsAsset pointer is put on v43 — which is a
> five-minute editor action on an unprotected asset, not a rebuild.** Details and the two
> rejected options in §4. The 9.5× density worry that drove the original block is **wrong about
> where the density is**, and I can show the wrongness with a measurement rather than an argument:
> the shipped mesh is not uniformly 9.5× denser, it is a **466 490-triangle head on a 16 738-triangle
> body**.

---

## 1. Triangle counts — re-derived from source, both figures reproduced to the digit

### 1.1 Method, and why the source FBX is the right place to measure

The two numbers in the brief (`50 938` / `483 228`) appear **nowhere on disk**. I searched every
`.md`, `.txt`, `.json`, `.py`, `.ps1`, `.cpp`, `.h` under `E:\GNight` excluding
`Saved\`, `Intermediate\`, `Binaries\`, `.git\` and got **zero** line hits for either figure
(instrument: `[System.IO.File]::ReadAllLines` per file, line-by-line; proved on a known-positive
first — the same sweep returns 286 lines for the regex `NumTriangles|num_triangles|tri_count|tris\b`,
so a zero is a zero and not a broken filter). **So I derived them myself.**

Both `.uasset` files are 6.4 MB and 77.4 MB and their render data lives in serialised bulk data,
which is not reachable without a cooked/loaded `UObject`. The import **sources** are on disk and
unambiguous:

| source | bytes | mtime |
|---|---|---|
| `E:\GNight\Art\GN_Grandpa.fbx` | 11 941 484 | 14.09.2026 23:01:56 |
| `E:\GNight\Art\GN_Grandpa_v43.fbx` | 1 797 308 | 26.09.2026 00:52:56 |

`Research/threat_anim_pie_2026-09-27.md:185` independently ties `GN_Grandpa_v43.uasset` to
`E:\GNight\Art\GN_Grandpa_v43.fbx`, so this is the right pair.

I wrote a binary-FBX reader (FBX 7400, Blender 5.2.1 LTS exporter — `Creator` string read from the
file: `Blender (stable FBX IO) - 5.2.1 LTS - 5.15.0`) and counted polygons from
`Geometry/PolygonVertexIndex`, then applied the fan rule **a polygon of size *k* contributes *k*−2
triangles**, which is what an FBX→UE import produces.

Three format facts had to be established on this file rather than assumed, and each is provable
from the bytes:

- **Scalars carry no length field.** `FBXHeaderVersion` at offset 58 has `EndOffset` 92 and name
  length 15, leaving a 6-byte property; `FBXVersion` at 92 has `EndOffset` 120, name length 10,
  leaving 5 bytes for the value 7400. Only `typecode + payload` fits. The `P` node at 2860
  (`NumProperties` 7, `PropertyListLen` 72) closes at `2874 + 72 = 2946 = EndOffset` only under
  this reading — and it does, exactly.
- **The array header's third word is a total byte count, not a per-element one.** The `Matrix`
  node at 1218577 reads `ArrayLength=16, Encoding=0, third=128`. 16 doubles *are* 128 bytes; the
  on-disk span is 2048 bytes, which would be nonsense for a 4×4 double matrix. So the element
  count is `ArrayLength × element_size`, not `ArrayLength × third`.
- **Each file parses end-to-end with no unparsed record.** Both files' top-level record lists come
  out as exactly `FBXHeaderExtension, FileId, CreationTime, Creator, GlobalSettings, Documents,
  References, Definitions, Objects, Connections, Takes`, terminating on a clean null record. A
  parser that silently derailed would not produce that.

### 1.2 The numbers

```
E:\GNight\Art\GN_Grandpa_v43.fbx
  Geometry nodes          : 1  ['GN_Grandpa\x00\x01Geometry']
  Materials               : 3  ['GN_Face', 'GN_Metal', 'GN_Cloth']
  Deformers total         : 25   BlendShape count: 0
  Vertices (control pts)  : 25 999
  Edges                   : 66 913
  Polygons                : 40 977
  face-size histogram     : {3: 33078, 4: 6988, 6: 863, 8: 12, 12: 36}
  TRIANGLES (sum k-2)     : 50938        <-- EXACT match to the recorded figure

E:\GNight\Art\GN_Grandpa.fbx
  Geometry nodes          : 1  ['GN_Grandpa\x00\x01Geometry']
  Materials               : 3  ['GN_Face', 'GN_Metal', 'GN_Cloth']
  Deformers total         : 25   BlendShape count: 0
  Vertices (control pts)  : 271 127
  Edges                   : 522 244
  Polygons                : 241 654
  face-size histogram     : {3: 416, 4: 241190, 8: 12, 12: 36}
  TRIANGLES (sum k-2)     : 483228       <-- EXACT match to the recorded figure
```

Arithmetic, so it can be checked without rerunning anything:

- v43: `33078·1 + 6988·2 + 863·4 + 12·6 + 36·10 = 33 078 + 13 976 + 3 452 + 72 + 360 = ` **50 938**
- old: `416·1 + 241 190·2 + 12·6 + 36·10 = 416 + 482 380 + 72 + 360 = ` **483 228**

**Verdict: both recorded figures are confirmed, and they are FBX polygon counts triangulated as
`k−2`, not a `get_num_triangles()` reading of the imported asset.** Two independent cross-checks
agree with the FBX being the source of the numbers: the `.uasset`/`.fbx` byte ratios (6 410 524 /
1 797 308 = 3.57 and 77 400 936 / 11 941 484 = 6.48) are in the same direction and rough magnitude
as the control-point ratio 271 127 / 25 999 = 10.4; and `PHYSICS_REBUILD.md:399` independently
cites "the **241 654** render triangles" for the old mesh — my polygon count, word for word.

⛔ **Still `UNVERIFIED`:** the triangle count *actually resident in the `.uasset` LOD0*. The FBX
number is what the importer produced from this source at default settings, but if either import ran
with decimation or "reduce" options the asset differs. One editor call settles it and I could not
make it read-only — see §5.6, which is why it is an acceptance criterion rather than a footnote.

### 1.3 The number that actually matters: the density is not uniform

Bucket both meshes' triangles by the centroid Z of each polygon. The FBX unit is **1 metre** (Z span
1.92, X span 0.70 — a 192 cm figure), so the head occupies the top ~20 cm.

**`GN_Grandpa` (shipped), 483 228 triangles total:**

```
  z  -0.0 .. 0.1 :       56 tris ( 0.01%)
  z   0.1 .. 0.2 :      804 tris ( 0.17%)
  ...
  z   1.3 .. 1.4 :    1 540 tris ( 0.32%)
  z   1.4 .. 1.5 :    4 316 tris ( 0.89%)
  z   1.5 .. 1.6 :  126 262 tris (26.13%)  ###############################
  z   1.6 .. 1.7 :  207 960 tris (43.04%)  ###################################################
  z   1.7 .. 1.8 :  132 324 tris (27.38%)  ################################
  z   1.8 .. 1.9 :      456 tris ( 0.09%)
  top 20% of height (z >= 1.51) : 466 490 tris (96.54% of mesh)
```

**`GN_Grandpa_v43`, 50 938 triangles total:**

```
  z   1.4 .. 1.5 :    8 670 tris (17.02%)
  z   1.5 .. 1.6 :    4 160 tris ( 8.17%)
  z   1.6 .. 1.7 :    5 039 tris ( 9.89%)
  z   1.7 .. 1.8 :    4 093 tris ( 8.04%)
  z   1.8 .. 1.9 :    2 609 tris ( 5.12%)
  top 20% of height (z >= 1.51) :  15 960 tris (31.33% of mesh)
```

| | shipped `GN_Grandpa` | `GN_Grandpa_v43` | ratio |
|---|---|---|---|
| total triangles | 483 228 | 50 938 | 9.48× |
| **head band (z ≥ 1.51 m)** | **466 490** | **15 960** | **29.2×** |
| body below the head | 16 738 | 34 978 | 0.48× |
| share of mesh in the head | **96.54 %** | 31.33 % | — |

**The shipped mesh is 483 k triangles of which 466 k are a head, on a 17 k-triangle body.** The
"9.5× density drop" framing in the brief is real as a ratio and misleading as a diagnosis: the
decimation is **29× on the face** and a *doubling* of the body. Nobody is proposing to give a
192 cm endoskeleton fewer than 35 000 triangles, and the shipped version's body was not a model
anyone would defend.

### 1.4 What 15 960 head triangles buys and costs at 1.5 m

First, the distance figure: **the GDD does not contain it.** `GDD.md` is UTF-8, 233 lines, and its
only two `1.5` occurrences are `ACE-Step 1.5 (MIT)` at `GDD.md:12` and `GDD.md:171` — a music model.
There is no `1,5` and no `150 см` anywhere in the file. The 1.5 m figure is real but it is the
**QA harness's** distance, not the GDD's, and it is the project's own:
- `Research/aaa_detail_execution_plan.md:295` — "PIE, camera locked 1.5 m from Grandpa's face (jumpscare range)"
- `Research/eyes_flicker_gate_e4_2026-10-03.md:55` — "12 captures, fixed camera at **150 cm** (E3's jumpscare range)"
- `Research/eyes_flicker_gate_e4_2026-10-03.md:239` — "across the face at both 1.5 m and 2.5 m, and the mask reads as a studded plate with no eyes in it"

Use 1.5 m — it is the tightest framing the project has actually photographed, and it is the
right worst case.

Now the arithmetic, with every assumption named:

- Head band = top 20 cm of a 192.05 cm figure → a head **0.20 m** tall, ~0.18 m wide.
- Front-facing projected area ≈ ellipse `π · 0.10 · 0.09 = 0.0283 m²`.
- Camera FOV **60** — the value the existing harness uses (`Research/face_yaw_verdict_2026-10-03.md:106`,
  "the same 150 cm, the same FOV 60"). ⛔ Whether the project's capture path treats 60 as horizontal
  or vertical is `UNVERIFIED`; both are given.

| 1080-line assumption | focal px | px/m at 1.5 m | head px tall | visible head px² | **v43** | **shipped** |
|---|---|---|---|---|---|---|
| 60° **horizontal** on 1920 | 1663 | 1109 | 222 | 34 806 | **2.18 px²/tri → 1.48 px/edge** | 0.075 px²/tri → **0.27 px/edge** |
| 60° **vertical** on 1080 | 935 | 623 | 125 | 10 984 | 0.69 px²/tri → **0.83 px/edge** | 0.023 px²/tri → **0.15 px/edge** |

At 4K (3840 wide, same FOV) every figure doubles in each axis: v43 reaches **4.3 px/edge**
(horizontal-FOV case), shipped reaches **0.54 px/edge**.

**What that buys:** 1.5 px triangles (1080p, 60°H) is comfortably past the point where a triangle
edge is resolvable. Silhouette and shading gradients will be smooth; nothing faceting will be
visible on the mask. Under the harsher reading (60° vertical) v43 lands at 0.83 px/edge — still
sub-pixel, and if a real edge ever showed, the fix is a subdivision-surface level in Blender, not a
refusal to ship.

**What that costs:** the shipped mesh is at **0.27 px per triangle edge, i.e. ~13.6 triangles inside
a single pixel** at 1080p. That is not "high quality". It is 9–13× more geometry than the nearest
pixel can carry, and it is spent on a face the player sees for the duration of a jumpscare. It
buys nothing observable and costs 71 MB of package, a 6.5 MB source FBX, and a vertex-shader skinning
load that a low-poly alternative would not have.

⛔ **Causation is `UNVERIFIED`, and I am not claiming it.** It is *plausible* that 466 k triangles on
a face is what let a mask read as a flat photo card — a dense subdivision of a flat quad-ish sheet
is exactly what a flat card is — but that is a hypothesis about a render, and this project's own
rule (`AGENTS.md` §4.1) is that a render is the only claim about a screen. It is testable in one
capture and it is criterion **C2** in §5. What *is* measured is the distribution above.

---

## 2. The PhysicsAsset problem

### 2.1 What the recorded blocker says vs what I measured

| Recorded claim | Verdict | Evidence |
|---|---|---|
| `GN_Grandpa_PhysicsAsset.uasset`, 5 248 B, magic `0x9E2A83C1` | **confirmed** | bytes 0–3 = `c1 83 2a 9e`; size 5 248 on disk |
| name table holds exactly two bones, `pelvis` and `spine_03` | **confirmed** | 84 FString-shaped runs extracted; the only bone-shaped names are `pelvis` (@1513) and `spine_03` (@1750). `spine_02` = 0 raw hits, `head` = 0, `jaw` = 0, `neck` = 0, `root` = 0, `thigh*`/`shin*`/`foot*`/`hand*` = 0 |
| containers `SphylElems` / `BoundsBodies` | **confirmed as names**, and they are *property* names not containers holding data | `SphylElems` @1731, `BoundsBodies` @800 |
| **zero** `ConstraintBone*` | **⛔ REFUTED as a byte claim.** There are **2** ASCII hits | `ConstraintBone1` @950, `ConstraintBone2` @974 |
| v43 has `PhysicsAsset = None` | **confirmed, explicitly, not inferred** | see §2.2 |

The `ConstraintBone*` correction matters only in one direction, and it is the safe one: both hits are
**`FConstraintInstance` property names** (`ConstraintBone1`, `ConstraintBone2`, alongside
`ConstraintSetup`, `DefaultInstance`, `ConeLimit`, `Swing1Motion`, `TwistLimit`), i.e. the shape of
the *default* `PhysicsConstraintTemplate` that every `UPhysicsAsset` serialises. **No bone is named
`ConstraintBone*`** — the name-table bone count is still exactly two. The recorded claim was right
about the physics and wrong about the bytes; the fix is the claim, not the asset.

### 2.2 Which mesh carries it — the decisive pair of byte reads

Both `.uasset` files were scanned with the same ASCII/UTF-16 counter, and every zero is paired with
a known-positive control **in the same file** so the instrument is proven on every call.

`GN_Grandpa_v43.uasset`, the tagged-property block at byte 14151:

```
... NeverStream\0  False\0  PhysicsAsset\0  None\0  PhysicsSize\0  0\0
    ShadowPhysicsAsset\0  None\0  Skeleton\0
    /Script/Engine.Skeleton'/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton' ...
```

`GN_Grandpa.uasset`, the same block at byte 12022:

```
... PhysicsAsset'/Game/GN_Character/GN_Grandpa_PhysicsAsset.GN_Grandpa_PhysicsAsset'
    PhysicsSize 6912  ShadowPhysicsAsset ...
```

| scan | `GN_Grandpa.uasset` | `GN_Grandpa_v43.uasset` |
|---|---|---|
| `GN_Grandpa_PhysicsAsset` | **4** | **0** |
| `GN_Grandpa_Skeleton` | **4** | **4** |
| `PhysicsAsset` (property name) | present | present |
| PhysicsAsset **value** | full soft path | **`None`** |
| `GN_Grandpa_v43` | **0** | 7 (self) |

So: **v43's PhysicsAsset is explicitly `None`; the shipped mesh's is a real reference.** And the
PhysicsAsset is bound to the shipped mesh — `GN_Grandpa_PhysicsAsset.uasset` byte 3021 holds
`PreviewSkeletalMesh` = `/Game/GN_Character/GN_Grandpa.GN_Grandpa`, one ASCII hit for
`GN_Grandpa.GN_Grandpa` and **0** for `GN_Grandpa_v43`.

### 2.3 Does `ApplyEndoskeletonCollision()` compensate? **No. Read it.**

`Source/GrandpaNight/GNThreat.cpp:744-838`, in full behaviour:

```cpp
void AGNThreat::ApplyEndoskeletonCollision()
{
    USkeletalMeshComponent* ThreatMesh = GetMesh();          // :749
    if (!ThreatMesh) { return; }                             // :750-753
    ThreatMesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);  // :780
    ThreatMesh->SetCollisionResponseToChannel(ECC_Pawn,        ECR_Block);   // :832
    ThreatMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);  // :833
    ThreatMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore); // :834
    ThreatMesh->SetCollisionResponseToChannel(ECC_Visibility,  ECR_Ignore);  // :835
    ThreatMesh->SetCollisionResponseToChannel(ECC_Camera,      ECR_Ignore);  // :836
    ThreatMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);  // :837
}
```

**It creates nothing.** Seven writes, all of them a collision *profile* and a six-entry channel
*response table*. There is no `CreateNewBodyAtIndex`, no `KSphylElem`, no `USkeletalBodySetup`, no
`SetPhysicsAsset`, no call into `FPhysicsAssetUtils`. A grep over the whole of
`E:\GNight\Source` for `ApplyEndoskeletonCollision` returns 14 hits, all of them either the
declaration at `GNThreat.h:342`, the two call sites, or prose in
`Tests/GNNThreatCollisionTests.cpp`. **It cannot compensate for a missing PhysicsAsset, and it is
not mesh-density dependent — it never touches geometry at all.**

Its two call sites are `GNThreat.cpp:663` (constructor) and `GNThreat.cpp:876` (BeginPlay), and
`:876` is deliberately the first thing after `Super::BeginPlay()`; `:844-858` explains why the
constructor call alone is insufficient — `SetCollisionProfileName` in a constructor only records the
name, and `ApplyDeferredCollisionProfileName` then re-reads every response out of the profile and
throws the table away.

**So what breaks physically.** A `USkeletalMeshComponent` derives its `BodyInstance` array from
`SkeletalMesh->GetPhysicsAsset()`. Today `BP_Threat_C` carries `GN_Grandpa`, which carries a
PhysicsAsset with **2** `KSphylElem` capsules on `pelvis` and `spine_03`, so the narrowed table at
`:832` has two real shapes to block the player's `R34/H82` capsule (`GNCharacter.cpp:23`) with —
which is the entire stated point of the table (`:783-787`: "Pawn -> BLOCK is the entire point of
this change"). After a naive swap to v43 the component has **collision enabled, profile
`PhysicsActor`, `Pawn = Block`, and zero shapes**. Nothing about the profile changes and nothing
about the player's experience of the profile changes; the collision simply has nothing to express
itself with. The player's capsule would pass through his pelvis and his spine.

**And a second-order one.** `GNNThreatCollisionTests.cpp:25-28`, quoted exactly:

> `//   * The C++ class never assigns a USkeletalMesh to GetMesh(). BP_Threat does.`
> `//     A spawned AGNThreat therefore has a mesh with NO PhysicsAsset and therefore`
> `//     ZERO collision bodies, before or after the rebuild. There is nothing here`
> `//     to count.`

So the 2 bodies exist **only** on the `BP_Threat_C` path. A bare `AGNThreat` has none today either.
A v43 swap therefore regresses the *shipped* path from 2 bodies to 0 and leaves the *test* path
unchanged at 0 — which is exactly the shape of regression a green test run cannot see, and it is
why the acceptance list in §5 includes a body count, not just a profile assertion.

### 2.4 The blocker is one editor action away from being false

A `UPhysicsAsset` binds to a **`USkeleton`**, not to a mesh. `GN_Grandpa_PhysicsAsset` and
`GN_Grandpa_v43` both reference the same skeleton — `/Game/GN_Character/GN_Grandpa_Skeleton`, 4
byte hits in each — so the existing 2-body asset **can be assigned to v43 unchanged**. And v43 is
**not** the protected file; only `BP_Threat.uasset` is. `_staging/build/rebuild_physics.py:74`
carries `MESH_PATH = "/Game/GN_Character/GN_Grandpa"` as a one-line constant, and
`rebuild_physics.py:37` states it "re-assigns Content/GN_Character/GN_Grandpa.uasset's PhysicsAsset
pointer" — so the 11-body rebuild has a single point of change if it is ever run.

**This is the whole finding of §2: the blocker is not "rebuild the physics", it is "assign the
existing physics asset".** The recorded `chaos_cloth_setup_spec_2026-09-27.md:634-636` and
`CLOTH_SETUP.md:96` verdicts ("`GN_Grandpa_v43` **cannot do cloth**") are true as written and become
false the moment the pointer exists. They should not be cited after the swap.

---

## 3. The C++ assignment seam

### 3.1 Nothing in production selects the mesh

Grep over all of `E:\GNight\Source` for `SetSkeletalMesh|GetMesh\(\)->Set|SkeletalMeshAsset|GN_Grandpa`
→ 22 hits. Every one accounted for:

| path | what it is |
|---|---|
| `Tests/GNThreatAnimHysteresisTests.cpp:409` `:412` `:417` `:419` | the test's `StaticLoadObject` of v43 and `GetMesh()->SetSkeletalMesh(Mesh)` |
| `GNThreat.cpp:973` `:980` `:986` `:990` `:996` `:1000` | `ResolveDefault` for the four `GN_Grandpa_Anim_GN_Endo_*` sequences — **animations, not geometry** |
| `GNThreat.cpp:582`, `GNThreat.h:199` `:214`, `GrandpaNightGameMode.h:384` | comments |
| `GNClothCollectionAuthor.cpp:344` | `Cloth.SetSkeletalMeshSoftObjectPathName(...)` — on a `UChaosClothAsset`, **not** on a mesh component |
| `GNClothCollectionAuthor.h:81` `:92` `:221`, `Tests/GNClothAssetTests.cpp:74` `:168`, `Tests/GNNThreatCollisionTests.cpp:20` | comments / test constants |

**The only `USkeletalMeshComponent::SetSkeletalMesh` call in the entire codebase is in a test.**
The mesh arrives exclusively through `BP_Threat`'s hardcoded archetype reference — `Mesh`
(`BP_Threat.uasset` @2259) → `SkeletalMesh` (@3126) → `GN_Grandpa` (@4415), with
`CharacterMesh0` (@4068) and `SkeletalMeshComponent` (@4844) as the component. `BP_Threat.uasset`
scans: `GN_Grandpa` **8** ASCII hits, `GN_Grandpa_v43` **0**; `L_ParkNight.umap`:
`BP_Threat` **6** (the positive control), `GN_Grandpa` **1**, `GN_Grandpa_v43` **0**. Every recorded
blocker in the brief is confirmed.

`GNThreatAnimHysteresisTests.cpp:399-406` states the situation and its own hazard:

> `//         The C++ class NEVER assigns a USkeletalMesh to GetMesh() - BP_Threat does,`
> `//         ... A spawned AGNThreat therefore has a mesh component with no skeleton,`
> `//         PlayAnimation resolves nothing, and GetCurrentAnimSequence() reads null forever.`

**Animation is safe, and I re-verified it rather than inheriting it.** All four AnimSequence assets
reference `/Game/GN_Character/GN_Grandpa_Skeleton` — 4 ASCII hits each in
`GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}.uasset`, 0 hits for `GN_Grandpa_v43` in any of
them — and v43's own `Skeleton` property is that same skeleton (§2.2). Both FBX files also carry
**identical** bone lists (26 `Model` nodes: `GN_Endo`, `GN_Grandpa`, plus the same 24 bones) and
**25** `Deformer` nodes each, and v43's `.uasset` name table lists the same 24 bones in reference
order at bytes 18350–18906 (`root, pelvis, spine_01, spine_02, spine_03, neck, head, jaw,
clavicle_L, upperarm_L, forearm_L, hand_L, fingers_L, clavicle_R, upperarm_R, forearm_R, hand_R,
fingers_R, thigh_L, shin_L, foot_L, thigh_R, shin_R, foot_R`). Both meshes carry the **identical
142-char material slot list** `GN_Face,'/Game/GN_Character/GN_Face.GN_Face'>GN_Metal,…>GN_Cloth,…>`
(`GN_Grandpa.uasset` @11693, `GN_Grandpa_v43.uasset` @13822) — same three slots, same order. So the
"byte-identical skeleton, 25 matching bones, same 3 material slots" audit claim is **confirmed**.

### 3.2 Where the override goes: `GNThreat.cpp`, immediately after line 842

`BeginPlay` runs `Super::BeginPlay();` at **`GNThreat.cpp:842`**. The insertion point is a new block
at **`GNThreat.cpp:843`**, i.e. *before* `ApplyEndoskeletonCollision()` at `:876` and before
`GNApplyFaceYawCompensation()` at `:919`.

Three ordering constraints, each from the file's own reasoning:

1. **After `Super::BeginPlay()` and after the Blueprint construction script.** `GNThreat.cpp:612-623`
   is the measurement that forces this: a Blueprint instance re-initialises its components from the
   archetype *after* the native constructor, so a constructor-time write is discarded —
   "measured 180.0 on the Blueprint instance against 90.0 on a bare `AGNThreat`". A mesh swap is the
   same kind of write and would be silently reverted in the constructor for exactly the same reason.
   `BeginPlay` "is the first frame on which a write can stick."
2. **Before `ApplyEndoskeletonCollision()` at `:876`.** `SetSkeletalMesh` re-creates the component's
   physics state, which re-reads the profile and the channel table. Swap after `:876` and the table
   is thrown away with no log line saying so. Insert at `:843` and the table is written last.
3. **Order-independent of the face-yaw fix.** `GNApplyFaceYawCompensation` (`:636-654`, called at
   `:919`) is an **absolute** `SetRelativeRotation` — `Corrected.Yaw = GNFaceYawCompensationDeg`
   at `:652` — so it does not compose with anything and a second application is a no-op. Its own
   header comment (`:631-635`) says so: "Assignment is what makes this safe to call from a path that
   can run more than once." A mesh swap touches no rotation. **The two do not interfere.**

The shape (not to be applied by me — this lane is read-only and `BP_Threat.uasset` is protected):

```cpp
// AGNThreat::BeginPlay, GNThreat.cpp:843, immediately after Super::BeginPlay():
USkeletalMeshComponent* const ThreatMesh = GetMesh();
if (ThreatMesh && ThreatMesh->GetSkeletalMeshAsset() &&
    ThreatMesh->GetSkeletalMeshAsset()->GetName() != GNThreatMeshAssetName)
{
    if (USkeletalMesh* const Override = Cast<USkeletalMesh>(
            StaticLoadObject(USkeletalMesh::StaticClass(), nullptr,
                             TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"))))
    {
        ThreatMesh->SetSkeletalMesh(Override);
        UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat mesh override asset=%s ... "), ...);
    }
}
```

Two things make this cheap. First, the asset-load idiom already exists in this exact function —
`GNThreat.cpp:963-966` `ResolveDefault` does `Cast<UAnimSequence>(StaticLoadObject(...))` and its
comment at `:961-962` records the rule: "a missing asset returns null and is simply skipped, so
adding a fifth sequence later needs no code change." Second, `Research/evidence` aside, the Python
bridge on this build has already proved the runtime setter works:
`_staging/build/face_azimuth_measure_result.json` `"api_probe"` records
`"get_skeletal_mesh_asset": true` and **`"set_skeletal_mesh_asset": true`** — the 5.8 Python surface
accepts a mesh swap, so the editor-side preview and a runtime capture can both be driven without a
build. (That same JSON is also a warning: its `probe_actor.mesh` is
`/Game/GN_Character/GN_Grandpa.GN_Grandpa` — the **old** mesh — even though
`face_azimuth_measure.py:84` defines `MESH_PKG_V43 = "/Game/GN_Character/GN_Grandpa_v43"`. **v43 has
never been measured in the editor.** See criterion **C0**.)

**⛔ One hazard, and it is the one that has already bitten this project once.**
`Research/face_yaw_verdict_2026-10-03.md:109-111`: the e4 and e5 face captures "both spawn with
`EditorLevelLibrary.spawn_actor_from_class` into the **editor world**, so neither ever contained the
antagonist as the game spawns him… That is why e4 and e5 are geometrically identical." A
`BeginPlay` swap is invisible in an editor-world capture. **The acceptance captures must be PIE.**
There is exactly one prior example of doing it correctly:
`Research/evidence/eyes_flicker_e4_pie/pie_az000_face.png`.

---

## 4. The decision

### Option A — SWAP NOW via a C++ override. **Rejected, for one reason only.**
It ships the two face fixes and silently drops Grandpa's limb collision from 2 capsules to 0, on the
one actor the game spawns, with no log line and no failing test. The density argument against it is
refuted above; the collision argument against it is not.

### Option B — SWAP AFTER the PhysicsAsset pointer is authored. **RECOMMENDED.**
Two steps, in this order:

1. **Editor, ~5 minutes, on an unprotected asset.** Assign the existing
   `GN_Grandpa_PhysicsAsset` to `GN_Grandpa_v43`. Skeleton matches (§2.4), so no rebuild, no
   re-authoring, no new asset. *This is the whole of the "after physics bodies are authored" step —
   the bodies already exist, they are just not pointed at.*
2. **C++, `GNThreat.cpp:843`**, the override above, plus one `UE_LOG` receipt.

What this buys: the jaw rod and the mask card both get fixed, which is the whole of outcome #7's
visual debt; the mesh drops from 77.4 MB / 483 k triangles to 6.4 MB / 51 k; limb collision is
**preserved at the same 2 capsules**, so nothing regresses; and the override is 20 lines in one file
with an existing load idiom three hundred lines below it and an existing name-based gate that makes
it revertible by deleting itself.

What it costs: one editor session touching a non-protected `.uasset`, one build, one PIE night, and
one risk that the two face fixes do not look as good as claimed — which is a *measurement*, taken in
§5, and the only genuinely open question in this document.

**Why this is the right call for a friends-only «офигеть круто» beta.** The bar is a friend opening
the build and having Grandpa's face land in a jumpscare. Today both face defects are on screen and
the 29× head over-tessellation is invisible at 1.5 m, so the density is buying nothing a friend can
see while the two geometry defects are costing everything they will. The swap converts effort from
unobservable to observable. The 5-minute prerequisite is not a project; it is a pointer.

**Evidence for:** `PhysicsAsset None` proven at byte level with an explicit `None` value (§2.2);
same skeleton on both meshes (§2.4); identical skeleton, bone list, material slots, and four
AnimSequences on the same skeleton (§3.1) so animation is safe; mesh setter proven available in the
5.8 Python API (`face_azimuth_measure_result.json` `api_probe`); existing test already drives v43
through `SetSkeletalMesh` and asserts playback (`GNThreatAnimHysteresisTests.cpp:407-423`);
`BeginPlay` proven to be the frame where a Blueprint-child component write sticks
(`GNThreat.cpp:612-623`); face-yaw fix is absolute assignment so it cannot be disturbed (`:652`).

**Evidence against:** v43 has never been rendered or measured — `face_azimuth_measure.py:84` defines
the constant and the artefact on disk still reads the old mesh, so the claim "it fixes the two worst
defects" rests entirely on a naming convention (`v43`) and a 26.09 timestamp; the two-body PhysicsAsset
is itself a known-inadequate asset (`PHYSICS_REBUILD.md:391-402` plans 11 bodies and they have never
been built); and the override is a runtime write on the shipping actor, which is one more thing that
only PIE can prove. All three are covered by named acceptance criteria.

### Option C — FIX v43's density, then swap. **Rejected as unnecessary.**
The head is at 1.5 px per triangle edge at 1080p / 60° horizontal, and at 0.83 px under the harsher
60°-vertical reading (§1.4). There is no density problem to fix at the only distance the game ever
shows his face. If a real edge shows in the capture, the correct response is one more subdivision
level in Blender on the head only — **not** rejection of the swap, and not a return to 466 k.

### Option D — FIX THE CURRENT MESH'S FACE IN PLACE. **Rejected.**
Rejected on arithmetic and on the protection rule. `GN_Grandpa.uasset` is 77 400 936 B and
`Art\GN_Grandpa.fbx` is 11 941 484 B with 241 654 polygons; repairing a face in a 466 490-triangle
head sculpt is a Blender edit plus a **77 MB re-import**, and the current `.blend` set has already
drifted past the assets (`chaos_cloth_setup_spec_2026-09-27.md:896` records the newest `.blend` on
disk as `GN_Endo_v44`, 26.09 01:04, while the name of the shipped `.uasset` says v43 was the last
import — the source of truth for the shipped mesh is not established). Meanwhile `v43` already
exists, already carries the same skeleton, materials and animations, and is **not** protected. Doing
the hard version when the finished version is sitting next to it is the wrong trade.

**Lowest-risk option, stated separately:** Option B's step 1 alone is the lowest-risk change in this
document — assign a pointer, on a non-protected asset, to a matching skeleton, with no code and no
behaviour change (v43 is still unused, so nothing observes it). It is also the step that makes B
possible. Do it first and separately.

---

## 5. Acceptance criteria for Option B

Each criterion names the artefact that settles it. **The standing rule applies throughout: a
passing assertion is a claim about a field; a render is the only claim about the screen**
(`AGENTS.md` §4.1). No criterion below is satisfied by a test alone.

The existing harness is the instrument and it must be reused, not reinvented. Recipe from
`Research/face_yaw_verdict_2026-10-03.md:105-106`: aim `(−2500, 1500, 194)`, distance **150 cm**,
FOV **60**, azimuth sweep at 45°. Baseline PNGs of the **shipped** mesh already exist and are
committed, so the diff is against a photograph, not a memory:

- `Research/evidence/eyes_flicker_e4/e4_facehunt_yaw+000.png` `+090` `+180` `+270`
- `Research/evidence/eyes_flicker_e5/e5_facehunt_yaw+000.png` … `+315.png` (8)
- `Research/evidence/face_yaw_correction/faceyaw_corrected_az000.png` … `_az315.png` (8) and the
  matching `faceyaw_asauthored_az*.png` (8)
- `Research/evidence/eyes_face_truth_f1/f1_front70_bone_jaw_x4.png` and `f1_series_JAW_01..12.png`
- `Research/evidence/eyes_flicker_e4_pie/pie_az000_face.png` — the only **PIE** face capture

### C0 — v43 measured before anything is swapped *(editor, no build)*
Run `face_azimuth_measure.py` with `MESH_PKG_V43` actually applied, and with the 24-bone hierarchy
asserted. Artifact: **`_staging/build/face_azimuth_measure_result.json`** rewritten with
`"mesh": "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"` (today it reads `GN_Grandpa`), 24 bones,
`get_skeletal_mesh_asset` / `set_skeletal_mesh_asset` both `true`. **If the face azimuth on v43 is not
`+90.000°`, stop** — the face-yaw fix would then be wrong for the new mesh and §3.2's ordering
argument collapses.

### C1 — the loaded mesh path, in a log line
The `UE_LOG` added at `GNThreat.cpp:843` must print the resolved asset, and the line must be present
in a PIE log:

```
[GNLog] threat mesh override asset=GN_Grandpa_v43 phys_asset=GN_Grandpa_PhysicsAsset
```

⛔ **Name the log file in full** — `NightWithGrandpa.log` is truncated on every editor launch and the
editor deletes backups mid-session (`AGENTS.md` §2.4). Copy it with a bounded retry before reading
(`AGENTS.md` §3 trap 5b), then count `Test Completed`-style hits by **line**, never `.Matches.Count`.

### C2 — the mesh actually in use: triangle count, from the engine
Add to the same `UE_LOG`: the LOD0 render-section sum from
`GetSkeletalMeshAsset()->GetResourceForRendering()->LODRenderData[0].RenderSections`, summing
`NumTriangles`, plus the same line with the override disabled as the control. Expected:
`~50938` with the override, `~483228` without. This is also the receipt that closes §1.2's
`UNVERIFIED`. Artifact: **the same PIE log line**, quoted with its filename.

### C3 — the jaw rod no longer bisects the face *(eyes gate, PIE)*
PIE only — an editor-world capture cannot show a `BeginPlay` write
(`face_yaw_verdict_2026-10-03.md:109-111`). Same aim, 150 cm, FOV 60.
**PNGs:** `Research/evidence/v43_swap/v43swap_pie_az000_face_x8.png`, `…_az090_…`, `…_az180_…`,
`…_az270_…` — the four-azimuth set that `eyes_flicker_gate_e4_2026-10-03.md:40` already calls the
standard. Judge with the `read` tool against `e4_facehunt_yaw+270.png` and
`f1_front70_bone_jaw_x4.png`: the rod must not cross the face plane, and the chin must read as
chin. **A crop is required** — the defects are a few dozen pixels at 150 cm.
**`Research/evidence/v43_swap/v43swap_pie_az000_jaw_x12.png`** — the 12× magnified jaw crop, named to
pair with `f1_series_JAW_01..12.png`.

### C4 — the mask is no longer a flat card *(eyes gate, PIE)*
Same capture, three lighting levels (the existing `eyes_face_truth_f1` ladder: 300 / 1 500 /
6 000 / 24 000 cd). **PNGs:** `Research/evidence/v43_swap/v43swap_pie_face_00300cd_x3.png`,
`…_01500cd_x3.png`, `…_06000cd_x3.png`, `…_24000cd_x3.png`. Test: the mask must show curvature —
a terminator that moves across it, and visible form shading at a grazing light. A mask that reads
the same at 300 cd and 24 000 cd is a card. Record the verdict **with the PNG path, and commit the
PNGs** (`Saved/` is gitignored; a render nobody committed is a render that did not happen).
Compare against `Research/evidence/eyes_face_truth_f1/f1_face_01500cd_x3.png`, which is the same
exposure on the shipped mesh.

### C5 — physics bodies still collide *(test + PIE, and neither alone)*
Two parts, because they are different claims:

- **Data.** `GN_Grandpa_PhysicsAsset.uasset` unchanged on disk (5 248 B, `0x9E2A83C1`, name table
  still exactly `pelvis` + `spine_03`), and `GN_Grandpa_v43.uasset`'s `PhysicsAsset` property now
  resolves to `/Game/GN_Character/GN_Grandpa_PhysicsAsset` instead of `None` — verifiable by the same
  byte scan used in §2.2, which must now return **4** hits for `GN_Grandpa_PhysicsAsset` in v43
  where it returned **0**.
- **Behaviour.** Extend `GNNThreatCollisionTests.cpp` with the body count it currently explicitly
  refuses to assert (`:25-28`): on a `BP_Threat_C` instance, count
  `GetMesh()->GetPhysicsAsset()->SkeletalBodySetups.Num()` and assert **2**, then assert
  `GetMesh()->GetPhysicsAsset()->GetPhysicsBlendProfile()` is null or `Custom`. Before the swap this
  test must FAIL (0 bodies); after, it must pass. **A test that cannot fail on the old state is not
  a test** (`AGENTS.md` §3 trap 5). Artifact: **`_staging/testrun_v43swap_nullrhi.log`** counted by
  line, run with `_staging/run_suite.ps1 -Tag v43swap` — never a hand-rolled `-ExecCmds`
  (§3 trap 5b).
- **And the only assertion that can see all three at once:** the PIE walk-into-the-arm test from
  `PHYSICS_REBUILD.md` §7 V2, which is what `GNNThreatCollisionTests.cpp:29-39` already names as the
  real gate. Its receipt is a `[GNLog] chase end` line with `outcome=Captured` after a
  `threat state -> Attack` line.

### C6 — the full night still runs *(PIE, regression)*
`_staging/run_suite.ps1 -Tag v43swap` green in **both** populations (`-nullrhi` and RHI up), then one
360 s PIE night on `L_ParkNight` with the real pawn, checking that
`[GNLog] threat face yaw applied=1 rel_yaw=-90.000` still holds (`:937-938`) and that
`[GNLog] threat collision profile=PhysicsActor enabled=3 objectType=5 pawn=2 worldStatic=0
physicsBody=0` is unchanged (`:899-905`). Both lines exist precisely so this is greppable. Any
`applied=0` or a changed channel table means the swap landed in the wrong place in `BeginPlay`.

### C7 — revert path, tested
The override is name-gated and self-deleting. Prove it: comment out the block at `GNThreat.cpp:843`,
rebuild, re-run C1, and confirm the line reads
`[GNLog] threat mesh override asset=GN_Grandpa` (or is absent) with C2 reporting `~483228`. **A
revert nobody has executed is not a revert.** Artifact: the second PIE log line, quoted in full.

---

## 6. What is `UNVERIFIED` in this document

1. **Triangle count resident in the `.uasset` LOD0.** §1 derives it from the FBX and reproduces both
   recorded figures exactly; the asset-side count is criterion **C2**. The FBX→import path could
   have run with decimation.
2. **Whether v43 actually looks better.** Nothing on disk has ever rendered it.
   `face_azimuth_measure.py:84` defines `MESH_PKG_V43` and the artefact on disk
   (`face_azimuth_measure_result.json`, 03.10 19:55) still reads `GN_Grandpa`. The entire premise of
   the swap — that v43 fixes the jaw rod and the mask card — is an **assertion inherited from a
   naming convention**, and per `AGENTS.md` §2.4 an inherited claim is not evidence. Criterion **C0**
   and **C3/C4** are how it becomes evidence.
3. **Whether the project's 60° capture FOV is horizontal or vertical.** §1.4 gives both.
4. **Why the head ended up at 96.54 % of the mesh.** I measured the distribution; I did not establish
   the cause, and I am not asserting that it caused the flat-card reading.
5. **`GN_Grandpa_v43.uasset`'s `ImportedBounds` and LOD count.** The asset has `LODs` /
   `LODSettings` names in its table but I did not parse the LOD array.
6. **Whether the two-body PhysicsAsset is adequate.** `PHYSICS_REBUILD.md:391-402` says the rebuild
   to 11 bodies has never been run and that arms still pass through the player without the profile
   fix (which *is* now applied). Preserving 2 is preserving the status quo, not shipping a fix.

## 7. Files this lane did not touch

`BP_Threat.uasset` — SHA256 re-verified `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`,
77 735 B. No build, no test run, no editor, no `.uasset` written, no existing file modified. The
only file created is this one. Scratch scripts live outside the repo, in
`C:\Users\Ignat\AppData\Local\Temp\opencode\` (`fbx2.py`, `fbxzones.py`, `uasset.py`, `fstr.py`).