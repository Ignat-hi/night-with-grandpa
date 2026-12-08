# Loading screen — fix specification

**Date:** 2026-12-07 · **Tree:** HEAD `b0cb55e` (+ the uncommitted test-file include delta the audit records).
**Lane:** read-only. Nothing in `Source/`, `Config/` or `Content/` was edited; no build, no editor, no git writes. This file is the lane's only output.
**Input:** `_staging/roadmap/loading_screen_audit.md`, `Source/GrandpaNight/GNLoadingScreen.{h,cpp}`, `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp`, plus a pixel measurement of `Saved/shots/gn_loading_screen.png` and a git/grep pass for production callers.

**Read this first:** the render test this document is mostly about (`NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast`) carries `NonNullRHI`, and under `-nullrhi` the engine does not list it (`AutomationTest.cpp:934-945`). The suite of record (`_staging/testrun_w99e1_nullrhi.log.copy`, 270/269/1) contains **zero** assertions about any pixel in this document. Every item below is invisible to the green suite.

---

## 0. The four findings, in numbers

| # | Question | Verdict | The number that decides it |
|---|---|---|---|
| 1 | Predicted RHI red: seven-ring pool vs `SubFloorClusters == 1 && SubFloorPixels >= 50,000` | **The TEST is the wrong side.** The rule was cut for a flat pool; the design it protects is explicitly seven coverage steps | 7 rings → annuli 33,264 / 29,392 / 25,520 / 21,648 / 17,776 / 13,904 / 14,896 px → **6 sub-floor clusters, largest 33,264 px.** Both conjuncts fail (`==1` and `>=50,000`) |
| 2a | Rain assertion | **False green, worse than the audit states.** It counts the pool; the rain renders at sRGB ~132-192, not 89-127 | Band 75..140: **157,310 px, of which 156,400 is the pool; 0 rain px in the upper frame** (measured) |
| 2b | Pool assertion | **False green.** The pool cannot reach its own band, and the band is filled by the rain + rule | Pool centre measured **(90,86,83)**; band 141..199 measured **1,255 px = divider 467 + overline 456 + AA/rain 332** |
| 3 | Teardown recipe `H:164-168` | **A soft-lock recipe.** `CanDismissNow()` requires `Complete`; `Complete` is refused without a handle; a refused load is `NoSource` forever | 3 functions, one reachable state, no dismissal path. The suite pins the false half at `Tests:1433` and never asserts the true half |

---

## 1. Item 1 — the predicted RHI red: pool rings vs the one-cluster rule

### 1.1 What the test asserts today

`Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp:2222-2286`. The rule in code:

```cpp
	constexpr int32 PoolMinimumPixels = 50000;          // :2232
	...
		if (Cluster.Contrast < 3.0f)                    // :2263
		{
			++SubFloorClusters;
			SubFloorPixels = FMath::Max(SubFloorPixels, Cluster.TotalCount);   // :2266  MAX
			SubFloorPeakContrast = FMath::Max(SubFloorPeakContrast, Cluster.Contrast);
			continue;
		}
	...
	TestTrue(FString::Printf(
			TEXT("the only significant element below the 3:1 non-text floor is the "
				 "light pool: %d sub-floor cluster(s), largest %d px (pool floor "
				 "%d px), peak %.2f:1, floor 3.00:1"),
			SubFloorClusters, SubFloorPixels, PoolMinimumPixels, SubFloorPeakContrast),
		SubFloorClusters == 1 && SubFloorPixels >= PoolMinimumPixels);          // :2286
```

The clustering instrument is `MeasureContrast` (`Tests:420-475`): 64 luminance buckets of width 1/64 relative luminance, the modal bucket is the backdrop, every other populated bucket is one cluster scored at its **peak**.

### 1.2 The geometry

From `GNLoadingScreen.cpp:303-306` (`PoolRings = 7`, `PoolWidth = 340`, `PoolHeight = 460`, `PoolInsetPerRing = 22`) and `BuildTree` at `cpp:934-987` (each ring is a full filled `UBorder`; nesting is the accumulation):

| Ring | Rect (w × h) | Area | Annulus (this ring alone) |
|---|---|---|---|
| 0 | 340 × 460 | 156,400 | **33,264** |
| 1 | 296 × 416 | 123,136 | 29,392 |
| 2 | 252 × 372 | 93,744 | 25,520 |
| 3 | 208 × 328 | 68,224 | 21,648 |
| 4 | 164 × 284 | 46,576 | 17,776 |
| 5 | 120 × 240 | 28,800 | 13,904 |
| 6 | 76 × 196 | 14,896 | 14,896 |
| | | **156,400** | **156,400** |

**No annulus exceeds 33,264 px.** The 50,000-px floor was written against the *whole* pool's area (156,432 measured in the w251 run), not against any one band of it.

### 1.3 The alpha math

`cpp:161`: one colour for every ring, `Pool = (0.0378, 0.0335, 0.0287)`, `A = 0.045`. Coverage after *n* layers is `1-(1-0.045)^n`, and the composite linear value is `coverage × RGB`:

| Layers | Coverage | Composite linear R | Predicted sRGB8 (R,G,B) | WCAG Y | bucket = int(Y×64) |
|---|---|---|---|---|---|
| 1 | 0.0450 | 0.00170 | (41, 38, 35) | 0.0198 | **1** |
| 2 | 0.0880 | 0.00333 | (58, 55, 51) | 0.0387 | **2** |
| 3 | 0.1290 | 0.00488 | (69, 66, 61) | 0.0550 | **3** |
| 4 | 0.1682 | 0.00636 | (76, 73, 69) | 0.0673 | **4** |
| 5 | 0.2056 | 0.00777 | (82, 79, 74) | 0.0788 | **5** |
| 6 | 0.2414 | 0.00912 | (86, 83, 79) | 0.0873 | **5** |
| 7 | 0.2755 | 0.01041 | (90, 87, 82) | 0.0960 | **6** |

### 1.4 Why those sRGB8 values are the right prediction — measured, not assumed

`Saved/shots/gn_loading_screen.png` (1280×720, 2026-11-14 15:28, decoded with a from-scratch PNG reader; no PIL on this box) measures the **pre-2026-12-06 flat pool** as **exactly (90, 86, 83) over exactly 156,400 px** — the full pool rect, one value, no falloff. The authored centre brightness at that time was 0.0104 linear (`cpp:150-152` says the 0.276 coverage is chosen to preserve it).

* single sRGB encode of 0.0104 → 26 (8-bit);
* **double** sRGB encode → 90.2;
* measured → 90 (R), 86 (G), 83 (B) — the per-channel double encode predicts (90, 87, 82).

So this render path applies the sRGB transfer **twice** (`FWidgetRenderer(bUseGammaCorrection=true)` + the `RCM_UNorm` read-back). That is also why the two comments that compute rain colours with a *single* encode (`cpp:359-367`, `Tests:2367-2371`) do not match what the renderer delivers. The model above is calibrated to the byte on the pool; the ring values follow from it.

### 1.5 The predicted failure

Bucket contents with the seven rings (modal bucket 0 = the backdrop, 753,460 px in the measured capture):

| bucket | rings | px |
|---|---|---|
| 1 | 1 layer | 33,264 |
| 2 | 2 layers | 29,392 |
| 3 | 3 layers | 25,520 |
| 4 | 4 layers | 21,648 |
| 5 | 5 + 6 layers | 17,776 + 13,904 = **31,680** |
| 6 | 7 layers | 14,896 |

`SubFloorClusters = 6` (fails `== 1`), `SubFloorPixels = max = 33,264` (fails `>= 50,000`). Peak sub-floor contrast: **2.92:1** against a pure-black backdrop, **2.24:1** against the measured backdrop peak (0.01515) — under 3:1 either way.

Expected log line on the next RHI run:

```
  cluster 33264 px, peak luminance ..., CONTRAST 1.07:1
  cluster 29392 px, ...
  ... 6 sub-floor lines ...
the only significant element below the 3:1 non-text floor is the light pool:
6 sub-floor cluster(s), largest 33264 px (pool floor 50000 px), peak 2.24:1 -> FAIL
```

### 1.6 Verdict: change the test, not the render

Three independent reasons, all numeric:

1. **The design is the seven steps.** `cpp:143-161` and `cpp:918-924` state that alpha 1.0 was the defect ("ONE flat RGB value … no falloff, while the build comment described seven steps") and that the coverage ladder is the mechanism. A test rule that requires *one* cluster contradicts the artefact it exists to protect.
2. **The 50,000-px number is a whole-pool area.** 156,400 authored / 156,432 measured. The largest *band* is 33,264. The rule cannot be satisfied by any pool that actually falls off.
3. **Collapsing the ladder is not an available fix.** To put all seven levels in one bucket the total spread must be < 1/64 in WCAG Y. Today the spread is 0.0198→0.0960 (0.076, ~5 buckets). Shrinking it 5× puts the whole pool in bucket 0 (the modal backdrop bucket), where it stops being a cluster at all — and `Significant >= 5` (`Tests:2328-2333`) then fails because the frame has only the 4 text clusters. The render cannot be made to fit the rule; the rule has to follow the render.

### 1.7 Exact edits

**(a) `Tests/GNLoadingScreenTests.cpp:398-405` — give a cluster a position-awareness counter.**

```cpp
	struct FCluster
	{
		float PeakLuminance = 0.0f;
		int32 PeakCount = 0;
		int32 TotalCount = 0;
		/** Pixels of this cluster that fall OUTSIDE the exempt rect (the light
		 *  pool). A cluster made only of pool wash has 0 here; a faint rule, icon
		 *  or second wash elsewhere does not. Added 2026-12-07: the pool now
		 *  occupies six luminance buckets, so "exactly one sub-floor cluster" can
		 *  no longer distinguish it from a stray faint element. */
		int32 OutsideExemptCount = 0;
		float Contrast = 0.0f;
	};
```

**(b) `Tests:420-421` — signature.**

```cpp
	void MeasureContrast(const TArray<FColor>& Pixels, TArray<FCluster>& OutClusters,
		float& OutBackdropLum, const FGNLoadingRect& ExemptRect)
```

**(c) `Tests:423-441` — pass 1 becomes indexed and accumulates the outside count.**

```cpp
		constexpr int32 Buckets = 64;

		TArray<int32> Counts;
		TArray<int32> OutsideCount;
		TArray<float> PeakLum;
		Counts.Init(0, Buckets);
		OutsideCount.Init(0, Buckets);
		PeakLum.Init(0.0f, Buckets);

		// Pass 1: histogram by luminance, remember each bucket's peak, and count how
		// many of its pixels lie outside the exempt rect. The position comes from the
		// index because the buffer is a flat W*H array in row order (RenderToPng).
		for (int32 Index = 0; Index < Total; ++Index)
		{
			const FColor& C = Pixels[Index];
			if (C.A <= 8)
			{
				continue;
			}
			const float L = RelativeLuminance(C);
			const int32 Bucket = FMath::Clamp(static_cast<int32>(L * Buckets), 0, Buckets - 1);
			++Counts[Bucket];
			PeakLum[Bucket] = FMath::Max(PeakLum[Bucket], L);

			const int32 X = Index % DrawW;
			const int32 Y = Index / DrawW;
			const bool bInside =
				(static_cast<float>(X) >= ExemptRect.X)
				&& (static_cast<float>(X) < ExemptRect.X + ExemptRect.SizeX)
				&& (static_cast<float>(Y) >= ExemptRect.Y)
				&& (static_cast<float>(Y) < ExemptRect.Y + ExemptRect.SizeY);
			if (!bInside)
			{
				++OutsideCount[Bucket];
			}
		}
```

**(d) `Tests:463-467` — carry the counter into the cluster.**

```cpp
			FCluster Cluster;
			Cluster.PeakLuminance = PeakLum[B];
			Cluster.PeakCount = Counts[B];
			Cluster.TotalCount = Counts[B];
			Cluster.OutsideExemptCount = OutsideCount[B];
			Cluster.Contrast = ContrastRatio(PeakLum[B], OutBackdropLum);
			OutClusters.Add(Cluster);
```

**(e) `Tests:2187-2190` — build the exempt rect (2 px inflate so the pool's own edge antialias belongs to the pool).**

```cpp
	// --- The measured contrast, from the pixels that were rendered.
	TArray<FCluster> Clusters;
	float BackdropLum = 0.0f;
	// ⛔ THE EXEMPT RECT IS THE POOL, AND IT IS INFLATED BY 2 px SO ITS OWN EDGE
	// ANTIALIAS IS NOT MISTAKEN FOR A STRAY FAINT ELEMENT. The rect comes from the
	// product function, not from a restated constant.
	FGNLoadingRect PoolExempt = GNLoadingPoolRect(
		static_cast<float>(DrawW), static_cast<float>(DrawH));
	PoolExempt.X -= 2.0f;
	PoolExempt.Y -= 2.0f;
	PoolExempt.SizeX += 4.0f;
	PoolExempt.SizeY += 4.0f;
	MeasureContrast(Pixels, Clusters, BackdropLum, PoolExempt);
```

**(f) `Tests:2232-2236` — counters; the sum, not the max.**

```cpp
	// ⛔ 2026-12-07: THE ONE-CLUSTER RULE WAS CUT FOR A FLAT POOL, AND THE POOL IS
	// NOT FLAT ANY MORE. With alpha 1.0 the whole wash was one RGB value and one
	// cluster (156,432 px in w251:7015). Since 2026-12-06 it is seven coverage
	// steps (cpp:143-161), whose annuli are 33,264 / 29,392 / 25,520 / 21,648 /
	// 17,776 / 13,904 / 14,896 px and whose predicted WCAG luminance lands them in
	// SIX of the 64 buckets (1,2,3,4,5,5,6). "Exactly one cluster, >= 50,000 px"
	// therefore fails on a CORRECT render: six clusters, largest 33,264.
	//
	// The property that survives the split is spatial and total:
	//   - every sub-floor cluster must have pixels inside the pool rect (a faint
	//     rule or icon elsewhere makes one that is 100% outside -> red);
	//   - the sub-floor pixels must total at least the pool's own area budget
	//     (156,400 authored; 123,136 even if the dimmest ring merges into the
	//     modal backdrop bucket, 141,504 if the innermost crosses 3:1);
	//   - at least one sub-floor cluster must exist, so a brightened or deleted
	//     pool still fails.
	constexpr int32 PoolMinimumPixels = 50000;
	int32 SubFloorClusters = 0;
	int32 SubFloorPixels = 0;					// SUM over sub-floor clusters
	int32 SubFloorOutsideOnlyClusters = 0;
	float SubFloorPeakContrast = 0.0f;
	int32 TextClusterPixels = 0;
```

**(g) `Tests:2263-2269` — the sub-floor branch.**

```cpp
		if (Cluster.Contrast < 3.0f)
		{
			++SubFloorClusters;
			SubFloorPixels += Cluster.TotalCount;
			if (Cluster.OutsideExemptCount == Cluster.TotalCount)
			{
				++SubFloorOutsideOnlyClusters;
			}
			SubFloorPeakContrast = FMath::Max(SubFloorPeakContrast, Cluster.Contrast);
			continue;
		}
```

**(h) `Tests:2281-2286` — the assertion.**

```cpp
	TestTrue(FString::Printf(
			TEXT("the only elements below the 3:1 non-text floor are the light pool's "
				 "own coverage steps: %d sub-floor cluster(s), %d px in total (pool "
				 "floor %d px), %d entirely outside the pool, peak %.2f:1"),
			SubFloorClusters, SubFloorPixels, PoolMinimumPixels,
			SubFloorOutsideOnlyClusters, SubFloorPeakContrast),
		SubFloorClusters >= 1
			&& SubFloorPixels >= PoolMinimumPixels
			&& SubFloorOutsideOnlyClusters == 0);
```

**Why not the pure bounding-box rule the audit suggests.** A bbox is decided by its most extreme pixel. Text antialias and sub-pixel rain fragments put single pixels into the pool's low buckets far from the pool (the measured capture already has 465 px at sRGB 33..74 and 910 px at 75..140 outside the pool — all glyph antialias), and one such pixel inside a ring's bucket would stretch that cluster's bbox across the frame and red the test for no defect. The outside-only-count rule is immune to strays and still catches a fully displaced faint element. Its residual hole is stated in §5.

### 1.8 Sabotage that must turn it red

| Sabotage (one line) | Expected failure |
|---|---|
| `cpp:934` `for (int32 Ring = 0; Ring < GNLoadingPrivate::PoolRings; ++Ring)` → `Ring < 0` | `SubFloorClusters >= 1` — 0 sub-floor clusters, `SubFloorPixels` = the ~910 px of text antialias |
| `cpp:161` `const FLinearColor Pool(0.0378f, 0.0335f, 0.0287f, 0.045f);` → alpha `1.0f` | The pool renders at sRGB ≈ (128,119,112), Y ≈ 0.214, contrast ≈ 4.06:1 → no sub-floor cluster → same failure. This is the RV09 flat-pool defect |
| `cpp:116` `const FLinearColor Divider(0.38f, 0.42f, 0.48f, 1.0f);` → `(0.01f, 0.01f, 0.01f, 1.0f)` | The divider is ~600 px at sRGB ≈ 89 → a *second* sub-floor cluster, 100% outside the pool → `SubFloorOutsideOnlyClusters == 1` |

### 1.9 Verification

`_staging\run_suite.ps1` with RHI up on the 5.9 build at HEAD (G7). Read the loading test's `cluster … px, peak …, CONTRAST …` lines: expect **six** sub-floor lines with the areas in §1.5 and the test green under the new rule, red under the old one. Then run the three sabotages and confirm the named failures. ⛔ This has never been measured — see §5.

---

## 2. Item 2 — the two false-green render assertions

All numbers below are from `Saved/shots/gn_loading_screen.png` (1280×720, 2026-11-14 15:28) and `_staging/testrun_w251_rhi_rhi.log:7011-7017`.

### 2.1 The rain assertion (`Tests:2350-2426`)

**Measured, in that capture:**

| band | total px | outside the pool | outside the pool AND above row 396 |
|---|---|---|---|
| sRGB 75..140 (the asserted "rain" band) | 157,310 | 910 | **0** |
| sRGB 141..199 (the asserted "pool" band) | 1,255 | 1,255 | 141 |

The pool is 156,400 px of (90,86,83). `RainPixelsAnywhere` is therefore 99.4% pool. The composition half (`RainPixelsUpper > RainPixelsAnywhere/4`, `:2426`) is satisfied by the pool's own area above row 396: **340 × 266 = 90,440 px**, exactly the audit's figure.

**Where the rain actually renders.** The three authored depths, double-encoded per §1.4: `RainFar` (0.100,0.115,0.135) → **(160,164,170)** *measured exactly* (119 px in the capture); `RainMid` → (174,178,184); `RainNear` → (192,195,200). A 1-px streak landing between pixels (the anchor is a viewport fraction, e.g. x = 0.4926×1280 = 630.5) gets ~50% coverage on two columns → **≈132** for Far, ≈147 for Mid, ≈167 for Near. So the rain spans **sRGB ≈132-192**, straddling both asserted bands. The band comments (`Tests:2367-2371`: "0.100 -> ~89, 0.150 -> ~109, 0.230 -> ~127") are single-encode values and are wrong by the same factor as the pool comment.

**Also wrong in the same comment block:** "fifteen 1px streaks, each 26-74px long, for roughly 8,400 px of a 921,600 px frame - 0.9%". 15 × 26..74 = **390..1,110 px** (the authored lengths average 47.0 → **705 px = 0.077%**). The 8,400 figure is ~12× too large. Consequence: the rain is ~705 px spread over 3 colours and their antialias into ≥6 buckets → **no rain bucket reaches the 461-px significance floor**, so the rain can never be a contrast cluster and the contrast instrument is structurally blind to it. Only a direct count can see it.

**What the capture also shows (and why the column check below exists).** In the 11-14 capture the entire rain field rendered as a single 2-px column at x=0..1, rows 0..72 — all 15 slots at x≈0, the defect the current `cpp:1071-1077` comment describes ("the whole field collapsed into a 1-px column"). The anchor fix landed later, in `ce1fa9e`; the PNG predates it. A regression to that state is invisible to a pixel count (the pixels are still there) and obvious to a column count.

**Old code — `Tests:2350-2426` (replace the block from the `// --- AND THE ATMOSPHERE IS VISIBLE` comment through the composition assertion):**

```cpp
	constexpr uint8 RainBandLow = 75;
	constexpr uint8 RainBandHigh = 140;
	constexpr int32 MinimumRainPixels = 500;
	...
	TestTrue(..., RainPixelsAnywhere >= MinimumRainPixels);      // :2415
	...
	TestTrue(..., RainPixelsUpper > RainPixelsAnywhere / 4);     // :2426
```

**New code:**

```cpp
	// --- AND THE ATMOSPHERE IS VISIBLE, which the pixel counts above cannot tell.
	//
	// ⛔ THE OLD BAND (sRGB 75..140) NEVER CONTAINED THE RAIN. This pipeline applies
	// the sRGB transfer twice - measured: the pool's authored 0.0104 linear reads
	// back as sRGB 90, not 26 - so the rain's three depths render at ~160 / 174 /
	// 192 at full coverage and ~132 / 147 / 167 at the half coverage a 1-px streak
	// gets when its fractional anchor splits it across two columns. The old band
	// was filled by the light pool (156,400 of its 157,310 px), so deleting every
	// streak still passed.
	//
	// ⛔ AND THE REGION IS THE EMPTY FRAME, NOT "THE UPPER 55%". The rain is allowed
	// to fall across the type by design, so the lockup is excluded rather than
	// ranged over; that also removes the only other thing on screen in this band
	// (the text antialias, ~910 px below row 396). What remains is the frame minus
	// the pool minus the lockup, where only rain can be.
	constexpr uint8 RainBandLow = 60;
	constexpr uint8 RainBandHigh = 210;
	constexpr int32 MinimumRainPixels = 100;

	const FGNLoadingRect LockupRect = GNLoadingLockupRect(
		static_cast<float>(DrawW), static_cast<float>(DrawH));
	const FGNLoadingRect PoolRect = GNLoadingPoolRect(
		static_cast<float>(DrawW), static_cast<float>(DrawH));
	auto InRect = [](const FGNLoadingRect& R, int32 X, int32 Y)
	{
		return static_cast<float>(X) >= R.X && static_cast<float>(X) < R.X + R.SizeX
			&& static_cast<float>(Y) >= R.Y && static_cast<float>(Y) < R.Y + R.SizeY;
	};

	int32 RainPixelsEmpty = 0;
	TArray<bool> RainColumns;
	RainColumns.Init(false, DrawW);
	for (int32 Y = 0; Y < DrawH; ++Y)
	{
		for (int32 X = 0; X < DrawW; ++X)
		{
			if (InRect(PoolRect, X, Y) || InRect(LockupRect, X, Y))
			{
				continue;
			}
			const FColor& C = Pixels[Y * DrawW + X];
			if (C.A > 8 && C.R >= RainBandLow && C.R <= RainBandHigh
				&& C.G >= RainBandLow && C.G <= RainBandHigh
				&& C.B >= RainBandLow && C.B <= RainBandHigh)
			{
				++RainPixelsEmpty;
				RainColumns[X] = true;
			}
		}
	}
	int32 RainColumnCount = 0;
	for (const bool bUsed : RainColumns)
	{
		if (bUsed)
		{
			++RainColumnCount;
		}
	}

	AddInfo(FString::Printf(
			TEXT("loading: %d rain px in the empty frame (sRGB %d..%d, pool and lockup "
				 "excluded), in %d distinct columns"),
			RainPixelsEmpty, RainBandLow, RainBandHigh, RainColumnCount));

	// 100 px is derived, not guessed: 15 streaks, of which 4 sit in the pool's
	// columns and 6 in the lockup's (x = 972.7 / 1063.6 / 1030.7 / 1082.0 and
	// 630.5 / 487.4 / 99.9 / 213.7 / 151.6 / 517.9), leaving 5 outside both, and
	// the shortest authored streak is 26 px -> a correct field contributes at
	// least 130 px there. Measured on a full field it should be ~235 px.
	TestTrue(FString::Printf(
			TEXT("the rain is actually drawn in the empty frame - %d px found, need "
				 "at least %d. The old band counted the light pool instead, so zero "
				 "rain still passed it"),
			RainPixelsEmpty, MinimumRainPixels),
		RainPixelsEmpty >= MinimumRainPixels);

	// ⛔ AND IT IS A FIELD, NOT A COLUMN. The 2026-11-14 capture rendered all
	// fifteen streaks in one 2-px column at x=0 (the jitter went into Position.X,
	// one pixel at most); every pixel-count assertion here passed that frame.
	TestTrue(FString::Printf(
			TEXT("the rain is spread across the frame, not collapsed into one column "
				 "(%d distinct columns, need at least 3)"),
			RainColumnCount),
		RainColumnCount >= 3);
```

**Sabotage that must turn it red:**

| Sabotage (one line) | Effect |
|---|---|
| `cpp:1060` `StreakBorder->SetBrushColor(StreakColor);` → `SetBrushColor(GNLoadingPrivate::Backdrop);` | Every streak renders as backdrop → `RainPixelsEmpty = 0`, `RainColumnCount = 0`. Under the **old** assertions both stay green (`RainPixelsAnywhere` = 156,400 from the pool; `RainPixelsUpper` = 90,440) |
| `cpp:1084` `StreakSlot->SetAnchors(FAnchors(XJitter, 0.0f, XJitter, 0.0f));` → `FAnchors(0.0f, 0.0f, 0.0f, 0.0f)` | All 15 streaks at x=0 → 2 columns → `RainColumnCount >= 3` fails while the pixel count still passes (~141 px) |

**Verification:** the RHI run of §1.9; the `AddInfo` line prints both numbers. Note the 5-of-15 derivation depends on the deterministic X jitter; if the printed column count is below 3 on a correct render, the threshold is wrong, not the rain — re-derive from the printed number before shipping.

### 2.2 The pool assertion (`Tests:2428-2453`)

**Measured:** the pool is (90,86,83). The asserted band is `C.R > 140 && C.R < 200` (`:2438`). **No pool pixel can be in it.** The measured 1,255 px are the divider (467 px, bbox x 56..515), the overline (456 px, x 58..256) and their antialias; in the current layout the spread rain (~132-192) adds to it as well. So `PoolPixels > 0` survives the pool being deleted — and survives it *more comfortably* once the rain anchor fix spreads 500+ rain pixels into that band.

**Old code — `Tests:2428-2453`:**

```cpp
	// The light pool, on the same direct-measurement principle: its centre is
	// authored at 0.279 accumulated linear, which is sRGB ~0.56 (~143). ...
	int32 PoolPixels = 0;
	for (const FColor& C : Pixels)
	{
		if (C.A > 8 && C.R > RainBandHigh && C.R < 200)
		{
			++PoolPixels;
		}
	}
	...
	TestTrue(..., PoolPixels > 0);
```

**New code:**

```cpp
	// The light pool, measured WHERE IT IS and in ITS OWN colour.
	//
	// ⛔ THE OLD BAND (sRGB 141..199) IS ON THE WRONG SIDE OF THE POOL. The pool's
	// measured centre is (90,86,83) - the 2026-11-14 capture is 156,400 px of that
	// exact value - and even the innermost of the seven rings is predicted at
	// sRGB 90. The 1,255 px the band counted were the overline (456), the divider
	// (467) and antialias, so a deleted pool still passed. The comment's "sRGB
	// ~0.56 (~143)" is the single-encode value; the render is double-encoded.
	//
	// Two independent claims, both inside GNLoadingPoolRect:
	//   (a) the wash covers its rect (>= 100,000 of its 156,400 px are above the
	//       backdrop - the dimmest ring is predicted at sRGB 41);
	//   (b) it FALLS OFF. Centre (90,87,82) vs outermost annulus (41,38,35): the
	//       predicted step is 49 sRGB levels. This is the property the 2026-12-06
	//       alpha change exists for, and the 2026-11-14 capture measures (90,86,83)
	//       at BOTH points - one flat value, which every assertion in this file
	//       passed.
	const int32 PoolCentreX = static_cast<int32>(PoolRect.X + PoolRect.SizeX * 0.5f);
	const int32 PoolCentreY = static_cast<int32>(PoolRect.Y + PoolRect.SizeY * 0.5f);
	const int32 PoolOuterX = static_cast<int32>(PoolRect.X) + 10;	// the 1-layer annulus
	const FColor PoolCentre = Pixels[PoolCentreY * DrawW + PoolCentreX];
	const FColor PoolOuter = Pixels[PoolCentreY * DrawW + PoolOuterX];

	int32 PoolLitPixels = 0;
	for (int32 Y = 0; Y < DrawH; ++Y)
	{
		for (int32 X = 0; X < DrawW; ++X)
		{
			if (InRect(PoolRect, X, Y) && Pixels[Y * DrawW + X].R >= 20)
			{
				++PoolLitPixels;
			}
		}
	}

	AddInfo(FString::Printf(
			TEXT("loading: pool centre (%d,%d,%d) at (%d,%d), outer ring (%d,%d,%d) at "
				 "(%d,%d), %d px above backdrop inside the pool rect"),
			PoolCentre.R, PoolCentre.G, PoolCentre.B, PoolCentreX, PoolCentreY,
			PoolOuter.R, PoolOuter.G, PoolOuter.B, PoolOuterX, PoolCentreY,
			PoolLitPixels));

	TestTrue(FString::Printf(
			TEXT("the light pool covers its rect - %d px above the backdrop inside "
				 "GNLoadingPoolRect, need 100000 of 156400"),
			PoolLitPixels),
		PoolLitPixels >= 100000);

	TestTrue(FString::Printf(
			TEXT("the light pool's rings actually accumulate - centre R=%d, outermost "
				 "ring R=%d, need a falloff of at least 15 sRGB levels. Equal values "
				 "mean alpha is back at 1.0 and the pool is one flat slab again"),
			PoolCentre.R, PoolOuter.R),
		PoolCentre.R > PoolOuter.R + 15);
```

**Sabotage that must turn it red:**

| Sabotage (one line) | Effect |
|---|---|
| `cpp:161` alpha `0.045f` → `1.0f` | Centre and outer both ≈ (128,119,112) → `PoolCentre.R > PoolOuter.R + 15` fails. Under the **old** assertion: the pool contributes 0 px to 141..199 and the rule/overline still supply ~1,000 → green |
| `cpp:934` `Ring < 0` | `PoolLitPixels = 0` → the coverage assertion fails |

**Verification:** same RHI run; the `AddInfo` line prints all three numbers. Predicted (90,87,82) / (41,38,35) / 156,400.

---

## 3. Item 3 — the teardown-recipe trap

### 3.1 The chain, with its lines

1. `GNLoadingScreen.h:164-168` — the wiring recipe: *"the wiring recipe … is to gate the remove on CanDismissNow()"*.
2. `GNLoadingScreen.cpp:1870-1871` — `CanDismissNow()` returns `(ProgressState == Complete) && (GetCompletionDwellRemaining() <= 0.0f)`.
3. `GNLoadingScreen.cpp:1662-1665` — `SetProgressState` refuses `Complete` when `!StreamableHandle.IsValid()`.
4. `GNLoadingScreen.cpp:1508-1512` — `BeginLoadForArea` returns **false** and stays `NoSource` for a null path or an uninitialised `UAssetManager`. That is a reachable, documented outcome.
5. `Tests/GNLoadingScreenTests.cpp:1433-1434` — the suite deliberately pins `TestFalse("a screen with no load must never claim it can be dismissed", …)`.

So the state the class calls honest — "no load in flight" — is **permanently non-dismissible**, and a future flow that follows the header's one-line recipe soft-locks on it. The audit's G2 is correct, and it is a defect of the *contract*, not of `CanDismissNow`'s completeness logic (which is right).

### 3.2 Corrected header recipe — `GNLoadingScreen.h:164-168`

**Old:**

```cpp
// ⛔ THE SCREEN STILL REMOVES ITSELF NEITHER NOW NOR EVER. Teardown belongs to
// whoever owns the flow; a widget that took itself down would be guessing. The
// dwell is a QUERY, and the wiring recipe (which this class does not own, and
// which is reported as a dependency rather than performed) is to gate the remove
// on CanDismissNow().
```

**New:**

```cpp
// ⛔ THE SCREEN STILL REMOVES ITSELF NEITHER NOW NOR EVER. Teardown belongs to
// whoever owns the flow; a widget that took itself down would be guessing. The
// dwell is a QUERY, and the wiring recipe has TWO branches, because the screen
// has two terminal states and only one of them is a completion:
//
//   BeginLoadForArea() returned TRUE
//     Remove when CanDismissNow() is true. It becomes true only after the engine
//     has reported HasLoadCompleted() AND the minimum dwell has been served.
//
//   BeginLoadForArea() returned FALSE
//     (a null path, or UAssetManager::IsInitialized() false - cpp:1508-1512)
//     Nothing is loading and nothing ever will, so Complete is UNREACHABLE:
//     SetProgressState refuses it without a handle (cpp:1662-1665), and the
//     completion arm of CanDismissNow() therefore stays false forever. The
//     screen becomes dismissible through the REFUSAL arm instead: the same
//     minimum dwell, measured from the refused attempt. Do not spin waiting for
//     a completion that cannot occur - that wait is the soft-lock this branch
//     exists to prevent.
//
// A screen that was NEVER asked to load anything is dismissible through neither
// arm. There is no flow that owns it, and it says so by staying false forever.
```

### 3.3 Corrected API doc — `GNLoadingScreen.h:664-668`

```cpp
	/** The one question a teardown owner should ask, and the only supported
	 *  reason to remove this screen. False while the engine still says "loading",
	 *  which makes it impossible to dismiss a screen mid-load by accident.
	 *
	 *  ⛔ TWO ARMS, AND THE SECOND IS NOT A CONVENIENCE. Complete is refused
	 *  without a real handle (SetProgressState), so a screen whose
	 *  BeginLoadForArea() returned false can never satisfy the completion arm.
	 *  Without the refusal arm this function is false forever in a REACHABLE
	 *  state, and a flow that follows the recipe at the top of this header
	 *  soft-locks. A screen that was never asked for a load returns false through
	 *  both arms, deliberately. */
```

### 3.4 Product changes

**(a) New member — `GNLoadingScreen.h:839-840`:**

```cpp
	bool bTreeBuilt = false;
	bool bReducedMotion = false;
	/** Whether BeginLoadForArea() has been called since the last phase change.
	 *  A refused request (null path / no AssetManager) is a DIFFERENT state from a
	 *  screen nobody has asked anything: the first may be dismissed once the
	 *  minimum dwell is served, the second may not. See CanDismissNow. */
	bool bLoadAttempted = false;
```

**(b) `GNLoadingScreen.cpp:1496-1498` — set it before the refusal return:**

```cpp
	SecondsInState = 0.0f;
	// The screen has now been ASKED. Set before the null-path return below, so
	// "asked and refused" is distinguishable from "never asked" - the two have
	// different dismissal rules.
	bLoadAttempted = true;
```

**(c) `GNLoadingScreen.cpp:1599` (in `AdvancePhase`, beside the dwell reset):**

```cpp
	SecondsInState = 0.0f;
	// ⛔ AND THE REFUSAL FACT RESETS WITH IT. The new area has not been attempted
	// yet; carrying bLoadAttempted across would make the next area's screen
	// dismissible before anything had been asked for it.
	bLoadAttempted = false;
```

**(d) `GNLoadingScreen.cpp:1870-1871` — `CanDismissNow`:**

```cpp
	const bool bCompleteAndHeld =
		(ProgressState == EGNLoadingProgressState::Complete)
		&& (GetCompletionDwellRemaining() <= 0.0f);
	const bool bRefusedAndHeld =
		(ProgressState == EGNLoadingProgressState::NoSource)
		&& bLoadAttempted
		&& (SecondsInState >= FMath::Max(0.0f, MinimumDwellSeconds));
	return bCompleteAndHeld || bRefusedAndHeld;
```

`SecondsInState` is already reset by `BeginLoadForArea` (`cpp:1498`) and clamped against negative deltas by `AdvanceDwell` (`cpp:1838`), so the refusal arm inherits a live, monotone clock with no new timing.

### 3.5 The missing assertions — append to `HoldsAtCompletion`, after `Tests:1515`

```cpp
	// ⛔ G3: THE POSITIVE DIRECTION OF THE GATE. Every CanDismissNow assertion in
	// this file (:1433, :1448) is TestFalse, so a gate stuck false forever passed
	// the whole suite. The screen is in Complete with a live dwell right here -
	// the only state in which the gate can be true - so this is the one place the
	// claim can be proved rather than restated.
	TestFalse(TEXT("a completed screen is not dismissible while its dwell is owed"),
		Screen->CanDismissNow());
	const float Owed = Screen->GetCompletionDwellRemaining();
	Screen->AdvanceDwell(Owed - 0.01f);
	TestFalse(TEXT("not dismissible one tick before the dwell is spent"),
		Screen->CanDismissNow());
	Screen->AdvanceDwell(0.02f);
	TestTrue(TEXT("dismissible exactly when the dwell is spent and the engine says "
				  "Complete"),
		Screen->CanDismissNow());

	// ⛔ AND THE TRAP THE OLD RECIPE HID. BeginLoadForArea returning false is a
	// real outcome (null path / no AssetManager, cpp:1508-1512) and Complete is
	// refused without a handle (cpp:1662-1665), so "gate the remove on
	// CanDismissNow()" used to soft-lock that screen forever. The rule:
	//   never asked        -> never dismissible;
	//   asked and refused  -> dismissible after the same minimum dwell.
	UGNLoadingScreen* Refused = MakeCheckedScreen(*this);
	if (Refused == nullptr)
	{
		return false;
	}
	Refused->SetMinimumDwellSeconds(0.75f);
	Refused->AdvanceDwell(20.0f);
	TestFalse(TEXT("a screen that was never asked to load anything is not dismissible"),
		Refused->CanDismissNow());
	TestFalse(TEXT("BeginLoadForArea with a null path is the honest no-source outcome"),
		Refused->BeginLoadForArea(EGNLoadingScreenPhase::Park, FSoftObjectPath()));
	TestFalse(TEXT("a load that was just refused is not instantly dismissible"),
		Refused->CanDismissNow());
	Refused->AdvanceDwell(0.74f);
	TestFalse(TEXT("still not dismissible a tick before the minimum dwell is served"),
		Refused->CanDismissNow());
	Refused->AdvanceDwell(0.02f);
	TestTrue(TEXT("a refused load becomes dismissible once the minimum dwell is "
				  "served, so the documented recipe cannot soft-lock"),
		Refused->CanDismissNow());
	Refused->AdvancePhase();
	Refused->AdvanceDwell(10.0f);
	TestFalse(TEXT("advancing to a new area withdraws the dismissal until that area "
				   "has been attempted"),
		Refused->CanDismissNow());
```

This keeps the loading suite at 13 tests / 270 total (`-nullrhi`), so it does not disturb the count of record. `Tests:1433` continues to pass unchanged: that screen never calls `BeginLoadForArea`, so `bLoadAttempted` is false.

### 3.6 Sabotages that must turn it red

| Sabotage (one line) | Expected failure |
|---|---|
| Restore `return (ProgressState == Complete) && (GetCompletionDwellRemaining() <= 0.0f);` | `"a refused load becomes dismissible once the minimum dwell is served…"` |
| Delete `&& bLoadAttempted` from the refusal arm | `"a screen that was never asked to load anything is not dismissible"` (and the old `:1433` assertion, which is the point) |
| Delete `bLoadAttempted = false;` in `AdvancePhase` | `"advancing to a new area withdraws the dismissal…"` |
| `return false;` at the top of `CanDismissNow` | `"dismissible exactly when the dwell is spent…"` — this is the exact stuck-false gate G3 names |

### 3.7 Verification

`-nullrhi` suite (`_staging\run_suite.ps1`): all 13 loading tests, the four new `TestTrue`s green on the shipped code, and each sabotage reddens exactly the named line. No renderer needed.

---

## 4. Item 4 — the screen has no production caller. Options, not a choice.

**Verified here (2026-12-07):**

- 13 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`s in `Tests/GNLoadingScreenTests.cpp`.
- `grep -rn "UGNLoadingScreen|GNLoadingScreen.h|BeginLoadForArea|CanDismissNow|GNLoading" Source Config` (excluding the class and its test) returns **one hit, a comment**: `Tests/GNMenuWidgetRenderTests.cpp:113`.
- `Config/` has no loading-screen key; its only "loading" hit is `bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically` (`DefaultEngine.ini:918`), unrelated.
- No `Content/` asset and no GameMode reference (audit §2 R0; not re-verified here — see §5).
- The project travels with `UGameplayStatics::OpenLevel(World, DestinationLevelName, true)` — `GNMenuSystem.cpp:1356` and `:1435`. That call is **blocking**, which constrains option A.

### Option A — wire it

Add a production caller in the travel flow. Because `OpenLevel` blocks, this means one of:

1. **Movie-player path.** Build the widget, hand its `TakeWidget()` to `FLoadingScreenAttributes::WidgetLoadingScreen` and let the engine's movie player present it during the map load (`MoviePlayer.h:135-150`, the same struct the header already cites for `MinimumLoadingScreenDisplayTime`). The class's own tick still cannot run during the blocking call, so `PollProgress` would have to be driven from a pre-load streaming phase or the screen would sit at `NoSource`.
2. **Pre-stream then travel.** `BeginLoadForArea` the target package, show the widget, remove it on `CanDismissNow()`, then `OpenLevel`. This is the only variant where the class's own progress source is the thing on screen, and it also makes item 3's recipe load-bearing immediately.

*Implication:* the first option that makes the feature real; a gameplay-lane change in `GNMenuSystem`, not a UI-lane one; and it is the option most exposed to the teardown trap (§3), so §3 should land first either way. *Verification:* a packaged run that clicks Play and records the screen on viewport during a real travel, with a real percentage on it.

### Option B — delete it

Remove `GNLoadingScreen.{h,cpp}` and `Tests/GNLoadingScreenTests.cpp` (13 tests).

*Implication:* the build stays green (nothing references it — that is exactly what the grep above proves), the suite drops 270 → 257 under `-nullrhi`, and the honesty contract plus its 13 tests are gone. Cheapest, and it makes the repo state what actually ships. *Verification:* build green, suite count, grep 0.

### Option C — keep it dormant, change the documentation

Record in `docs/ROADMAP.md` and `README.md` §1.3 that the class is **library-only, with no production caller**, citing this audit and the grep. Keep the 13 tests.

*Implication:* no product change; the screen still never appears; the risk is a future reader assuming a feature that is not wired. A negative call graph cannot be asserted from a unit test, so the check is a documentation row plus a grep receipt, re-runnable in one command. *Verification:* the roadmap row exists and the grep above is its receipt.

**Not chosen here, per the brief.** Whichever is chosen, §3 should land if the class is kept: the trap only bites the moment someone finally wires it.

---

## 5. Residuals, and what this spec does not claim

1. **The current tree has no RHI render.** The only loading PNG on disk is `Saved/shots/gn_loading_screen.png`, 2026-11-14 15:28, from the **UE 5.8** run (`testrun_w251_rhi_rhi.log`). It predates the 2026-12-06 changes (flat pool at alpha 1.0, `ColumnWidth` 460, `ColumnHeight` ~210) *and* the rain-anchor fix (`ce1fa9e`). Its **colour** measurements are layout-independent and are what §1.4 and §2 are calibrated on; its **geometry** is not current.
2. **The bucket distribution in §1.5 is arithmetic, not a measurement.** It follows from the double-sRGB model calibrated to the pool's measured (90,86,83). If the 5.9 renderer transforms differently, the buckets move; the *direction* (six clusters, none pool-sized) is robust to any transform that preserves the seven-step falloff, but the exact areas per bucket are not.
3. **The rain counts in §2.1 are derived** from the LCG (replicated here) and the layout, not measured on the current tree. The 5-of-15-outside-the-exempt-rects figure is the one number to re-read from the `AddInfo` line before trusting the 3-column threshold.
4. **No `Content/` byte-scan was run.** "There is no loading-screen asset" is the audit's finding (§2 R0), not re-measured here.
5. **A faint element that shares a luminance bucket with a pool ring is still invisible** to the rule in §1.7. The old `== 1` rule caught it; with six pool bands, bucket clustering cannot. Catching it needs a spatial *and* per-band instrument (or exporting the ring geometry so the test can predict each bucket's area) — a larger change, deliberately not proposed here.
6. **`MeasureContrast` is used only by this test** (`GNLoadingScreenTests.cpp`), so the signature change in §1.7 has no other call site — verified by grep in this file; not re-checked across the whole repo.

### UNVERIFIED

- **Current-tree RHI rendering: unmeasured.** No 5.9 RHI run lists `RendersWithMeasuredContrast` (`testrun_w99e1_nullrhi.log.copy` has 0 hits; the last RHI listing is `testrun_w251_rhi_rhi.log`, UE 5.8.4, 2026-11-14).
- The predicted six-cluster split and the per-bucket areas.
- The rain's current pixel/column counts.
- That no text-antialias cluster reaches 461 px in the *current* (600-px column) layout.
- The absence of a `Content/` loading asset (audit-sourced).
- The 5.9 renderer's sRGB transform being identical to the 5.8 one.

---

## 6. Receipts used

| Source | What it establishes |
|---|---|
| `Saved/shots/gn_loading_screen.png` (1280×720, 2026-11-14 15:28) | Pool = 156,400 px of exactly (90,86,83) — flat, full rect. Rain rendered as one 2-px column at x=0..1, rows 0..72, colour (160,164,170). Band 75..140: 157,310 px, 910 outside the pool, **0** in the upper frame. Band 141..199: 1,255 px (divider 467, overline 456, AA/rain 332) |
| `_staging/testrun_w251_rhi_rhi.log:7011-7017` | The historical render-test measurements: 4 text clusters, pool 156,432 px @ 2.44:1, rain band 157,258, pool band 1,255 |
| `Source/GrandpaNight/GNLoadingScreen.cpp` | `:116` Divider, `:143-161` pool alpha rationale, `:161` Pool colour, `:303-306` ring geometry, `:918-987` ring build, `:1060`/`:1084` rain colour/anchor, `:1498` dwell reset, `:1508-1512` refusal path, `:1592-1599` AdvancePhase reset, `:1662-1665` Complete refusal, `:1838` AdvanceDwell clamp, `:1852-1872` CanDismissNow |
| `Source/GrandpaNight/GNLoadingScreen.h` | `:100-124` deletable by construction, `:145-153` pool design, `:164-168` the teardown recipe, `:664-668` CanDismissNow doc, `:839-840` private flags |
| `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` | `:398-405` FCluster, `:420-475` MeasureContrast, `:1433-1448` the false-half assertions, `:1486-1515` the resident-load block, `:2187-2190` the call, `:2232-2286` the pool rule, `:2350-2453` the two false greens |
| `git log -S "SetAnchors(FAnchors(XJitter"` | The rain-anchor fix landed in `ce1fa9e`; the 11-14 PNG predates it |
| `grep -rn` over `Source`/`Config` | No production caller; 13 tests; only hit outside the three files is a comment at `GNMenuWidgetRenderTests.cpp:113` |
