# Cloth influence confinement — `FTransferBoneWeights`, the hem question, and what the right knob is

**Lane:** read-only analysis. **Date:** 2026-10-04.
**Subject:** `SimMeshIsSkinnedToRealBones` failing with `249 real bones outside the cloak set`.
**Verdict up front:** ⛔ **`SearchRadius` is the wrong knob, and the brief's stated root cause is factually wrong about the mechanism.** The recommended fix is a post-transfer bone allow-list with renormalisation, **plus** a correction to the test's allow-list for `pelvis`. Neither of those is "widen the assertion to shrink the number" — one confines the product, the other fixes an unargued exclusion.

---

## 0. Provenance of every number in this document

Nothing below is inherited from a brief. Two line-number citations handed to me were **wrong** and are corrected here; two more were right. Line counts use `[System.IO.File]::ReadAllLines`, never `Measure-Object -Line`.

| Given in the brief | Re-derived | Verdict |
|---|---|---|
| `TransferBodySkinWeightsToCloth` at `:387` | `GNClothCollectionAuthor.cpp:449` | ⛔ **WRONG** (drifted +62) |
| stage `[7.5]` at `:1048` | `GNClothCollectionAuthor.cpp:1246` (banner), call at `:1273` | ⛔ **WRONG** (drifted) |
| `SearchRadius` left at `-1` default at `:512` | `GNClothCollectionAuthor.cpp:541` is the comment; the value is never assigned, so it is the `TransferBoneWeights.h:133` default | ⚠️ **value right, line wrong** |
| figure ~189 cm | `bone_rest_measurements.json:6` `"stature_cm": 170.0` | ⛔ **WRONG** — the file says 170 |
| `249 real bones outside the cloak set` | confirmed, 5 independent logs (§5) | ✅ CONFIRMED |

### 0.1 ⛔ The engine files are NOT under `Engine\Source` — a search of `Engine\Source` alone finds nothing

The brief directs citations to `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`. `FTransferBoneWeights` is **not there**. A recursive `-Filter "TransferBoneWeights.*"` over `Engine\Source` returns **zero** files, and the only `GeometryProcessing*` directory under `Engine\Source` is `Developer\GeometryProcessingInterfaces`, which is an unrelated editor-interfaces module.

The real locations, found by a full-tree search of `UE_5.8`:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\GeometryProcessing\Source\DynamicMesh\Public\Operations\TransferBoneWeights.h      (303 lines)
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\GeometryProcessing\Source\DynamicMesh\Private\Operations\TransferBoneWeights.cpp    (769 lines)
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAssetDataflowNodes\Source\ChaosClothAssetDataflowNodes\Private\ChaosClothAsset\TransferSkinWeightsNode.cpp  (1040 lines)
```

**This matters beyond pedantry:** in UE 5.x `GeometryProcessing` moved from a runtime module to the `Runtime\GeometryProcessing` **plugin**. Any lane that greps `Engine\Source` will conclude "the operator is unavailable, UNVERIFIED" and stop. The file is present and readable. **Cite the plugin path.**

---

## 1. `FTransferBoneWeights` in full

### 1.1 The class, and every knob that matters

`TransferBoneWeights.h:90` — `class FTransferBoneWeights`. Full public surface, with the members this question turns on:

```cpp
// TransferBoneWeights.h:111
FProgressCancel* Progress = nullptr;
// :114
bool bUseParallel = true;
// :117
ETransferBoneWeightsMethod TransferMethod = ETransferBoneWeightsMethod::ClosestPointOnSurface;
// :120
FTransformSRT3d TargetToWorld = FTransformSRT3d::Identity();
// :126
bool bIgnoreBoneAttributes = false;
```

The two the brief asks about:

```cpp
// TransferBoneWeights.h:132-133
	/**  Radius for searching the closest point. If negative, all points are considered. */
	double SearchRadius = -1;

// TransferBoneWeights.h:135-139
	/** 
	 * Maximum angle (in radians) difference between target and source point normals to be considred a match. 
	 * If negative, normals are ignored.
	 */
	double NormalThreshold = -1;
```

```cpp
// TransferBoneWeights.h:157-161
	/** 
	 * During the transfer, only use this number of influences per vertex. Prune the excess with the smallest influences 
	 * and re-normalize. 
	 */
	int32 MaxNumInfluences = UE::AnimationCore::MaxInlineBoneWeightCount;
```

⛔ **The doc comment at `:132` is the whole answer, and it is one clause long: "Radius for searching the closest point."** The radius is measured from the **query point to the closest point on the source mesh's surface** — not to a bone, not to a body region, not to a candidate bone set. `SearchRadius` is a **surface-proximity accept/reject gate**, and nothing else.

### 1.2 `-1` semantics, legal range, units, and interaction with `MaxNumInfluences`

| Question | Answer, with citation |
|---|---|
| What does `-1` mean? | "If negative, all points are considered" (`:132`). Any negative value takes the same branch. |
| Legal range | Any `double`. Negative = gate disabled. Non-negative = enabled. There is no clamping and no validation of it — `Validate()` (`.cpp:152-181`) never reads `SearchRadius` or `NormalThreshold`. |
| Is it cm? | **Yes.** `TransferSkinWeightsNode.cpp:435`: `TransferBoneWeights.SearchRadius = TransferSettings.RadiusPercentage * TargetDynamicMesh.GetBounds().DiagonalLength();` — `FDynamicMesh3` local space is UE units (cm) and `DiagonalLength()` is a cm length. The engine's own idiom is a **fraction of the target's bounding-box diagonal**, not an absolute cm constant. |
| Interaction with `MaxNumInfluences` | **None.** `MaxNumInfluences` is consumed only inside `InterpolateBoneWeights` (`.cpp:54` `BlendSettings.SetMaxWeightCount(MaxNumInfluences)` and `:59` `OutWeights.Renormalize(BlendSettings)`), which runs **after** the radius gate has already passed (`.cpp:660` and `:699`). The radius decides *whether* a vertex gets weights; the influence count decides *how many* it keeps. They never interact. |

⛔ **Correction to a citation in the product source.** `GNClothCollectionAuthor.cpp:541-542` reads:

> `// SearchRadius / NormalThreshold stay at their -1 defaults (TransferBoneWeights.h:133`
> `// and :141) = "consider every point, ignore normals".`

`:133` is correct. **`:141` is wrong** — `:141` opens the doc comment for `LayeredMeshSupport`; `NormalThreshold` is declared at **`:139`**. Two lines of drift. Harmless, but it is the kind of drift that becomes a wrong pointer later.

### 1.3 `TransferWeightsToPoint` — signature, body, and how it picks bones

Two overloads.

The primary one, `TransferBoneWeights.h:259-262`:

```cpp
	UE_API virtual bool TransferWeightsToPoint(UE::AnimationCore::FBoneWeights& OutWeights, 
									const FVector3d& InPoint, 
									const TMap<FName, uint16>* TargetBoneToIndex = nullptr,
									const FVector3f& InNormal = FVector3f::Zero());
```

The typed one the project actually calls, `TransferBoneWeights.h:279-284` — and note `uint16` in the map type, which is why `GNClothCollectionAuthor.cpp:478` must declare `TMap<FName, uint16>`:

```cpp
	template<typename BoneIndexType, typename BoneFloatWeightType, typename PosVectorType,  typename NormalVectorType = float>
	bool TransferWeightsToPoint(TArray<BoneIndexType>& OutBones,
								TArray<BoneFloatWeightType>& OutWeights,
								const UE::Math::TVector<PosVectorType>& InPoint,
								const TMap<FName, uint16>* TargetBoneToIndex = nullptr,
								const UE::Math::TVector<NormalVectorType>& InNormal = UE::Math::TVector<NormalVectorType>::Zero());
```

Its definition, `.cpp:633-708`. **This is the decisive function in the whole investigation**, so it is quoted in the order that matters:

```cpp
// .cpp:640-646  -- STEP 1: nearest triangle, UNCONDITIONAL. No radius involved.
	// Find the containing triangle and the barycentric coordinates of the closest point
	int32 TriID; 
	FVector3d Bary;
	if (!FindClosestPointOnSourceSurface(InPoint, TargetToWorld, TriID, Bary))
	{
		return false;
	}
```

```cpp
// .cpp:657-661  -- STEP 2: the -1 fast path
	if (SearchRadius < 0 && NormalThreshold < 0)
	{
		// If the radius and normals are ignored, simply interpolate the weights and return the result
		TransferBoneWeightsLocals::InterpolateBoneWeights(OutWeights, TriVertex, BaryF, SourceSkinWeights, MaxNumInfluences, SourceBoneNames, TargetBoneToIndex);
	}
```

```cpp
// .cpp:662-669  -- STEP 3: the finite-radius gate, applied to the ALREADY-CHOSEN triangle
	else
	{
		bool bPassedRadiusCheck = true;
		if (SearchRadius >= 0)
		{
			const FVector3d MatchedPoint = SourceMesh->GetTriBaryPoint(TriID, Bary[0], Bary[1], Bary[2]);
			bPassedRadiusCheck = (InPoint - MatchedPoint).Length() <= SearchRadius;
		}
```

```cpp
// .cpp:697-707  -- STEP 4: accept/reject, then return
		if (bPassedRadiusCheck && bPassedNormalsCheck)
		{
			TransferBoneWeightsLocals::InterpolateBoneWeights(OutWeights, TriVertex, BaryF, SourceSkinWeights, MaxNumInfluences, SourceBoneNames, TargetBoneToIndex);
		}
		else
		{
			return false;
		}
	}

	return true;
```

### 1.4 ⛔ How it selects candidate bones — and why that settles the question

**There is no nearest-bone search.** The bone a vertex receives is determined entirely by **which body triangle `FindNearestTriangle` returned**, and then by **barycentric blending of that one triangle's three vertices' existing weights**:

`.cpp:47-55` inside `InterpolateBoneWeights`:

```cpp
		Attribute->GetValue(TriVertices[0], Weight1);
		Attribute->GetValue(TriVertices[1], Weight2);
		Attribute->GetValue(TriVertices[2], Weight3);
		...
		OutWeights = FBoneWeights::Blend(Weight1, Weight2, Weight3, Bary[0], Bary[1], Bary[2], BlendSettings);
```

⛔ **The brief's root-cause sentence is therefore wrong in its mechanism.** It says: *"`SearchRadius` is left at its `-1` default, so the nearest-bone search samples the whole body."* There is no nearest-bone search, and `-1` is not what causes the legs to be sampled. The legs are sampled because **the cloak physically surrounds the legs and the nearest body triangle to a hem vertex is a leg triangle.** `-1` is a *correct* setting for this operator on this asset — the product's own comment at `GNClothCollectionAuthor.cpp:541-544` argues exactly that, and the argument holds.

The consequence is a proof, and it needs no geometry:

> **Proposition.** The set of bones that can appear in the output is invariant under `SearchRadius`.
>
> **Proof.** `FindClosestPointOnSourceSurface` is called at `.cpp:643`, **before** any radius test, and is not itself radius-aware — `FindNearestTriangle` (`.cpp:745`/`:749`) takes no radius argument. `SearchRadius` is read only at `.cpp:665`, where it measures `InPoint` to a point on the triangle that `:643` has already chosen, and the only thing it can do is drive the `return false` at `:703`. Lowering `SearchRadius` therefore **removes matches; it can never substitute a different bone.** ∎

⛔ **So `SearchRadius` cannot do the job the brief asks it to do, at any value.** §3 turns that into numbers.

---

## 2. The selection loop, and the `OutBones` contract

### 2.1 Order of operations

The loop is not a "filter by radius, then weight, then influence count" pipeline. It is:

1. **Nearest triangle** — `.cpp:643` → `FindNearestTriangle` (`.cpp:745`), then `TriangleDistance` (`.cpp:757`) and `BarycentricCoords` (`.cpp:761`). No radius, no weight, no influence count.
2. **Radius / normal gate** — `.cpp:665-668` / `:672-694`. Pure accept/reject on the already-chosen triangle.
3. **Barycentric blend of 3 vertices** — `.cpp:55`.
4. **Prune to `MaxNumInfluences`, renormalise** — `.cpp:54` and `:59`.
5. **Re-index by bone NAME** — `.cpp:62-106`.
6. **Root-bone fallback if nothing mapped** — `.cpp:94-98`.

### 2.2 `-1` versus a finite value

| | `SearchRadius < 0` (current) | finite `SearchRadius >= 0` |
|---|---|---|
| Code path | `.cpp:657-661`, straight to `InterpolateBoneWeights` | `.cpp:662-705`, gate then interpolate |
| Vertices that match | **all**, always (`:643` can only fail on a degenerate BVH) | only those within `SearchRadius` of the chosen triangle |
| Bones reachable | all | **identical set** (§1.4 proof) |
| Operator's own all-matched check | **active** — `.cpp:293-304` `if (SearchRadius < 0 && NormalThreshold < 0) { ... bFailed = NumMatched != NumVerticesToTransfer; }` | ⛔ **SKIPPED** — so `TransferWeightsToMesh` returns `true` at `:630` even if **zero** vertices matched |

⛔ **That last cell is a silent-pass trap of exactly the family this project documents.** `TransferBoneWeights.cpp:293` reads:

```cpp
		if (SearchRadius < 0 && NormalThreshold < 0)
```

…so the guard that would have caught a total mismatch is **disabled by the very act of setting a radius.** The project is spared only because `GNClothCollectionAuthor.cpp:667-680` drives the **per-point** overload and counts its own failures at `:678`, refusing to save at `:722-732`. The engine's own node is *not* spared — `TransferSkinWeightsNode.cpp:762` discards `TransferWeightsToPoint`'s return value entirely.

### 2.3 ⛔ CONFIRMED: `false` is returned without touching `OutBones`

`.cpp:711-726`, the typed overload the project calls:

```cpp
	FBoneWeights BoneWeights;
	if (!this->TransferWeightsToPoint(BoneWeights, FVector3d(InPoint.X, InPoint.Y, InPoint.Z), TargetBoneToIndex, FVector3f((float)InNormal.X, (float)InNormal.Y, (float)InNormal.Z)))
	{
		return false;                                    // <-- :720
	}

	const int32 NumEntries = BoneWeights.Num();

	OutBones.SetNum(NumEntries);                         // <-- :725, never reached
	OutWeights.SetNum(NumEntries);                      // <-- :726
```

**Confirmed.** The early return at `:720` precedes `OutBones.SetNum()` at `:725`, so on failure both arrays retain their prior contents — untouched, not emptied.

This validates the product's `Reset()` discipline, and the citation it carries is **correct**:

`GNClothCollectionAuthor.cpp:669-673`
> `// Reset FIRST, unconditionally. TransferBoneWeights.cpp:719-721 returns false on a`
> `// failed match WITHOUT touching OutBones, so without this the array keeps whatever`
> `// it had -- and the whole D4 defect is an array that is the right length and empty.`
> `SimIndices[VertexID].Reset();`
> `SimWeights[VertexID].Reset();`

Re-read: `.cpp:719` is `{`, `:720` is `return false;`, `:721` is `}`. **Exact.** And the reason it matters is not theoretical — it is the D4 defect the whole author file exists to prevent, documented at `GNClothCollectionAuthor.cpp:1253-1265` and asserted by the test at `GNClothAssetTests.cpp:958-964`.

---

## 3. The right confinement mechanism

### 3.0 The measured cloak, first — everything below rests on this

Source of truth: `E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx`, line 34, the `Vertices: *13758` array (`:33`). 13758 / 3 = **4586 verts**, exactly `counts.verts_used` in `GN_CloakCloth_sim.pin.json`.

```
MEASURED cm: x[-46.8000, 46.8000]  y[-38.8790, 38.8790]  z[3.2237, 144.0151]
radius: min=8.4000  max=46.8343
```

These match `bounds_cm_predicted` in `GN_CloakCloth_sim.pin.json` to the digit, and match the ±0.5 cm tolerance the author asserts at `GNClothCollectionAuthor.cpp:2425-2436`. ⚠️ One immaterial discrepancy: the author records `x min -46.6807` (`:2428`) whereas the FBX source states `-46.8000` exactly (`:34` writes `0.468000`). The author measured the *UE-imported* result; I measured the *source file*. Both pass. **UNVERIFIED** which layer introduces the 0.1193 cm — not material, and not this lane's question.

Radial profile, 10 cm bins, measured:

```
 z-bin   n     r_min    r_med    r_max
    0    33    39.80    42.80    46.83
   10   207    38.53    44.64    46.83
   20   360    37.54    43.35    46.60
   30   338    36.46    42.16    45.40
   40   384    34.80    40.65    44.13
   50   320    33.37    38.73    42.26
   60   320    31.91    37.05    40.70
   70   384    30.13    35.30    39.06
   80   320    28.50    33.28    37.07
   90   384    26.09    30.87    35.11
  100   320    23.89    28.34    32.33
  110   384    20.77    25.18    29.55
  120   320    17.22    21.12    25.66
  130   320    11.39    15.08    19.79
  140   192     8.40     9.47    10.76
```

**It is a cone: 46.8 cm radius at the hem, 8.4 cm at the collar.** Bounding-box diagonal, which is the engine's own yardstick for a radius (`TransferSkinWeightsNode.cpp:435`):

```
size = (93.600, 77.758, 140.791)
diag = sqrt(93.600^2 + 77.758^2 + 140.791^2) = sqrt(8760.96 + 6046.31 + 19822.22) = sqrt(34629.49) = 186.09 cm
```

Skeleton, in cm, from `bone_rest_measurements.json` (metres × 100; head→tail per bone):

| bone | head (cm) | tail (cm) | z span |
|---|---|---|---|
| `root` | (0, 0, 0) | (0, 0, 95) | 0–95 |
| `pelvis` | (0, 0, 95) | (0, 0, 102) | **95–102** |
| `spine_01` | (0, 0, 102) | (0, −2, 118) | 102–118 |
| `spine_02` | (0, −2, 118) | (0, −4, 134) | 118–134 |
| `spine_03` | (0, −4, 134) | (0, −5, 148) | 134–148 |
| `neck` | (0, −5, 148) | (0, −6, 158) | 148–158 |
| `clavicle_L` | (2, −4, 146) | (18, −2, 148) | 146–148 |
| `upperarm_L` | (18, −2, 148) | (20, −1, 118) | 118–148 |
| `thigh_L` | (9, −1, 93) | (10, −2, 52) | **52–93** |
| `shin_L` | (10, −2, 52) | (10, −3, 10) | **10–52** |

**Read those two tables together and the case is over before any knob is chosen.** The cloak runs z 3.22 → 144.02. `pelvis` sits at z 95–102. `thigh` 52–93. `shin` 10–52. **The cloak is a floor-length garment and the legs are inside it.**

### 3.1 The arithmetic the brief asked for

**Hem ring** — the 64 lowest vertices, measured: z 3.2237 … 12.7000 cm, radius 39.290 … 46.834 cm.

Distance from each hem vertex to each bone **axis segment** (exact point-to-segment, cm):

| bone | hem min | hem median | hem max |
|---|---|---|---|
| **`pelvis`** | **92.10** | 95.71 | 100.62 |
| **`thigh_L`** | **52.97** | 58.18 | 72.03 |
| **`shin_L`** | **34.34** | 39.34 | 56.88 |
| `spine_01` | 98.43 | 102.01 | 107.05 |
| `spine_03` | 127.16 | 131.01 | 136.13 |

Nearest bone axis for **all 4586** vertices:

```
thigh_L     843 (18.38%)      shin_L      700 (15.26%)
thigh_R     806 (17.58%)      shin_R      665 (14.50%)
pelvis       62 ( 1.35%)      spine_02    162 ( 3.53%)
spine_01    131 ( 2.86%)      spine_03    108 ( 2.35%)
upperarm_L  474 (10.34%)      upperarm_R  474 (10.34%)
clavicle_L   81 ( 1.77%)      clavicle_R   80 ( 1.74%)

leg-nearest:   3014 verts (65.72%), z 3.22 .. 105.18
torso-nearest: 1510 verts (32.93%), z 97.78 .. 144.02
pelvis-nearest:  62 verts ( 1.35%), z 82.98 .. 103.33
```

⛔ **The brief's premise "the cloak's hem hangs near the thighs" is correct and understated — 66 % of the cloak's vertices have a leg bone as their nearest bone.** And `pelvis` is nearest for a band at **z 82.98 … 103.33**, straddling the pelvis bone's own 95–102 span. That is the waist.

⚠️ **This is a bone-axis proxy, not the engine's test.** The engine measures to the body **surface** (`.cpp:668`), and a bone axis lies *inside* the body, so these are **lower bounds** on the true surface distance. I do not have `GN_Grandpa`'s mesh, so the true standoff is **UNVERIFIED**. §3.2 does not depend on it.

### 3.2 ⛔ The radius that "admits the torso and excludes the legs" — computed, and it does not exist

Let `S` = max over all 4586 cloak vertices of the distance to the nearest body surface (the true standoff ceiling). The transfer produces zero unmatched vertices iff `SearchRadius >= S`. ⛔ And by the §1.4 proposition, the bone set is identical for every `SearchRadius >= S`.

So:

```
{ radii that keep all 4586 vertices matched }  =  [S, +inf)
{ radii whose output excludes thigh/shin/pelvis } =  {}          <-- empty, by the proposition
intersection                                   =  {}          <-- NO FEASIBLE RADIUS
```

**The feasible set is empty.** Any radius large enough to match the hem still yields the hem's own nearest triangle — a leg triangle — because the cloak surrounds the legs (§3.1). Any radius smaller drops vertices into the empty-array state, which the author already refuses at `GNClothCollectionAuthor.cpp:722-732` and the test asserts at `GNClothAssetTests.cpp:958-964, 1069-1077`.

**Sizing `S` for the record.** The hem is the farthest cloak region from the body (largest radius, lowest z, and the body there is only ankle/foot: `foot_L` tail at z 3, `bone_rest_measurements.json:15`). Using a foot/ankle surface radius of 12–18 cm — **UNVERIFIED, no mesh** — the hem standoff is **≈ 21–35 cm**, i.e. **11–19 % of the 186.09 cm diagonal**. The engine-idiomatic form of that is `RadiusPercentage ∈ [0.11, 0.19]`.

⛔ **Note the trap:** `RadiusPercentage = 0.2` → `0.2 × 186.09 = 37.22 cm`, a number that looks entirely reasonable, sits just above the plausible standoff band, and would match the hem — **and would still hand it leg bones**, because the radius does not choose bones. A plausible-looking number that fails for a reason unrelated to its size is the most expensive kind of bug in this list.

**And a smaller radius fails in the worst way.** Below ~21 cm the whole hem is unmatched. Because `.cpp:293` disables the operator's own all-matched check as soon as a radius is set, the engine would report success. Only the project's own per-point counter catches it. **Do not buy that with a radius.**

### 3.3 (a) finite `SearchRadius` — verdict

**Rejected, on a proof (§1.4) plus arithmetic (§3.2).** It cannot re-attribute; the feasible set is empty; and setting it *disables* the operator's own completeness check.

### 3.4 (b) an explicit bone allow-list passed to the transfer — verdict

⛔ **There is no bone allow-list parameter.** `TargetBoneToIndex` is a **name → index re-index map**, not a filter. What it does is `.cpp:62-106`:

```cpp
				if (TargetBoneToIndex->Contains(BoneName))
				{
					FBoneIndexType ToIdx = (*TargetBoneToIndex)[BoneName];
					FBoneWeight MappedBoneWeight(ToIdx, FromWeight);
					MappedWeights.SetBoneWeight(MappedBoneWeight, BoneSettings);
				}
				else 
				{	
					UE_LOGF(LogGeometry, Error, "FTransferBoneWeights: Bone name %ls does not exist in the target mesh.", *BoneName.ToString());
				}
```

and then the trap:

```cpp
			if (MappedWeights.Num() == 0)
			{
				// If no bone mappings were found, add a single entry for the root bone
				MappedWeights.SetBoneWeight(FBoneWeight(0, 1.0f), FBoneWeightsSettings());
			}
```

⚠️ **So passing a restricted map DOES filter by side effect** — a name absent from the map is dropped at `:80` and renormalised away at `:102`. But it fails two ways that are disqualifying here:

1. ⛔ **`.cpp:94-98` is the degenerate root bind.** If a triangle's three vertices are *all* leg-weighted, all three are dropped, `MappedWeights.Num() == 0`, and the operator writes `bone 0, weight 1.0`. That is **literally** the `ClothGeometryTools.cpp:839-840` state this entire author file exists to prevent, and it would **raise `sim_degenerate_root` from 0** — a green metric turned red by the "fix".
2. ⛔ **`:88` logs one `Error` per dropped influence.** With 249 offenders that is ≥ 249 error lines per author run, burying every other diagnostic.

### 3.5 (c) a post-transfer per-vertex filter — **RECOMMENDED**

Keep the transfer exactly as it is (it is producing *correct* weights for the geometry), then filter the resulting per-vertex weight set by bone name, renormalise, and **fail loudly if any vertex's set becomes empty**.

```
for each sim vertex V:
    SimIndices[V].Reset(); SimWeights[V].Reset();          // existing :672-673 discipline
    for i in 0 .. n-1:
        if IsCloakBone(RefSkeleton.GetRawRefBoneInfo()[SimIndices[V][i]].Name):
            keep (index, weight)
    if kept.Num() == 0:  ++PostFilterEmptied;  continue    // <-- LOUD, never silent
    FBoneWeights W; for each kept: W.SetBoneWeight({idx, w}, None)
    W.Renormalize(BoneWeightsSettings)                     // engine's own renormaliser
    write back into SimIndices[V] / SimWeights[V]
```

**Why this one and not the others:**

- It operates on weights that are **already correct**, so it cannot damage the 4337 conforming vertices. Verified: `sim_bad_weight_sum=0`, `sim_over_8_influences=0`, `sim_skinned_to_nonzero=4586` (§5).
- Its failure mode is **detectable**, where (b)'s is silent and (a)'s is empty-set-and-hope.
- It renormalises with the engine's own `FBoneWeights::Renormalize`, so `sim_bad_weight_sum=0` is preserved **by construction** — and §3.6 explains how to prove that rather than assume it.
- It composes with the existing `Reset()`-first discipline, so it cannot resurrect the D4 empty-array defect.

### 3.6 ⛔ Detecting "radius too small → unweighted vertices"

A radius that is too small does **not** produce bad weight sums — it produces **empty arrays**, which is a different failure and is already counted three times over. Do not add a new detector; wire the existing ones:

| Detector | Where it already exists | What it reports |
|---|---|---|
| `SimTransferFailures` | `GNClothCollectionAuthor.cpp:678`, gate at `:722-732` | refused-to-save on any unmatched vertex |
| `empty=` | `GNClothAssetTests.cpp:960-963`, gate at `:1069-1077` | count of empty bone-index entries |
| `degenerate(bone0,w1)=` | `GNClothAssetTests.cpp:978-982`, gate at `:1078-1086` | count of the literal `{0}/{1.0f}` bind |
| `bad weight sum=` | `GNClothAssetTests.cpp:1029-1037`, gate at `:1093-1098` | normalisation skipped |

⛔ **The one that matters for this change is new and must be added: `PostFilterEmptied`.** A post-filter is the only one of the three mechanisms that can *legitimately* empty a vertex — a vertex whose every weight was on a filtered bone. That must be counted and must abort, not pass. **Without it, the post-filter is a silent route straight back into D4**, which is the single failure mode `GNClothCollectionAuthor.cpp:1295` was written to close.

And the invariant to hold: **`sim_bad_weight_sum = 0` today and must stay 0.** A `Renormalize` to sum 1 makes that true by construction; the check exists so that a mistake in the renormalise call cannot hide.

---

## 4. Is `pelvis` actually wrong? — the honest answer

### 4.1 The comment above the allow-list, quoted in full

`GNClothAssetTests.cpp:860-880`:

```cpp
	// The bones a hooded cloak may legally touch, with the CAPITAL lateral suffix. There is
	// no `upperarm_l`: FindRawBoneIndex is an exact FName lookup (ReferenceSkeleton.h:337), so
	// a lowercase spelling returns INDEX_NONE and clause (3) would fail on a CORRECT asset.
	// That is not hypothetical -- a lowercase-only name-table filter is exactly what
	// produced the false "no upperarm" reading in cloth_d4_spec section 0, Control 3.
	//
	// `head` and `jaw` are DELIBERATELY ABSENT. The hood is a SEPARATE RIGID mesh
	// (_staging/blender/out/GN_Hood_Rigid.obj, 6,372 verts) whose bottom edge is 147.40 cm,
	// ABOVE the cloak sheet's top at 144.02 cm -- so a cloth influence on `head` means the
	// transfer reached geometry the cloak does not touch. That is worth a red if it ever
	// happens, and the message below says which bone, rather than reporting "weights odd".
	//
	// ⚠️ THE KNOWN GEOMETRY GAP, which this test does NOT paper over: the cloak pin band tops
	// at 141.02 cm and the hood starts at 147.40 cm -- 6.38 cm of nothing across the neck.
	// Invisible here by construction; obvious in one render frame. It is a fix_hood_apex.py
	// geometry fix, not a cloth-sim fix. See cloth_d4_spec section 6.3(c).
	static const TCHAR* kCloakBones[] = {
		TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck"),
		TEXT("clavicle_L"), TEXT("clavicle_R"),
		TEXT("upperarm_L"), TEXT("upperarm_R"),
	};
```

### 4.2 ⛔ What that comment argues, and what it does not

The comment **argues** for three things, each with a stated reason:

1. **Capital lateral suffix** — `:861-864`, because `FindRawBoneIndex` is exact-match (`:885` `RefSkel.FindRawBoneIndex(FName(BoneName))`). Well argued; it names a real past false positive.
2. **`head` / `jaw` excluded** — `:866-870`, because the hood is a separate rigid mesh starting at 147.40 cm, above the cloak's 144.02 cm top. **Measured and sound** — and note the cloak top I measured independently is 144.0151 cm, matching `:868`'s "144.02" to the rounding.
3. **The 6.38 cm neck gap** — `:872-875`, flagged as a geometry gap rather than papered over. Exemplary.

⛔ **It says nothing about `pelvis`. Nothing.** `pelvis` is not in the array and there is no sentence anywhere in that comment explaining why. Every other exclusion is defended with a mechanism; `pelvis` is simply **absent from an argument that argues everything else.**

And the geometry says the absence is a mistake:

| | |
|---|---|
| cloak pin band | z 129.52 … 141.02 cm (`GN_CloakCloth_sim.pin.json` `pin.z_weight0_below` / `z_weight1_above`) |
| cloak hem | z 3.22 cm |
| **`pelvis` bone** | **z 95–102 cm** |
| cloak vertices for which `pelvis` is the nearest bone | **62, spanning z 82.98 … 103.33** |

A garment pinned at the neck (141 cm) and hemmed at the ankle (3 cm) has its **waist at z 95–102**. `pelvis` is the waist bone. A cloak's wall rests against the hips. The 62 vertices the geometry assigns to `pelvis` are the **belt line**.

### 4.3 My honest opinion

⚠️ **This is a judgement call, and the call is LO's — but the three offenders are not equally judgeable, and I will not pretend they are.**

- **`pelvis` — the TEST is wrong. This is a correction, not a convenience.** The reasoning, so it can be checked: (i) no comment defends its exclusion, while every sibling exclusion is defended; (ii) it is the waist bone of a garment whose own geometry places the waist inside `pelvis`'s z-span; (iii) the cloth's kinematic reference bone is `spine_02` (`cloth_author_receipt.json`, stage `collection` notes `"refbone=spine_02"`), and `pelvis` is `spine_02`'s grandparent at `:2`'s chain — it is not a *foreign* bone, it is the spine chain itself; (iv) adding it **does not widen the assertion to make a number smaller** in the way the brief forbade — it removes a bone the assertion never justified excluding, and it does **not** make `thigh`/`shin` pass. **The test stays red after this change.** That is the test for whether a relaxation is a correction: *does it weaken the gate?* This one does not.

- **`thigh_L/R`, `shin_L/R` — the PRODUCT is wrong, or the cloak is too long. Not a judgement call about the test.** A cloak hem influenced by thigh bone is defensible in real cloth; but a **skinned** cloak should be driven from the waist, with the skirt hanging as cloth. Two sub-cases, and they are not the same problem:
  - **The hem at z 3.22 cm is ankle-length on a 170 cm figure.** `bone_rest_measurements.json:6` states `"stature_cm": 170.0` (the brief's "189 cm" is wrong). A 141 cm cloak on a 170 cm figure is a full-length robe. Grandpa is a *Stitchwraith endoskeleton*; a floor-length cloak on him is a silhouette decision nobody has made yet. **Knee-length (hem ≈ 50–60 cm) would put the hem at the shin's midpoint and make thigh influence marginal.** That is a `gen_cloak_cloth_sim` geometry change, not a skinning fix.
  - **The remaining leg influence above the hem** is then a real authoring question: whether a bone-skinned cloak skirt should carry leg bones at all, or whether the tatter pass should own everything below the waist.

- **What I am *not* saying:** I am not saying "widen the list until it goes green." `thigh` and `shin` are 3 014 vertices' worth of nearest-bone geometry and no allow-list should contain them. If the fix is a post-filter with a 9-bone list (`pelvis` added), the test goes from **249 offenders to 0** only if the filter also removes `thigh`/`shin` — which it will, because they are not in the list. So the mechanism and the list together turn the test green, and **the greenness is not the argument**; the argument is §1.4's proof plus §3.2's empty feasible set.

**Who decides:** the `thigh`/`shin` half is **LO's**, because it is a silhouette call on the antagonist and the project's quality bar is explicitly art-led. The `pelvis` half is **mine to recommend and LO's to ratify**, because it is a correctness correction with no art consequence. I would not ship the `pelvis` correction without saying plainly that it is a change to a test.

---

## 5. The test change, as a diff — NOT APPLIED

Two changes. The first is the correction; the second is a diagnosability fix that this investigation proved is missing.

### 5.1 Add `pelvis` to the allow-list

```diff
--- a/Source/GrandpaNight/Tests/GNClothAssetTests.cpp
+++ b/Source/GrandpaNight/Tests/GNClothAssetTests.cpp
@@ -873,10 +873,19 @@
 	// Invisible here by construction; obvious in one render frame. It is a fix_hood_apex.py
 	// geometry fix, not a cloth-sim fix. See cloth_d4_spec section 6.3(c).
+	//
+	// `pelvis` was ADDED 2026-10-04 and its earlier absence was a DEFECT IN THIS LIST, not a
+	// finding about the cloak. It was never argued here while every sibling exclusion above
+	// was, and the geometry puts the garment's waist inside the pelvis bone's own span:
+	// bone_rest_measurements.json gives pelvis z 95..102 cm, and 62 of the 4,586 sim vertices
+	// (z 82.98..103.33) have it as their nearest bone. The cloak is pinned at 141.02 cm and
+	// hemmed at 3.22 cm, so its belt line IS the pelvis. It is also the spine chain's own
+	// grandparent, not a foreign bone.
+	//
+	// ⛔ THIS DOES NOT WEAKEN THE GATE. `thigh_*` and `shin_*` stay out, so a leg-influenced
+	// cloak still fails here, and a fix must confine the product rather than widen this list.
+	// The test for whether a relaxation is a correction is whether the assertion still bites:
+	// after this edit it still does, on 3,014 vertices' worth of nearest-bone geometry.
 	static const TCHAR* kCloakBones[] = {
-		TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck"),
+		TEXT("pelvis"), TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck"),
 		TEXT("clavicle_L"), TEXT("clavicle_R"),
 		TEXT("upperarm_L"), TEXT("upperarm_R"),
 	};
```

### 5.2 ⛔ Name the offending bones — the failure message currently cannot

This is not cosmetic; it is what made this lane's job harder than it needed to be. `GNClothAssetTests.cpp:1003-1011`:

```cpp
				if (!AllowedIndices.Contains(BoneIndex))
				{
					++OutOfInfluenceSet;
					bAllExpected = false;
				}
				else
				{
					BonesObserved.Add(BoneIndex);
				}
```

⛔ **`BonesObserved` is added only in the `else` — the in-set branch.** So the `observed=` line at `:1058-1062` lists **only conforming bones**. Out-of-set bones are counted and then **never named anywhere in the test's output.** The measured run proves it — `observed=` contains **seven** bones and not one of the five offenders:

```
allowed=[spine_01,spine_02,spine_03,neck,clavicle_L,clavicle_R,upperarm_L,upperarm_R]
observed=[spine_02,spine_01,upperarm_L,upperarm_R,spine_03,clavicle_L,clavicle_R]
```

⛔ **The brief's statement that the failure names `pelvis, shin_L, shin_R, thigh_L, thigh_R` is not true of the current test.** Those five names come from the *author's* readback (`_staging\build\cloth_author_receipt.json`), a different artefact. `GNClothAssetTests.cpp:888-894` states the principle the code then breaks:

> `// A missing bone is a finding about the SKELETON, not about the cloth. Saying so`
> `// in the message is deliberate: a failure text that invites the wrong conclusion`
> `// will eventually produce the wrong conclusion.`

```diff
 	int32 OutOfSkeleton = 0;
 	int32 OutOfInfluenceSet = 0;
+	TMap<FString, int32> OutOfInfluenceByName;
@@ -1003,6 +1012,7 @@
 				if (!AllowedIndices.Contains(BoneIndex))
 				{
 					++OutOfInfluenceSet;
 					bAllExpected = false;
+					OutOfInfluenceByName.FindOrAdd(RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString())++;
 				}
@@ -1058,6 +1068,14 @@
 	                       *FString::Join(ObservedNames, TEXT(","))));
+	// NAME THE OFFENDERS. `observed=` above lists only CONFORMING bones -- BonesObserved is
+	// added in the else branch at :1010 -- so without this line a 249-influence failure names
+	// no bone at all and the reader is left to guess. Sorted, so two runs diff cleanly.
+	{
+		TArray<FString> OffenderParts;
+		for (const TPair<FString, int32>& P : OutOfInfluenceByName)
+		{
+			OffenderParts.Add(FString::Printf(TEXT("%s=%d"), *P.Key, P.Value));
+		}
+		OffenderParts.Sort();
+		AddInfo(FString::Printf(TEXT("outside-influence-set by bone: [%s]"),
+		                        *FString::Join(OffenderParts, TEXT(", "))));
+	}
@@ -1089,4 +1107,6 @@
-		AddError(FString::Printf(TEXT("%d influences are out of skeleton and %d are real bones ")
-		                         TEXT("outside the cloak set. The transfer sampled the wrong part ")
-		                         TEXT("of the body."), OutOfSkeleton, OutOfInfluenceSet));
+		AddError(FString::Printf(TEXT("%d influences are out of skeleton and %d are real bones ")
+		                         TEXT("outside the cloak set, by bone [%s]. The nearest body ")
+		                         TEXT("surface for those vertices is a leg: a cloak pinned at ")
+		                         TEXT("141.02 cm and hemmed at 3.22 cm surrounds the legs, and ")
+		                         TEXT("FTransferBoneWeights has no bone allow-list -- ")
+		                         TEXT("SearchRadius cannot re-attribute (TransferBoneWeights.cpp:643 ")
+		                         TEXT("picks the triangle before :665 tests the radius). Confine the ")
+		                         TEXT("product with a post-transfer allow-list; do not widen this list."),
+		                         OutOfSkeleton, OutOfInfluenceSet,
+		                         *FString::Join(OffenderParts, TEXT(", "))));
 	}
```

⚠️ `OffenderParts` must be hoisted above the gate at `:1087` for the error text to see it. **Not applied — this is a proposal.**

---

## 6. Measured baseline this recommendation must preserve

From `_staging\testrun_base1010v_nullrhi.log:3480-3481` (run 2026-10-04 14:21, the newest on disk), and corroborated at `cloth_author_receipt.json`:

```
sim verts=4586  empty=0  degenerate(bone0,w1)=0  out-of-skeleton=0
outside influence set=249  bad weight sum=0  over 8 influences=0
skinned to a cloak bone=4337
```

`4586 − 4337 = 249`, and the influence counter also reads 249 ⇒ **each of the 249 offending vertices carries exactly one out-of-set influence.** 5.43 % of the cloak; 94.57 % already conform.

The `249` is confirmed in **five** independent logs, all naming the current source line `GNClothAssetTests.cpp(1089)` — except `testrun_engfix_rhi.log:3999`, which names `(1046)`, confirming the test file has been edited since that 10:53 run and that **the current line is 1089**:

| log | line | source line named |
|---|---|---|
| `testrun_base1010v_nullrhi.log` | 3482 | `(1089)` |
| `testrun_base1010v_rhi.log` | 3997 | `(1089)` |
| `testrun_engfix2_nullrhi.log` | 3482 | `(1089)` |
| `testrun_engfix2_rhi.log` | 3997 | `(1089)` |
| `testrun_engfix_rhi.log` | 3999 | `(1046)` — stale |

⚠️ **`4586 × ~1.983 cm` ring pitch (72 rings × 64 segments, `pin.json` `counts`) means 249 vertices ≈ 3.9 rings — an ~8 cm tall band.** ⛔ **Which band is UNVERIFIED.** It cannot be read without the `.uasset`, and the new `outside-influence-set by bone` line (§5.2) is what will settle it. **Do not pick a fix for `thigh`/`shin` before that line has been read.**

---

## 7. Recommendation, in order

1. **Do not set `SearchRadius`.** §1.4 proves it cannot re-attribute; §3.2 shows the feasible set is empty; `.cpp:293` disables the operator's own completeness check when you do. The product's current `-1` at `GNClothCollectionAuthor.cpp:541` is **correct** and its comment should be kept — with `:141` corrected to `:139`.
2. **Fix the test's `pelvis` omission** (§5.1). It is unargued, and the geometry puts the waist inside `pelvis`. **It does not weaken the gate** — `thigh`/`shin` still fail.
3. **Add the by-name offender report to the test** (§5.2). Read it, and read the ~8 cm band it identifies, **before** touching the product.
4. **Then add the post-transfer allow-list + `PostFilterEmptied` abort** (§3.5) in `TransferBodySkinWeightsToCloth`, immediately after the loop at `GNClothCollectionAuthor.cpp:680`.
5. **Re-run and require:** `empty=0`, `degenerate(bone0,w1)=0`, `bad weight sum=0`, `over 8 influences=0`, `outside influence set=0`, `skinned to a cloak bone=4586`.
6. **Then raise the `thigh`/`shin` half with LO as a silhouette question** — a hem at 3.22 cm on a 170 cm endoskeleton is a full-length robe, and knee-length is a `gen_cloak_cloth_sim` change. **Not a skinning bug, and not mine to decide.**

---

## 8. `UNVERIFIED` register

| # | Claim | Why it is unverified | How to settle it |
|---|---|---|---|
| 1 | Which ~8 cm band of the cloak carries the 249 influences | needs the `.uasset`; this lane may not open it | the §5.2 by-name report, plus a z-histogram |
| 2 | True body-surface standoff `S` (≈ 21–35 cm est.) | no `GN_Grandpa` mesh; bone axes lie inside the body and are lower bounds only | project `SimPositions` onto `GN_Grandpa` LOD0 and measure |
| 3 | Whether the 66 % leg-nearest figure reconciles with only 5.43 % offending | bone-axis proxy ≠ surface test; `GN_Grandpa` is a thin endoskeleton whose mesh extent below the hip is unknown | (1) and (2) together |
| 4 | The 0.1193 cm `x min` discrepancy (`-46.6807` vs `-46.8000`) | author measured UE-imported, I measured source FBX | re-run the `[5.7]` bounds check and print the raw imported min |
| 5 | Whether adding `pelvis` flips the test green *together with* the post-filter | not run — this lane may not build or test | steps 4–5 of §7 |
| 6 | `RadiusPercentage ∈ [0.11, 0.19]` for a "safe" radius | rests on (2) | moot if §7.1 is followed |

**One-line summary:** `SearchRadius` gates *whether* a vertex gets weights, not *which bones* — `TransferBoneWeights.cpp:643` picks the triangle before `:665` ever reads the radius, so no value of it can exclude a leg bone; the feasible radius set is provably empty; confine the transfer with a post-filter that aborts on `PostFilterEmptied`, and correct the test's unargued `pelvis` exclusion, which does not weaken the gate because `thigh`/`shin` still fail it.