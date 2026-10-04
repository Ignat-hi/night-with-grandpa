# Cloth render-mesh spec — `CA_GN_Cloak`, and why `AssetHasSimulationData` is right to be red

**Read-only lane, 2026-10-04.** No build, no test run, no editor, no existing file modified, no
commit. One file written: this one.

**Engine tree:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine` (UE 5.8.3, CL 58210709). Every `file:LINE`
below was re-derived in this session by a command in this session. `rg` was not used;
`Measure-Object -Line` was not used anywhere (it skips blank lines and under-counts); every line
count is `[System.IO.File]::ReadAllLines(...).Count`.

---

## 0. Instrument proof — every zero in this document, paired with a known-positive control

⛔ `AGENTS.md` §2.4: *"Never report a zero without proving the instrument."* Six instruments, six
controls, all same-pass.

| # | Instrument | Known-positive control, same pass | Zero being licensed |
|---|---|---|---|
| 1 | `Select-String -SimpleMatch` over `*.h`/`*.cpp` under `Engine\Source` + `Engine\Plugins` — **117,367 files** | `CopySimMeshToRenderMesh` → **10 hits** | `FChaosClothAssetImporter` **0**, `ChaosClothAssetScene` **0**, `ComputeMaterialMask` **0** (§2) |
| 2 | Same sweep, over `GNClothCollectionAuthor.cpp` (**2,900 lines**) | `TransferBodySkinWeights` → **4 hits**; `SimVertex3DLookup` → **1 hit** (a comment at `:684`) | `SetNumSeams` / `AddSeam` / `GetNumSeams` → **0** ⇒ **0 seams** ⇒ `SimVertex3DLookup` identity |
| 3 | Same sweep, over `GNClothCollectionAuthor.cpp` | `TransferBodySkinWeights` → **4 hits** | `Materials` / `GetMaterials` / `SetMaterials` → **0** ⇒ the author never sets materials (which is *why* `Build` must) |
| 4 | `[System.IO.File]::ReadAllLines` + `InvariantCulture` float parse on `GN_CloakCloth_sim.fbx` | `Vertices` → **13,758** floats; `UVIndex` → 4,586; `Colors` → 18,344; `UV` → 9,172; line 1 = `; FBX 7.4.0 project file` | out-of-range triangle corners after the `−k−1` rule → **0**; `UVIndex` entries ≠ own index → **0** |
| 5 | `[System.IO.File]::ReadAllLines` + float parse on `GN_Hood_Rigid.obj` (**25,679 lines**) | line 1 = `# Blender 5.2.1 LTS`; `o GN_Hood_Rigid` at `:3`; `usemtl GN_Cloth` at `:4`; first vertex `:5` = `v 0.172916 0.024003 1.474098` | hood verts 6,372 / faces 12,744 (both non-zero) — establishes the file is in **metres** |
| 6 | `Get-ChildItem -Filter` under `Content\` and `Engine\Content\EditorMaterials` | `*Cloth*` under `Content\` → **5** files (4 of them `T_GNCloth_*` textures) | `M_GNCloth*` material → **0**; 167 files under `Engine\Content\EditorMaterials` |
| 7 | `Get-Item` on `CA_GN_Cloak.uasset` | file **exists**, **691,408 B**, mtime 2026-10-04 15:43:01 — matches the brief's figure | — (a positive, so it licenses nothing) |
| 8 | `Get-ChildItem -Filter "GN_Endo*"` | → **57** files | (search instrument proven; no zero claimed from it in this document) |

**Two independent derivations that must agree, and do:**

| Quantity | Path A | Path B | Δ |
|---|---|---|---|
| sim sheet z-max | FBX `Vertices` parsed ×100 → **144.0151 cm** | `GN_CloakCloth_sim.pin.json:60-63` `bounds_cm_predicted.z` → **144.0151** | **0** |
| boundary edges | 13,586 distinct edges, 172 with one incident triangle | `pin.json:34` `"boundary_edges": 172` | **0** |
| sim verts | FBX `Vertices: *13758` ÷ 3 → **4,586** | `pin.json:31` `"verts_used": 4586` | **0** |
| triangles | FBX `PolygonVertexIndex: *27000` ÷ 3 → **9,000** | `pin.json:32` `"tris": 9000` | **0** |
| fully pinned | (not re-parsed) | `pin.json:36` `"fully_pinned": 128` | carried |

**Engine pointers re-derived, not inherited.** `ClothAsset.cpp:422` `ClothCollections = MoveTemp(InClothCollections);` — **confirmed this session** (it is inside `SetClothCollections`, whose body starts at `:417`). `ReferenceSkeleton.h:361-364`:

```cpp
	bool IsValidIndex(int32 Index) const
	{
		return (FinalRefBoneInfo.IsValidIndex(Index));
	}
```

— **confirmed this session**, so the author's citation of `:361` at `.cpp:382` is **correct**, and so is
`ClothAsset.cpp:59`'s use of it. Worth recording: the author file's *line numbers* were all stale
(§Lead, Correction 1) while its *engine* citations checked out. Those are different kinds of claim.

---


### What `HasValidRenderData()` requires

*(§0 is the instrument proof. §1 is the predicate. §2 is the engine's writer. §3 is the count. §4 is
where to put it. §5 is the test. §6 is the hood — and it is a different problem.)*

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Private\ChaosClothAsset\CollectionClothFacade.cpp:37-43`

```cpp
	bool FCollectionClothConstFacade::HasValidRenderData() const
	{
		return IsValid() &&
			GetNumRenderPatterns() &&
			GetNumRenderVertices() &&
			GetNumRenderFaces();
	}
```

**Four conditions, all mandatory, all conjunctive.** Enumerated, with the reader for each:

| # | Condition | Reader | Evaluates to today |
|---|---|---|---|
| 1 | `IsValid()` | `CollectionClothFacade.cpp:23-26` — `ClothCollection->IsValid(OptionalSchemas) && GetNumElements(ClothCollectionGroup::Lods) == 1` | **true** (stage `[7.6]` reads the same collection back off the asset and reports 4,586 sim verts, so `IsValid()` is already true) |
| 2 | `GetNumRenderPatterns()` | `CollectionClothFacade.cpp:452-455` → `GetNumElements(ClothCollectionGroup::RenderPatterns)` | **0** ❌ |
| 3 | `GetNumRenderVertices()` | `CollectionClothFacade.cpp:502-505` → `GetNumElements(ClothCollectionGroup::RenderVertices)` | **0** ❌ |
| 4 | `GetNumRenderFaces()` | `CollectionClothFacade.cpp:582-585` → `GetNumElements(ClothCollectionGroup::RenderFaces)` | **0** ❌ |

⛔ **Conditions 2, 3 and 4 are one fact, not three.** `SetNumRenderPatterns`
(`CollectionClothFacade.cpp:1391-1406`) is the only writer of `RenderPatterns`, and each render
pattern's vertex/face extent is a per-element pair of `int32` attributes
(`RenderVerticesStart/End`, `RenderFacesStart/End`, `ClothCollection.cpp:679-682`) read back by
`GetNumRenderVertices()` / `GetNumRenderFaces()` via
`GetArrayIndexForContainedElement(GetRenderVerticesStart(), GetRenderVerticesEnd(), …)`
(`CollectionClothFacade.cpp:472-480`). **A collection with zero render patterns has no pattern to
contain a vertex, so all three are zero simultaneously.** Saying "3 conditions fail" overstates
the work; there is one absence with three readers.

⛔ **`IsValid()` is NOT what fails, and that matters.** `ClothCollection.cpp:508-513` and
`:564-582` list `RenderVerticesStart/End`, `RenderFacesStart/End`, `RenderMaterialSoftObjectPathName`,
`RenderIndices`, `RenderPosition`, `RenderNormal`, `RenderTangentU/V`, `RenderUVs`, `RenderColor`,
`RenderBoneIndices`, `RenderBoneWeights` as part of `IsValid()` — but those are checks that the
**pointers are non-null**, i.e. that the schema was *defined*, not that the arrays are non-empty.
`ClothCollection.cpp:679-683` shows `DefineSchema` creates them unconditionally in the **default**
schema, with no `OptionalSchemas` guard. So the schema is present and correct, the arrays are simply
**zero-length**. `GetNumRenderVertices()` is a `Num()`; zero elements means false.

**Precisely what is missing: the render group was never written.** Not wrong, not malformed, not
partially skinned — absent. One array family (`RenderVertices` group: position, normal, tangentU,
tangentV, UVs, colour, bone indices, bone weights) and one array family (`RenderFaces` group:
`RenderIndices`), plus the `RenderPatterns` group entry that owns their extents.

### The expected render-vertex count

> **4,586 render vertices, 9,000 render faces, 1 render pattern.**
> **Render vertex `i` ↔ sim 2D vertex `i` (identity). No seam, so sim 2D == sim 3D == render.**

Arithmetic, from the engine's own writer and this sheet's own numbers:

```
ClothGeometryTools.cpp:539   const int32 TotalNumVertices = ClothFacade.GetNumSimVertices2D();
ClothGeometryTools.cpp:538   const int32 TotalNumFaces    = ClothFacade.GetNumSimFaces();
ClothGeometryTools.cpp:544   RenderPattern.SetNumRenderVertices(bSingleRenderPattern ? TotalNumVertices : ...)
ClothGeometryTools.cpp:545   RenderPattern.SetNumRenderFaces   (bSingleRenderPattern ? TotalNumFaces    : ...)
```

| Quantity | Value | Where measured (this session) |
|---|---|---|
| `Vertices: *13758` | 13,758 floats = **4,586** verts | `GN_CloakCloth_sim.fbx:33`, parsed |
| `PolygonVertexIndex: *27000` | 27,000 = **9,000** tris | `:36`, parsed, all 9,000 resolve in range, max index **4,585** |
| `GetNumSimVertices2D()` | **4,586** | forced by the author's own gate, `.cpp:1068` `Positions2D.Num() == Vertices.Num()`, and `Positions2D` is 4,586 (`UV: *9172` = 4,586×2, `:63`) |
| `GetNumSimFaces()` | **9,000** | `.cpp:1097-1099` `Pat.Initialize(…, GClothSimSheetCache.Triangles, …)` |
| ⇒ **`GetNumRenderVertices()`** | **4,586** | `ClothGeometryTools.cpp:539` + `:544` |
| ⇒ **`GetNumRenderFaces()`** | **9,000** | `ClothGeometryTools.cpp:538` + `:545` |
| ⇒ **`GetNumRenderPatterns()`** | **1** | `ClothGeometryTools.cpp:536` with `bSingleRenderPattern = true`, which is what `UChaosClothAsset::CopySimMeshToRenderMesh` passes (`ClothAsset.cpp:794`) |

⛔ **The 172 boundary edges do not enter this arithmetic, and any spec that multiplies by them is
wrong.** Measured on this sheet: `boundary_edges = 172` (`GN_CloakCloth_sim.pin.json:34`),
re-derived independently here as **172** undirected edges with exactly one incident triangle, out of
13,586 distinct edges, non-manifold = **0**. Those 172 edges are a **topological property of the
cylinder's two open rims** (χ = V − E + F = 4,586 − 13,586 + 9,000 = **0**, i.e. a cylinder — the
brief's Euler claim is correct and I reproduced it). The render mesh is the **2D pattern mesh**,
copied verbatim at `ClothGeometryTools.cpp:578` `RenderIndices[FaceIndex] = Face;` — same 9,000
triangles, same 4,586 corner-referenced vertices. The engine adds **no** seam-splitting vertices,
because there is nothing to split: see the next section.

### Two corrections to the brief, both load-bearing

**⛔ CORRECTION 1 — the brief's author line numbers are ALL STALE.** `GNClothCollectionAuthor.cpp` is
**2,900 lines** (`[System.IO.File]::ReadAllLines(...).Count`), not the ~2,400 the brief assumes.
Re-derived:

| Anchor | Brief said | **Measured today** |
|---|---|---|
| stage `[7.5]` skinning block | `:1048` | **`:1246`** (comment) / **`:1273`** (the `TransferBodySkinWeightsToCloth` call) |
| stage `[7.6]` readback block | `:1101` | **`:1362`** (comment) / **`:1415`** (`Pass(R, TEXT("skinning_readback"), …)`) |
| stage `[7.7]` version block | `:1194` | **`:1505`** (comment) / **`:1538-1546`** (the reload loop) |
| `Asset->Build(...)` | `:1383` | **`:1433`** |
| `Asset->SetClothCollections(...)` | — | **`:1359`** |
| "the render group is `vacuously valid`" | `:377-379` | **`:403-408`** |

The brief's own warning ("several have proven stale; re-derive every one you quote") was correct and
all five of its pointers were wrong. The *content* it describes is all still there.

**⛔ CORRECTION 2 — the render mesh is not merely "unwelded"; it is the 2D mesh, and on this asset
the two are the same size.** `ClothGeometryTools.cpp:533` says so in a comment:
`// Use 2D topology (unwelded mesh)`. But unwelded-relative-to-3D only bites when seams exist.
`CollectionClothSimPatternFacade::Initialize` (`:125-200`) calls `AppendSimVertices(Positions2D.Num())`
(`:135`), and `AppendSimVertices` writes the lookup as a straight identity at `:280`
`SimVertex3DLookup[LocalVertex2D] = Vertex3D;` with `check(StartVertexIndex[0] == 0)` at `:136`.
Welding only happens via `FCollectionClothSeamFacade` (`CollectionClothSeamFacade.cpp:120`
`SimVertex3DLookup[ReverseIndex] = PrimaryIndex3D;`) — and **`SetNumSeams` / `AddSeam` occur 0 times
in the author's 2,900 lines** (same-pass control: the literal `SimVertex3DLookup` in a comment at
`:684` returns 1 hit, so the sweep works). **Zero seams ⇒ the lookup is identity ⇒ sim 2D count ==
sim 3D count == render count == 4,586.** So the render mesh is "unwelded" in the *code path* and
welded in *fact*, and the two statements are not in conflict.

---

## 1. `HasValidRenderData()` — every condition, quoted

Already established above. Three supporting details worth keeping:

**The declaration and its doc-comment are at `CollectionClothFacade.h:60-61`:**

```cpp
		/** Return whether the facade has a non-empty sim mesh data. */
		UE_API bool HasValidRenderData() const;
```

⛔ **The doc-comment is wrong** — it says "sim mesh data" for the *render* predicate, one line after
`:57-58`'s `/** Return whether the facade has a non-empty simulation mesh data. */`. A copy-paste
slip in the engine. It does not affect behaviour, but it is exactly the kind of sentence that makes
a reader believe `HasValidRenderData` is about the sim mesh — which is plausibly how the author's
audit came to treat an absent render group as a non-defect.

**`HasValidData()` is the conjunction of both, and is the predicate that actually describes this
asset.** `CollectionClothFacade.cpp:45-55`:

```cpp
	bool FCollectionClothConstFacade::HasValidData() const
	{
		return IsValid() &&
			GetNumSimPatterns() &&
			GetNumRenderPatterns() &&
			GetNumSimVertices2D() &&
			GetNumSimVertices3D() &&
			GetNumSimFaces() &&
			GetNumRenderVertices() &&
			GetNumRenderFaces();
	}
```

**Where the renderer consumes the group** — this is why "0 render vertices" is a rendering defect and
not a cosmetic one. `ClothAssetBuilder.cpp:161-162`:

```cpp
	const int32 NumSections = ClothFacade.GetNumRenderPatterns();  // Cloth Render Patterns == Skeletal Mesh Sections
	LODModel.Sections.SetNum(NumSections);
```

and `ClothAssetBuilder.cpp:200-207`:

```cpp
		const int32 NumVertices = RenderPatternFacade.GetNumRenderVertices();
		const int32 NumFaces = RenderPatternFacade.GetNumRenderFaces();
		const int32 NumIndices = NumFaces * 3;
		…
		Section.SoftVertices.SetNumUninitialized(NumVertices);
```

With `NumSections == 0` the LOD gets **zero `FSkelMeshSection`s**, so `FSkeletalMeshRenderData`
exists and is valid — it is simply empty. The asset's sim model runs, the cloak simulates, and
`UChaosClothAsset::CreatePreviewAssetCopy` (`ClothAsset.cpp:816-823`) even has a fallback for exactly
that state:

```cpp
	const bool bHasRenderData = RenderData &&
		RenderData->LODRenderData.Num() &&
		RenderData->LODRenderData[0].GetTotalFaces();

	return !bHasRenderData && HasValidClothSimulationModels() ?
		CreateSimModelPreviewAsset(*this, Outer, Flags, FClothEngineTools::GetSimPreviewMaterial()) :
		nullptr;  // The asset already has render data; the thumbnail renderer will use the asset itself.
```

⛔ **So the engine has a *named state* for "simulates but does not render": it falls back to a sim-model
preview asset.** `CA_GN_Cloak` today is permanently in that state. It will never draw the cloak.

**The engine's own boolean for the same fact**, `ClothGeometryTools.cpp:479-483` — note it asks for
vertices *and* faces but **not** for patterns:

```cpp
	bool FClothGeometryTools::HasRenderMesh(const TSharedRef<const FManagedArrayCollection>& ClothCollection)
	{
		FCollectionClothConstFacade ClothFacade(ClothCollection);
		return ClothFacade.GetNumRenderVertices() > 0 && ClothFacade.GetNumRenderFaces() > 0;
	}
```

---

## 2. How the render group is legitimately built — the engine's own function

⛔ **The prior lane's names are confirmed absent, and the zero is proven with a same-pass control.**
Sweep of **117,367** `.h`/`.cpp` files under `Engine\Source` **and** `Engine\Plugins`:

| Symbol | Hits | |
|---|---|---|
| `FChaosClothAssetImporter` | **0** | ❌ pre-5.x name, do not cite |
| `ChaosClothAssetScene` | **0** | ❌ pre-5.x name, do not cite |
| `ComputeMaterialMask` | **0** | ❌ does not exist in 5.8 |
| `CopySimMeshToRenderMesh` | **10** | ✅ **control — the sweep works** |

### The real 5.8 function

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAsset\Source\ChaosClothAsset\Public\ChaosClothAsset\ClothGeometryTools.h:42-43`

```cpp
		/** Turn the sim mesh portion of this ClothCollection into a render mesh. */
		static UE_API void CopySimMeshToRenderMesh(const TSharedRef<FManagedArrayCollection>& ClothCollection, const FSoftObjectPath& RenderMaterialPathName, bool bSingleRenderPattern);
```

`UE_API` — **public, exported, and callable from a game module.** It takes a **non-const**
`TSharedRef`, so it mutates the collection in place. `ChaosClothAsset` is already a dependency of
`GrandpaNight` (`GrandpaNight.Build.cs:107-110`, cited by the plan at `§1.3`).

**The body, `ClothGeometryTools.cpp:529-628`, quoted in the four parts that matter.**

**(a) The extent, `:531-546`** — note `:533`, the comment that names the topology:

```cpp
		FCollectionClothFacade ClothFacade(ClothCollection);

		// Use 2D topology (unwelded mesh)

		// Render pattern data
		const int32 NumRenderPatterns = bSingleRenderPattern ? 1 : ClothFacade.GetNumSimPatterns();
		ClothFacade.SetNumRenderPatterns(NumRenderPatterns);
		const int32 TotalNumFaces = ClothFacade.GetNumSimFaces();
		const int32 TotalNumVertices = ClothFacade.GetNumSimVertices2D();
		for (int32 RenderPatternIndex = 0; RenderPatternIndex < NumRenderPatterns; ++RenderPatternIndex)
		{
			FCollectionClothRenderPatternFacade RenderPattern = ClothFacade.GetRenderPattern(RenderPatternIndex);
			RenderPattern.SetRenderMaterialSoftObjectPathName(RenderMaterialPathName);
			RenderPattern.SetNumRenderVertices(bSingleRenderPattern ? TotalNumVertices : ClothFacade.GetSimPattern(RenderPatternIndex).GetNumSimVertices2D());
			RenderPattern.SetNumRenderFaces(bSingleRenderPattern ? TotalNumFaces : ClothFacade.GetSimPattern(RenderPatternIndex).GetNumSimFaces());
		}
```

**(b) UV normalisation and tangent accumulation, `:548-595`** — `:562-563` zeroes both tangent
arrays first, `:578` copies the sim face verbatim, `:580-588` derives per-triangle tangents from the
3D positions over the 2D UVs:

```cpp
			RenderTangentU[VertexIndex] = FVector3f::ZeroVector;
			RenderTangentV[VertexIndex] = FVector3f::ZeroVector;
		}
		const FVector2f UVScale = MaxPosition - MinPosition;
		const FVector2f UVInvScale(
			UVScale.X < SMALL_NUMBER ? 0.f : 1.f / UVScale.X,
			UVScale.Y < SMALL_NUMBER ? 0.f : 1.f / UVScale.Y);
```

```cpp
			const FIntVector3& Face = SimIndices[FaceIndex];
			RenderIndices[FaceIndex] = Face;

			const FVector3f Pos01 = SimPosition3D[SimVertex3DLookup[Face[1]]] - SimPosition3D[SimVertex3DLookup[Face[0]]];
			const FVector3f Pos02 = SimPosition3D[SimVertex3DLookup[Face[2]]] - SimPosition3D[SimVertex3DLookup[Face[0]]];
			const FVector2f UV01 = SimPosition2D[Face[1]] - SimPosition2D[Face[0]];
			const FVector2f UV02 = SimPosition2D[Face[2]] - SimPosition2D[Face[0]];

			const float Denom = UV01.X * UV02.Y - UV01.Y * UV02.X;
			const float InvDenom = (FMath::Abs(Denom) < SMALL_NUMBER) ? 0.f : 1.f / Denom;
			const FVector3f TangentU = (Pos01 * UV02.Y - Pos02 * UV01.Y) * InvDenom;
			const FVector3f TangentV = (Pos02 * UV01.X - Pos01 * UV02.X) * InvDenom;
```

**(c) The vertex loop, `:597-622`** — and this is where the brief's `SimVertex3DLookup` citation
lands, precisely:

```cpp
		// NOTE: This sim data is stored on welded vertices.
		const TArrayView<TArray<int32>> SimBoneIndices = ClothFacade.GetSimBoneIndices();
		const TArrayView<TArray<float>> SimBoneWeights = ClothFacade.GetSimBoneWeights();

		for (int32 VertexIndex = 0; VertexIndex < TotalNumVertices; ++VertexIndex)
		{
			const int32 VertexIndex3D = SimVertex3DLookup[VertexIndex];

			RenderPosition[VertexIndex] = SimPosition3D[VertexIndex3D];
			RenderNormal[VertexIndex] = -SimNormal[VertexIndex3D];  // Simulation normals use reverse normals
			RenderUVs[VertexIndex] = { (SimPosition2D[VertexIndex] - MinPosition) * UVInvScale };
			RenderUVs[VertexIndex][0].Y = 1.f - RenderUVs[VertexIndex][0].Y;  // Reverse Y axis 
			RenderColor[VertexIndex] = FLinearColor::White;
			RenderTangentU[VertexIndex].Normalize();
			RenderTangentV[VertexIndex].Normalize();
			RenderBoneIndices[VertexIndex] = SimBoneIndices[VertexIndex3D];
			RenderBoneWeights[VertexIndex] = SimBoneWeights[VertexIndex3D];
		}
```

The `SimVertex3DLookup` indirection is at **`:611`** (position/normal/bones) and **`:620-621`**
(bone arrays) — the brief said `:620-621`, which is the bone-weight half and is correct as far as it
goes. **What the brief did not say is the half that decides everything: `:614` negates the normal**
(`-SimNormal`, *"Simulation normals use reverse normals"*), and `:615-616` **renormalises the 2D
UV into the unit square and flips V**.

**(d) The tail, `:624-627`** — and this is the single most important line in the whole function for
stage ordering:

```cpp
		// Bind to root bone
		constexpr bool bBindSimMesh = false;
		constexpr bool bBindRenderMesh = true;
		BindMeshToRootBone(ClothCollection, bBindSimMesh, bBindRenderMesh);
```

⛔ **`CopySimMeshToRenderMesh` deliberately welds the render mesh to bone 0 at weight 1.0.** See §4.

### Callers, so the "legitimate path" is demonstrated and not asserted

| Caller | Line | Note |
|---|---|---|
| `UChaosClothAsset::CopySimMeshToRenderMesh` | `ClothAsset.cpp:780-809`, call at **`:795`** | the asset-level path; **`:794`** `constexpr bool bSingleRenderPattern = true;`; **`:786-788`** default material `/Engine/EditorMaterials/Cloth/CameraLitDoubleSided.CameraLitDoubleSided`; **`:800-808`** also sets `Materials` |
| `FChaosClothAssetCopySimulationToRenderMeshNode::Evaluate` | `CopySimulationToRenderMeshNode.cpp:41` | **the Dataflow node an authored `.uasset` uses**; **`:33`** `DeleteRenderMesh` first, **`:36-38`** same default material |
| `FChaosClothAssetThumbnailRenderer` | `ChaosClothAssetThumbnailRenderer.cpp:134` | operates on a **copy** (`CollectionCopy`) |
| `ClothingAssetToClothAssetExporter` | `ClothingAssetToClothAssetExporter.cpp:169` | after **`:164-165`** `constexpr bool bBindRenderMesh = false;  // Will get bound below in CopySimMeshToRenderMesh` — the exporter deliberately opts out first because it knows `:627` will bind |

⛔ **`ClothAsset.h:126-127` marks the `UChaosClothAsset` wrapper `UE_DEPRECATED(5.6, "Use
FClothGeometryTools:CopySimMeshToRenderMesh on the cloth collections instead.")`** — so call the
`FClothGeometryTools` one directly, exactly as `ClothingAssetToClothAssetExporter.cpp:169` does. Do
not call `Asset->CopySimMeshToRenderMesh(Material)`: it is deprecated, it works on a **copy** it then
swaps in (`:793`, `:797`), and it would fight the author's own `OwnedColls` arrangement.

### What it does *not* do, and must be followed by

- **⛔ It does NOT set `Asset->Materials`, and neither should you — `Build` does it, and anything you
  set beforehand is destroyed.** `ClothAsset.cpp:440-442`, inside `Build`:

  ```cpp
  	// Reset the asset's material list
  	TArray<FSkeletalMaterial>& OutMaterials = GetMaterials();
  	OutMaterials.Reset();
  ```

  and then `ClothAsset.cpp:477-495` **repopulates it from the collection's own per-pattern material
  paths** — i.e. from exactly the value `CopySimMeshToRenderMesh` wrote at `:543`:

  ```cpp
  		// Add this LOD's materials to the asset
  		const int32 NumLodMaterials = ClothFacade.GetNumRenderPatterns();

  		OutMaterials.Reserve(OutMaterials.Num() + NumLodMaterials);

  		const TConstArrayView<FSoftObjectPath> LodRenderMaterialPathName = ClothFacade.GetRenderMaterialSoftObjectPathName();
  		for (int32 LodMaterialIndex = 0; LodMaterialIndex < NumLodMaterials; ++LodMaterialIndex)
  		{
  			const FSoftObjectPath& RenderMaterialPathName = LodRenderMaterialPathName[LodMaterialIndex];

  			if (UMaterialInterface* const Material = Cast<UMaterialInterface>(RenderMaterialPathName.TryLoad()))
  			{
  				OutMaterials.Emplace(Material, true, false, Material->GetFName());
  			}
  			else
  			{
  				OutMaterials.Emplace();  // Must keep one material slots per render pattern, do not change this behavior without updating the fix up code in GetOutfitClothCollectionsNode.cpp
  			}
  		}
  ```

  **So the material contract is one value, not two:** pass a **loadable** `RenderMaterialPathName` to
  `CopySimMeshToRenderMesh`, and `Build` derives `Asset->Materials` from it. Note `:493`'s comment —
  a failed `TryLoad()` still gets a slot (empty), which is why `NumMaterials == 1` and the array is
  *not* short; the failure surfaces later as a **null material**, not as a count mismatch.

  ⛔ **Why it matters here:** `ClothAssetBuilder.cpp:220-225` warns per LOD when the pattern's
  material index is out of range:

  ```cpp
  			if (!ClothAsset.GetMaterials().IsValidIndex(MaterialIndex))
  			{
  				const FString MaterialPath = RenderPatternFacade.GetRenderMaterialSoftObjectPathName().ToString();
  				UE_LOGF(LogChaosClothAsset, Warning, "Cloth Asset BuildLod: Pattern %d in LOD %d has invalid material index. Material index is %d, asset has %d materials. Expected material path for this pattern: %ls",
  					SectionIndex, LodIndex, MaterialIndex, ClothAsset.GetMaterials().Num(), *MaterialPath);
  			}
  ```

  With `NumSections == 1` and `Build` reserving one slot per render pattern, `IsValidIndex(0)` is true
  and **this warning does not fire** — *provided* the render pattern exists when `Build` runs, which is
  the whole point of `[7.4]`. Today, with zero render patterns, `NumSections == 0` and the loop at
  `ClothAssetBuilder.cpp:191` never runs, so the warning is silent too. ⛔ **The warning is therefore
  not a usable receipt either way** — the real check is `Asset->GetMaterials()[0].Material` being
  non-null after `Build`, which belongs in `[7.4]`'s readback.

  ⛔ **Do NOT port `ClothAsset.cpp:800-808`'s `Materials` assignment.** It is correct in *that*
  function only because `UChaosClothAsset::CopySimMeshToRenderMesh` never calls `Build` afterwards
  (`:780-809` ends at `Materials.Emplace(...)` with no `Build`). In `AuthorClothAsset` the sequence is
  the opposite, so copying those five lines would be silently undone at `ClothAsset.cpp:442`.

- **It does not set `RecomputeTangents`** — that is a *user-defined attribute* on the `RenderPatterns`
  group (`ClothAssetBuilder.cpp:167`). Unset ⇒ `ClothAssetBuilder.cpp:230`
  `Section.bRecomputeTangent = false`, which is **correct here** because `CopySimMeshToRenderMesh`
  already computed tangents at `:587-594`.

- **`RenderTangentU/V` can silently end up zero.** `:618-619` calls `.Normalize()` unguarded. A
  vertex touched only by degenerate-UV triangles accumulates `TangentU = 0`, and `Normalize()` on a
  zero `FVector3f` returns zero — no log, no assert. On this sheet every triangle has
  `UVIndex` = identity (measured: **0** of 4,586 entries differ from their own index) and the UV spans
  `u ∈ [0, 3.092505]`, `v ∈ [0, 1]`, so the interior is well-conditioned; the risk is confined to the
  two rims. **This is a render judgement, not a field assertion** (`AGENTS.md` §4.1) — but the *count*
  of zero-length tangents is a field assertion and is worth taking.

---

## 3. How many render vertices, and what topology

Answered in the lead. The mechanism, stated as rules:

| Rule | Engine line | Consequence on this sheet |
|---|---|---|
| **R1 — render vertex count = `GetNumSimVertices2D()`**, not 3D, not corner-unwelded | `:539`, `:544` | **4,586** |
| **R2 — render face count = `GetNumSimFaces()`** | `:538`, `:545` | **9,000** |
| **R3 — render indices are the sim 2D indices, verbatim** | `:578` `RenderIndices[FaceIndex] = Face;` where `Face = SimIndices[FaceIndex]` | render↔sim **identity**; no reindexing, no offset |
| **R4 — position/normal/bones come through `SimVertex3DLookup`** | `:611`, `:613-614`, `:620-621` | the *only* place unwelding could show, and the lookup is identity here (`:280`, zero seams) |
| **R5 — boundary/seam edges create NO extra render vertices** | the seam machinery is `FCollectionClothSeamFacade` (`CollectionClothSeamFacade.cpp:120`, `:360`, `:463-465`), and `CopySimMeshToRenderMesh` never calls it | the 172 boundary edges change **nothing** about the count |
| **R6 — UV is renormalised to the unit square and V-flipped** | `:615-616` | sheet UV `u ∈ [0, 3.0925]` → render UV `u ∈ [0, 1]`, `v ∈ [0,1]` → `v' = 1−v`. **A 3.09× aspect squash in U**, which is correct for a cylinder wrap and is the tiling the material must expect. |
| **R7 — render normals are the NEGATED sim normals** | `:614` | any later "fix the lighting" edit must not also negate |
| **R8 — render colour is forced opaque white** | `:617` `RenderColor[VertexIndex] = FLinearColor::White;` | the FBX's R/G/B pin channels are **not** vertex colours to the renderer; they were consumed at `[5]` into weight maps. `SetHasVertexColors(true)` (`ClothAsset.cpp:572`) stays true and the render buffer carries white. |

`R1`+`R4` together are the whole answer to "unwelded": **the render mesh is unwelded against the 3D
mesh in general, and welded in this asset because it has no seams.** `R5` is the rule that makes the
172 boundary edges a red herring, and it is the one a hand-rolled "unwrap the rim" implementation
would get wrong.

---

## 4. Where to insert it in `AuthorClothAsset`

### Insert as stage `[7.4]`, immediately before the `[7.5]` comment block at `:1246`

Not after it, not near `Build`. **Three independent reasons, each fatal in the other order.**

**ⓘ Reason 1 — `CopySimMeshToRenderMesh` destroys the D4 weights if it runs after `[7.5]`.**
`:624-627` calls `BindMeshToRootBone(ClothCollection, /*bBindSimMesh*/false, /*bBindRenderMesh*/true)`,
and that function's entire render half is `ClothGeometryTools.cpp:844-855`:

```cpp
		if (bBindRenderMesh)
		{
			const int32 NumVertices = ClothFacade.GetNumRenderVertices();
			TArrayView<TArray<int32>> BoneIndices = ClothFacade.GetRenderBoneIndices();
			TArrayView<TArray<float>> BoneWeights = ClothFacade.GetRenderBoneWeights();

			for (int32 VertexIndex = 0; VertexIndex < NumVertices; ++VertexIndex)
			{
				BoneIndices[VertexIndex] = { 0 };
				BoneWeights[VertexIndex] = { 1.0f };
			}
		}
```

⛔ **`{ 0 }` / `{ 1.0f }` on all 4,586 render vertices — byte-for-byte the D4 defect, reintroduced by
the very function that creates the render group.** `ClothingAssetToClothAssetExporter.cpp:164-165`
knows this and passes `bBindRenderMesh = false` *before* calling in. So `[7.4]` must be **before**
`[7.5]`, so that `[7.5]`'s render branch (`.cpp:689-720`) runs afterwards and overwrites `:627`'s
output with the real transfer.

**ⓘ Reason 2 — `[7.5]` only skins the render group if it already exists.** `.cpp:687-691`:

```cpp
		int32 RenderTransferFailures = 0;
		int32 NumRender = 0;
		if (Cloth.GetNumRenderVertices() > 0)
		{
			NumRender = Cloth.GetNumRenderVertices();
```

So an absent render group means `[7.5]` renders **4,586 render vertices born with empty bone arrays**,
and `.cpp:1283` records `render_verts = 0` — which is exactly the number the receipt already shows.

**ⓘ Reason 3 — after `SetClothCollections` (`:1359`), empty render weights become D4 on the render
mesh, silently, inside the engine.** `ClothAsset.cpp:550-555`:

```cpp
		const bool bHasValidSimSkinweights = Private::HasValidSkinweights(InClothFacade.GetSimBoneIndices(), InClothFacade.GetSimBoneWeights(), &GetRefSkeleton());
		const bool bHasValidRenderSkinweights = Private::HasValidSkinweights(InClothFacade.GetRenderBoneIndices(), InClothFacade.GetRenderBoneWeights(), &GetRefSkeleton());
		if (!ensureAlwaysMsgf(bHasValidSimSkinweights && bHasValidRenderSkinweights, TEXT("A Dataflow node, likely an import node, has generated missing or invalid skin weights in this collection LOD. This must be fixed ASAP!")))
		{
			FClothGeometryTools::BindMeshToRootBone(ClothCollection, !bHasValidSimSkinweights, !bHasValidRenderSkinweights);
		}
```

`HasValidSkinweights` (`ClothAsset.cpp:43-67`) returns **false** on `!BoneIndices[Index].Num()`
(`:53`) — so a *populated but unskinned* render group trips `:552` and gets `BindMeshToRootBone`'d.
Whereas an **absent** one returns **true** vacuously (the `:51` loop never runs). So the ordering is
exactly inverted between the two states, and only one of them is safe:

| render group state at `SetClothCollections` | `bHasValidRenderSkinweights` | `:552` | outcome |
|---|---|---|---|
| **absent** (today) | **true** (vacuous) | no fire | 0 render verts — test red, nothing renders |
| **present + skinned by `[7.5]`** | **true** | no fire | ✅ 4,586 verts, real bones |
| **present + NOT skinned** | **false** | **fires** | 💀 render mesh welded to bone 0 |

### So: before `SetClothCollections`, not after. Answered explicitly.

> **The render group must be populated BEFORE `SetClothCollections` at `:1359`.**
> `SetClothCollections` (`ClothAsset.h:103`, body `ClothAsset.cpp:422` `ClothCollections = MoveTemp(...)`)
> hands the asset a *reference* to the same `FManagedArrayCollection` the author is still holding, so
> populating afterwards is not mechanically forbidden. It is forbidden because of the table above.

### And it must exist before `Build()` at `:1433`

`ClothAsset.h:112-116`:

```cpp
	UE_API void Build(
		const TArray<TSharedRef<const FManagedArrayCollection>>& InClothCollections,
		TArray<FChaosClothAssetLodTransitionDataCache>* InOutTransitionCache = nullptr,
		FText* ErrorText = nullptr,
		FText* VerboseText = nullptr);
```

`Build` → `BuildClothSimulationModel` + `ExecuteBuildInternal` (`ClothAsset.cpp:610`, `:614`) →
`BuildLODModel` (`ClothAsset.h:65`) → `ClothAssetBuilder.cpp:161-162` `NumSections =
GetNumRenderPatterns()`. With 0 render patterns the render data is built with 0 sections and there is
no second chance: `Build` is the last writer before `SavePackage`. `ClothAsset.cpp:616-617` even
notes the ordering constraint it is inside: *"Update bounds (must be after render data is built,
since CalculateBounds reads the position buffer)"*.

### No schema change is needed

`ClothCollection.cpp:679-683` adds `RenderVerticesStart/End`, `RenderFacesStart/End` and
`RenderMaterialSoftObjectPathName` **unconditionally** in `DefineSchema`, with no `OptionalSchemas`
guard (contrast `:514-515` and `:576-582`, which *are* guarded). The author's existing
`Cloth.DefineSchema(Solvers | Fabrics)` at **`.cpp:953-956`** is therefore already sufficient. ⛔ Do
not widen the schema — `EClothCollectionExtendedSchemas::RenderDeformer` would additionally require
`RenderDeformerNumInfluences` and six deformer arrays, and `SetRenderDeformerNumInfluences`
(`CollectionClothRenderPatternFacade.cpp:260-272`) would then need a non-zero count.

### The exact signature

Place it in `namespace GNClothAuthorPrivate`, immediately after
`TransferBodySkinWeightsToCloth` (which ends at `.cpp:738`, namespace closes at `:739`), so it is
declared before `AuthorClothAsset`. It follows this module's established convention — `static bool`,
`FString& OutError`, `false` + reason on any failure, never `true` on partial work — which is
`TransferBodySkinWeightsToCloth`'s own contract at `.cpp:446-447`: *"@return false with the reason in
OutError. Never returns true on a partial transfer."*

```cpp
	/**
	 * Populate the render group (RenderPatterns / RenderVertices / RenderFaces) from the
	 * authored sim mesh, via the engine's own writer.
	 *
	 * MUST run BEFORE stage [7.5] and before SetClothCollections. Two engine facts force it:
	 *   ClothGeometryTools.cpp:624-627  CopySimMeshToRenderMesh ends by calling
	 *       BindMeshToRootBone(Coll, /*bBindSimMesh*/false, /*bBindRenderMesh*/true), whose body
	 *       at :844-855 writes BoneIndices[i]={0}; BoneWeights[i]={1.0f} on EVERY render vertex.
	 *       So running this AFTER [7.5] re-introduces D4 on the render mesh.
	 *   ClothAsset.cpp:551-554          HasValidSkinweights on a POPULATED-but-unskinned render
	 *       group returns false (:53), fires ensureAlwaysMsgf (:552) and calls BindMeshToRootBone.
	 *       Running this after SetClothCollections therefore also re-introduces D4.
	 *
	 * @param RenderMaterialPathName  soft path stored on the render pattern
	 *        (CollectionClothRenderPatternFacade.cpp:274-277). MUST be LOADABLE: Build reads it
	 *        back at ClothAsset.cpp:482-489 and TryLoad()s it into Asset->GetMaterials(). A path
	 *        that fails to load still gets a slot (:493) but it is a NULL material. Do NOT set
	 *        Asset->GetMaterials() here -- Build resets it at ClothAsset.cpp:442.
	 * @return false with the reason in OutError. Never true on a partial render group.
	 */
	static bool BuildRenderGroupFromSimMesh(
		FCollectionClothFacade& Cloth,
		UChaosClothAsset& Asset,
		const FSoftObjectPath& RenderMaterialPathName,
		FString& OutError);
```

**It must return `bool` (false + `OutError`), never void.** The engine function it wraps
(`ClothGeometryTools.h:43`) is `void` and reports nothing — so *every* acceptance check has to be
written by hand on the far side. Concretely, the body must:

1. ⛔ **Do NOT call `DeleteRenderMesh` first, and know why.** `ClothGeometryTools.cpp:485-489`:

   ```cpp
   	void FClothGeometryTools::DeleteRenderMesh(const TSharedRef<FManagedArrayCollection>& ClothCollection)
   	{
   		FCollectionClothFacade ClothFacade(ClothCollection);
   		ClothFacade.SetNumRenderPatterns(0);
   	}
   ```

   `CopySimulationToRenderMeshNode.cpp:33` calls it first because a Dataflow graph may re-evaluate over
   a collection that already has one. Here the group is known-empty and `SetNumRenderPatterns(1)` at
   `:537` overwrites the count anyway. It is **idempotent and harmless**, not required — but if you do
   call it, do it *before* `CopySimMeshToRenderMesh`, never between the two.

2. `FClothGeometryTools::CopySimMeshToRenderMesh(Cloth.GetClothCollection() /* or the TSharedRef */,
   RenderMaterialPathName, /*bSingleRenderPattern*/ true);`
   ⛔ **`Cloth` is a `FCollectionClothFacade`, and `CopySimMeshToRenderMesh` wants the raw
   `TSharedRef<FManagedArrayCollection>`.** Either pass the `TSharedRef` directly (cleanest — the
   author already holds it as `Collection` at `.cpp:945`), or add a small accessor. Do **not** try to
   reach it through the facade: `FCollectionClothFacade::GetClothCollection()` is **private**
   (`CollectionClothFacade.h:499`, `private:` at `:495`), accessible only to its five `friend`
   declarations at `:501-503`. This is a real compile error waiting to happen, not a style note.

3. **Verify, do not hope** — the whole point is that the engine returns `void`:

   ```cpp
   UE::Chaos::ClothAsset::FCollectionClothConstFacade Check(ClothCollection);
   const int32 ExpectVerts = Check.GetNumSimVertices2D();   // 4586
   const int32 ExpectFaces = Check.GetNumSimFaces();        // 9000
   ```

   | Assertion | Expected | Engine predicate that turns |
   |---|---|---|
   | `Check.HasValidRenderData()` | **true** | `CollectionClothFacade.cpp:37-43` |
   | `Check.GetNumRenderPatterns()` | 1 | `:452-455` |
   | `Check.GetNumRenderVertices()` | **4,586** | `:502-505` |
   | `Check.GetNumRenderFaces()` | **9,000** | `:582-585` |
   | `FClothGeometryTools::HasRenderMesh(Coll)` | **true** | `ClothGeometryTools.cpp:479-483` |
   | every `RenderBoneIndices[i].Num() == RenderBoneWeights[i].Num() != 0` | 4,586/4,586 | feeds `ClothAsset.cpp:551` |
   | every `RenderBoneIndices[i]` passes `RefSkeleton.IsValidIndex` | 4,586 | `ReferenceSkeleton.h:361` per `.cpp:382` |
   | `RenderColor` all `FLinearColor::White` | 4,586 | `ClothGeometryTools.cpp:617` |
   | count of zero-length `RenderTangentU`/`V` after `:618-619` | **report, do not gate** | `:618-619` `Normalize()` on zero returns zero, silently |
   | min/max of every `RenderUVs[i][0]` | `u ∈ [0,1]`, `v ∈ [0,1]` | `:565-568`, `:615-616` — proves the renormalisation ran and the V flip is real |

   ⛔ **One assertion cannot be made from inside this function** and belongs in the `[7.4]` readback
   *after* `Asset->Build(...)` at `:1433`, because `Build` is what populates `Materials` from the
   collection (`ClothAsset.cpp:477-495`):

   | Assertion (post-`Build`) | Expected | Engine site |
   |---|---|---|
   | `Asset.GetMaterials().Num()` | **1** | `ClothAssetBuilder.cpp:161` — `NumSections == GetNumRenderPatterns()` |
   | `Asset.GetMaterials()[0].Material` non-null | true | `ClothAsset.cpp:487-489` `TryLoad()` succeeded; `:493` is the empty-slot fallback |
   | `Asset->GetResourceForRendering()->LODRenderData[0].GetTotalFaces()` | **9,000** | `ClothAsset.cpp:816-819` uses exactly this to detect "no render data" |

4. **Pass a LOADABLE material soft path** — and nothing else. `Build` derives `Asset->Materials` from
   it (`ClothAsset.cpp:477-495`); setting `Materials` by hand is destroyed at `ClothAsset.cpp:442`.
   ⛔ **There is no `M_GNCloth` material in this project.** Measured: under `Content\` the only cloth
   assets are **4 textures** — `T_GNCloth_BaseColor.uasset` (1,576,057 B),
   `T_GNCloth_BaseColor_Dark.uasset` (1,066,182 B), `T_GNCloth_Normal.uasset` (3,240,473 B),
   `T_GNCloth_ORM.uasset` (3,410,114 B) — and **no** material asset (same-pass control: 5 files match
   `*Cloth*` under `Content\`, 4 of them textures). So the honest choice today is the engine's default,
   which is what `ClothAsset.cpp:788` and `CopySimulationToRenderMeshNode.cpp:38` both use, and which
   **exists on disk** (measured: `Engine\Content\EditorMaterials\Cloth\CameraLitDoubleSided.uasset`,
   16,625 B; control: 167 files under `Engine\Content\EditorMaterials`):
   `/Engine/EditorMaterials/Cloth/CameraLitDoubleSided.CameraLitDoubleSided`.
   ⚠ **That is an editor material.** It is what the engine itself falls back to, so it is the correct
   *first* choice, but it must not be mistaken for a shipped material. Authoring `M_GNCloth` and
   binding the four textures is separate work and is **not** a prerequisite for turning this test
   green.

5. Record the stage with this module's own helpers — `Pass(R, TEXT("rendermesh"), N, Notes)` — and
   `N` must include `render_verts`, `render_faces`, `render_patterns`, and `zero_tangents`.

### The placement, as a diff-shaped sketch

```
  .cpp:1244   // (end of stage [7] / SetSkeleton / SetPhysicsAsset)
              //
+ .cpp:NEW    // ---- [7.4] RENDER GROUP: turn the sim mesh into a render mesh -------------
+             // MUST be before [7.5] and before SetClothCollections. See the comment block on
+             // BuildRenderGroupFromSimMesh for the two engine lines that make the other two
+             // orders fatal. ClothGeometryTools.cpp:624-627 re-binds the render mesh to bone 0.
+             {
+                 FString RenderError;
+                 if (!BuildRenderGroupFromSimMesh(Cloth, *Asset, RenderMaterialPathName, RenderError))
+                 {
+                     Empty(R, TEXT("rendermesh"), RenderError);
+                     Failures = R.Failures;
+                     return R;          // hard stop: see the table in section 4
+                 }
+                 TMap<FString, float> RN;
+                 RN.Add(TEXT("render_verts"),  float(Cloth.GetNumRenderVertices()));
+                 RN.Add(TEXT("render_faces"),  float(Cloth.GetNumRenderFaces()));
+                 RN.Add(TEXT("render_patterns"), float(Cloth.GetNumRenderPatterns()));
+                 Pass(R, TEXT("rendermesh"), RN, TEXT("FClothGeometryTools::CopySimMeshToRenderMesh, bSingleRenderPattern=true"));
+             }
              //
  .cpp:1246   // ---- [7.5] D4: skin the sim + render vertices to the body, BY POSITION ---
```

⛔ **`Empty(...)` + `return R` (hard stop), not `Fail(...)`.** `Fail` records and continues; `Empty`
aborts the stage list. A stop is correct because of the table in §4: if `[7.4]` half-succeeded and the
run continued, `SetClothCollections` at `:1359` would hit `ClothAsset.cpp:552` and silently
`BindMeshToRootBone` the render mesh — i.e. **continuing past a failed `[7.4]` produces D4 on the
render mesh instead of an honest failure.** That is the same class of error as the one this file
exists to prevent.

### Two follow-on edits the new stage makes load-bearing

- **`.cpp:403-408`** — the "an ABSENT render group is vacuously valid and must not be reported as a
  defect" comment. After `[7.4]` it is no longer describing a reachable state. It must be rewritten to
  say: *`HasValidSkinweights` is vacuously true for an absent render group, which is why the ABSENCE
  needed a separate predicate — `HasValidRenderData()` — and why stage `[7.4]` now exists.* Keep the
  observation; delete the conclusion. §5.
- **`.cpp:682-686`** — the comment *"The render mesh is UNWELDED — ClothGeometryTools.cpp:620-621
  indexes it through SimVertex3DLookup, so render vertex i is NOT sim vertex i."* The first half is
  right (`:611`, `:620-621`). ⛔ **The second half becomes false for this asset**: with 0 seams the
  lookup is identity (`CollectionClothSimPatternFacade.cpp:280`), so render vertex `i` **is** sim
  vertex `i`. The transfer is by position anyway (`:702-704`), so the code stays correct — but the
  comment now teaches the next reader a falsehood, and `AGENTS.md` §2.4 is explicit that an inherited
  claim re-read against the source is worth more than the code it annotates.
- **`.cpp:1283`** — `N.Add(TEXT("render_verts"), float(Cloth.GetNumRenderVertices()));` inside `[7.5]`
  will start reporting **4,586** instead of 0. That is the cheapest possible confirmation the stage
  landed, and it is already in the receipt.

---

## 5. The test, and why it is right to be red

### The test

`E:\GNight\Source\GrandpaNight\Tests\GNClothAssetTests.cpp:200-202`, `:246-249`, `:267-271`

```cpp
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothAssetHasSimulationDataTest,
	"GrandpaNight.Cloth.AssetHasSimulationData",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
```

```cpp
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		// CollectionClothFacade.h:58 / :61
		bSimValid &= F.HasValidSimulationData();
		bRenderValid &= F.HasValidRenderData();
```

```cpp
	if (!bRenderValid)
	{
		AddError(TEXT("HasValidRenderData() is false (CollectionClothFacade.h:61). The cloak "
		              "simulates and then renders nothing."));
	}
```

**The test's citations are CORRECT.** Verified against the header this session:
`CollectionClothFacade.h:58` is `HasValidSimulationData`, `:61` is `HasValidRenderData`, `:64` is
`HasValidData`. Three for three. (Recorded because §4's corrections show the *author* file's
pointers were stale; the test file's were not, and the difference is worth knowing.)

### The author's counter-claim

`GNClothCollectionAuthor.cpp:403-408`:

```cpp
			// ---- render group -------------------------------------------------------------
			// Only if one exists. ClothAsset.cpp:220 runs HasValidSkinweights on the render
			// group unconditionally, but its loop at :51 never executes when the arrays are
			// zero-length, so an ABSENT render group is vacuously valid and must not be
			// reported as a defect. A render group that exists and is unskinned is a defect,
			// and the counts below say which case this is.
```

Restated at `.cpp:711-714`:

```cpp
				// Reported, not fatal: a render group with the wrong stride is the engine's
				// own HasValidRenderData() to complain about, and ClothAsset.cpp:220 treats a
				// zero-length render array as vacuously valid.
```

### Which is correct: the test. And the author is right about a *different, smaller* claim.

**The author's factual observation is TRUE and I reproduced it.** `ClothAsset.cpp:43-67`:

```cpp
	static bool HasValidSkinweights(const TConstArrayView<TArray<int32>> BoneIndices, TConstArrayView<TArray<float>> BoneWeights, const FReferenceSkeleton* RefSkeleton)
	{
		…
		check(BoneIndices.Num() == BoneWeights.Num());
		for (int32 Index = 0; Index < BoneIndices.Num(); ++Index)
		{
			if (!BoneIndices[Index].Num() || !BoneWeights[Index].Num() || BoneIndices[Index].Num() != BoneWeights[Index].Num())
			{
				return false;
			}
			…
		}
		return true;
	}
```

A zero-length array runs the `:51` loop zero times and falls to `return true` at `:66`.
**`HasValidSkinweights` is vacuously true for an absent render group. That is a fact.**

⛔ **But it is a fact about the wrong function, and the author promoted it to a conclusion about the
render group.** Three separate refutations, each quoted:

1. **`HasValidSkinweights` is not the predicate that governs render validity.** `HasValidRenderData()`
   is a *different function* (`CollectionClothFacade.cpp:37-43`) that never calls
   `HasValidSkinweights` and never returns vacuously true. The author read a skin-weight validator and
   generalised it into a mesh validator. The test called the right one.

2. **The engine has a dedicated boolean for the render group, and it is unambiguous.**
   `ClothGeometryTools.cpp:479-483` — `HasRenderMesh`, quoted in §1 — and its doc-comment at
   `ClothGeometryTools.h:27`: *"Return whether at least one pattern of this collection has any faces
   to render."* An absent render mesh returns **false**. The engine does **not** consider an absent
   render mesh valid; it has a name for the condition.

3. **"Vacuously valid" is the wrong reading of a vacuous loop even on its own terms.** A loop that
   never executes proves nothing about the array; it proves the loop had nothing to check. Quoting it
   as validation inverts the direction of the inference — and the engine's own
   `UChaosClothAsset::CreatePreviewAssetCopy` (`ClothAsset.cpp:816-823`) treats the zero-render-data
   state as a *degraded asset needing a stand-in preview*, not as a valid one.

**And the practical proof that the author was wrong is already in the file it wrote.** `.cpp:1283`
records `render_verts` — and the receipt the brief quotes is `sim_verts=4586` with render verts
absent from the pass. A stage that reports a number nobody wanted is a stage that knows the number is
a finding.

⛔ **One correction the test's own comment does not make, which is the sharpest form of the point.**
The test says *"The cloak simulates and then renders nothing."* That is **understated**. It renders
**nothing at all** — not even the pin band — because `NumSections = 0`
(`ClothAssetBuilder.cpp:161-162`) means there is no `FSkelMeshSection` to draw, and
`ClothAssetBuilder.cpp:257` `Section.SoftVertices.SetNumUninitialized(NumVertices)` is never reached
for any section. `UChaosClothAsset::CreatePreviewAssetCopy` would substitute a sim-model preview, so a
screenshot of the asset shows a *proxy of the simulation mesh*, which is precisely the kind of thing
that looks plausible and is not the deliverable.

⛔ **The test that would have caught it earlier** is the one the author already half-wrote.
`AuditClothSkinweights` (`.cpp:328-429`) already tracks `RenderVerts` (`:412`) and reads
`bAllRenderValid &= F.HasValidRenderData()` at **`.cpp:828`** — in `CensusClothAsset`, not in
`AuthorClothAsset`. So the predicate **is** evaluated by the project's own code, it just never became
a **gate**. The shape of the miss:

| Where | Reads `HasValidRenderData()` | Gates the save? |
|---|---|---|
| `GNClothAssetTests.cpp:249` | yes | **yes** — `AddError` |
| `GNClothCollectionAuthor.cpp:828` (`CensusClothAsset`) | yes | **no** — recorded, not gated |
| `AuthorClothAsset` | **never** | — |

⛔ **That is the actual root cause, and it is more precise than "the render group is missing."**
`AuthorClothAsset` has a `SaveGate` (`.cpp:1303` per its own comment; the `Asset->Build` receipt
follows at `:1433`) and a re-audit after `Build`, and **neither ever asks whether the asset can
render.** An author that refuses to save on `SimDegenerateRoot > 0` and on `GetNumClothSimulationModels() == 0`
waves through an asset with zero render vertices. `AGENTS.md` §3 trap 6 in its purest form: *"matches
nothing" and "nothing is there" are the same sentence* — except here it is the inverse, *"checks
nothing" and "nothing is wrong" are the same sentence.*

**So there are two defects, and the second is the one that let the first through:**

1. The render group is absent. → fixed by stage `[7.4]`, §4.
2. `AuthorClothAsset` never gates on `HasValidRenderData()`, so its own receipt cannot distinguish
   "cloth renders" from "cloth simulates". → fixed by adding `RenderVerts == 0` (and
   `!bAllRenderValid`) to `Audit::IsClean()` or the `SaveGate`, so the author fails on the same
   predicate the test does.

Fix (1) without (2) and the next regression is silent again.

---

## 6. The hood gap — restated, and **it does not block the render mesh**

### The arithmetic, re-derived from both files this session

**Sim sheet**, `GN_CloakCloth_sim.fbx` parsed ×100 (control: `Vertices` returned 13,758 floats):

```
x [-46.8000, 46.8000]   y [-38.8790, 38.8790]   z [  3.2237, 144.0151]  cm
```

⛔ **Matches `GN_CloakCloth_sim.pin.json:60-63` `bounds_cm_predicted.z` = `[3.2237129570954814, 144.0151]`
with a z-max delta of exactly `0`.** Two independent paths agree.

**Pin band**, `pin.json:16-17` ×100:

```
z_weight1_above  1.410151333808899 m  ->  141.0151 cm
z_weight0_below  1.295151333808899 m  ->  129.5151 cm
```

**Hood**, `_staging\blender\out\GN_Hood_Rigid.obj`, **25,679 lines** (control: line 1 =
`# Blender 5.2.1 LTS`), `o GN_Hood_Rigid` at `:3`, `usemtl GN_Cloth` at `:4`:

```
6,372 verts, 12,744 faces
z [147.4019, 189.5648] cm  (height 42.1629)
x [-17.5602,  18.7383] cm  (width  36.2985)
y [ -1.7252,  16.4545] cm  (centre  +7.3646)
```

ⓘ **The OBJ is in METRES.** Established from the raw first vertex line, `:5`:
`v 0.172916 0.024003 1.474098` → ×100 = cm. (Do not read `1.895648` as a centimetre value.)

**Bottom band** — the band a skirt extension must move (`z < 151 cm`), which is the 849-vertex band:

```
849 verts   z [147.4019, 150.4868]   x [-17.3012, 18.3938]  width 35.695 cm
```

### The two gaps — confirmed, and they really are two

| Gap | Arithmetic | Value |
|---|---|---|
| **pin-band-top → hood-bottom** | 147.4019 − **141.0151** | **6.3868 cm** |
| **sheet-top → hood-bottom** (no geometry at all between) | 147.4019 − **144.0151** | **3.3868 cm** |

Both re-derived, both exact. The brief's "6.38 cm" is the first; the second is **3.3868 cm of
literal nothing** — the only geometry at the top of the sheet is the top ring itself, at
144.0151 cm, and the hood's lowest vertex is at 147.4019 cm. Top ring cross-section, measured:
**64 verts, x ∈ [−8.85, +8.85] (17.70 cm wide), y ∈ [−8.40, +8.40] (16.80 cm deep), centre 0.00.**
Pinned band (z ≥ 141.0152), **128 verts, x width 19.4966 cm.**

### ⛔ It does **not** block the render mesh. They are unrelated, and conflating them is the trap.

| | Render mesh | Hood gap |
|---|---|---|
| **What reads it** | `HasValidRenderData()` → `GetNumRenderVertices()`; `BuildLODModel` → `NumSections` | nothing. No test, no build step, no solver |
| **Input it needs** | `GetSimVertices2D()` / `GetSimFaces()` — `:539`/`:538`. **The hood is not an input to `CopySimMeshToRenderMesh` at all** | hood geometry, which lives in a *different asset* |
| **Asset** | `CA_GN_Cloak` (the cloth collection) | `GN_Hood_Rigid` — **not in `Content\`** (the plan records this at `§4.4`; the OBJ is at `_staging\blender\out\`, i.e. staged, never imported) |
| **Fix** | one `FClothGeometryTools::CopySimMeshToRenderMesh` call, stage `[7.4]` | extend the hood skirt in Blender, re-import — **and it is blocked on LO's rigid-vs-cloth ruling** (plan `§4.4`, `§5` rank 10) |
| **Test that gates it** | `AssetHasSimulationData` — **red today** | **none exists** |

**The gap is a visual defect that no field assertion can see** — `AGENTS.md` §4.1 exactly: the
render gate is the only thing that catches it, and it catches it *after* `[7.4]` has made the render
mesh exist. ⛔ **Ordering consequence: fix `[7.4]` first, then look.** A render of `CA_GN_Cloak` today
shows nothing at all, so the gap is not merely unfixed — it is **unobservable**. The two are
sequential, not competing.

**The gap's own arithmetic, unchanged and re-confirmed** — the fix is a vertical extension:

```
extension                        = 147.4019 − 140.2              = 7.20 cm
overlap below the sheet's top    = 144.0151 − 140.2              = 3.82 cm
clearance above the pin ramp     = 140.2     − 129.5151          = 10.68 cm
```

Target **140.2 cm** gives 3.82 cm of overlap while staying 10.68 cm clear of the pin band's lower
edge. Landing exactly on the pin-band top (141.0151 cm) needs only 6.3868 cm and gives 3.00 cm of
overlap — acceptable, and it is the *other* number from §6's first table, which is why the two gaps
being distinct matters: the naive fix closes the wrong one.

⛔ **The vertical extension does not fix the Y offset.** Hood whole-mesh Y centre is **+7.3646 cm**;
the sheet's top ring Y centre is **0.00 cm**. The hood's front lip reaches y = +16.4545 cm against
the sheet's +8.40 cm — it overhangs the cloak's front by **8.0545 cm**. And the hood is already
**wider** than the cloak up there (35.695 cm at the bottom band vs the cloak's 17.70 cm top ring), so
a vertical extension lands the hood cleanly *outside* the cloak with no intersection to arrange.
⛔ **But a Y offset is a separate one-value decision and must be made in a render, not here** — it may
read as a hood worn forward of the body axis. That is LO's call, exactly as the plan records it at
`§6` UNVERIFIED #5. **It is also not fixed by `[7.4]`, and `[7.4]` does not need to wait for it.**

⛔ **`fix_hood_apex.py` cannot do it, re-confirmed by search rather than by reading.** Its only vertex
filter is `z > 1.84` (the crown — the top 5.6 cm of a 42.16 cm mesh); `skirt` and `hem` occur **0
times** in its 1,100 lines (plan `§4.4`, and I did not re-run that sweep — **carried forward from the
plan's own measurement, marked UNVERIFIED in this session**). The fix is a **fourth** fix in that
script, on the bottom band. Not this lane's file.

---

## 7. UNVERIFIED register

| # | Claim | Why unverified here | How to settle |
|---|---|---|---|
| 1 | `GNClothAssetTests.cpp` is currently red on `AssetHasSimulationData` | **Not run.** This lane may not build or run tests. The brief's measurement (`4,586 sim verts / 0 render verts`) is carried forward, not re-measured. | `_staging\run_suite.ps1 -Tag clothrendermesh` |
| 2 | `CA_GN_Cloak.uasset` reloads with `sim_verts=4586, weight_maps=3, tethers=4586, 12 bones, 0 root-bound, must-be-resaved=0` | **Not loaded.** Carried from the brief. File existence and size **are** re-measured: `Content\GN_Character\CA_GN_Cloak.uasset`, **691,408 B**, mtime 2026-10-04 15:43:01 — matches the brief. | Fresh-process `CensusClothAsset` |
| 3 | `fix_hood_apex.py`: only vertex filter is `z > 1.84`; `skirt`/`hem` occur 0× | I read the plan's sweep, not the 1,100-line script. **Not re-run this session.** | `Select-String` over the script |
| 4 | Count of zero-length `RenderTangentU/V` after `CopySimMeshToRenderMesh` on this sheet | Requires executing the function. Predicted low (UVs are non-degenerate, `UVIndex` identity) but **not measured**. | The `[7.4]` stage's own assertion; then a render |
| 5 | Whether `/Engine/EditorMaterials/Cloth/CameraLitDoubleSided` is acceptable as the shipped material | It is the engine's own fallback (`ClothAsset.cpp:788`) and exists on disk (16,625 B), but it is an **editor** material and `M_GNCloth` does not exist | Author `M_GNCloth`, bind the four `T_GNCloth_*` textures, then change one line |
| 6 | `RecalculateRenderMeshNormals` (`ClothGeometryTools.h:56`) is or is not needed after `[7.4]` | `CopySimMeshToRenderMesh` computes tangents at `:587-594`, so it looks unnecessary — but it only *accumulates and normalises*, never Gram-Schmidt-orthogonalises against the normal. Whether UE's tangent basis needs that is a render judgement. | Look at the cloak with `view_selected` + MATERIAL shading |
| 7 | `AuthorClothAsset`'s `SaveGate` sits at `:1303` | That is the author's own comment (`.cpp:1346`) citing itself. The surrounding code I read runs `:1359` → `:1362` → `:1433`. The gate's own condition was not located. | Read `.cpp:1290-1340` |
| 8 | That 0 render patterns yields `FSkeletalMeshRenderData` with 0 sections rather than a null render data | Inferred from `ClothAssetBuilder.cpp:161-162` + `ClothAsset.cpp:603` (`NumLods = Max(collections.Num(), 1)`) + `ClothAsset.cpp:816-819`. Not executed. | `Asset->GetResourceForRendering()->LODRenderData[0].Sections.Num()` in the `[7.4]` readback |

---

## 8. Corrections collected, for the next reader

| Source says | Measured | Where |
|---|---|---|
| brief: `[7.5]` `:1048`, `[7.6]` `:1101`, `[7.7]` `:1194`, `Build()` `:1383` | **`:1246` / `:1362` / `:1505` / `:1433`**; the file is **2,900** lines | §Lead, Correction 1 |
| brief: "the author calls an absent render group *vacuously valid* at `:377-379`" | true in substance, at **`:403-408`** (and restated `:711-714`) | §Lead |
| brief: `ClothGeometryTools.cpp:620-621` indexes the render mesh through `SimVertex3DLookup` | **correct but partial** — `:611` is the position/normal index; `:620-621` is the bone arrays | §2(c) |
| brief implies the render mesh needs extra vertices for the 172 boundary edges | **refuted.** Render verts = `GetNumSimVertices2D()` = **4,586**, full stop. `CopySimMeshToRenderMesh` never touches the seam machinery | §3, R5 |
| brief: "the render mesh is unwelded, so it cannot simply be the sim mesh aliased" | **half right.** Unwelded *in the code path* (`:533`); **welded in fact** here, because there are 0 seams and `SimVertex3DLookup` is identity (`CollectionClothSimPatternFacade.cpp:280`). It is not an alias — `:614` negates normals and `:615-616` renormalises + flips UVs | §Lead, Correction 2 |
| brief: "Euler for the sheet is 0, not 2 — it is a cylinder" | **confirmed independently**: 4,586 − 13,586 + 9,000 = **0**; 172 boundary edges, 0 non-manifold | §Lead |
| brief: `FChaosClothAssetImporter` / `ChaosClothAssetScene` / `ComputeMaterialMask` are 0 hits | **confirmed**, with a same-pass control (`CopySimMeshToRenderMesh` = 10 hits over 117,367 files). The real name is `FClothGeometryTools::CopySimMeshToRenderMesh` | §2 |
| `CollectionClothFacade.h:58/:61/:64` cited by `GNClothAssetTests.cpp:247` | **correct**, all three | §5 |
| brief: hood is 6,372 verts, z 147.4019–189.5648 | **confirmed**, plus 12,744 faces, y centre +7.3646 cm. ⚠ the OBJ is in **metres** | §6 |
| brief: hood Y offset ≈ +7.31 cm | **+7.3646 cm** whole-mesh (the plan's figure was bottom-band-only) | §6 |
| brief: 6.3868 cm gap | **two gaps: 6.3868 and 3.3868** — confirmed | §6 |
| `HasValidRenderData()` fails 3 conditions | **one absence, three readers** — zero render patterns ⇒ zero vertices ⇒ zero faces, structurally | §Lead |
| ⛔ **an earlier draft of this spec** said "populate `Asset->GetMaterials()` in `[7.4]`" | **wrong, and self-corrected.** `Build` resets it at `ClothAsset.cpp:442` and repopulates it from the collection's per-pattern paths at `:477-495`. `UChaosClothAsset::CopySimMeshToRenderMesh`'s own `Materials` assignment (`:800-808`) works only because that function never calls `Build` | §2, §4 |
| `ClothAsset.cpp:220` "runs `HasValidSkinweights` on the render group unconditionally" (author's words, `.cpp:404`) | the **call** is unconditional; the `ensure` it guards is inside `if (!ensureAlwaysMsgf(...))` at `:552`, so it is a *guarded* check. The author's *conclusion* is still wrong — see §5 | §5 |

---

## 9. Ranked next steps

| # | Action | Why here |
|---|---|---|
| **1** | **Add stage `[7.4]`** (`BuildRenderGroupFromSimMesh`, §4), before `:1246` | The only fix for the red test. §4's ordering table says every other position is fatal in a different way |
| **2** | In the same edit, pass a **loadable** material soft path — `/Engine/EditorMaterials/Cloth/CameraLitDoubleSided.CameraLitDoubleSided` — and assert post-`Build` that `GetMaterials().Num() == 1` with a non-null `[0].Material` | ⛔ Do **not** set `Asset->GetMaterials()`: `Build` resets it at `ClothAsset.cpp:442` and repopulates from the collection at `:477-495`. A non-loadable path yields a *null* material, not a count mismatch |
| **3** | In the same edit, **gate the save** on `HasValidRenderData()` / `RenderVerts == 0`, and add `GetTotalFaces() == 9000` to the post-`Build` readback | §5's actual root cause: the author never asks. Without this the next regression is silent |
| **4** | Rewrite `.cpp:403-408` and `.cpp:682-686` | Both comments become false or misleading after `[7.4]`. §4's "two follow-on edits" |
| **5** | Run `_staging\run_suite.ps1 -Tag clothrendermesh`; expect `sim verts=4586 faces=9000` **and** `AssetHasSimulationData` green | ⛔ Never hand-roll the `-ExecCmds` (`AGENTS.md` §3 trap 5b) |
| **6** | Read the `[7.4]` receipt: `render_verts=4586`, `render_faces=9000`, `render_patterns=1`, `zero_tangents=?` | The receipt, not the green, is the result (`AGENTS.md` §4.1) |
| **7** | **Eyes.** `view_selected` + MATERIAL on the cloak | §6's gap becomes *observable* at this point and not before. Nothing in any field assertion can see it |
| **8** | Only then: decide the hood's **+7.3646 cm** Y offset, and author `M_GNCloth` | Both are render judgements and both are downstream of 7. `M_GNCloth` is **not** a prerequisite for step 5 |
| **9** | The hood skirt extension (7.20 cm to z ≈ 140.2 cm) | ⛔ Still blocked on LO's rigid-vs-cloth ruling. **Do not start it before step 7** — you cannot see the gap until the cloak renders |

**Rank 1-4 are one edit to one file** and they turn the red test green. Rank 5-6 are the receipt.
Rank 7-9 are the separate visual programme, and **rank 9 is not blocked by ranks 1-8 — it is blocked
by a decision, not by this defect.**
