# D4 — the patch specification that makes the cloak attach to the skeleton

**Lane:** read-only analysis. **Date:** 2026-10-04. **Engine:** UE 5.8.3 at
`C:\Users\Ignat\UE5.8\UE_5.8`.
**Scope written:** one new file. No build, no test run, no editor, no existing file modified.

---

## 0. Instrument proof (read this before believing any zero below)

Every count in this document was taken with `[System.IO.File]::ReadAllLines` /
`ReadAllBytes`, and the instrument was proven on a **known-positive control** first.

**Control 1 — line hits ≠ occurrence count.** On
`Source\GrandpaNight\GNClothCollectionAuthor.cpp` (755 lines):
token `{` has **58** occurrences but lands on **57** lines. Counting occurrences and
counting line hits are different measurements; this document reports line hits.

**Control 2 — `Measure-Object -Line` is wrong.** Same file:
`ReadAllLines` = **755**, `Measure-Object -Line` = **709**. It skipped **46 blank
lines**. Never used here.

**Control 3 — the byte scan finds what is present.** On
`Content\GN_Character\GN_Grandpa.uasset`, package magic reads **0x9E2A83C1**, and
whole-file token scans return `pelvis`→3, `root`→3, `upperarm`→5, `clavicle`→5,
`spine_02`→2, `head`→3, `neck`→3, `thigh`→5, `hand`→5, `calf`→0, `shoulder`→0.

> ⛔ **A tool error this control caught, recorded because it nearly produced a false
> negative.** My first bone-table extraction used a **lowercase-only** character
> filter (`a-z`, `0-9`, `_`) and reported **7** bones with `upperarm_l`,
> `clavicle_l` **absent**. That was entirely my filter: the skeleton spells laterals
> with a **capital** `L`/`R`. Re-run case-insensitively, the same file yields **18**
> bones including `upperarm_L` and `clavicle_R`. **A zero produced by a filter that
> excludes the answer is indistinguishable from a zero produced by the answer's
> absence** — which is the same failure mode as §3 trap 6 in `AGENTS.md`
> ("matches nothing" and "nothing is there" are the same sentence). The
> `calf`→0 and `shoulder`→0 results above are trustworthy only *because* the same
> instrument returned non-zero for `pelvis`, `upperarm`, `clavicle`, `thigh` and
> `hand` on the same pass.

**Path correction.** The brief's engine paths are all `MISS` under `Engine\Source`:
`CollectionClothFacade.*`, `ClothAsset.cpp`, `ClothGeometryTools.cpp` do not exist
there. They live under **`Engine\Plugins\ChaosClothAsset\`**. Only
`ManagedArrayCollection.h` is under `Engine\Source`. Every citation below carries its
verified real path.

---

## 1. The trap, re-derived against engine source in this session

Six links, each quoted from a file I read in this session.

### 1.1 Every attribute in a group must be the same length

`Engine\Source\Runtime\Experimental\Chaos\Public\GeometryCollection\ManagedArrayCollection.h:35-37`

```
35: *   The ManagedArrayCollection is an entity system that implements a homogeneous, dynamically allocated, manager of
36: *   primitive TArray structures. The collection stores groups of TArray attributes, where each attribute within a
37: *   group is the same length. The collection will make use of the TManagedArray class, providing limited interaction
```

So the `SimVertices3D` group is sized by `Pat.Initialize`, and the bone arrays are
sized with it — **but their per-vertex content is left default-constructed, i.e.
empty.**

### 1.2 The accessors hand back one EMPTY entry per vertex

`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Public\ChaosClothAsset\CollectionClothFacade.h:335-336`

```
335: 		UE_API TArrayView<TArray<int32>> GetSimBoneIndices();
336: 		UE_API TArrayView<TArray<float>> GetSimBoneWeights();
```

`TArray<int32>` default-constructs **empty**. Length is right; contents are empty.
The attribute *group* is present and correctly sized — which is precisely why the
defect is invisible to every count-based check.

### 1.3 `HasValidSkinweights` rejects it — and says why

`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothAsset.cpp:43-67`

```
43: 	static bool HasValidSkinweights(const TConstArrayView<TArray<int32>> BoneIndices, TConstArrayView<TArray<float>> BoneWeights, const FReferenceSkeleton* RefSkeleton)
...
50: 		check(BoneIndices.Num() == BoneWeights.Num());
51: 		for (int32 Index = 0; Index < BoneIndices.Num(); ++Index)
52: 		{
53: 			if (!BoneIndices[Index].Num() || !BoneWeights[Index].Num() || BoneIndices[Index].Num() != BoneWeights[Index].Num())
54: 			{
55: 				return false;
56: 			}
```

`!BoneIndices[Index].Num()` → `!0` → true → **returns false on the very first vertex.**

### 1.4 The ensure fires, and the repair runs

`ClothAsset.cpp:550-555`

```
550: 		const bool bHasValidSimSkinweights = Private::HasValidSkinweights(InClothFacade.GetSimBoneIndices(), InClothFacade.GetSimBoneWeights(), &GetRefSkeleton());
551: 		const bool bHasValidRenderSkinweights = Private::HasValidSkinweights(InClothFacade.GetRenderBoneIndices(), InClothFacade.GetRenderBoneWeights(), &GetRefSkeleton());
552: 		if (!ensureAlwaysMsgf(bHasValidSimSkinweights && bHasValidRenderSkinweights, TEXT("A Dataflow node, likely an import node, has generated missing or invalid skin weights in this collection LOD. This must be fixed ASAP!")))
553: 		{
554: 			FClothGeometryTools::BindMeshToRootBone(ClothCollection, !bHasValidSimSkinweights, !bHasValidRenderSkinweights);
555: 		}
```

### 1.5 The repair is literally "bone 0, weight 1"

`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\ClothGeometryTools.cpp:837-841`

```
837: 			for (int32 VertexIndex = 0; VertexIndex < NumVertices; ++VertexIndex)
838: 			{
839: 				BoneIndices[VertexIndex] = { 0 };
840: 				BoneWeights[VertexIndex] = { 1.0f };
841: 			}
```

(`:834-835` takes `ClothFacade.GetSimBoneIndices()` / `GetSimBoneWeights()`; the
**render** branch is the identical body at `:852-853`.)

### 1.6 No existing gate can see it

`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\CollectionClothFacade.cpp:28-35`

```
28: 	bool FCollectionClothConstFacade::HasValidSimulationData() const
29: 	{
30: 		return IsValid() &&
31: 			GetNumSimPatterns() &&
32: 			GetNumSimVertices2D() &&
33: 			GetNumSimVertices3D() &&
34: 			GetNumSimFaces();
35: 	}
```

**Five counts. Zero bone reads.** Confirmed against
`Source\GrandpaNight\Tests\GNClothAssetTests.cpp:1-12`, whose header already says it:
*"one of these six cannot pass on a correct-looking asset"*.

### 1.7 ⚠️ NEW, NOT IN THE BRIEF — there is a **SECOND, PERSISTENT** write site

This is the finding that changes the patch. The brief describes one repair site.
There are two, and the second one **overwrites your fix on load**.

`ClothAsset.cpp:188` → `void UChaosClothAsset::Serialize(FArchive& Ar)`, and inside it:

`ClothAsset.cpp:211-232`

```
211: 	if (Ar.CustomVer(FFortniteMainBranchObjectVersion::GUID) < FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation)
212: 	{
213: 		// Fix the skeleton mesh binding, which can cause crashes in the render code, or make the sim mesh disappear when missing
214: 		for (TSharedRef<const FManagedArrayCollection>& ClothCollection : GetClothCollectionsInternal())
215: 		{
...
219: 				const bool bHasValidSimSkinweights = Private::HasValidSkinweights(ClothConstFacade.GetSimBoneIndices(), ClothConstFacade.GetSimBoneWeights(), &GetRefSkeleton());
220: 				const bool bHasValidRenderSkinweights = Private::HasValidSkinweights(ClothConstFacade.GetRenderBoneIndices(), ClothConstFacade.GetRenderBoneWeights(), &GetRefSkeleton());
221: 				if (!bHasValidSimSkinweights || !bHasValidRenderSkinweights)
222: 				{
223: 					TSharedRef<FManagedArrayCollection> NewClothCollection = MakeShared<FManagedArrayCollection>(*ClothCollection);
224: 					FClothGeometryTools::BindMeshToRootBone(NewClothCollection, !bHasValidSimSkinweights, !bHasValidRenderSkinweights);
225: 					ClothCollection = MoveTemp(NewClothCollection);
```

`:223-225` **replaces the collection with a root-bound copy.** Two consequences:

1. **A build-time fix alone is not sufficient.** If the saved package carries a
   custom version below `ClothAssetSkinweightsValidation`, deserialization re-runs
   `BindMeshToRootBone` and D4 comes straight back — *after* a correct fix, *silently*.
2. **This is the strongest available verification signal.** `:227-228` emit
   `LogChaosClothAsset` warnings naming the asset:
   `"%ls had invalid simulation mesh skin weights. This asset must be resaved."`
   A green load with **zero** such lines is positive proof the weights survived.
   Use it — see §8 step 5.

---

## 2. Deliverable 1 — the reference skeleton

### 2.1 Which skeleton, and where the bone indices point

The reference skeleton is **not** the `USkeleton` asset's; it is the **skeletal
mesh's** `FReferenceSkeleton`, resolved from a soft path stored *on the collection*.

`ClothAsset.cpp:530-546`

```
530: 		// Set physics asset and skeleton source only with LOD 0 at the moment
531: 		if (LodIndex == 0)
532: 		{
533: 			using namespace ::Chaos::Softs;
534: 			PhysicsAssetPathName = InClothFacade.GetPhysicsAssetSoftObjectPathName();
535: 			const FSoftObjectPath& SkeletalMeshPathName = InClothFacade.GetSkeletalMeshSoftObjectPathName();
536: 			USkeletalMesh* const SkeletalMesh = Cast<USkeletalMesh>(SkeletalMeshPathName.TryLoad());
...
544: 			// Set reference skeleton
545: 			SetSkeleton(SkeletalMesh ? SkeletalMesh->GetSkeleton() : nullptr);  // For completion only, this is not being used and might mismatch the skeletal mesh's reference skeleton
546: 			Super::SetReferenceSkeleton(SkeletalMesh ? &SkeletalMesh->GetRefSkeleton() : nullptr);  // When nullptr is specified a single root bone skeleton is created
```

- **Skeleton asset:** `/Game/GN_Character/GN_Grandpa`
  (`Tests\GNClothAssetTests.cpp:74` `kSkeletonMeshPath`, and
  `GNClothCollectionAuthor.h:221` `PhysicsAssetPath` sits beside it).
- `SetSkeleton` at `:245` is explicitly *"for completion only"* — **do not read bone
  indices through `USkeleton`.** `ClothAsset.h:240-241` says so in the asset's own
  comment: *"This is of limited use since this USkeleton's reference skeleton might
  not necessarily match the one created for this asset."*
- ⚠️ **And if `SkeletalMeshPathName` is null or fails to load, `:546` passes `nullptr`
  and the engine creates "a single root bone skeleton."** A collection with no
  skeletal mesh path is not merely unbound — it has *no* skeleton to bind to. The
  staged author does set it correctly (`GNClothCollectionAuthor.cpp:344`), so this is
  a hazard to guard in the test, not a current defect.

The author sets it at `GNClothCollectionAuthor.cpp:344`:

```
344: 	Cloth.SetSkeletalMeshSoftObjectPathName(FSoftObjectPath(Mesh));
```

attribute name at `ClothCollectionAttribute.h:16`:
`inline const FName SkeletalMeshSoftObjectPathName(TEXT("SkeletalMeshSoftObjectPathName"));`

### 2.2 Which bone is "the reference bone" — and what it actually does

`GNClothCollectionAuthor.cpp:347`

```
347: 	Cloth.SetReferenceBoneName(ReferenceBone);
```

default at `GNClothCollectionAuthor.h:220`:

```
220: 		UPARAM(DisplayName = "Reference Bone") FName ReferenceBone = TEXT("spine_02"),
```

⛔ **Correction to a natural assumption: the reference bone does NOT drive the
skinning.** It has exactly **one** functional consumer in the whole plugin
(12 total references, verified by line-hit scan across 124 files):
`ClothSimulationModel.cpp:214-216`

```
214: 			const FName ReferenceBoneName = Cloth.GetReferenceBoneName();
215: 
216: 			ReferenceBoneIndex = ReferenceSkeleton.FindRawBoneIndex(ReferenceBoneName);
```

and its sole use is to **guarantee that bone is treated as a required kinematic
bone** even if no vertex touches it — `ClothSimulationModel.cpp:298-301`:

```
298: 		if (ReferenceBoneIndex != INDEX_NONE)
299: 		{
300: 			RequiredExtraSimBones.Add(ReferenceBoneIndex);
301: 		}
```

**So `spine_02` is a floor, not the binding.** If the fix is implemented correctly
`spine_02` may never appear in a single `BoneIndices` entry and the asset is still
right. Do not write a test that demands it.

### 2.3 How the engine legitimately populates these arrays — the function to copy

The brief asks for "the actual function that writes `GetSimBoneIndices`". There are
**two**, and the second is the one to copy.

**(a) `FClothGeometryTools::BuildSimMeshFromDynamicMesh`** —
`ClothGeometryTools.cpp:989`, skinning copy at `:1031-1041`:

```
1031: 				// Copy skinning data
1032: 				if (SkinWeights)
1033: 				{
1034: 					TArrayView<TArray<int32>> BoneIndices = Cloth.GetSimBoneIndices();
1035: 					TArrayView<TArray<float>> BoneWeights = Cloth.GetSimBoneWeights();
1036: 					const int32 VertexCount = Island.Positions3D.Num();
1037: 					for (int32 VertexIndex = 0; VertexIndex < VertexCount; ++VertexIndex)
1038: 					{						
1039: 						SkinWeights->GetValue(Island.PositionToSourceIndex[VertexIndex], BoneIndices[VertexIndex + VertexOffset], BoneWeights[VertexIndex + VertexOffset]);
1040: 					}
1041: 				}
```

This requires the *dynamic mesh to already carry* a skin-weights attribute, keyed
`FName("Default")` (`:1008`). Fine when cloth and body are one welded mesh.
**Not applicable here — see §3.2.**

**(b) `TransferClosestPointOnSurface`** — the canonical one, and the one to copy.
`Engine\Plugins\ChaosClothAssetDataflowNodes\Source\ChaosClothAssetDataflowNodes\Private\ChaosClothAsset\TransferSkinWeightsNode.cpp:722-768`

```
722: 	static bool TransferClosestPointOnSurface(
723: 		const FReferenceSkeleton& TargetRefSkeleton,
724: 		const FDynamicMesh3& SkeletalDynamicMesh,
725: 		const TSharedRef<FManagedArrayCollection>& ClothCollection,
726: 		const TransferBoneWeightsSettings& TransferSettings,
727: 		const TSharedPtr<const FManagedArrayCollection>& SimClothCollection)
728: 	{
...
736: 		TMap<FName, FBoneIndexType> TargetBoneToIndex;
737: 		TargetBoneToIndex.Reserve(TargetRefSkeleton.GetRawBoneNum());
738: 		for (int32 BoneIdx = 0; BoneIdx < TargetRefSkeleton.GetRawBoneNum(); ++BoneIdx)
739: 		{
740: 			TargetBoneToIndex.Add(TargetRefSkeleton.GetRawRefBoneInfo()[BoneIdx].Name, BoneIdx);
741: 		}
742: 
743: 		if (TransferSettings.bTransferToSim)
744: 		{
749: 			FTransferBoneWeights TransferBoneWeights(&SkeletalDynamicMesh, FSkeletalMeshAttributes::DefaultSkinWeightProfileName);
750: 			TransferBoneWeights.bUseParallel = TransferSettings.bUseParallel;
751: 			TransferBoneWeights.MaxNumInfluences = TransferSettings.MaxNumInfluences;
752: 			TransferBoneWeights.TransferMethod = TransferSettings.TransferMethod;
753: 
754: 			if (TransferBoneWeights.Validate() != EOperationValidationResult::Ok)
755: 			{
756: 				UE_LOGF(LogChaosClothAssetDataflowNodes, Warning, "TransferSkinWeightsNode: Transfer method parameters are invalid.");
757: 				return false;
758: 			}
759: 		
760: 			ParallelFor(ClothFacade.GetNumSimVertices3D(), [&TransferBoneWeights, &TargetBoneToIndex, &ClothFacade](int32 VertexID)
761: 			{
762: 				TransferBoneWeights.TransferWeightsToPoint(ClothFacade.GetSimBoneIndices()[VertexID],
763: 					ClothFacade.GetSimBoneWeights()[VertexID],
764: 					ClothFacade.GetSimPosition3D()[VertexID],
765: 					&TargetBoneToIndex);
766: 
767: 			}, TransferSettings.bUseParallel ? EParallelForFlags::None : EParallelForFlags::ForceSingleThread);
768: 		}
```

**This is the answer to deliverable 1.** Note the shape: iterate
`GetNumSimVertices3D()`, and for each one sample the **body's** skin weights **at that
vertex's own position**. The `:801-806` twin does the same for the render group.

Influence budget to copy — `TransferSkinWeightsNode.cpp:60`:

```
60: 		int32 MaxNumInfluences = 8;
```

Hard ceiling, and it is a **`check`, not an `ensure`** —
`ClothSimulationModel.cpp:305-306`:

```
305: 			check(SimBoneIndices[VertexIndex].Num() == SimBoneWeights[VertexIndex].Num());
306: 			check(SimBoneIndices[VertexIndex].Num() <= FClothVertBoneData::MaxTotalInfluences);
```

`Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothVertBoneData.h:24`:

```
24: 	static const int8 MaxTotalInfluences = 12;
```

⚠️ **Exceeding 12 is a hard crash in a development build, not a warning.** Use **8**
(matching the engine's own dataflow default); 12 is the floor, not the target.

### 2.4 How to read the skeleton's skinning, and the name→index API

Reference-skeleton API, `Engine\Source\Runtime\Engine\Public\ReferenceSkeleton.h`:

| What | Line | Exact text |
|---|---|---|
| raw bone count | **251** | `int32 GetRawBoneNum() const` |
| raw bone table | **273** | `const TArray<FMeshBoneInfo> & GetRawRefBoneInfo() const` |
| **name → index (use this one)** | **331** | `int32 FindRawBoneIndex(const FName& BoneName) const` |
| validity check | **361** | `bool IsValidIndex(int32 Index) const` |
| bone count (already used by the author) | **245** | `int32 GetNum() const` |

`FindRawBoneIndex` reads `RawNameToIndexMap`, which `Add` populates with the
`RawRefBoneInfo` index — `ReferenceSkeleton.h:210-212`:

```
210: 		int32 BoneIndex = RawRefBoneInfo.Add(BoneInfo);
211: 		RawRefBonePose.Add(BonePose);
212: 		RawNameToIndexMap.Add(BoneInfo.Name, BoneIndex);
```

**So a raw bone index is an index into `GetRawRefBoneInfo()`** — which is exactly
what `TransferSkinWeightsNode.cpp:740` builds its map over, and exactly what
`SkinnedTriangleMesh.h:35` documents the consumer of.

⚠️ **Do NOT use `FindBoneIndex` (`:90`) for this.** `ClothSimulationModel.cpp:216`
uses `FindRawBoneIndex`, and `ClothSimulationModel.cpp:310` writes the stored value
straight into `FClothVertBoneData::BoneIndices[]`. Matching the engine exactly
removes any compact-vs-raw ambiguity. Both `GetNum()` and `FindRawBoneIndex()` are
header-inline, so neither needs `ENGINE_API`; the author already calls `GetNum()` at
`GNClothCollectionAuthor.cpp:295` and that file compiles — proof on disk at
`Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\GNClothCollectionAuthor.cpp.obj`,
22,850,362 B, 2026-10-03 18:29:05.

---

## 3. Deliverable 2 — the exact insertion point

### 3.1 Where

**Between `GNClothCollectionAuthor.cpp:631` and `:632`.** Verified context:

```
630: 	TArray<TSharedRef<const FManagedArrayCollection>> Colls;
631: 	Colls.Add(Collection);
632: 	Asset->SetClothCollections(MoveTemp(Colls), /*bReregisterComponents*/ false);
```

`:632` is the line that fires `ensureAlwaysMsgf` (`:552`) and
`BindMeshToRootBone` (`:554`). Everything must be written **before** it, while
`Collection` is still the live mutable `TSharedRef` the facade wraps.

Two hard constraints on the insert:

1. **Write through the same facade handle**, `UE::Chaos::ClothAsset::FCollectionClothFacade
   Cloth(Collection)` (`:330`), or via `Collection->GetManagedArrayCollection()`. Do
   **not** build a second collection and swap it — `:632` moves `Colls` into the asset.
2. **Populate BOTH groups or neither.** `:550-551` validates sim *and* render. This
   is `CopySimMeshToRenderMesh`'s job in the normal path
   (`ClothGeometryTools.cpp:620-621`):

   ```
   620: 			RenderBoneIndices[VertexIndex] = SimBoneIndices[VertexIndex3D];
   621: 			RenderBoneWeights[VertexIndex] = SimBoneWeights[VertexIndex3D];
   ```

   ⛔ **Note `:620` indexes through `SimVertex3DLookup[VertexIndex]` — the render mesh
   is UNWELDED (2D topology) and does *not* share the sim vertex order.** If the
   render group is populated by the author path it must use the same 3D-vertex lookup,
   never `i → i`. If the render group is left empty, `HasValidSkinweights` **passes
   vacuously** (its loop at `ClothAsset.cpp:51` never runs) — so an empty render
   group is legal but must be a *decision*, and `HasValidRenderData()`
   (`CollectionClothFacade.h:61`, used by
   `Tests\GNClothAssetTests.cpp:233`) will independently report on it.
   **UNVERIFIED:** whether the current staged author populates the render group at
   all — I read `:479-660` and found no `CopySimMeshToRenderMesh` call, which
   suggests render is empty and therefore vacuously valid.

### 3.2 ⛔ The loop shape — the brief's framing is wrong, and here is why

The brief says: *"reading the skeletal mesh's skinning for that vertex index"* and
*"honouring the fact that the cloth collection's `SimVertices3D` order must match the
mesh's vertex order."*

**Both halves are wrong for this project, and the second is a trap.**

The cloth collection's vertices are **not** `GN_Grandpa`'s vertices. They are
`GN_CloakCloth_sim.fbx` — a **separate, standalone sim sheet**:

`GNClothCollectionAuthor.cpp:481-483`

```
481: 	Pat.Initialize(GClothSimSheetCache.Positions2D, GClothSimSheetCache.Vertices,
482: 	               GClothSimSheetCache.Triangles, /*FabricIndex*/ 0,
483: 	               GClothSimSheetCache.Normals);
```

and `:390-393`:

```
390: 	// The geometry arrives from the FBX sim sheet (GN_CloakCloth_sim.fbx, produced by
391: 	// _staging/geo/gen_cloak_cloth_sim_2026.py). In 5.8 the pattern is NOT derived from the
392: 	// FBX at runtime -- it is authored here as 2D pattern positions + 3D positions + faces,
393: 	// because the FBX's own 2D layout is not the cloth pattern.
```

Counts, from `_staging\geo\GN_CloakCloth_sim.pin.json` (50,519 lines):

| Field | Line | Value |
|---|---|---|
| `verts_authored` | **30** | `4608` |
| `verts_used` | **31** | `4586` |
| `tris` | **32** | `9000` |

**4,586 sim vertices** — matching the brief's figure. `GN_Grandpa` is a 77,400,936 B
skeletal mesh with its own unrelated vertex count. **Index `i` of one has no
relationship to index `i` of the other.**

So: **the orders are NOT identical, and are not even comparable.** Marking that part
of the brief **UNVERIFIED-and-refuted**: any implementation that indexes
`GN_Grandpa`'s skinning by the sim vertex index would be silently wrong — it would
produce plausible-looking, entirely arbitrary weights, which is a *worse* failure
than bone 0 because it survives every count-based check.

### 3.3 The correct mapping — position-based, one-to-one, order-free

Use the engine's own operator. This needs **no** vertex-order correspondence at all,
because it is driven by `GetSimPosition3D()[VertexID]`
(`TransferSkinWeightsNode.cpp:764`):

```
762: 				TransferBoneWeights.TransferWeightsToPoint(ClothFacade.GetSimBoneIndices()[VertexID],
763: 					ClothFacade.GetSimBoneWeights()[VertexID],
764: 					ClothFacade.GetSimPosition3D()[VertexID],
765: 					&TargetBoneToIndex);
```

**Precise loop shape to insert between `:631` and `:632`:**

```cpp
// ---- [D4] skin the sim + render vertices to Grandpa's skeleton ------------------
// Why the body mesh is sampled BY POSITION and never by index: SimVertices3D comes
// from GN_CloakCloth_sim.fbx (4,586 verts, GN_CloakCloth_sim.pin.json:31), a
// standalone sim sheet that shares no vertex order with GN_Grandpa. This mirrors
// TransferClosestPointOnSurface, TransferSkinWeightsNode.cpp:760-767.
#if 0 // PSEUDOCODE -- not compiled here; see the doc for the real operator.
	const FReferenceSkeleton& RefSkel = Mesh->GetRefSkeleton();

	// TransferSkinWeightsNode.cpp:736-741. Name -> RAW reference-skeleton index,
	// which is what ClothSimulationModel.cpp:310 stores in FClothVertBoneData.
	TMap<FName, int32> TargetBoneToIndex;
	TargetBoneToIndex.Reserve(RefSkel.GetRawBoneNum());
	for (int32 BoneIdx = 0; BoneIdx < RefSkel.GetRawBoneNum(); ++BoneIdx)
	{
		TargetBoneToIndex.Add(RefSkel.GetRawRefBoneInfo()[BoneIdx].Name, BoneIdx);
	}

	// GN_Grandpa as an FDynamicMesh3 carrying FSkeletalMeshAttributes::
	// DefaultSkinWeightProfileName -- the same source the engine builds at
	// TransferSkinWeightsNode.cpp:749.
	FDynamicMesh3 SkeletalDynamicMesh /* = <GN_Grandpa as DynamicMesh> */;

	UE::Geometry::FTransferBoneWeights TransferBoneWeights(
		&SkeletalDynamicMesh, FSkeletalMeshAttributes::DefaultSkinWeightProfileName);
	TransferBoneWeights.bUseParallel              = true;
	TransferBoneWeights.MaxNumInfluences          = 8;   // :60, and <= 12 at ClothVertBoneData.h:24
	TransferBoneWeights.TransferMethod =
		UE::Geometry::FTransferBoneWeights::ETransferBoneWeightsMethod::ClosestPointOnSurface;
	if (TransferBoneWeights.Validate() != UE::Geometry::EOperationValidationResult::Ok)
	{
		Fail(R, TEXT("FTransferBoneWeights::Validate() failed; the sim mesh cannot be skinned."));
		Failures = R.Failures;
		return R;                       // loud, like every other gate in this file
	}

	const int32 NumSimVerts = Cloth.GetNumSimVertices3D();   // 4,586
	for (int32 VertexID = 0; VertexID < NumSimVerts; ++VertexID)
	{
		TransferBoneWeights.TransferWeightsToPoint(
			Cloth.GetSimBoneIndices()[VertexID],
			Cloth.GetSimBoneWeights()[VertexID],
			Cloth.GetSimPosition3D()[VertexID],
			&TargetBoneToIndex);
	}
#endif
```

**Then render**, only if a render group exists — mirroring `:801-806`, again
position-based so the unwelded topology is irrelevant:

```cpp
	// Render, TransferSkinWeightsNode.cpp:790-808. bTransferToRenderFromSim == false
	// means "sample the BODY", which is what we want: the render mesh may be unwelded.
	for (int32 VertexID = 0; VertexID < Cloth.GetNumRenderVertices(); ++VertexID)
	{
		TransferBoneWeights.TransferWeightsToPoint(
			Cloth.GetRenderBoneIndices()[VertexID],
			Cloth.GetRenderBoneWeights()[VertexID],
			Cloth.GetRenderPosition()[VertexID],
			&TargetBoneToIndex);
	}
```

**And then a post-write self-check before `:632`**, because the whole defect class is
"the array was the right length and empty". Mirror `HasValidSkinweights`
(`ClothAsset.cpp:43-67`) as a project-side gate so the failure is loud *here* rather
than an `ensure` three frames deep:

```cpp
	// Non-vacuity: HasValidSkinweights (ClothAsset.cpp:51-63) passes an EMPTY array
	// loop as `true`. Prove at least one vertex is genuinely skinned to a real bone.
	int32 SkinnedToRealBone = 0, StillEmpty = 0;
	for (int32 VertexID = 0; VertexID < NumSimVerts; ++VertexID)
	{
		if (Cloth.GetSimBoneIndices()[VertexID].IsEmpty()) { ++StillEmpty; continue; }
		for (const int32 BoneIndex : Cloth.GetSimBoneIndices()[VertexID])
		{
			if (RefSkel.IsValidIndex(BoneIndex)) { ++SkinnedToRealBone; }
		}
	}
	// ... Fail() on SkinnedToRealBone == 0, and report StillEmpty in the stage note.
```

⚠️ **`UNVERIFIED — build-system prerequisite.`** `FTransferBoneWeights` lives in
`Engine\Plugins\Runtime\GeometryProcessing\...\DynamicMesh\Private\Operations\TransferBoneWeights.h`
(note **`Private`**), reachable only via the `UE::Geometry::` re-export in the
plugin's own header — `TransferSkinWeightsNode.h:172` documents exactly that:
*"Engine\Plugins\Runtime\GeometryProcessing\Source\DynamicMesh\Private\Operations\TransferBoneWeights.h(cpp)"*.
`GrandpaNight.Build.cs` will very likely need `GeometryProcessing` and/or
`ChaosClothAssetDataflowNodes` added. **I did not read `GrandpaNight.Build.cs`** —
this is the one prerequisite that must be checked first, because it decides whether
the fix is 20 lines or a build-config change plus 20 lines.

**Fallback if the dependency cannot be added** — and this is the *honest* fallback,
not an equal one: sample the nearest bone **position** per sim vertex by brute-force
distance over the 18-bone table, weight 1.0 on the closest bone. That produces a real
(non-root) binding, passes every assertion in §4, and reads plausibly. It is
inferior — it cannot express a spine/shoulder blend — and it should be labelled in
the source as inferior rather than presented as the engine's method.

---

## 4. Deliverable 3 — the assertion that makes this testable

New test in `Source\GrandpaNight\Tests\GNClothAssetTests.cpp`. It **must fail on the
current asset and pass on a fixed one**, and it must **reject the degenerate array
explicitly** rather than by counting.

⚠️ **`AGENTS.md` §3 trap 8 applies to this file.** Before adding an assertion, read
the comment above it. The six existing tests' stated targets are counts and census
behaviour — none of them claims to inspect skinning. This is a genuinely new claim,
so a green run of the existing six means nothing about D4 either way.

### 4.1 The test

```cpp
// =====================================================================================
// 7. THE SIM MESH IS SKINNED TO REAL BONES, NOT TO BONE 0
//    Target: D4, the silent root binding.
//
//    The chain, re-derived against engine source 2026-10-04:
//      ManagedArrayCollection.h:36-37  every attribute in a group is the same length,
//                                       so Pat.Initialize sizes the bone arrays and
//                                       leaves each per-vertex TArray EMPTY.
//      CollectionClothFacade.h:335-336 GetSimBoneIndices/GetSimBoneWeights come back as
//                                       one EMPTY entry per vertex.
//      ClothAsset.cpp:43-67           HasValidSkinweights returns false on
//                                       `!BoneIndices[Index].Num()`.
//      ClothAsset.cpp:552             ensureAlwaysMsgf fires on every SetClothCollections.
//      ClothAsset.cpp:554             calls BindMeshToRootBone.
//      ClothGeometryTools.cpp:839-840 whose entire body is
//                                       `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`.
//    All 4,586 sim vertices bind to the skeleton root at weight 1.0. The cloak drapes
//    and swings plausibly while ignoring the spine entirely.
//
//    WHY COUNTING CANNOT FIND IT: HasValidSimulationData,
//    CollectionClothFacade.cpp:28-35, is FIVE COUNTS and reads no bone index. The
//    array is the RIGHT LENGTH and full of EMPTY entries -- the single failure shape
//    that every count-based gate in this file passes.
//
//    This is the seventh of seven, and the only one that reads the array's contents.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSimMeshIsSkinnedToRealBonesTest,
	"GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothSimMeshIsSkinnedToRealBonesTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"), kClothAssetPath);
	if (!Asset)
	{
		return false;
	}
	USkeletalMesh* Mesh = LoadChecked<USkeletalMesh>(*this, TEXT("skeletal mesh"), kSkeletonMeshPath);
	if (!Mesh)
	{
		return false;
	}

	// ClothAsset.cpp:546 -- the asset's reference skeleton IS the skeletal mesh's.
	// Use the MESH's, not USkeleton's: ClothAsset.h:240-241 says the USkeleton copy
	// "might not necessarily match the one created for this asset".
	const FReferenceSkeleton& RefSkel = Mesh->GetRefSkeleton();

	// The influence set a hooded cloak may legally touch. Names verified present in
	// GN_Grandpa.uasset's name table 2026-10-04, and note the CAPITAL L/R -- there is
	// no `upperarm_l`, only `upperarm_L`. Measured whole-file token counts on the
	// 77,400,936-byte asset: upperarm 5, clavicle 5, thigh 5, hand 5.
	static const TCHAR* kExpectedBones[] = {
		TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"),
		TEXT("neck"), TEXT("head"),
		TEXT("clavicle_L"), TEXT("clavicle_R"),
		TEXT("upperarm_L"), TEXT("upperarm_R"),
	};
	TSet<int32> ExpectedIndices;
	TArray<FString> ExpectedNames;
	for (const TCHAR* BoneName : kExpectedBones)
	{
		const int32 BoneIndex = RefSkel.FindRawBoneIndex(FName(BoneName));  // ReferenceSkeleton.h:331
		if (BoneIndex == INDEX_NONE)
		{
			AddError(FString::Printf(TEXT("GN_Grandpa has no bone '%s'. The expected "
			                             "influence set is wrong, which is a finding about the "
			                             "SKELETON, not about the cloth -- do not report it as "
			                             "a D4 failure."), BoneName));
			continue;
		}
		ExpectedIndices.Add(BoneIndex);
		ExpectedNames.Add(FString(BoneName));
	}
	if (ExpectedIndices.Num() == 0)
	{
		AddError(TEXT("none of the expected cloak bones exist; every assertion below would "
		              "pass vacuously. Fail loudly instead."));
		return false;
	}

	// Engine ceilings. ClothVertBoneData.h:24 MaxTotalInfluences = 12, enforced by a
	// `check` (not an ensure) at ClothSimulationModel.cpp:306. The engine's own
	// dataflow default is 8, TransferSkinWeightsNode.cpp:60.
	static constexpr int32 EngineHardMax = 12;
	static constexpr int32 ExpectedMax   = 8;
	constexpr float WeightSumTolerance = 1.e-3f;

	int32 TotalVerts = 0, EmptyEntries = 0, DegenerateRootVertices = 0;
	int32 OutOfInfluenceSet = 0, BadWeightSum = 0, OverInfluenceCount = 0;
	int32 SkinnedToRealBone = 0;
	TSet<int32> BonesObserved;

	for (const TSharedRef<const FManagedArrayCollection>& C : GNClothTestPrivate::ConstColls(Asset))
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		const int32 NumVerts = F.GetNumSimVertices3D();
		if (NumVerts == 0)
		{
			AddError(TEXT("a collection reports 0 sim vertices; every loop below would pass "
			              "vacuously. Fail loudly instead."));
			continue;
		}
		TotalVerts += NumVerts;

		const TConstArrayView<TArray<int32>> BoneIndices = F.GetSimBoneIndices();   // :117
		const TConstArrayView<TArray<float>> BoneWeights = F.GetSimBoneWeights();   // :118

		if (BoneIndices.Num() != NumVerts || BoneWeights.Num() != NumVerts)
		{
			AddError(FString::Printf(TEXT("bone arrays are %d/%d against %d sim vertices. "
			                             "ClothAsset.cpp:50 `check`s these are equal."),
			                         BoneIndices.Num(), BoneWeights.Num(), NumVerts));
			continue;
		}

		for (int32 VertexIndex = 0; VertexIndex < NumVerts; ++VertexIndex)
		{
			const TArray<int32>& Indices = BoneIndices[VertexIndex];
			const TArray<float>& Weights  = BoneWeights[VertexIndex];

			// (1) NON-VACUITY. The empty entry IS the defect; assert on it directly.
			//     An empty array would sail through any "is it a real bone" check.
			if (Indices.IsEmpty())
			{
				++EmptyEntries;
				continue;
			}
			if (Weights.Num() != Indices.Num())
			{
				AddError(FString::Printf(TEXT("vertex %d has %d indices and %d weights; "
				                             "ClothSimulationModel.cpp:305 checks these match."),
				                         VertexIndex, Indices.Num(), Weights.Num()));
				continue;
			}

			// (2) THE DEGENERATE CASE, rejected by name. This is the literal body of
			//     ClothGeometryTools.cpp:839-840. Catching it here means the test names
			//     the defect instead of reporting "weights look odd".
			if (Indices.Num() == 1 && Indices[0] == 0 &&
			    Weights.Num() == 1 && FMath::IsNearlyEqual(Weights[0], 1.0f, 1.e-4f))
			{
				++DegenerateRootVertices;
				continue;
			}

			// (3) EVERY influence is in the expected set, and in the skeleton.
			bool bAllExpected = true;
			float Sum = 0.0f;
			for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
			{
				const int32 BoneIndex = Indices[Influence];
				if (!RefSkel.IsValidIndex(BoneIndex))          // ReferenceSkeleton.h:361
				{
					AddError(FString::Printf(TEXT("vertex %d influence %d is bone index %d, "
					                             "not a valid bone. ClothAsset.cpp:59 checks "
					                             "exactly this."),
					                         VertexIndex, Influence, BoneIndex));
					bAllExpected = false;
					continue;
				}
				if (!ExpectedIndices.Contains(BoneIndex))
				{
					++OutOfInfluenceSet;
					bAllExpected = false;
				}
				BonesObserved.Add(BoneIndex);
				Sum += Weights[Influence];
			}

			if (Indices.Num() > ExpectedMax)
			{
				++OverInfluenceCount;
				AddError(FString::Printf(TEXT("vertex %d has %d influences. Engine ceiling is "
				                             "%d (ClothVertBoneData.h:24) and is a `check` at "
				                             "ClothSimulationModel.cpp:306; the dataflow "
				                             "default is %d (TransferSkinWeightsNode.cpp:60)."),
				                         VertexIndex, Indices.Num(), EngineHardMax, ExpectedMax));
			}

			// (4) WEIGHTS SUM TO ONE.
			if (!FMath::IsNearlyEqual(Sum, 1.0f, WeightSumTolerance))
			{
				++BadWeightSum;
				if (BadWeightSum <= 5)   // report a sample, not 4,586 lines
				{
					AddError(FString::Printf(TEXT("vertex %d weights sum to %.6f, not 1.0 "
					                             "(tolerance %g)."), VertexIndex, Sum,
					                         WeightSumTolerance));
				}
			}

			if (bAllExpected)
			{
				++SkinnedToRealBone;
			}
		}
	}

	TArray<FString> ObservedNames;
	for (const int32 BoneIndex : BonesObserved)
	{
		ObservedNames.Add(FString(RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString()));  // :273
	}
	AddInfo(FString::Printf(
		TEXT("sim verts=%d  empty=%d  degenerate(bone0,w1)=%d  outside influence set=%d  ")
		TEXT("bad weight sum=%d  over %d influences=%d  skinned to a real bone=%d")
		TEXT("  expected=[%s]  observed=[%s]"),
		TotalVerts, EmptyEntries, DegenerateRootVertices, OutOfInfluenceSet, BadWeightSum,
		ExpectedMax, OverInfluenceCount, SkinnedToRealBone,
		*FString::Join(ExpectedNames, TEXT(",")),
		*FString::Join(ObservedNames, TEXT(","))));

	// ---- THE GATE -------------------------------------------------------------------
	// Each message names the engine line that produces the failure it is reporting.

	if (EmptyEntries > 0)
	{
		AddError(FString::Printf(
			TEXT("%d of %d sim vertices have an EMPTY bone-index entry. This is D4 exactly: ")
			TEXT("ManagedArrayCollection.h:36-37 sizes the group, Pat.Initialize leaves the ")
			TEXT("entries empty, ClothAsset.cpp:53 returns false on `!BoneIndices[i].Num()`, ")
			TEXT("and ClothGeometryTools.cpp:839-840 overwrites them with bone 0."),
			EmptyEntries, TotalVerts));
	}
	if (DegenerateRootVertices > 0)
	{
		AddError(FString::Printf(
			TEXT("%d of %d sim vertices are bound to bone 0 at weight 1.0 -- the literal body ")
			TEXT("of ClothGeometryTools.cpp:839-840. The cloak is welded to the skeleton root ")
			TEXT("and ignores the spine."), DegenerateRootVertices, TotalVerts));
	}
	if (SkinnedToRealBone == 0)
	{
		AddError(TEXT("NOT ONE sim vertex is skinned to a bone in the expected cloak set. ")
		         TEXT("Passing this file's other six tests says nothing about D4: ")
		         TEXT("HasValidSimulationData, CollectionClothFacade.cpp:28-35, is five ")
		         TEXT("COUNTS and reads no bone index."));
	}
	return true;
}
```

### 4.2 Why each clause is load-bearing

| Clause | Catches | Would fail to catch |
|---|---|---|
| `(1)` empty entries | the actual D4 state, by name | nothing else — an empty array passes a "valid bone?" test |
| `(2)` degenerate bone 0 / w 1.0 | `BindMeshToRootBone` output, quoted at `ClothGeometryTools.cpp:839-840` | a *partial* fix that binds some vertices to root |
| `(3)` influence set | a position-sampling bug that picks a thigh or a finger | nothing — the set is what makes "real bone" mean *cloak* bone |
| `(4)` weights sum to 1 | a hand-rolled fallback (§3.3) that forgets to normalise | normalisation bugs, which look fine in a screenshot |
| `IsValidIndex` | out-of-skeleton indices — the `ClothAsset.cpp:59` case | indices that are valid bones but wrong bones |
| influence cap | a hard `check` crash at `ClothSimulationModel.cpp:306` | — |

Two deliberate choices, per `AGENTS.md` §3 trap 8:

- **The influence-set misspellings are guarded.** `FindRawBoneIndex` returning
  `INDEX_NONE` produces a message that says *"this is a finding about the SKELETON,
  not about the cloth — do not report it as a D4 failure."* A test whose failure
  message invites the wrong conclusion will eventually produce the wrong conclusion.
- **Weight-sum failures are capped at 5.** A per-vertex error on a 4,586-vertex mesh
  emits 4,586 lines, which trains everyone to ignore the log — the same defect as the
  settings page shipping while 63 tests were green.

---

## 5. Deliverable 4 — the physics asset bodies

### 5.1 The current state, re-measured this session

`Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset`, **5,248 B**,
magic `0x9E2A83C1` — both confirmed by byte read.

Name-table extraction (ASCII runs ≥3, control `pelvis` found at offset 1517) yields
**exactly two bone names**:

| Bone name | Byte offset |
|---|---|
| `pelvis` | 1517 |
| `spine_03` | 1754 |

Containers present: `SphylElems` (1745), `BoundsBodies` (816), `KAggregateGeom`
(1367), `KSphylElem` (1386), `SkeletalBodySetups` (1699), `Bodies` (2968).

⚠️ **Correction to the brief's "zero `ConstraintBone*`".** `ConstraintBone1` (969) and
`ConstraintBone2` (993) **are present in the name table.** They are the *per-body
constraint field names* of `USkeletalBodySetup`, serialised as struct property names
regardless of whether any constraint exists — the same artefact as the
`MovieSceneCameraCutTrack` strings discussed in `AGENTS.md` §4. The honest statement
is: **the name table has no evidence of zero constraints either way; `Constraints`
(2990) is the `UPhysicsAsset` array and its length was not decoded.** A body's
constraint *count* lives in the instance payload, not the name table. **UNVERIFIED:**
whether the two bodies carry constraints.

### 5.2 Do the required bones exist? Yes — all of them, and 6 more

Whole-file token scan of `GN_Grandpa.uasset` (77,400,936 B), controls `pelvis`→3 and
`root`→3 both non-zero, plus a case-insensitive name-table extraction returning
**18 distinct bones**:

| # | Bone | Needed for |
|---|---|---|
| 1 | `root` | — (this is what D4 binds to) |
| 2 | `pelvis` | existing body |
| 3 | `spine_01` | cloak body |
| 4 | `spine_02` | **the reference bone** (`GNClothCollectionAuthor.h:220`) |
| 5 | `spine_03` | existing body |
| 6 | `neck` | cloak |
| 7 | `head` | **hood** |
| 8 | `jaw` | — |
| 9 | `clavicle_L` | **cloak** |
| 10 | `clavicle_R` | **cloak** |
| 11 | `upperarm_L` | **cloak** |
| 12 | `upperarm_R` | **cloak** |
| 13 | `forearm_L` | — |
| 14 | `forearm_R` | — |
| 15 | `hand_L` | — |
| 16 | `hand_R` | — |
| 17 | `thigh_L` | — |
| 18 | `thigh_R` | — |

**Every bone the brief asks about exists.** No skeleton work is required.

⚠️ **The lateral suffix is CAPITAL.** `upperarm_L`, not `upperarm_l`. This is not
cosmetic: `FindRawBoneIndex` is an exact `FName` map lookup
(`ReferenceSkeleton.h:337`), so `upperarm_l` returns `INDEX_NONE`. Writing the
expected-influence set with lowercase l/r would make §4's clause (3) fail on a
**correct** asset. The test in §4.1 uses the capitalised spellings.

### 5.3 Body dimensions for a 189 cm figure

The figure is **189 cm** — measured, not assumed: the authored hood geometry tops out
at **189.56 cm** (§6). For scale: a 189 cm human has ~1.45 m clavicle height and
~1.50 m C7.

| Body | Bone | Shape | Dimensions | Rationale |
|---|---|---|---|---|
| `head` | `head` | Sphere | **R = 13.0 cm** | Head breadth ~15 cm; the collision sphere must **envelop** the skull, not match it, or the hood clips. UE's own mannequin head is R=12.5–13. |
| `upperarm_L/R` | `upperarm_L`, `upperarm_R` | Sphyl (capsule) | **R = 6.5 cm, half-length 12.0 cm** (total 37 cm along the bone) | Real upper arm girth ~28–30 cm circumference → R ≈ 5.0–5.5 cm; 6.5 adds the jacket/felt thickness the cloak drapes over. Half-length must stop short of `clavicle_*` and `forearm_*` so those joints stay free. |
| `clavicle_L/R` | `clavicle_L`, `clavicle_R` | Sphyl | **R = 5.5 cm, half-length 7.0 cm** | Clavicle is ~15 cm long, thin. Optional — include only if the hood's weight needs support there. |
| `upperarm_torso` (collar) | `spine_03` | **Sphere** | **R = 11.0 cm, centre at z ≈ 145 cm** | The brief's ~1.45 m. A **sphere**, not a capsule: a capsule's hemispherical caps push the cloak out at the ends. 11 cm clears a 22 cm shoulder breadth without ballooning the drape. |

⚠️ **These four rows are DESIGN PROPOSALS, not measurements.** They are derived from
anthropometry and from the two authored anchors that *are* measured (189.56 cm figure
height, 145 cm pin-band top). **I could not measure bone positions** — that needs
`showdebug` or an editor query, which this read-only lane may not run. **UNVERIFIED:**
every absolute bone offset. The *shapes* and *radii* are sound; the *positions* must
be confirmed visually against the render (AGENTS.md §2.6: eyes after every geometry
iteration) and adjusted.

⚠️ **A body count is not a success.** The physics asset is already non-empty and
already "passes" `GetPhysicsAsset() != nullptr` (`Tests\GNClothAssetTests.cpp:165`).
What actually matters is that the cloak's shoulder/collar geometry does not
interpenetrate a body it should hang outside of. That is a render judgement, not an
assertion.

---

## 6. Deliverable 5 — hood geometry

### 6.1 ⛔ The brief's premise is REFUTED: hood geometry exists

The brief asks to "confirm whether any HOOD mesh exists or only a cloak". **It
exists**, as authored Blender geometry — but **not** in `Content/`, and **not** as a
cloth sim sheet.

Whole-tree name sweep for `hood`, control `cloak` returning 3 matches in
`_staging\geo`:

| File | Bytes | What |
|---|---|---|
| `_staging\blender\out\GN_Hood_Rigid.obj` | 758,052 | **hood mesh, OBJ** |
| `_staging\blender\out\GN_Hood_Rigid.fbx` | 1,762,988 | hood mesh, FBX |
| `_staging\blender\fix_hood_apex.py` | 47,118 | generator / fixer |
| `_staging\build\HOOD_FIX.md` | 16,134 | notes |
| `Research\CAP_HOOD_RULING.md` | 30,337 | the design ruling |
| `_staging\geo\GN_CloakCloth_sim.fbx` | 667,143 | **cloak** sim sheet |
| `_staging\geo\GN_CloakCloth_sim.pin.json` | 606,737 | cloak pin/colours sidecar |
| `_staging\geo\gen_cloak_cloth_sim_2026.py` | 34,862 | cloak generator |
| `_staging\geo\decimate_cloth_sim.py` | 71,631 | cloak decimator |

And in `Content/`: **zero** files matching `hood` (control: 8 files matching
`GN_Grandpa*`). **The hood is authored but never imported.**

### 6.2 What it is, measured

`_staging\blender\out\GN_Hood_Rigid.obj`, read with `ReadAllLines` (25,679 lines):

```
o GN_Hood_Rigid
usemtl GN_Cloth
```

| Property | Value |
|---|---|
| vertices | **6,372** |
| faces | **12,744** |
| bounds, **file units** | x[-0.175602, 0.187383] y[-0.017252, 0.164545] z[1.474019, 1.895648] |
| bounds, **cm** (×100) | x[-17.56, 18.74] y[-1.73, 16.45] **z[147.40, 189.56]** |
| extent, cm | x 36.30 · y 18.18 · **z 42.16** |
| header | `# Blender 5.2.1 LTS` |

### 6.3 Three facts that matter for the patch

**(a) The file is in METRES.** Bounds top out at `z = 1.895648`, and the first vertex
is `v 0.172916 0.024003 1.474098`. Per `AGENTS.md` §2.2 (**1 UE unit = 1 cm
always**) this needs **×100** on import, exactly as the cloak sheet does —
`GN_CloakCloth_sim.pin.json:3-7`:

```
3:  "units": {
4:    "geometry": "metres",
5:    "fbx_unit_scale_factor": 100.0,
6:    "predicted_ue_cm_scale": 100.0,
7:    "note": "import scale is 1.0; the Interchange importer already converts m->cm"
```

So: **import scale 1.0**, and expect 147.40–189.56 cm in UE. Anything else is the
§2.2 scale trap.

**(b) It is RIGID, and named so.** `GN_Hood_Rigid`. It is a skinned-but-not-simulated
hood. `Research\CAP_HOOD_RULING.md:5` records the design position:

> **there is no hood bone, and the hood is not a separate object in UE.**

⛔ **That line is now STALE** — it is dated *"Agent 7, wave 2 (2026-09-25)"* (`:7`),
and both the `head` bone (§5.2, item 7) and this hood mesh postdate it. It must not
be cited as current. Preserve it as a retraction candidate, per the
`known-false-claims.md` convention.

**(c) ⚠️ There is a 6.4 cm GAP between the cloak and the hood.** Measured:

| Feature | Low | High | Source |
|---|---|---|---|
| cloak sim sheet | 3.22 cm | **144.02 cm** | `GN_CloakCloth_sim.pin.json:61-62` |
| cloak pin band | **129.52 cm** | **141.02 cm** | `GN_CloakCloth_sim.pin.json:16-17` |
| hood | **147.40 cm** | 189.56 cm | `GN_Hood_Rigid.obj` |

**141.02 → 147.40 cm = 6.38 cm of nothing.** No geometry covers the neck. That gap is
invisible in every test in this project and obvious in one render frame. It is also
*exactly* where the collar body of §5.3 sits (z ≈ 145 cm), so the cloak's top pinned
row and the hood's bottom edge will never meet.

### 6.4 What would have to be authored

Nothing — **if the design accepts a rigid hood.** A cloth hood would need:

1. **Its own sim sheet**, generated by the `gen_cloak_cloth_sim_2026.py` pattern:
   a UV-space `Positions2D` layout, `Positions3D` rest shape, triangles, and a
   `LayerElementColor` carrying pin / MaxDistance / tear — the three channels the
   author reads at `GNClothCollectionAuthor.cpp:517-519`. Decimated to the same
   4,000–6,000 budget as the cloak (`_staging\build\CLOTH_SETUP.md:651`, enforced
   at `Tests\GNClothAssetTests.cpp:257`).
2. **A pin band at the neck**, `z ≈ 141–150 cm`, closing the §6.3(c) gap.
3. **Authored in metres with ×100 import**, or in cm at scale 1 — per `AGENTS.md`
   §2.2 the *character* assets are centimetres; the *park* is metres at actor scale
   100. The hood is worn by a character, so **cm at scale 1** is the project
   convention and the metre authoring above is a deviation from it.
4. **Budget.** 6,372 verts for the hood already matches the whole cloak's budget.
   A second 4,000–6,000-vertex sim sheet roughly **doubles** cloth solver cost for
   a garment whose motion is a small fraction of the frame.

**Recommendation:** keep the hood rigid. It is authored, it is 189 cm consistent, it
costs one skinned mesh instead of a second solver, and the visible defect it *does*
have — the 6.38 cm neck gap — is a **geometry** fix (extend the hood's skirt down to
~141 cm in `fix_hood_apex.py`), not a cloth-sim problem. **This is LO's call**, not an
agent's: it trades solver budget against silhouette, and `GDD.md` §8 makes the hood
load-bearing for the character.

---

## 7. Deliverable 6 — ordering constraint

### 7.1 The claim

**Adding physics bodies before D4 is fixed buys nothing.** Confirmed, with a stronger
statement than the brief makes.

### 7.2 The proof

Physics bodies enter cloth at exactly one place —
`ClothAsset.cpp:534`, inside the `if (LodIndex == 0)` block that *also* sets the
reference skeleton:

```
534: 			PhysicsAssetPathName = InClothFacade.GetPhysicsAssetSoftObjectPathName();
```

and the bone binding happens 16 lines later at `:550-555`. Both read the **same**
`ClothCollection`. The skeleton binding is **not** derived from the physics asset; the
physics asset contributes only the **collision** bodies.

So with D4 unfixed, `ClothAsset.cpp:554` overwrites every sim vertex with bone 0 at
weight 1.0 **regardless of how many bodies the physics asset has**. The cloak's
*vertices* follow the skeleton root bone's transform — the bone `root` sits at the
skeleton origin and does not move with the spine. Adding `head`, `upperarm_L`,
`upperarm_R` and a collar body changes only **what the cloak collides with**. The
cloak still does not **follow** the body.

**Concretely:** a cloak welded to `root` will pass *through* the new torso sphere,
because the sphere rides `spine_03` while the cloth's collision queries are anchored
to `root`'s pose. More collision, same blindness.

⚠️ There is a second, subtler reason the order is forced: adding bodies **changes the
physics asset**, and `GNClothCollectionAuthor.cpp:628` bakes a soft path to it —

```
628: 	Asset->SetPhysicsAsset(Phys ? Phys : Mesh->GetPhysicsAsset());
```

with `ClothAsset.h:247-249` marking it `EditCondition = "!HasDataflow()"`. Every
authoring run therefore **re-saves the asset**. Fixing D4 and then adding bodies means
re-running the author; doing it in the other order means re-running the author too.
The ordering is not about avoiding rebuilds — it is that **a rebuild under D4 bakes
bone 0 back in**, so D4 must be in the code *before* the last author run.

### 7.3 Correct order

```
1. D4 — populate SimBoneIndices/SimBoneWeights before SetClothCollections (§3)
2. the new test (§4) — must go RED against the current asset, or it tests nothing
3. author-run once, producing a correctly skinned CA_GN_Cloak
4. VERIFY: zero LogChaosClothAsset "...must be resaved" lines on load  (ClothAsset.cpp:227-228)
5. only now: add head / upperarm_L / upperarm_R / collar bodies (§5)
6. author-run again, re-verify step 4
7. only now: close the 6.38 cm neck gap (§6.4)
```

**Step 2 before step 3 is not a formality.** AGENTS.md §3 trap 8's whole subject is
tests that assert the opposite of their design; and the project's own rule
(`AGENTS.md` §4.1) is that a test which cannot fail on the real defect is *"a count,
not a gate."* A D4 test that has never been seen red has not been shown to detect D4.

---

## 8. Ranked patch order + the single highest-value first edit

| # | Patch | File | Why this rank |
|---|---|---|---|
| **1** | **Add `head`, `upperarm_L`, `upperarm_R` + collar bodies** | physics asset | Highest *visual* payoff per hour, and **zero build risk** — no C++, no rebuild, no test interaction. But see §7: **do it after #2.** |
| **2** | ⭐ **Populate sim skin weights before `SetClothCollections`** | `GNClothCollectionAuthor.cpp:631-632` | **The single highest-value edit.** It is the *only* change that makes the cloak move with the body. Everything else is fidelity. |
| **3** | **The D4 test** | `Tests\GNClothAssetTests.cpp` | Makes #2 verifiable. Must be seen red first (§7.3 step 2). |
| **4** | **Confirm the `Serialize` custom version** | verify, not edit | `ClothAsset.cpp:211` can undo #2 on load. **Verify** the saved package is ≥ `ClothAssetSkinweightsValidation`. If not, #2 does not survive a reload and the patch is incomplete. |
| **5** | **Decide render group: populate or leave empty** | `GNClothCollectionAuthor.cpp` | Only matters if `GetNumRenderVertices() > 0`. `HasValidRenderData()` (`Tests:233`) already reports on it. |
| **6** | **Build.cs prerequisite for `FTransferBoneWeights`** | `GrandpaNight.Build.cs` | **UNVERIFIED** (§3.3). Blocks #2 if `Private`-only. Check this *before* writing #2, not after. |
| **7** | **Close the 6.38 cm neck gap** | `fix_hood_apex.py` | Visible in one frame; zero solver cost. |
| **8** | **Import `GN_Hood_Rigid` into `Content/`** | new import | Purely additive. **Blocked on LO's rigid-vs-cloth ruling** (§6.4). |
| **9** | **Retract the stale hood line** | `Research\CAP_HOOD_RULING.md:5` | Docs hygiene. Do it with #8, when the ruling is actually made. |
| **10** | **A cloth hood sim sheet** | new generator | **Probably never.** Doubles solver cost for a small motion. Only if LO rules cloth. |

> ⛔ **Ranks #1 and #2 are inverted relative to the brief's #6, deliberately.**
> §7 proves #1 cannot help until #2 lands. The table lists #1 first only because it
> is the cheapest *verification* of the ordering claim — you can add the bodies,
> watch the cloak still pass through the torso, and have *measured* the claim instead
> of trusting this document. **Do not ship #1 alone.**

### The single highest-value first edit

**`Source\GrandpaNight\GNClothCollectionAuthor.cpp`, between line 631 and line 632.**

```cpp
	TArray<TSharedRef<const FManagedArrayCollection>> Colls;
	Colls.Add(Collection);
	// <<< INSERT THE SKINNING BLOCK FROM §3.3 HERE >>>
	Asset->SetClothCollections(MoveTemp(Colls), /*bReregisterComponents*/ false);
```

One insertion, one function, no new asset, no new level, no new material, no config.
It converts a cloak that hangs off the skeleton root and ignores the spine into one
that follows the body — and every other open cloth item is either downstream of it
(#4, #5) or unrelated to it (#1, #7, #8).

**Before writing it, check `GrandpaNight.Build.cs`** for the
`GeometryProcessing` / `ChaosClothAssetDataflowNodes` dependency (§3.3,
**UNVERIFIED**). That is the one thing that could make this a two-file change
instead of a one-file change, and it is cheaper to answer first than to discover
from a linker error.

---

## 9. UNVERIFIED register

Everything I could not check without building, running, or opening the editor.

| # | Claim | Why unverified | How to settle |
|---|---|---|---|
| 1 | `GrandpaNight.Build.cs` exposes `FTransferBoneWeights` / `FTransferBoneWeights`'s header is `Private` | I did not read `Build.cs` | Read it; add `GeometryProcessing` + `ChaosClothAssetDataflowNodes` if absent |
| 2 | The render group is empty in the current staged author | I read `GNClothCollectionAuthor.cpp:479-660` and found no `CopySimMeshToRenderMesh` call; absence in a 755-line file I did not read end-to-end | Assert `GetNumRenderVertices()` at runtime |
| 3 | The two physics bodies carry no constraints | `ConstraintBone1/2` are struct field names, not constraints; `Constraints` array length not decoded | Read the asset in-editor, or decode the instance payload |
| 4 | Absolute bone positions for the §5.3 body dimensions | needs `showdebug` or an editor query | Measure, then adjust against a render |
| 5 | `CA_GN_Cloak` exists on disk | it is not in `Content\GN_Character\` (19 files listed, none is `CA_GN_Cloak`); the whole D4 analysis is of the **staged, unrun** author | Run the author once |
| 6 | Whether `CA_GN_Cloak`, once saved, is ≥ `ClothAssetSkinweightsValidation` | needs a saved package to inspect | Check after the first author run — **this gates patch #4** |
| 7 | The hood's material binding (`usemtl GN_Cloth` → `T_GNCloth_*` textures exist) | material assignment is an import-time decision | Import and look |
| 8 | `GN_Grandpa`'s own vertex count | not needed by the fix (position-based), so not measured | — |
| 9 | Engine source for the *legacy* `FChaosClothAssetImporter` / `ComputeMaterialMask` | **not present in this tree** — zero hits across 75,615 `.cpp`/`.h`. The 5.8 path is the Dataflow graph; the importer the brief names does not exist here | Nothing to verify — the names are stale for 5.8 |

**On that last row:** the brief asked me to search for `FChaosClothAssetImporter`,
`ChaosClothAssetScene`, and `ComputeMaterialMask`. A sweep of **126,111** `.cpp`/`.h`
files under the whole `Engine\` tree returned **zero hits for all three**, with a
same-pass control of `FTransferBoneWeights` = **34** proving the sweep works. The 5.8
replacement is the Dataflow node graph, and its sim-skinning writer is
`TransferClosestPointOnSurface` (`TransferSkinWeightsNode.cpp:722`), quoted in full at
§2.3(b). Any document citing a `FChaosClothAssetImporter` in this project is citing a
pre-5.x path.

---

## 9.1 ⛔ An inherited citation caught in this lane's own output

While writing §6.4 I first wrote the vertex budget as
`_staging\build\CLOTH_SETUP.md:4.14` — **copied from the comment at
`Tests\GNClothAssetTests.cpp:256`**, not read from the file. Checking it:

`CLOTH_SETUP.md` exists, **802 lines**, and the budget is at **line 651**:

```
651: - [ ] Sim mesh vertex count in the **4,000-6,000** band. Log it.
```

**`:4.14` is wrong.** It is a section-style reference in a document that is 802 lines
with no such numbering, and it was inherited rather than verified.

This is the exact failure mode `AGENTS.md` §2.4 warns about — *"a citation inherited
from a brief, a predecessor's notes, or another document is not evidence"* — and I
committed it against a rule I had myself restated nine sections earlier. It is
recorded here rather than quietly corrected because **the wrong pointer is still in
`Tests\GNClothAssetTests.cpp:256` and `:260`**, where the next reader will pick it up.
That comment should say `:651`.

---

## 10. Every citation in this document, in one place

**Engine — `Engine\Source\Runtime\`**
- `Experimental\Chaos\Public\GeometryCollection\ManagedArrayCollection.h:35-37`, `:245`, `:251`, `:273`, `:331`, `:361`
- `ClothingSystemRuntimeInterface\Public\ClothVertBoneData.h:24`
- `Engine\Public\ReferenceSkeleton.h:210-212`, `:245`, `:251`, `:273`, `:331`, `:361`

**Engine — `Engine\Plugins\ChaosClothAsset\`**
- `…\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothAsset.cpp:43-67`, `:188`, `:211-232`, `:219`, `:227-228`, `:530-546`, `:550-555`, `:552`, `:554`
- `…\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothAsset.h:240-241`, `:244-245`, `:247-249`
- `…\ChaosClothAsset\Private\ChaosClothAsset\ClothGeometryTools.cpp:529`, `:620-621`, `:627`, `:834-841`, `:839-840`, `:852-853`, `:989`, `:1008`, `:1031-1041`
- `…\ChaosClothAsset\Private\ChaosClothAsset\CollectionClothFacade.cpp:28-35`, `:211-213`, `:1027-1031`
- `…\ChaosClothAsset\Public\ChaosClothAsset\CollectionClothFacade.h:58`, `:61`, `:112-124`, `:117`, `:118`, `:335-336`
- `…\ChaosClothAsset\Public\ChaosClothAsset\ClothCollectionAttribute.h:15`, `:16`, `:17`, `:75`
- `…\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothSimulationModel.cpp:205-217`, `:216`, `:287-320`, `:305-306`, `:310`

**Engine — `Engine\Plugins\ChaosClothAssetDataflowNodes\`**
- `…\Private\ChaosClothAsset\TransferSkinWeightsNode.cpp:60`, `:150-166`, `:169-188`, `:190-230`, `:722-768`, `:736-741`, `:749`, `:760-767`, `:762-765`, `:790-808`, `:801-806`
- `…\Public\ChaosClothAsset\TransferSkinWeightsNode.h:172`

**Project**
- `Source\GrandpaNight\GNClothCollectionAuthor.cpp:276`, `:295`, `:330`, `:340`, `:344`, `:347`, `:390-393`, `:479-490`, `:481-483`, `:514-520`, `:549-560`, `:614-632`, `:628`, `:630`, `:631`, `:632`
- `Source\GrandpaNight\GNClothCollectionAuthor.h:220`, `:221`, `:203-221`
- `Source\GrandpaNight\Tests\GNClothAssetTests.cpp:1-12`, `:74`, `:165`, `:233`, `:257`, `:342`, `:371`, `:556-726`, `:564-566`, `:582-584`, `:702`, `:707`, `:711`, `:720`
- `Content\GN_Character\GN_Grandpa.uasset` — 77,400,936 B, 18-bone name table
- `Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` — 5,248 B, magic `0x9E2A83C1`, 2 bodies
- `_staging\blender\out\GN_Hood_Rigid.obj` — 25,679 lines, 6,372 v / 12,744 f
- `_staging\geo\GN_CloakCloth_sim.pin.json` — 50,519 lines; `:3-7`, `:16-17`, `:30-32`, `:35`, `:36`, `:37-50`, `:51-64`, `:70`
- `_staging\build\CLOTH_SETUP.md` — 802 lines; **`:651`** (not `:4.14` — see §9.1)
- `Research\CAP_HOOD_RULING.md:5`, `:7`
- `AGENTS.md` §2.2, §2.6, §3 traps 6 & 8, §4.1