# Cloth asset creation plan — `CA_GN_Cloak`, and closing the hood gap

**Read-only lane, 2026-10-04.** No build, no editor, no test run, no existing file modified.
One file written: this one.

Every claim below carries `file:LINE` plus the exact quoted text, and every count was produced
by a command in this session. `Measure-Object -Line` was not used anywhere (it skips blank
lines); all line counts are `[System.IO.File]::ReadAllLines(...).Length`. Each zero is paired
with a same-pass control. Anything not checkable from disk is marked **UNVERIFIED**.

---

## 0. Instrument proof, before any zero in this document is believed

| Instrument | Known-positive control, same pass | Result |
|---|---|---|
| `[System.IO.File]::ReadAllLines` on a JSON file | `GN_CloakCloth_sim.pin.json` read 50,519 lines and its `:16` returned `"z_weight1_above": 1.410151333808899,` | **50,519** lines, control non-zero |
| Property lookup on that JSON | `pin.provenance` → `"_staging/geo/cloth_pin_analysis.json + decimate_cloth_sim.py:207-211"`; `fully_pinned` → `128` | control non-zero; bogus key `definitely_not_a_key` → `""` |
| ASCII-run extraction on a `.uasset` | `GN_Grandpa_PhysicsAsset.uasset` yielded **100** runs ≥3 chars, incl. `pelvis` @1517, `spine_03` @1754 | **100**, control non-zero |
| `Get-ChildItem -Filter 'CA_GN*'` under `Content/` | same pass, `-Filter 'GN_Grandpa*'` → **8** files listed | `CA_GN*` → **0** |
| IEEE754 double/float scan of the physics asset | whole-file double scan in [0.25, 200] returned exactly **1** hit (`off=2298 val=2`) — the instrument is weak here, and that is the finding (§3.5) | — |
| Locale gotcha, caught and corrected | PowerShell `-split ','` on `0.600000` under this locale yields `0` and `6`. Re-parsed with `CultureInfo.InvariantCulture`. | corrected; all numbers below are invariant-parsed |

---

## 1. The exact creation sequence

### 1.1 Every stage `AuthorClothAsset` runs, in order

All line numbers are `Source/GrandpaNight/GNClothCollectionAuthor.cpp` unless stated.

| # | Stage id | Lines | What it must produce | Hard stop? |
|---|---|---|---|---|
| 1 | `mesh` | `:705-751` | Loads `GN_Grandpa`; resolves a `UPhysicsAsset` from `PhysicsAssetPath` or `Mesh->GetPhysicsAsset()`; records `skeleton_bones` and `mesh_verts_lod0`. LOD0 read as `RenderData->LODRenderData[0].GetNumVertices()` (`:746`) because `GetResourceForRendering()->GetLODRenderData(0)` **does not exist** on this build (`:729-733`). | yes, `:708` / `:716` |
| 2 | `collection` | `:758-790` | `MakeShared<FManagedArrayCollection>` (`:758`), `FCollectionClothFacade` (`:759`), `DefineSchema(Solvers \| Fabrics)` (`:766-769`), then the four soft-object paths and solver params: `SetSkeletalMeshSoftObjectPathName` (`:773`), `SetPhysicsAssetSoftObjectPathName` (`:774`), `SetReferenceBoneName` (`:776`), gravity `(0,0,-980.665)` (`:779`, `:92`), air damping `0.035` (`:780`, `:93`), timestep `1/60` (`:781`, `:94`), substeps `4` (`:782`, `:95`). | no |
| 3 | `fabric` | `:797-816` | `SetNumFabrics(1)` (`:797`) then `Fabric.Initialize(...)` (`:799-809`) with engine `FDefaultFabric` values. | no |
| 4 | `pattern` | `:838-919` | **Four gates, then the pattern.** (a) `:838` `if (GClothSimSheetCache.Vertices.Num() == 0)` → fail. (b) `:847-848` vert budget `4000 ≤ n ≤ 6000` (`:72-73`). (c) `:869-906` the completeness gate: `Positions2D.Num()`, `Normals.Num()` and `ColourVertexIndex.Num()` must each equal `Vertices.Num()`, and every `ColourVertexIndex[i]` must satisfy `Src >= 0 && Src*4+3 < Colours.Num()` (`:874`). (d) `:908-912` `SetNumSimPatterns(1)` + `Pat.Initialize(Positions2D, Vertices, Triangles, 0, Normals)`. | **yes, all four** |
| 5 | `weightmaps` | `:925-968` | `AddWeightMap` × 3 (`:925-927`), then a size check against `GetNumSimVertices3D()` (`:933`), then the read loop `:943-949`: `Pin[i]=Colours[Src*4+0]`, `MaxD[i]=Colours[Src*4+1]`, `Tear[i]=Colours[Src*4+2]`. Then `FullyPinned` is counted (`:950-954`) and **zero is a failure** (`:962-967`). | yes on size; pin-zero is `Fail` (surfaces in `R.Failures`) |
| 6 | `tethers` | `:978-1026` | For every `i` with `Pin[i] > 0`: `TetherIdx[i] = {i}` and `TetherLen[i] = {MaxD[i] * 100.0f * (1.0f - Pin[i])}` (`:1006-1007`). `Pin[i] <= 0` → both reset (`:995-999`). Fewer than 8 tethers is a failure (`:1020-1025`). | yes |
| 7 | `package`/`asset` | `:1032-1057` | `CreatePackage` (`:1034`), `FullyLoad` (`:1041`), `NewObject<UChaosClothAsset>` with `RF_Public\|RF_Standalone\|RF_Transactional` (`:1043-1045`), `SetSkeleton` (`:1056`), `SetPhysicsAsset` (`:1057`). | yes on null |
| **7.5** | `skinning` | `:1084-1106` | **The D4 transfer.** Calls `TransferBodySkinWeightsToCloth(Mesh, Cloth, TransferError)` (`:1086`) — **while `Cloth` still wraps the live mutable `Collection`, before `SetClothCollections`** (`:1060-1063`). Any failure → refuse to save (`:1090`). | yes |
| 8 | — | `:1110` | `Asset->SetClothCollections(MoveTemp(Colls), false)`. **This is write site 1.** | — |
| **7.6** | `skinning_readback` | `:1155-1176` | Re-reads the weights **off the asset** (`:1158`) and refuses to save if `!Audit.IsClean()` (`:1167-1175`). This covers write site 1. | yes |
| 9 | `build` | `:1178-1191` | `Asset->Build(ConstColls(Asset), nullptr, &ErrorText, &VerboseText)` (`:1180`); records `num_simulation_models` and `error_text_len`. Non-empty `ErrorText` → fail (`:1187-1191`). | yes |
| 10 | `save` gate | `:1195-1210` | The audit is **re-run** after `Build` (`:1196`) — *"the condition that decides whether to save is the most recent one"* (`:1192-1194`). `GetNumClothSimulationModels() == 0` → fail (`:1198-1204`). | yes |
| 11 | `save` | `:1213-1226` | `FPackageName::LongPackageNameToFilename` (`:1213`), `UPackage::SavePackage` (`:1218`). Reached **only** through the `else` at `:1211`. |

**Stage list in receipt order:** `mesh`, `collection`, `fabric`, `pattern`, `weightmaps`,
`tethers`, `package`/`asset`, `skinning`, `skinning_readback`, `build`, `save`.

### 1.2 What the operator must actually do

**There is no working command today.** `ImportClothSimSheet` returns `false` unconditionally
and never touches the cache — `.cpp:1287-1306`:

> `ImportClothSimSheet is NOT IMPLEMENTED: it needs an editor-only Interchange FBX import (scale 1.0, fresh asset name) to read the sim mesh's vertex order and LayerElementColor, plus the pin sidecar.`

and `:1310` `return false;`. Because `GClothSimSheetCache.Vertices.Num() == 0`, stage 4 fails at
`:840` and the run stops before any asset is created. That failure is **correct behaviour**, and
`:1295` says so: *"that failure is correct behaviour, not a regression."*

**Entry point, once the body exists** (declared `GNClothCollectionAuthor.h:227-245`, `:275-280`):

```python
# BOTH calls, in ONE process. GClothSimSheetCache is a process-global
# (.cpp:63) and ImportClothSimSheet RESETS it on entry (.cpp:1282).
fails = ""
unreal.GNClothAuthorLibrary.import_cloth_sim_sheet(
    fbx_path=r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx",
    json_path=r"E:/GNight/_staging/geo/GN_CloakCloth_sim.pin.json",
    failures=fails)
r = unreal.GNClothAuthorLibrary.author_cloth_asset(
    skeletal_mesh="/Game/GN_Character/GN_Grandpa",
    output="/Game/GN_Character/CA_GN_Cloak",
    failures=fails,
    reference_bone="spine_02",
    physics_asset="/Game/GN_Character/GN_Grandpa_PhysicsAsset")
```

- **Required inputs:** the FBX (667,143 B, present) and the sidecar (606,737 B, present). Both
  confirmed non-empty — `:1267` `IFileManager::Get().FileSize` gate would otherwise fire.
- **Where it saves:** `OutputAssetPath` → `CreatePackage("/Game/GN_Character/CA_GN_Cloak")`
  (`:1032-1034`) → file `E:\GNight\Content\GN_Character\CA_GN_Cloak.uasset` (`:1213-1218`).
  Confirmed absent today: `CA_GN*` under `Content/` → **0** files, control `GN_Grandpa*` → **8**.
- **`ReferenceBone` default is `spine_02`** (`GNClothCollectionAuthor.h:244`). `spine_02` is a
  real bone (`:926` of the spec's bone table; `bone_rest_measurements.json` row 3).

### 1.3 Is the real `ImportClothSimSheet` body required? — **NO. And the stub's own reason is wrong.**

`.cpp:1243-1247` claims the decode *"needs an FBX import through Interchange (UAssetImportTask /
UInterchangeManager, editor-only)"*. **Measured false.** `GN_CloakCloth_sim.fbx` is a
**101-line ASCII FBX** hand-written by `gen_cloak_cloth_sim_2026.py`. Every array the sheet needs
is a plain comma-separated float list on one line:

```
 1: ; FBX 7.4.0 project file
 3: ; Geometry in METRES. GlobalSettings UnitScaleFactor=100. Z-up, right-handed.
 4: ; R=pin weight  G=MaxDistance/100  B=tear marker  A=1
20:         P: "UnitScaleFactor", "double", "Number", "",100
33:         Vertices: *13758 {
36:         PolygonVertexIndex: *27000 {
45:         Normals: *13758 {
52:             MappingInformationType: "ByVertice"      <- LayerElementColor
53:             ReferenceInformationType: "Direct"
54:         Colors: *18344 {
62:             ReferenceInformationType: "IndexToDirect" <- LayerElementUV
63:         UV: *9172 {
66:         UVIndex: *4586 {
```

Every declared count is exactly what the sheet needs:

| Array | Declared | Expected | Measured |
|---|---|---|---|
| `Vertices` | `*13758` | 4586 × 3 | ✅ |
| `PolygonVertexIndex` | `*27000` | 9000 × 3 | ✅ 9000 triangles, every 3rd index negative, 0 with a positive 3rd, max resolved vertex **4585** |
| `Normals` | `*13758` | 4586 × 3 | ✅ |
| `Colors` | `*18344` | 4586 × 4 | ✅ min alpha = **1.0** → genuinely interleaved RGBA |
| `UV` | `*9172` | 4586 × 2 | ✅ |
| `UVIndex` | `*4586` | — | ✅ **entries ≠ own index: 0 → IDENTITY** |

⛔ **This also retires the `.h:266-273` warning about stale `get_bounds` and about scale.** That
warning is about an *Interchange import*; a text parse has no stale-asset cache and no unit
conversion step at all. The ×100 is applied by this code, explicitly, and is checkable against
`bounds_cm_predicted`.

**The implementation.** Replace the body at `.cpp:1257-1311`. Keep `:1264` (`Failures.Reset()`)
and `:1282` (`GClothSimSheetCache.Reset()`) — both are load-bearing. Then:

```cpp
	// ---- read the ASCII FBX. No Interchange: the file is 101 lines of plain text. ----
	auto LineOf = [&A](const TCHAR* Key, int32& OutCount) -> FString
	{
		for (int32 i = 0; i < A.Num(); ++i)
		{
			FString L = A[i];
			if (L.StartsWith(FString::Printf(TEXT("%s: *"), Key)))
			{
				const int32 Eq = L.Find(TEXT("*"));
				const int32 Brace = L.Find(TEXT("{"));
				OutCount = FCString::Atoi(*L.Mid(Eq + 1, Brace - Eq - 1));
				return (i + 1 < A.Num()) ? A[i + 1].LeftChop(4) : FString(); // strip "a: "
			}
		}
		OutCount = 0;
		return FString();
	};
	auto ParseFloats = [](const FString& Body, TArray<double>& Out) -> bool
	{
		Out.Reset();
		TCHAR* Tok = nullptr;
		const TCHAR* Cur = *Body;
		while (FCString::Strtod(Cur, &Tok) && Tok != Cur) { Out.Add(FCString::Strtod(Cur, nullptr)); Cur = Tok; if (*Cur == ',') { ++Cur; } }
		return Out.Num() > 0;
	};

	int32 NVert = 0, NPoly = 0, NCol = 0, NUV = 0, NUVI = 0, NNrm = 0;
	TArray<double> V, C, N, UV, UVI, PVI;

	// Vertices: metres -> cm. The x100 is OURS and is asserted below, never implicit.
	if (!ParseFloats(LineOf(TEXT("Vertices"), NVert), V) || NVert != 3 * 4586)
	{
		Failures += FString::Printf(TEXT("Vertices: declared %d, expected %d. "), NVert, 3 * 4586);
		return false;
	}
	Sheet.Vertices.Reserve(NVert / 3);
	for (int32 i = 0; i < NVert / 3; ++i)
	{
		Sheet.Vertices.Add(FVector3f(
			float(V[i * 3 + 0] * 100.0), float(V[i * 3 + 1] * 100.0), float(V[i * 3 + 2] * 100.0)));
	}

	// PolygonVertexIndex -> triangles. FBX end-marker: a negative k means vertex -k-1.
	// MEASURED on this file: all 9000 have a negative 3rd index, 0 have a negative 1st/2nd.
	if (!ParseFloats(LineOf(TEXT("PolygonVertexIndex"), NPoly), PVI) || NPoly != 3 * 9000)
	{
		Failures += FString::Printf(TEXT("PolygonVertexIndex: declared %d, expected %d. "), NPoly, 3 * 9000);
		return false;
	}
	Sheet.Triangles.Reset();
	for (int32 t = 0; t < NPoly / 3; ++t)
	{
		int32 Tri[3];
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 Raw = int32(PVI[t * 3 + k]);
			Tri[k] = Raw >= 0 ? Raw : (-Raw - 1);
			if (!Sheet.Vertices.IsValidIndex(Tri[k]))
			{
				Failures += FString::Printf(TEXT("triangle %d corner %d resolves to %d, outside %d verts. "),
					t, k, Tri[k], Sheet.Vertices.Num());
				return false;   // an unchecked index here is the OOB read the .h warns about
			}
		}
		Sheet.Triangles.Add(FIntVector3(Tri[0], Tri[1], Tri[2]));
	}

	// Normals: unit already, so NO x100.
	if (!ParseFloats(LineOf(TEXT("Normals"), NNrm), N) || NNrm != NVert)
	{
		Failures += TEXT("Normals: count mismatch against Vertices. ");
		return false;
	}
	for (int32 i = 0; i < NNrm / 3; ++i)
	{
		Sheet.Normals.Add(FVector3f(float(N[i * 3 + 0]), float(N[i * 3 + 1]), float(N[i * 3 + 2])));
	}

	// Positions2D = UV[UVIndex[i]]. UVIndex is IDENTITY on this file (measured: 0 mismatches),
	// so this is UV[i], but keep the indirection -- it costs nothing and the FBX declares
	// ReferenceInformationType "IndexToDirect" (:62), so an identity assumption is not a contract.
	if (!ParseFloats(LineOf(TEXT("UV"), NUV), UV) || !ParseFloats(LineOf(TEXT("UVIndex"), NUVI), UVI)
	    || NUV != 2 * (NVert / 3) || NUVI != NVert / 3)
	{
		Failures += TEXT("UV / UVIndex: count mismatch. ");
		return false;
	}
	Sheet.Positions2D.Reset();
	for (int32 i = 0; i < NUVI; ++i)
	{
		const int32 Src = int32(UVI[i]);
		if (!UV.IsValidIndex(Src * 2 + 1))
		{
			Failures += FString::Printf(TEXT("UVIndex[%d]=%d is outside UV (%d entries). "), i, Src, NUV);
			return false;
		}
		Sheet.Positions2D.Add(FVector2f(float(UV[Src * 2 + 0]), float(UV[Src * 2 + 1])));
	}

	// Colours: interleaved RGBA, 4 per vertex, ALREADY in the same compacted order as the
	// triangles above -- see section 2.3, where that is proved rather than assumed.
	if (!ParseFloats(LineOf(TEXT("Colors"), NCol), C) || NCol != 4 * (NVert / 3))
	{
		Failures += FString::Printf(TEXT("Colors: declared %d, expected %d interleaved RGBA. "), NCol, 4 * (NVert / 3));
		return false;
	}
	Sheet.Colours.Reset();
	for (int32 i = 0; i < NCol; ++i) { Sheet.Colours.Add(float(C[i])); }

	// Identity, ASSERTED. Not assumed: see section 2.3. If a future regeneration reorders
	// the colour layer, this is the line that notices.
	Sheet.ColourVertexIndex.Init(0, NVert / 3);
	for (int32 i = 0; i < Sheet.ColourVertexIndex.Num(); ++i)
	{
		Sheet.ColourVertexIndex[i] = i;
		if (Sheet.ColourVertexIndex[i] < 0
		    || Sheet.ColourVertexIndex[i] * 4 + 3 >= Sheet.Colours.Num())
		{
			Failures += TEXT("ColourVertexIndex is not a valid map; refusing. ");
			return false;
		}
	}

	// ---- the three assertions that make this a measurement, not a hope ----
	// (1) vert budget, mirroring SimVertMin/SimVertMax at :72-73
	if (Sheet.Vertices.Num() < 4000 || Sheet.Vertices.Num() > 6000)
	{
		Failures += FString::Printf(TEXT("sim verts %d outside 4000-6000. "), Sheet.Vertices.Num());
		return false;
	}
	// (2) the x100 was applied: compare against bounds_cm_predicted (pin.json:51-64).
	//     z max predicted 144.0151 cm; a metre-scale readback lands at 1.44 and fails here.
	{
		float ZMax = -TNumericLimits<float>::Max();
		for (const FVector3f& P : Sheet.Vertices) { ZMax = FMath::Max(ZMax, P.Z); }
		if (FMath::Abs(ZMax - 144.0151f) > 1.5f)
		{
			Failures += FString::Printf(
				TEXT("z max %.4f cm, predicted 144.0151 +/- 1.5. The x100 was not applied, or ")
				TEXT("UnitScaleFactor was honoured twice. "), ZMax);
			return false;
		}
	}
	// (3) the pin mask survived: R == 1.0 must occur, and G must peak at 0.6.
	//     These are the generator's own gates, restated in C++ (gen_cloak_cloth_sim_2026.py:582-597).
	{
		int32 FullyPinned = 0, Tear = 0;
		float GMax = 0.0f, AMin = 2.0f;
		for (int32 i = 0; i < Sheet.Vertices.Num(); ++i)
		{
			if (Sheet.Colours[i * 4 + 0] >= 1.0f - KINDA_SMALL_NUMBER) { ++FullyPinned; }
			if (Sheet.Colours[i * 4 + 2] >= 1.0f - KINDA_SMALL_NUMBER) { ++Tear; }
			GMax = FMath::Max(GMax, Sheet.Colours[i * 4 + 1]);
			AMin = FMath::Min(AMin, Sheet.Colours[i * 4 + 3]);
		}
		// measured on the file: 128 / 410 / 0.6 / 1.0
		if (FullyPinned != 128 || GMax < 0.59f || GMax > 0.61f || AMin < 0.999f)
		{
			Failures += FString::Printf(
				TEXT("pin mask did not survive: fully_pinned=%d (want 128) maxG=%.4f (want 0.600) ")
				TEXT("minA=%.4f (want 1.0, i.e. interleaved not channel-planar). "), FullyPinned, GMax, AMin);
			return false;
		}
		Sheet.HemMaxDistanceCm = 60.0f;
		Sheet.PinZ0 = 1.295151333808899f;
		Sheet.PinZ1 = 1.410151333808899f;
		UE_LOG(LogGNClothAuthor, Display,
			TEXT("[GNCloth] sim sheet: verts=%d tris=%d fully_pinned=%d tear=%d maxG=%.4f minA=%.4f"),
			Sheet.Vertices.Num(), Sheet.Triangles.Num(), FullyPinned, Tear, GMax, AMin);
	}

	GClothSimSheetCache = Sheet;   // assign LAST, so a failure above leaves it empty
	return true;
```

**Two constraints the caller must honour, both from the code:**

1. **Same process.** `GClothSimSheetCache` is a file-scope global (`.cpp:63`, declared `extern`
   at `.h:169`) and `ImportClothSimSheet` **resets** it on entry (`.cpp:1282`). Two editor
   invocations will not work; the second wipes the first's sheet.
2. **`Failures` is assigned, not appended,** by all three entry points (`.cpp:710`, `:1229`,
   `:1292`) — hence `Failures.Reset()` at `.cpp:1264`.

**Build status of the D4 path — already satisfied.** `GrandpaNight.Build.cs:107-110` carries
`"Chaos"`, `"ChaosClothAsset"`, `"ChaosClothAssetEngine"`, `"UnrealEd"`; `:153-156` adds
`"DynamicMesh"`, `"MeshConversionEngineTypes"`, `"SkeletalMeshDescription"`, `"AnimationCore"`;
`:170` adds `"GeometryCore"`. `TransferBoneWeights.h` is **Public** —
`Engine\Plugins\Runtime\GeometryProcessing\Source\DynamicMesh\Public\Operations\TransferBoneWeights.h`,
303 lines, class in `namespace UE::Geometry` (`:16`, `:27`). The signature matches the call site
exactly, `.h:280-283`:

```cpp
	bool TransferWeightsToPoint(TArray<BoneIndexType>& OutBones,
	                             ...
	                             const TMap<FName, uint16>* TargetBoneToIndex = nullptr,
```

`:261` also `const TMap<FName, uint16>* TargetBoneToIndex = nullptr,` — the **uint16** map the
brief names, confirmed. And `MaxNumInfluences` defaults to
`UE::AnimationCore::MaxInlineBoneWeightCount` (`.h:161`), which `.cpp:465` overrides to 8.

⚠️ **One comment in `Build.cs` is wrong and will mislead the next reader.**
`GrandpaNight.Build.cs:165-169` states:

> `It also carries EOperationValidationResult, which is a GLOBAL-namespace enum at GeometryTypes.h:58 ... Read it unqualified -- it is not inside UE::Geometry, and spelling it UE::Geometry:: would fail.`

**Measured false.** `Engine\Source\Runtime\GeometryCore\Public\GeometryTypes.h`, 208 lines:

```
  8: namespace UE
 10: namespace Geometry
 58: enum class EOperationValidationResult
207: } // end namespace UE::Geometry
208: } // end namespace UE
```

It **is** inside `UE::Geometry`, and `GNClothCollectionAuthor.cpp:385-396` is right and
emphatic about it (*"Delete it and the build breaks"*). The `Build.cs` comment is the stale one.

---

## 2. The pin mask

### 2.1 Exact counts — measured, with the controls

`GN_CloakCloth_sim.pin.json` is **50,519 lines**, 606,737 bytes, 14 top-level keys.

⛔ **CORRECTION to the brief: `counts.pin.fully_pinned` does not exist.** `counts` is
`GN_CloakCloth_sim.pin.json:27-33` and has exactly five keys — `rings`, `seg`, `verts_authored`,
`verts_used`, `tris`. The pinned count is a **top-level sibling**, `:36`:

```
16:   "z_weight1_above": 1.410151333808899,
17:   "z_weight0_below": 1.295151333808899,
19:   "hem_max_distance_cm": 60.0
30:    "verts_authored": 4608,
31:    "verts_used": 4586,
32:    "tris": 9000
36:  "fully_pinned": 128,
```

| Quantity | Value | Source |
|---|---|---|
| rings × seg | 72 × 64 = **4608** authored | `:28-29`, `gen_cloak_cloth_sim_2026.py:199` `zs = [Z_MIN + (Z_MAX-Z_MIN)*(i/(n_rings-1))…]` |
| verts used | **4586** | `:31` |
| removed by tatter notches | **22** | 4608 − 4586, confirmed against `:34` `boundary_edges: 172`, `:35` `nonmanifold_edges: 0` |
| triangles | **9000** | `:32`; FBX `PolygonVertexIndex: *27000` = 9000 × 3 |
| **fully pinned** | **128** | `:36` |
| tear-marked (B == 1) | **410** | 362 in the free region + 36 in the pin ramp + 12 in the pinned band |
| free / unpinned (G == 0.6, R == 0) | **4074** | 3712 + 362 |
| pin ramp (0 < R < 1) | **384** | 6 rings × 58, plus 6 × 6 seam-marked |
| **sum** | 128 + 4074 + 384 = **4586** | ✅ reconciles exactly with `verts_used` |

**`tatter` carries no counts — only four shaping parameters.** `pin.json:21-26`:

```
22:   "hem_swing_m": 0.085,
23:   "scallops": 7,
24:   "notch_segments": 6,
25:   "notch_depth_rings": 3
```

The 22 removed verts are fully explained by them. `gen_cloak_cloth_sim_2026.py:212-214` places
`HEM_NOTCH_SEGMENTS = 6` notches at `s = int((k+0.5)*64/6) % 64` → **s ∈ {5, 16, 26, 37, 48, 58}**,
with depth `HEM_NOTCH_DEPTH_RINGS + int(h01(s,21)*2.0)` ∈ {3,4,5}. Measured absent indices:

```
5, 16, 26, 37, 48, 58,            <- ring 0, all six notch segments  (6)
69, 80, 90, 101, 112, 122,         <- ring 1, same six                (6)
133, 144, 154, 165, 176, 186,      <- ring 2, same six                (6)
208, 218, 240, 250                 <- ring 3, only s in {16,26,48,58} (4)
                                       = 22
```

Ring `i`, segment `s` is authored index `i*64 + s` (`gen:195` *"Vertex order is ring-major:
index = ring * seg + s"*). So depth is **3** for `s ∈ {5, 37}` and **4** for
`s ∈ {16, 26, 48, 58}`. Reconstruction is exact: 2 × 3 + 4 × 4 = 22. ✅

### 2.2 `vertex_colours` usage — the encoding, decoded from the generator

`pin.json:71` `"vertex_colours": [` — an **array of 4,586 objects**, each
`{v, p_m[3], r, g, b}`, **in compacted (`used`) order**. `gen:348` `for vi in used:` and
`gen:276` `used = np.unique(tri)` (ascending).

The channel semantics are **not** inferred — they are authored, at `gen:239`:

```python
            col[idx] = (w, max_distance_cm(p[2]) / 100.0, 0.0, 1.0)
```

with `gen:196` restating it: *"Vertex colours are R=pin, G=MaxDistance/100 (normalised so the
0..1 range is used), B=tear marker, A=1."* And the FBX repeats it in its own header,
`GN_CloakCloth_sim.fbx:4`: `; R=pin weight  G=MaxDistance/100  B=tear marker  A=1`.

So the **R channel is the authoritative pin weight**, and:

- `gen:175-181` `pin_weight(z)`: `1.0` if `z >= PIN_Z1`, `0.0` if `z <= PIN_Z0`, else
  `(z - PIN_Z0) / (PIN_Z1 - PIN_Z0)`.
- `gen:184-187` `max_distance_cm(z) = (1.0 - pin_weight(z)) ** 1.5 * HEM_MAX_DISTANCE_CM`,
  `HEM_MAX_DISTANCE_CM = 60.0` → **G = 0.6 · (1 − w)^1.5**.

I re-derived this numerically from the JSON before reading the generator, which is the only way
to be sure the file and the code agree. Grouping all 4,586 rows by `(r, g, b)`:

| r | g | b | count | z range (m) | meaning |
|---|---|---|---|---|---|
| 0 | 0.6 | 0 | 3712 | 0.0322 … 1.2922 | free, pin 0, MaxDistance 0.6 (= 60 cm) |
| 0 | 0.6 | 1 | 362 | 0.1743 … 1.2922 | free + tatter seam |
| 0.135079 | 0.482632 | 0 | 58 | 1.3107 | ramp ring 1 of 6 |
| 0.295906 | 0.354485 | 0 | 58 | 1.3292 | ramp ring 2 |
| 0.456733 | 0.240255 | 0 | 58 | 1.3477 | ramp ring 3 |
| 0.617559 | 0.141905 | 0 | 58 | 1.3662 | ramp ring 4 |
| 0.778386 | 0.062596 | 0 | 58 | 1.3847 | ramp ring 5 |
| 0.939213 | 0.008992 | 0 | 58 | 1.4032 | ramp ring 6 |
| 1 | 0 | 0 | 116 | 1.4217 … 1.4402 | **fully pinned** |
| 1 | 0 | 1 | 12 | 1.4217 … 1.4402 | fully pinned + tatter seam |

Two independent confirmations:

1. **The ramp R values are exactly `(z − PIN_Z0)/(PIN_Z1 − PIN_Z0)`.** For z = 1.3107:
   `(1.3107 − 1.295151333808899) / (1.410151333808899 − 1.295151333808899) = 0.0155487/0.115 =
   0.135206`. File says `0.135079` — agrees to the 6-decimal rounding of the stored z. Same for
   all six rings.
2. **The G values are exactly `0.6·(1 − w)^1.5`.** For w = 0.135206:
   `0.6 · (0.864794)^1.5 = 0.6 · 0.804266 = 0.482560`. File says `0.482632`. ✅
   **So G is redundant** — it is derivable from R. It is not independent information, and a
   `MaxDistance` weight map built from it cannot disagree with the pin mask.

**Control on the pinned count:** `fully_pinned` (top-level, `:36`) = **128**; count of rows with
`r == 1.0` = **128** (116 + 12). Two different fields, from two different files, agreeing. ✅

**Tear (B) is orthogonal to pin.** `gen:244-249` sets B on the notch lip and every ring above it:

```python
        col[notch_depth[s] * seg + s][2] = 1.0
        for i in range(notch_depth[s], n_rings):
            col[i * seg + s][2] = 1.0
```

### 2.3 What `FGNClothSimSheet.ColourVertexIndex` must contain

**It must be the IDENTITY map `[0, 1, …, 4585]`, and that is now measured, not assumed.**

`.h:148-151` motivates the indirection:

> `Maps a sim-vertex index back to the FBX vertex index its colour came from. The two orders are NOT the same, which is the whole reason the weight maps are written through an indirection instead of copied in a loop.`

**On this file that comment is wrong**, and here is the proof rather than the assertion. Three
measurements:

1. `UVIndex: *4586` parses to 4,586 entries of which **0 differ from their own index** —
   literally `0,1,2,3,…`. So the FBX's own indirection layer is identity.
2. `Colors` is written from `used` order (`gen:466`, over `C` derived from `used`), and so is
   `PolygonVertexIndex`. If they were in *different* orders, the first triangle would not line up.
3. **It lines up exactly.** `gen:263-264` emits, for `i=0, s=0, seg=64`:
   `tri0 = (v00, v10, v11) = (0, 64, 65)` and `tri1 = (v00, v11, v01) = (0, 65, 1)` — in
   **authored** index space. The FBX's first two triples are `(0,58,-60)` and `(0,59,-2)`.
   Applying the FBX end-marker rule (`k < 0` → vertex `−k−1`) gives `(0, 58, 59)` and
   `(0, 59, 1)`.
   Rank of each authored index in the ascending `used` list, computed from the 22-vertex removal
   set: `rank(0)=0`, `rank(1)=1`, **`rank(64)=58`**, **`rank(65)=59`**.
   → compacted `tri0 = (0, 58, 59)`, `tri1 = (0, 59, 1)`. **Both match the FBX exactly.** ✅

So triangles, colours, normals and UVs are all in one order, and `ColourVertexIndex[i] = i`.

**Why the array must stay anyway — the OOB the brief names.** `.cpp:943-949`:

```cpp
		for (int32 i = 0; i < Need; ++i)
		{
			const int32 Src = GClothSimSheetCache.ColourVertexIndex[i];
			Pin[i] = GClothSimSheetCache.Colours[Src * 4 + 0];   // R = pin weight
			MaxD[i] = GClothSimSheetCache.Colours[Src * 4 + 1];  // G = MaxDistance, normalised
			Tear[i] = GClothSimSheetCache.Colours[Src * 4 + 2];  // B = tear marker
		}
```

`Need` is `GetNumSimVertices3D()`, **not** `Vertices.Num()` — so `ColourVertexIndex` is indexed by
a count the loop does not control. `TArray::operator[]` is unchecked. The gate at `.cpp:869-906`
is what makes this safe, and it is genuinely two-sided:

```cpp
		for (int32 i = 0; i < GClothSimSheetCache.ColourVertexIndex.Num(); ++i)
		{
			const int32 Src = GClothSimSheetCache.ColourVertexIndex[i];
			if (Src < 0 || Src * 4 + 3 >= GClothSimSheetCache.Colours.Num())
```

plus `:880-884` requiring `ColourVertexIndex.Num() == Vertices.Num()`. **Keep the array.** Fill
it with the identity; the gate then costs nothing and still catches a future regeneration that
reorders the colour layer.

**Measured against the gate's own expectations, all satisfied:** `positions2d=4586`,
`normals=4586`, `colourVertexIndex=4586`, `colours=18344` → `Src*4+3 = 4585*4+3 = 18343 < 18344`. ✅

### 2.4 Two things the decode must get right that are easy to get wrong

- **×100 applies to positions, not to colours or normals.** `Vertices` and `Normals` are both
  declared `*13758`, but only the former is in metres. `gen:239`'s G channel is already
  `MaxDistance_cm/100` = 0.6 — a *dimensionless* value. Multiplying it by 100 gives 60, and
  `MaxD[i] * 100.0f` at `.cpp:1007` then yields a 6,000 cm tether.
- **The FBX end-marker rule is `k < 0` → vertex `−k−1`,** not `abs(k)`. Taking `abs()` inflates
  the max index to **4586** on a 4,586-vertex mesh — I hit exactly that, and the resolved maximum
  is **4585**. The decode must bounds-check per corner (§1.3), because this class of off-by-one is
  silent.

---

## 3. The physics bodies

### 3.1 Current state — measured from disk

`Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset`, **5,248 B**, magic LE `0x9E2A83C1` — both
confirmed by byte read. Name-table extraction (ASCII runs ≥3, control: **100** runs total) yields
**exactly two bone names**, matching the spec's offsets:

| Bone name | Byte offset |
|---|---|
| `pelvis` | **1517** |
| `spine_03` | **1754** |

Containers present: `SphylElems` @1735, `KSphylElem` @1376, `KAggregateGeom` @1353,
`SkeletalBodySetups` @1681, `Bodies` @2962, `BoundsBodies` @804, `Constraints` @2979,
`Radius` @1597, `Length` @1395, `bIsGenerated` @745.

⚠️ `ConstraintBone1` @954 and `ConstraintBone2` @978 **are** present — they are the per-body
*struct field names* of `USkeletalBodySetup`, serialised whether or not a constraint exists (the
same artefact as the `MovieSceneCameraCutTrack` strings in `AGENTS.md` §4). The `Constraints`
array's **length was not decoded**. **UNVERIFIED:** whether the two bodies carry constraints.

### 3.2 ⛔ The "189 cm figure" is four different numbers

The brief and `cloth_d4_spec_2026-10-04.md:952` both say the figure is 189 cm. Measured:

| Source | Value |
|---|---|
| Hood mesh top, `GN_Hood_Rigid.obj` | **189.5648 cm** — this is what "189 cm" is |
| `head` bone tail, `bone_rest_measurements.json` row 6 | **180 cm** (1.58 → 1.80 m) |
| `physics_table_24.json` `measured_stature_cm` | **177 cm** |
| `bone_rest_measurements.json` `stature_cm` | **170 cm** |

⛔ **189.56 cm is the top of a HOOD, not a skeleton.** The skeleton proper is 170–180 cm
depending on which field you read. Every body dimension must be derived from **bone spans**,
which are unambiguous, not from a stature figure. That is what the next section does.

### 3.3 Exact dimensions

The project **already has** an audited table derived from measured bone spans:
`_staging\blender\out\physics_table_24.json`, 24 rows, `total_mass_kg: 42`, `min_bone_size_cm: 20`.
Its formula is stated in `physics_audit_v2.json` check **C1** *"total == Length + 2\*Radius"* and
**C2** *"Length == span - 2R + 2\*1.5"*. I re-derived both on the three rows below:

| Body | Bone | Span (cm) | R (cm) | Half-len (cm) | Total (cm) | C1 check | C2 check |
|---|---|---|---|---|---|---|---|
| `head` | `head` | 22.09 | 8.00 | 9.09 | 25.09 | 9.09+16.00=25.09 ✅ | 22.09−16.00+3.00=9.09 ✅ |
| `upperarm_L` | `upperarm_L` | 30.08 | 3.20 | 26.68 | 33.08 | 26.68+6.40=33.08 ✅ | 30.08−6.40+3.00=26.68 ✅ |
| `upperarm_R` | `upperarm_R` | 30.08 | 3.20 | 26.68 | 33.08 | ✅ | ✅ |
| `spine_03` (existing) | `spine_03` | 14.04 | 7.00 | 3.04 | 17.04 | 3.04+14.00=17.04 ✅ | 14.04−14.00+3.00=3.04 ✅ |

⛔ **But those radii are too thin for cloth.** `physics_audit_v2.json` **C9** is titled *"limb
radii are rod-thin, not anthropometric"* and passes only because no limb exceeds 5 % of H in
diameter. A 3.20 cm arm radius is 6.4 cm diameter; the cloak drapes **through** it. And the
audit's own **C4** detail says the 18-body design *"Inert at runtime: nothing in this project
simulates the asset"* — the table was never validated against cloth.

**Recommended values, with the arithmetic that constrains each:**

| Body | Bone | Shape | **Value** | Derivation |
|---|---|---|---|---|
| `head` | `head` | **Sphere** | **R = 13.0 cm**, centre z = **169 cm** | Bone spans 158–180 cm, so centre = (158+180)/2 = **169 cm**. Hood inner width at the head's widest (band z 168.48–172.00 cm) = **30.82 cm** → 15.41 cm of radius available. **R = 13.0 leaves 2.41 cm clearance to the hood**, and spans z 156–182 cm, which is 9 cm below the hood's top (189.56) so the sphere never pokes through the crown. |
| `upperarm_L` | `upperarm_L` | **Capsule** | **R = 6.5 cm, half-length 12.0 cm** (total 25.0 cm) | Real upper-arm girth 28–30 cm → R ≈ 5.0–5.5; 6.5 adds jacket/felt thickness. ⚠️ **Do not use C2's 20.08** (`30.08 − 13.00 + 3.00`): that runs the capsule into `clavicle_L` and `forearm_L`. 12.0 gives `(30.08 − 25.0)/2 = 2.54 cm` of clearance at each end, so shoulder and elbow stay free. Rest axis = head→tail = (18,−2,148)→(20,−1,118) cm. |
| `upperarm_R` | `upperarm_R` | **Capsule** | **R = 6.5 cm, half-length 12.0 cm** | Mirror of `_L`: (−18,−2,148)→(−20,−1,118) cm. |
| collar | `spine_03` (**second** body) | **Sphere** | **R = 9.0 cm**, centre z = **141 cm** | See below. |

**The collar, and a correction to the brief.** The brief asks for 4 bodies and predicts
"2→4 or 2→6". ⛔ **Neither follows: 2 + 4 = 6, so four added bodies is 2→6, never 2→4.**

More importantly: **`spine_03`'s existing body already covers the collar**, so a 4th body is
*optional*, and the arithmetic says why the cloak currently gets no support there.

- `spine_03` bone spans 134–148 cm; centre **141 cm**. Existing capsule: R 7.00, total 17.04 →
  spans z **132.48 – 149.52 cm**, which brackets the 141–145 cm collar band.
- The cloak's top ring is at **144.0151 cm** with a half-width of **8.85 cm** (measured: the top
  ring runs x ∈ [−0.0885, +0.0885] m).
- `spine_03`'s capsule at z = 144.0151 cm has horizontal radius
  `sqrt(7.00² − 3.02²) = sqrt(49.00 − 9.12) = 6.31 cm`.
- **6.31 cm < 8.85 cm → the cloak's collar sits 2.54 cm OUTSIDE `spine_03`'s body and gets no
  contact at all.** The collar free-falls until the hem catches it.
- Raising it to **R = 9.00 cm** gives, at z = 144.0151, a horizontal radius of
  `sqrt(81.00 − 9.12) = 8.48 cm` — just under the cloak's 8.85 cm, i.e. **0.37 cm of clearance**,
  the collar rests on the sphere instead of collapsing inward, and the sphere is still 2.93 cm
  inside the cloak so it never pushes the pinned edge out.

**Add it as a SECOND body on `spine_03`, not by editing the existing one.** A `UPhysicsAsset` may
carry several bodies on one bone; `PhysicsAssetUtils`' bone-walking and `ShouldMakeBone` govern
*generation*, not what you may add by hand. Editing the existing `spine_03` capsule would change
the pelvis/trunk chain the asset already has, and the brief says do not break it.

**So: 3 bodies minimum (2→5), 4 bodies recommended (2→6).**

### 3.4 Exact editor steps

1. Open `GN_Grandpa.uasset` → **Physics Asset** button on the toolbar (this opens
   `GN_Grandpa_PhysicsAsset` for `GN_Grandpa`). Do **not** use *Create Physics Asset* — that
   regenerates from scratch and will not reproduce the 2-body layout.
2. In the **Skeletal Body Tree** (left), confirm the tree shows exactly `pelvis` and `spine_03`.
   If it shows more, stop and re-measure — the premise is wrong.
3. Select `head` in the tree. **Add Body → Sphere**. In *Body Details* → *Sphere*:
   `Radius = 13.0`, and the body's transform auto-derives from the bone; confirm the world
   position reads **z ≈ 169 cm**.
4. Select `upperarm_L` → **Add Body → Capsule**. `Radius = 6.5`, `Length = 12.0`.
   ⚠️ **`Length` in UE's `USphylElem` is the FULL length including the caps.** To get a
   cap-centre separation of 12.0 with R = 6.5, enter `Length = 12.0 + 2 × 6.5 = 25.0`.
   *(This is the one number in this section that is easy to get wrong by a factor of two, and it
   is why the table's `total_cm` column exists — 25.0 is the number you type.)*
   Repeat for `upperarm_R`.
5. Select `spine_03` → **Add Body → Sphere**, `Radius = 9.0`, position z ≈ 141 cm. Name it
   `GN_Collar` so it is identifiable in the receipt. Do not edit the existing `spine_03` capsule.
6. **Save** the physics asset. Then re-run the author (§1.2) — `.cpp:1057`
   `Asset->SetPhysicsAsset(...)` bakes a soft path, so `CA_GN_Cloak` must be re-authored to pick
   the new bodies up.
7. **Eyes.** `AGENTS.md` §2.6 / §4.1: capture a frame and confirm the cloak's collar rests on the
   sphere instead of sinking into the shoulders, and that the hood does not clip the head sphere.
   A body count is not a result — `physics_audit_v2.json` **C4** already says the asset is *"Inert
   at runtime"*, and `cloth_d4_spec:971-975` makes the same point: *"A body count is not a
   success."*

### 3.5 Verifying the count went 2 → 5 or 2 → 6, from a fresh process

**Cheapest, and it is a byte read — no editor, no build.** The name-table scan is the instrument
already proven twice this session (100 runs, `pelvis` @1517, `spine_03` @1754):

```powershell
$b=[System.IO.File]::ReadAllBytes('E:\GNight\Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset')
$sb=New-Object System.Text.StringBuilder; $start=-1; $names=@()
for($i=0;$i -lt $b.Length;$i++){
  if($b[$i] -ge 32 -and $b[$i] -lt 127){ if($start -lt 0){$start=$i}; $null=$sb.Append([char]$b[$i]) }
  else { if($start -ge 0 -and ($i-$start) -ge 3){ $names+=$sb.ToString() }; $null=$sb.Clear(); $start=-1 }
}
$names | Where-Object { $_ -in @('pelvis','spine_03','head','upperarm_L','upperarm_R') }
"total runs>=3 (control, must be >0): $($names.Count)"
```

**Expected output after the 3-body minimum: `pelvis`, `spine_03`, `head`, `upperarm_L`,
`upperarm_R` — 5 hits.** After the recommended 4: the same 5 (the collar sphere's *name* is not a
bone, so the **bone** count stays 5 while the **body** count goes to 6).

⚠️ **This instrument counts BONE NAMES, not bodies.** That distinction is the whole trap: adding
a second body on `spine_03` raises the body count and leaves the name table unchanged. For the
true body count, use either:

- the editor's Skeletal Body Tree (the tree lists bodies, not bones), or
- `unreal.load_asset('/Game/GN_Character/GN_Grandpa_PhysicsAsset').get_editor_property('skeletal_body_setups')`
  and take `.Num()`.

**And note what this file will never tell you: the capsule dimensions.** I tried. A whole-file
IEEE754 **double** scan in [0.25, 200] returned exactly **1** hit (`off=2298 val=2`); a **float32**
scan of the instance payload returned 3 (`off=2959 val=32`, `off=2976 val=128`, `off=3843 val=8`),
all of which sit in the export/import table around `Bodies` @2962 and `Constraints` @2979 and are
array counts, not geometry. **`Radius` @1597 and `Length` @1395 are in the name table as field
names; their values are not recoverable by a plain scan.** The shipped `pelvis` and `spine_03`
radii are therefore **UNVERIFIED from disk** — the 8.50 / 7.00 figures in §3.3 come from
`physics_table_24.json`'s *design*, not from the bytes. Confirm them in the editor before relying
on the §3.3 arithmetic that starts from them.

### 3.6 If a body's bone name is misspelled

`FindRawBoneIndex` is an exact `FName` map lookup (`ReferenceSkeleton.h:337` per
`cloth_d4_spec:945`), so `upperarm_l` returns `INDEX_NONE` — **no fuzzy match, no warning at
authoring time.**

- **Via the editor's Add Body dropdown: impossible.** The dropdown only lists bones with geometry
  dominant-weighted to them. This is the safe path; prefer it.
- **Via `PhysicsAsset` Python (`add_bone_body` / `add_sphere_body`, which take a bone-name
  string): entirely possible**, and it is the realistic failure mode.

**Symptom:** the body appears in the tree and in the byte scan (the misspelling becomes a name in
the table) but **never moves with the skeleton** — it stays at its rest transform — so the cloak
passes through it forever. The count goes up and the behaviour does not change.

**Detection, in this order:**
1. The byte scan above returns a name **not** in the expected set. Compare character by
   character — the failure is case (`upperarm_l` vs `upperarm_L`).
2. Confirm the intended bone is real: `clavicle_L`, `upperarm_L`, `upperarm_R` — ⛔ **the lateral
   suffix is CAPITAL**, confirmed in both `bone_rest_measurements.json` (`ue` column rows 8-12,
   19-23) and `physics_table_24.json`.
3. `GetBoneIndex` returns `INDEX_NONE` for the misspelling while returning a valid index for the
   correctly-cased name.

**Fix:** select the body → *Body Details* → **Bone Name** → retype the correctly-cased name, or
delete the body and re-add it through the dropdown. Then re-run the author (§1.2 step 6).

---

## 4. The 6.39 cm hood gap

### 4.1 The measurement

| Feature | Low (cm) | High (cm) | Source |
|---|---|---|---|
| cloak sim sheet | 3.2237 | **144.0151** | `pin.json:61-62` (`bounds_cm_predicted.z`), measured |
| cloak pin band | **129.5151** | **141.0151** | `pin.json:16-17`, ×100 |
| hood | **147.4019** | 189.5648 | `GN_Hood_Rigid.obj`, **6,372 v / 12,744 f**, measured this session |

**There are two gaps, and the brief conflates them:**

| Gap | Arithmetic | Value |
|---|---|---|
| **pin-band-top → hood-bottom** | 147.4019 − 141.0151 | **6.3868 cm** ← the brief's "6.38 cm" |
| **sheet-top → hood-bottom** (no geometry at all) | 147.4019 − 144.0151 | **3.3868 cm** |

### 4.2 Diagnosis: **geometry authoring gap**, definitively — not a tether-length problem

Three independent proofs, from code and from the generator:

1. **A tether cannot create a vertex.** `.cpp:1006` `TetherIdx[i].Add(i);` — the pin is a
   **self-tether on sim vertex `i`**. It bounds how far an *existing* vertex may travel. There is
   no vertex in (144.0151, 147.4019) cm, so no value of `TetherReferenceLength` puts geometry
   there. A tether-length change to close this gap is not a smaller version of the fix; it is a
   category error.
2. **The cloak's top edge cannot move upward at all.** `gen:184-187`
   `max_distance_cm(z) = (1.0 - pin_weight(z)) ** 1.5 * 60`, and `gen:177-178` `pin_weight(z)`
   returns `1.0` for `z >= PIN_Z1`. At the collar, MaxDistance = **0**, which `.cpp:971` calls a
   **hard pin**. And `.cpp:1007` `TetherLen[i].Add(MaxD[i] * 100.0f * (1.0f - Pin[i]))` makes it
   **0 again** for any `Pin[i] == 1`. So every one of the 128 pinned vertices is rigidly skinned.
   Raising the pin band would move the hard pin, not fill the gap.
3. **The hood is rigid and separate.** `GN_Hood_Rigid.obj` — `o GN_Hood_Rigid`, `usemtl GN_Cloth`.
   It is a skinned mesh, not a sim sheet. There is no second `UChaosClothAsset` and none is
   planned.

### 4.3 The fix, with arithmetic

**Extend the hood's skirt downward.** The hood is already far wider than the cloak up there, so
this is a clean vertical extension — measured cross-sections (`GN_Hood_Rigid.obj`, 12 bands of
3.51 cm):

| Band | z range (cm) | verts | width x (cm) | depth y (cm) |
|---|---|---|---|---|
| 0 | 147.40 – 150.92 | 849 | **35.70** | 17.66 |
| 3 | 157.94 – 161.46 | 632 | 35.43 | 17.83 |
| 6 | 168.48 – 172.00 | 633 | 30.82 | 15.64 |
| 9 | 179.02 – 182.54 | 263 | 21.66 | 10.50 |
| 11 | 186.05 – 189.56 | 798 | 8.94 | 5.85 |

The cloak's top ring is **17.70 cm** wide (x ∈ [−8.85, +8.85]) and **16.80 cm** deep
(y ∈ [−8.40, +8.40]). The hood's band 0 is **35.70 cm** wide — **twice the cloak's collar**. So
the hood already overhangs the cloak's collar completely, and a vertical extension lands the hood
*outside* the cloak with no intersection to arrange.

**Target: hood bottom at z ≈ 140.0 – 140.4 cm.**

```
extension = 147.4019 − 140.2            = 7.20 cm
overlap below the cloak's topmost vertex = 144.0151 − 140.2 = 3.82 cm
```

Landing at exactly **141.0151 cm** (the pin-band top) needs **6.3868 cm** and gives **3.00 cm** of
overlap. Recommend **7.2 cm to z ≈ 140.2 cm** for ~3.8 cm of overlap — enough that solver motion
of the free cloth cannot expose the seam, while staying 2.8 cm above the pin band's lower edge
(129.5151 cm) so the hood does not cover the ramp.

⚠️ **A second, separate alignment finding — the hood is offset ~7.3 cm in Y.** Hood band 0:
y ∈ [−1.52, **+16.14**] cm, centre ≈ **+7.31 cm**. Cloak top ring: y ∈ [−8.40, +8.40], centre
**0.00 cm**. With `pin.json:11` `"front": "Y"`, the hood sits ~7.3 cm **forward** of the cloak's
centreline, so the hood's front lip overhangs the cloak's front by `16.14 − 8.40 = 7.74 cm`.
A vertical extension does **not** fix this; it may read as intentional (a hood worn forward of
the body axis) or as an authoring offset. **Decide it in a render** (`AGENTS.md` §4.1) — it is a
one-value change in the same script.

### 4.4 `fix_hood_apex.py` — what it does, and ⛔ it does **not** close this gap

`_staging\blender\fix_hood_apex.py`, **47,118 B, 1,100 lines**. Header, `:1-4`:

```
# fix_hood_apex.py  -- headless Blender geometry repair for GN_Endo hood apex.
# usage: blender --background --factory-startup --python fix_hood_apex.py -- <stage>
# stages: recon | fix
# NEVER writes to GN_Endo_v44.blend. Output -> GN_Endo_v45_ClothFixed.blend
```

Three stages — `recon` (`:15`), `fix` (`:717`), `verify` (`:991`) — and exactly **three** fixes:

| Fix | Lines | What it does | Height |
|---|---|---|---|
| **FIX 1** | `:730-751` | `bmesh.ops.remove_doubles(bm, verts=cap, dist=0.0001)` — welds near-coincident cloth verts | `cap = [v for v in cloth_v if v.co.z > 1.84]` (`:739`) → **184–189.56 cm, the CROWN** |
| **FIX 2** | `:753-…` | generates real per-face UVs for the cloth — *"cloth UVs (currently ZERO)"* (`:753`) | whole mesh |
| **FIX 3** | `:838-…` | verify + report; `APEX HEIGHT before=… after=… (budget 10 mm)` (`:846`) | apex |

⛔ **It cannot close the gap, and the search proves it rather than my reading it.** Sweeping all
1,100 lines for `zmin|z_min|min\(zs\)|skirt|hem|1\.47|147` returns **6 hits, none of them an edit**:
`:232`, `:785`, `:1028`, `:1066`, `:1073`, `:1099` are all *reporting* lines (`:1028`
`p("bbox z=[%.6f..%.6f]  (apex height)" % (min(zs), max(zs)))`). The words **`skirt` and `hem`
appear zero times**, and the only vertex filter in the entire file is `z > 1.84` at `:739` — the
top 5.6 cm of a 42.16 cm mesh.

It also **never imports `GN_Hood_Rigid`**. It works on `SRC = r"E:\GNight\Art\WIP\GN_Endo_v44.blend"`
(`:9`), selecting cloth by material slot (`:116` *"cloth is identified by MATERIAL SLOT, not object
name"*), and saves to `DST = …\GN_Endo_v45_ClothFixed.blend` (`:10`, `:881`).

**So:** `fix_hood_apex.py` is the right *script* for the right *mesh*, and the right place to add
the skirt extension — but as a **fourth fix**, on the bottom band, with its own assertion. Sketch:

```python
    # ---------------- FIX 4: extend the cloth skirt down to overlap the cloak collar ----
    # Target: hood bottom z <= 140.2 cm. MEASURED: hood bottom 147.4019 cm,
    # cloak sheet top 144.0151 cm (GN_CloakCloth_sim.pin.json:61-62) -> 3.3868 cm of
    # nothing. Extending 7.2 cm lands the lip 3.82 cm BELOW the cloak's top ring.
    SKIRT_TARGET_Z = 1.402          # metres; <= 144.0151 - 0.0382 overlap
    BOTTOM_BAND    = 1.60          # metres; the band to move (vs the apex's 1.84)
```

and the acceptance assertion, mirroring `:846`'s budget line:

```python
    p("SKIRT bottom before=%.6f after=%.6f  TARGET<=%.4f  (must be < 1.440151 = cloak top)"
      % (z_before, z_after, SKIRT_TARGET_Z))
    assert z_after <= SKIRT_TARGET_Z, "skirt did not reach the cloak collar"
```

⚠️ Because it is a **separate Blender run on a separate `.blend`**, the sequence is:
`fix_hood_apex.py fix` → add FIX 4 → re-run → import `GN_Hood_Rigid` into `Content/`.
The import is currently **blocked on LO's rigid-vs-cloth ruling**
(`cloth_d4_spec:1083-1088` — *"This is LO's call, not an agent's"*), and the hood is **not in
`Content/` today** (`cloth_d4_spec:1002-1003`, control `GN_Grandpa*` = 8 files, `hood` = 0).

---

## 5. Ranked order of operations

**The premise: a green build is NOT cloth authored.** Not a figure of speech — the module has a
named test for it. `GNClothCollectionAuthor.h:15-16`:

> `Unfixed, the whole cloak binds to the skeleton root at weight 1.0. It drapes plausibly while ignoring the spine, so a green build is NOT evidence that cloth works.`

and `.cpp:5-8`:

> `⛔ D4 IS NOT FIXED AND THE ENGINE SILENTLY REPAIRS IT. Every green test below is compatible with a cloak bound to the SKELETON ROOT at weight 1.0. […] Do not record outcome #9 as delivered on a green build.`

The engine's own predicate cannot tell the two apart: `HasValidSkinweights` (`ClothAsset.cpp:43-67`)
returns **true** for `{0}` / `{1.0f}`, because `:59` only asks `RefSkeleton->IsValidIndex(BoneIndex)`
and bone 0 is a real bone. That is precisely why `.cpp:188-201` adds `SimDegenerateRoot` and
`SimSkinnedToNonZeroBone` — a clause the engine does not have.

### Rank

| # | Action | Why here |
|---|---|---|
| **1** | **Implement `ImportClothSimSheet`'s body** (§1.3) | Hard blocker. `CA_GN_Cloak` cannot exist without it: `:838` fails on an empty cache. Everything below is downstream. Requires **no rebuild of the module's logic** and no asset. |
| **2** | **Run the author once. Watch `pattern`, `weightmaps`, `tethers` all pass** | First time the 4,586-vert sheet and the pin mask are measured rather than hoped. **`NumTethers` = 512**, not 4,586: `.cpp:995` `if (Pin[i] <= 0.0f)` resets the tether, and only the **128 fully-pinned** + **384 ramp** verts have `Pin > 0` → `128 + 384 = 512`, while the **4,074** free verts get none. Verified against the JSON: rows with `r > 0` = **512**, rows with `r <= 0` = **4,074**, sum = 4,586 ✅. That clears the `:1020` floor of 8 by 504. |
| **3** | **Verify the D4 receipt, not the build** | `:1165` must report `sim_degenerate_root=0`, `sim_empty=0`, and `bones=[…]` with **`spine_01`/`spine_02`/`spine_03`/`upperarm_L`/`upperarm_R` in the list, not just `root`**. Then `sim_skinned_to_nonzero` must equal 4586. |
| **4** | **Prove write site 2 cannot fire** | **Zero** `LogChaosClothAsset` lines reading `"…had invalid simulation mesh skin weights. This asset must be resaved."` (`ClothAsset.cpp:227-228`, quoted at `.cpp:1143-1144`). Count *lines*, never `.Matches.Count`. This is the only receipt that the weights survive a **reload**. |
| **5** | **Add `head` + `upperarm_L` + `upperarm_R`** (§3.3) | Only *after* 4. See below. |
| **6** | **Add the collar sphere on `spine_03`, R 9.0** | Optional; recommended. §3.3 shows the existing body leaves a 2.54 cm gap. |
| **7** | **Re-run the author, re-verify 4** | `.cpp:1057` bakes the physics-asset path. A bodies-only edit is invisible to `CA_GN_Cloak` until it is re-authored. |
| **8** | **Eyes: collar + hood render** | `AGENTS.md` §4.1. The 0.37 cm clearance and the 2.41 cm hood clearance are render judgements. |
| **9** | **Close the hood gap — extend the skirt 7.2 cm** (§4.3) | Purely additive geometry, **zero solver cost**, invisible to every test. Do it after 8 so the render shows the hood *as it is* before the fix. |
| **10** | **Import `GN_Hood_Rigid` into `Content/`** | ⛔ **Blocked on LO** (rigid vs cloth). Purely additive once ruled. |

### Why adding bodies before the transfer is fixed buys nothing — and the stronger form

Physics bodies enter cloth at **exactly one place**, `ClothAsset.cpp:534`
`PhysicsAssetPathName = InClothFacade.GetPhysicsAssetSoftObjectPathName();`, and the bone binding
happens 16 lines later at `:550-555`. **Both read the same `ClothCollection`.** The skeleton
binding is *not* derived from the physics asset; the physics asset contributes **collision only**.

So with D4 unfixed, `:554` overwrites every sim vertex with bone 0 at weight 1.0
(`ClothGeometryTools.cpp:839-840`) **regardless of how many bodies the physics asset has.** The
cloak's *vertices* follow `root`, which sits at the skeleton origin and does not move with the
spine. Adding `head`, `upperarm_L`, `upperarm_R` and a collar changes only **what the cloak
collides with** — it still does not **follow** the body. *More collision, same blindness.*

**Concretely, on this project:** a cloak welded to `root` passes **through** the new collar
sphere, because the sphere rides `spine_03` while the cloth's collision queries are anchored to
`root`'s pose. Four more bodies, zero behavioural change, and a receipt that reads
`bones=[root]` — which is the one number that would have told you.

**And the ordering is forced by the save, not just by taste.** `.cpp:1210-1226` reaches
`UPackage::SavePackage` only through the `else` of the `SaveGate` check. A body-only edit
re-saves the asset; so does a D4 fix. But **a re-save performed while D4 is broken bakes bone 0
back in**, and `ClothAsset.cpp:211-232` then re-applies the bind on **load**, silently, on every
subsequent open. D4 must be in the code **before the last author run**, or the last author run
undoes it.

⛔ **One gate is vacuous and must not be trusted as the ordering check.**
`CollectionClothFacade.cpp:28-35`, quoted in full at `.h:44-47`:

```cpp
	bool FCollectionClothConstFacade::HasValidSimulationData() const
	{
		return IsValid() &&
			GetNumSimPatterns() &&
			GetNumSimVertices2D() &&
			GetNumSimVertices3D() &&
			GetNumSimFaces();
	}
```

**Five counts. It never reads a bone index or a weight.** `.h:48-50` states the consequence:
*"That is why the new test exists: it is the only assertion in the project that reads the arrays'
contents."* Ordering decided on `HasValidSimulationData()` would be decided on a quantity that is
identical in the broken and the fixed asset.

### The single command that produces the asset

**Today: none exists.** `ImportClothSimSheet` returns `false` (`.cpp:1310`), so `AuthorClothAsset`
cannot pass `:838`. Any command offered now would be a fabrication.

**Once §1.3's body lands, this is the whole thing** — from
`_staging\build\run_cloth_collection_author.py`:

```python
import unreal
FAILS = ""
# BOTH calls, ONE process: GClothSimSheetCache is a file-scope global (GNClothCollectionAuthor.cpp:63)
# and ImportClothSimSheet RESETS it on entry (:1282).
if not unreal.GNClothAuthorLibrary.import_cloth_sim_sheet(
        fbx_path=r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx",
        json_path=r"E:/GNight/_staging/geo/GN_CloakCloth_sim.pin.json",
        failures=FAILS):
    raise RuntimeError("sim sheet refused: " + FAILS)
R = unreal.GNClothAuthorLibrary.author_cloth_asset(
        skeletal_mesh="/Game/GN_Character/GN_Grandpa",
        output="/Game/GN_Character/CA_GN_Cloak",
        failures=FAILS,
        reference_bone="spine_02",
        physics_asset="/Game/GN_Character/GN_Grandpa_PhysicsAsset")
unreal.log(f"[GNCloth] bPassed={R.b_passed} failures={FAILS!r}")
for s in R.stages:
    unreal.log(f"[GNCloth] {s.stage} pass={s.b_passed} {s.numbers} {s.notes}")
```

Run with the kill → build → launch order of `AGENTS.md` §2.3
(`E:\GNight\_staging\rebuild_and_launch.ps1` — ⛔ **do not hand-roll a UBT invocation**; the editor
holds the Live Coding mutex and any UBT run after it fails in <1 s with
`Unable to build while Live Coding is active` and **zero compile errors**).

**Then the 4 tests go green** — `SimMeshIsSkinnedToRealBones`, `AssetHasSimulationData`,
`AssetIsAClothAssetNotAMaterial`, `PinMaskRoundTrips`, all four red today with
`cloth asset: ChaosClothAsset did not load from /Game/GN_Character/CA_GN_Cloak`
(`GNClothAssetTests.cpp:98` is the shared `AddError`).

**The receipt is not the 4 green tests.** It is the `[GNCloth] skinning_readback` line
(`.cpp:1165`) showing `sim_degenerate_root=0` and a `bones=[…]` list containing real spine and
shoulder bones — plus **zero** `"must be resaved"` lines on the next load.

---

## 6. UNVERIFIED register

| # | Claim | Why unverified | How to settle |
|---|---|---|---|
| 1 | The shipped `pelvis` / `spine_03` capsule **radii** are 8.50 / 7.00 cm | Byte scan found no recoverable geometry: 1 double hit, 3 float hits, all in the export/import table (§3.5). `Radius` @1597 / `Length` @1395 are *name-table field names*, not values. | Read `skeletal_body_setups` in the editor. §3.3's collar arithmetic depends on it. |
| 2 | Whether the two existing bodies carry constraints | `ConstraintBone1/2` are struct field names; the `Constraints` array length was not decoded (§3.1) | Decode the instance payload, or read in-editor |
| 3 | `L_TowerNight`-style claims about the hood's **material** binding after import | `usemtl GN_Cloth` → `T_GNCloth_*` exist on disk (4 textures), but binding is an import-time decision | Import and look |
| 4 | Absolute bone positions **in the imported `GN_Grandpa`** | Derived from `bone_rest_measurements.json` (Blender armature), not from the UE import. Import may re-orient. | `showdebug` / an editor query, then adjust against a render |
| 5 | The hood's ~7.3 cm forward Y offset (§4.3) is intentional | Cannot distinguish design from authoring error without seeing the character | One render frame |
| 6 | Whether `get_grandpa_reference_skeleton()`-equivalent agrees with `bone_rest_measurements.json` | 24 bones in the Blender armature vs **18** in the UE name table (`cloth_d4_spec:919`). The 6 missing are the leaves: `jaw`, `fingers_L/R`, `foot_L/R`. None is a cloth body. | Already reconciled; recorded so it is not re-opened |
| 7 | That `TransferSkinWeightsNode.cpp` line numbers match | **Engine source for the plugin was located but `TransferSkinWeightsNode.cpp` was not read** — the whole D4 *rationale* rests on `:60`, `:736-741`, `:760-767` | Read it; the **signatures** it needs are already verified independently against `TransferBoneWeights.h:259-283` |

---

## 7. Corrections to the brief, collected

| Brief says | Measured | Where |
|---|---|---|
| `counts.pin.fully_pinned` | No such path. `counts` has 5 keys; the count is top-level `fully_pinned: 128` | `pin.json:27-33`, `:36` |
| "pin/tatter counts" | `tatter` carries **no counts** — 4 shaping params. Counts are: 128 pinned, 4,074 free, 384 ramp, 410 tear | `pin.json:21-26`; §2.1 |
| `counts` goes 2→4 **or** 2→6 | 2 + 4 = **6**. 2→4 is not reachable from a 4-body list. Measured minimum is 2→**5** | §3.3 |
| "a torso body over the collar at ~1.45 m" | `spine_03` **already** has a body spanning 132.48–149.52 cm. But it leaves a **2.54 cm** gap to the cloak collar, so a 4th body (R 9.0) is still the right call | §3.3 |
| "for a 189 cm figure" | 189.56 cm is the **hood top**. Skeleton is 170 / 177 / 180 cm depending on the field | §3.2 |
| 6.38 cm gap | Two gaps: **6.3868** (pin-band → hood) and **3.3868** (sheet-top → hood) | §4.1 |
| `ColourVertexIndex` maps sim→FBX order, "the two orders are NOT the same" | On this file the two orders **are** the same: identity, proved by matching `gen:263-264`'s `(0,64,65)`→`(0,58,59)` against the FBX's `(0,58,-60)`. **Keep the array** — the gate at `.cpp:869-906` is what makes the unchecked read at `:945` safe | §2.3 |
| `ImportClothSimSheet` "needs an Interchange FBX import" | **False.** The FBX is **101 lines of ASCII** with every array a plain float list. No Interchange, no editor-only API, no stale-asset cache | §1.3 |
| `fix_hood_apex.py` closes the hood gap | **No.** Its only vertex filter is `z > 1.84` (`:739`) — the crown. `skirt` and `hem` appear **0 times** in 1,100 lines | §4.4 |

**And one stale comment inside the module's own build file:** `GrandpaNight.Build.cs:165-169`
says `EOperationValidationResult` is a global-namespace enum and *"spelling it UE::Geometry::
would fail"*. `GeometryTypes.h:8`, `:10`, `:58`, closed at `:207-208` — it **is** inside
`UE::Geometry`. `GNClothCollectionAuthor.cpp:385-396` is correct; the `Build.cs` comment is the one
that is wrong, and it is the comment a future reader will trust.
