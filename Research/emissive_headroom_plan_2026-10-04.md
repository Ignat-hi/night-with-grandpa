# Emissive headroom: the computed target, the tonemapper curve, and the gate that measures it

**Lane:** read-only analysis. No build, no tests, no editor, no `.uasset` touched.
**Date:** 2026-10-04. **Subject:** objective #7's "emissive eyes DONE (§E2 flicker chain wired +
pixel-verified)" — the chain is wired, the **visibility** claim is not, and this document
computes the number that fixes it instead of guessing it.
**Files written:** this file, and `_staging/build/emissive_headroom_gate_v43.py`.

---

## 0. THE ANSWER FIRST

> ## Set `EyeEmissive` = **0.575** (from **4.0**).
> ## Predicted crest luma **187–210 / 255** depending on which of the two possible graph wirings
> ## is real. **Neither clips.** The crest ceiling is 245 and the hard clip is 255.

| | value | where it comes from |
|---|---|---|
| **Target `EyeEmissive`** | **0.575** | solved through the engine's own Filmic curve, §3 |
| Robust window | **0.36 – 0.82** | every value in it keeps c1 inside 0.15–0.45 **under both** candidate wirings **and** keeps the crest under 245 |
| **Predicted crest** | **210.0 / 255** (full-window wiring) · **187.4 / 255** (clamp-floored wiring) | §3.4 |
| Predicted trough | 152.1 / 255 | §3.4 |
| Predicted c1 | **0.310** · **0.216** | band 0.15–0.45, target 0.30 |
| **K-free statement** | required crest linear radiance **L = 0.745373** (= 210.0/255) | this is the number that does not depend on exposure |
| Exposure gain **K** | **0.894627** | solved from the shipped reading, §3.2 — **UNVERIFIED until measured** |
| Curve ceiling | **259.43 / 255** | `FilmWhiteClip = 0.04`, §2 |
| Luma that actually clips | **L ≥ 10.137** | §2.4 |

**Why 0.575 and not the shipped 4.0.** At 4.0 the crest lands at **251.0/255**, and the curve's
own slope there is **1.25 luma per unit of radiance** against **595** near L = 0.1 — a **476×
compression**. A breath that swings its input across a 476× compression moves the displayed
value by ~3 units, and 3 units is inside the 8-bit quantisation of a dark surround. The breath
is not weak; it is **arithmetically invisible**, and no amount of sampling will find it.

⛔ **The single most important caveat, and it is not optional:** the prior lane's transfer
measurements (**3.41** luma/emissive-unit at 8.0, **26.62** at 0.5) **cannot pin K**. Proven in
§3.3: that pair is the Filmic curve multiplied by **one single constant, 2.118570** — identical
to six significant figures on *both* numbers. A pair that is off by the same factor twice is not
a pair of measurements of the eye core; it is a measurement of something else multiplied by a
constant. **K must be measured on the core, which is what the gate in §4 does.**

---

## 1. The current material state, measured

Re-derived from the bytes of `Content\GN_Character\GN_Face.uasset` (**21,187 B**). Nothing in
this section is inherited from the brief. Three claims in the brief are **corrected** below.

### 1.1 How the file was read, and how the read was proved

The name table was walked with the format proven from engine source, not guessed:

`Engine/Source/Runtime/Core/Private/UObject/UnrealNames.cpp:4505-4508` — the save side writes
`FString Str` then `uint16 NonCasePreservingHash` then `uint16 CasePreservingHash`. `FString`'s
length prefix **includes the terminating NUL**, which is what makes the four printable junk
characters between names in a byte dump legible instead of mysterious. Verified on three
consecutive entries before trusting the walk:

```
0x0002B7  06 00 00 00 | 41 6c 70 68 61 00 | 5f 2a 0e f4 | 12 00 00 00 | 61 6e 74 61 67 5f 65 79 65 …
          len=6         "Alpha\0"           2×u16 hash   len=18        "antag_eye_mask_4k\0"
```

**Name table: 143 entries, starting at `0x000220`, 25 of 26 probe names recovered.** The one
miss is itself a finding (§1.4).

The property-tag wire layout was established empirically rather than assumed, because the
new-format path in `CoreUObject/Private/UObject/PropertyTag.cpp:439-490` does not fit this
package and the legacy path at `:216-229` is missing a field. The layout was then **pinned by a
raw hex dump** of the `MinDefault` tag at `0x003EED`, not inferred:

```
0x003EED  50 00 00 00  00 00 00 00  31 00 00 00  00 00 00 00        |P.......1.......|
0x003EFD  00 00 00 00  04 00 00 00  00 cd cc 4c 3f  4e 00 00        |...........L?N..|

  +0  (0x003EED) = 80    "MinDefault"     Name.ComparisonIndex
  +4  (0x003EF1) = 0                      Name.Number
  +8  (0x003EF5) = 49    "FloatProperty"  Type.ComparisonIndex
  +12 (0x003EF9) = 0                      Type.Number
  +16 (0x003EFD) = 0                      <-- an int32 that is ALWAYS 0 here
  +20 (0x003F01) = 4                      Size
  +24 (0x003F05) = 0x00                   Flags (uint8)
  +25 (0x003F06) = 0.800000012            <-- the value, an UNALIGNED float32
```

So, from a tag's start: **`Size` at +20, `Flags` at +24, value at +25**, and a tag's start is
the position of the `FloatProperty` type-index **minus 8**. The discriminator was not "it
parsed" but **three-for-three exact decimal agreement** with two independently-known authored
constants (`FlickerMin 0.55`, `FlickerMax 1.45`) plus `EyeEmissive 4.0`. A wrong offset does not
produce 0.55, 1.45 and 4.0 at the same displacement.

⛔ **The near-miss is worth recording, because it is this project's oldest failure.** My first
pass measured the value as "tag+17" — which was *accidentally* right, because the offset was
counted from the **type-index position** (`+17` from there = `+25` from the tag start). Writing
that number down as a tag-relative offset and then re-deriving the tag starts from it produced
**12 wrong pointers out of 13**, and a `COUNT = 0` on the verification pass. ⛔ **A pointer that
was measured from one origin and reported from another is not a pointer.** Every offset in the
table below is from the tag start, and the `COUNT = 13` in the verification run is the receipt.

⛔ **Note on the two false positives this layout admits.** A raw scan for the `FloatProperty`
type-index finds **15** hits; **13** are genuine (they carry `Name.Number == 0`,
`Type.Number == 0`, `Size == 4` **at +20** and `Flags == 0` **at +24**). The other two, at
`0x000044` and `0x00013E`, are the byte sequence `49` appearing inside the header and the
embedded **JPEG thumbnail** (`JFIF` magic). **A count of 15 here would have been a count of a
thumbnail.** A third decoy exists: the int32 `80` (`MinDefault`) occurs at `0x001C7B` inside an
all-zero struct, so a name-first scan finds it first.

### 1.2 Every float in the package — 13 tags, complete

| property | tag start | value | what it is |
|---|---|---|---|
| `SamplingScale` | `0x0037AC` | **1.0** | texture sample |
| `SamplingScale` | `0x003844` | **1.0** | texture sample |
| `MinDefault` | `0x003EED` | **0.800000012** | ⛔ `Clamp`'s **literal** min |
| `MaxDefault` | `0x003F0A` | **1.20000005** | ⛔ `Clamp`'s **literal** max |
| `R` | `0x003FCC` | **0.5** | `MaterialExpressionConstant` |
| `R` | `0x00408E` | **0.0500000007** | `MaterialExpressionConstant` |
| `ConstB` | `0x004349` | **1.38199997** | breath frequency, rad/s |
| `ConstB` | `0x004460` | **0.419999987** | breath amplitude |
| `ConstB` | `0x004577` | **45.8699989** | role **UNVERIFIED** |
| `ConstB` | `0x00468E` | **0.0299999993** | role **UNVERIFIED** |
| `DefaultValue` | `0x0049D1` | **4.0** | **`EyeEmissive`** |
| `DefaultValue` | `0x004AF5` | **0.550000012** | **`FlickerMin`** |
| `DefaultValue` | `0x004C70` | **1.45000005** | **`FlickerMax`** |

`COUNT = 13` on the verification pass, and 13 is every `FloatProperty` in the package.

Graph shape from the name table (`0x000220`, 143 entries): the classes present are
`MaterialExpressionAdd`, `Clamp`, `Constant`, `LinearInterpolate`, `Multiply`,
`ScalarParameter`, `Sine`, `TextureSample`, `Time` (indices 132–140). Textures:
`antag_eye_mask_4k` and `antag_face_4k`. Material flags: `BLEND_Opaque`, `MD_Surface`,
**`MSM_DefaultLit`** — so the emissive is an ordinary opaque emissive and **is** tonemapped;
there is no post-tonemap emissive bypass to exploit.

### 1.3 ⛔ Three corrections to the brief

**(a) `BreathAmp 0.42` is NOT a named scalar parameter.** The name `BreathAmp` occurs **zero**
times in the package — it is not in the 143-entry name table. The value 0.42 exists as
`ConstB = 0.419999987`, i.e. **the literal B constant of a `Multiply` node**. The brief's number
is right; its *kind* is wrong, and the difference matters: a `ConstB` cannot be swept from a
console or a test without opening the editor, whereas a `ScalarParameter` can. Anyone planning
to tune the amplitude at runtime will find nothing to tune.

**(b) The frequency is NOT on a `Period` property.** `Period` is **absent from the name table
entirely** — the single probe my walker missed. Engine source says why that is meaningful:

```
Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionSine.h:23   float Period = 1.0f;
Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionTime.h:24   uint32 bOverride_Period:1 = false;
Engine/Source/Runtime/Engine/Public/Materials/MaterialExpressionTime.h:28   float Period = 0.0f;
```

Both `Sine` and `Time` nodes exist in this material, so both would carry a `Period` property
tag, so the name `Period` would be in the table. It is not. **The frequency is therefore set on
a `Multiply` feeding the `Sine`, exactly like the amplitude** — and `MaterialExpressionTime.h:24`
confirms `bOverride_Period` is false, so `Time` is unbounded and the wrap does not apply.

**(c) The `Clamp` window is 0.55–1.45 via *wired parameters*, not via its own defaults.** The
brief's parenthetical — "the `Clamp` Min/Max (`FlickerMin 0.55` / `FlickerMax 1.45`)" — reads as
though those numbers are the Clamp's min and max. They are not:

- the Clamp node's **literal** `MinDefault` / `MaxDefault` are **0.80 / 1.20**;
- **0.55 / 1.45** are the `DefaultValue`s of the two `ScalarParameter`s, and the node comments
  in the package say so in plain text. The ASCII payloads begin at byte **`0x004C29`** and
  **`0x004DA4`** (each preceded by the int32 `0x3A` = 58, a 57-character string plus its NUL):

```
"E4 breath window FlickerMin (wired to the emissive Clamp)"
"E4 breath window FlickerMax (wired to the emissive Clamp)"
```

Engine source confirms the mechanism — `MaterialExpressionClamp.h:39-43`:

```
39: UPROPERTY(EditAnywhere, Category=MaterialExpressionClamp, Meta=(OverridingInputProperty = "Min"))
40: float MinDefault = 0.0f;
43: UPROPERTY(EditAnywhere, Category=MaterialExpressionClamp, Meta=(OverridingInputProperty = "Max"))
```

so a connected input **overrides** the literal. **The effective window is 0.55–1.45, ratio
2.6364** — the brief's number is right for the running material, and wrong for the Clamp node.
This distinction is the whole difference between a 2.64× input swing and a 1.50× one.

### 1.4 What the breath arithmetic predicts

`ConstB = 1.38199997` is the breath's angular frequency:

```
f = 1.38199997 / 2π = 0.21995213 Hz
T = 1 / f            = 4.546442 s
```

⛔ **This confirms the brief's "period 4.5464 s" to five significant figures, and it is the
first inherited number in this document that survived a re-derivation.** The author typed a
period of 4.5464 s and the node stores `2π/4.5464 = 1.382013` as float32 `1.38199997`.

The modulation therefore sweeps the window **[0.55, 1.45]**, and at the shipped
`EyeEmissive = 4.0` the **effective linear radiance entering the tonemapper swings
`4.0 × [0.55, 1.45] × K = [2.46, 6.48]`** at K = 0.894627. Over that range the Filmic curve
returns **244.60 → 253.52** (§2.2): a **8.9 luma** total swing, on a signal that crosses the
point where the curve has already flattened. That is the saturation, stated as arithmetic.

⛔ **`ConstB = 45.8699989` and `ConstB = 0.0299999993` are UNVERIFIED as to role.** They are
`Multiply`/`Add` B-literals with their A inputs wired (`ConstA` is absent from the name table,
so every one of these nodes has A connected and uses the B literal). `45.8699989` as rad/s is
7.3004 Hz — a plausible second shimmer; as a period multiplier it is something else entirely.
**I did not guess.** §3.4 brackets the answer across both plausible wirings instead, and §4
measures which one is real.

---

## 2. The tonemapper model, from engine source

### 2.1 ⛔ The active tonemapper is **Filmic**. Not ACES. Not AgX.

This is the crux of the whole document, and it is not what the brief assumed.

```
Engine/Source/Runtime/Engine/Private/Scene.cpp:440
    TonemappingMethod = ETonemappingMethod::Filmic;
```

The enum has **exactly two** members — `Engine/Source/Runtime/Engine/Classes/Engine/Scene.h:74-79`:

```
74: enum class ETonemappingMethod : uint8
75: {
76:     Filmic UMETA(DisplayName = "Filmic"),
77:     StandardACES UMETA(DisplayName = "Standard ACES", ToolTip = "Film settings do not apply to this method."),
78:     MAX,
79: };
```

⛔ **AgX does not exist in this build.** It is not in the enum, not in
`TonemapCommon.ush:22-24` (`TONEMAPPING_METHOD_Filmic 0`, `TONEMAPPING_METHOD_ACES 1`), and not
in any shader under `Engine/Shaders`. Any tuning note that says "AgX" for this project is
describing a different engine.

**It is Filmic, and the project does not override it.** `Config\DefaultEngine.ini` is **898
lines**; a scan for `r.Tonemapper`, `r.LUT.`, `AgX`, `r.HDR.Display`, `WorkingColorSpace`
returns **exactly one hit**:

```
84: WorkingColorSpaceChoice=sRGB
```

The only override path is `r.LUT.TonemappingMethod`, whose default is `-1` =
"Use PostProcessSettings (default)" (`Renderer/Private/PostProcess/PostProcessCombineLUTs.cpp`,
`TEXT("r.LUT.TonemappingMethod"), -1`), and that resolves to the `Scene.cpp:440` default above.

So the brief's "if the project uses ACES, quote the ACES fit; if AgX, quote that instead"
resolves to **neither** — the answer is the Uncharted-2-style log filmic curve, which *is* the
family ACES's RRT approximates, but is not ACES. Quoting the ACES fit here would have produced
confidently wrong arithmetic.

### 2.2 The curve, exactly

The chain, for a **neutral** input, in order:

| # | step | source |
|---|---|---|
| 1 | scene linear → `WorkingColorSpace.ToAP1` | `PostProcessCombineLUTs.usf:375` |
| 2 | blue correction, `BlueCorrection = 0.6` | `Scene.cpp:436`, `PostProcessCombineLUTs.usf:181` |
| 3 | `FilmToneMap(ColorAP1)` | `PostProcessCombineLUTs.usf:184` → `TonemapCommon.ush:110-225` |
| 4 | `lerp(ColorAP1, ToneMapped, ToneCurveAmount=1.0)` | `:185`, `Scene.cpp:438` |
| 5 | inverse blue correction | `:188` |
| 6 | AP1 → working space (sRGB) | `:191` |
| 7 | `pow(FilmColor, InverseGamma.Y)` | `:305` |
| 8 | sRGB output → `LinearToSrgb` | `:410-416` |

⛔ **Four steps are provable no-ops on a neutral input, and I checked each rather than assuming
it** (this is the kind of assumption that produces a plausible wrong curve):

- **step 2 / 5, blue correction** — `PostProcessCombineLUTs.usf:167-170`'s matrix has row sums
  `1.0000000000`, `1.0000000000`, `1.0000000001`. Its inverse at `:172-175` has row sums
  `1.000003`, `0.9999963`, `0.99999959`. Neutral in, neutral out.
- **step 3, the glow module** — `TonemapCommon.ush:154-158`. For neutral,
  `rgb_2_saturation()` (`:140-146`) is **0**, so
  `s = sigmoid_shaper((0 − 0.4)/0.2) = sigmoid_shaper(−2)`. `ACESCommon.ush:292-299` gives
  `t = max(1 − |0.5·(−2)|, 0) = 0`, `y = 1 + (−1)(1 − 0) = 0`, return `0.5·0 = 0`. So
  `RRT_GLOW_GAIN * s = 0.05 × 0 = 0`, and `glow_fwd(yc, 0, 0.08)` returns 0 on **all three
  branches** of `ACESCommon.ush:238-248`. `addedGlow = 1`.
- **step 3, the red modifier** — `TonemapCommon.ush:167-171` scales by `hueWeight * saturation`,
  and saturation is 0.
- **step 3, both desaturations** — `:180` `lerp(dot(W, AP1_RGB2Y), W, 0.96)` and `:221`
  `lerp(..., 0.93)`. `AP1_RGB2Y` (`ACESCommon.ush:59-64`) sums to `0.9999999…`, so `dot(W,W…,W)`
  = W and both are identities.

⛔ **step 7 is also a no-op, and this one decides the whole calibration.**
`PostProcessTonemap.cpp:281`:

```
281: InvDisplayGammaValue.Y = (OutputDeviceValue == EDisplayOutputFormat::HDR_LinearWithToneCurve) ? 1.f : (2.2f / Family.RenderTarget->GetDisplayGamma());
```

At the sRGB display gamma of 2.2 that is **1.0**, so `pow(x, 1.0)` is the identity. `r.TonemapperGamma`
defaults to `0.0f` (`PostProcessTonemap.cpp:46`) → "Default behavior" → the sRGB transform at
`PostProcessCombineLUTs.usf:416`, not the `pow(..., InverseGamma.z)` branch at `:473`.

What remains is the log curve at `TonemapCommon.ush:206-218`, with the constants from
`Scene.cpp:445-449`:

```
FILM_SLOPE = 0.88   FILM_TOE = 0.55   FILM_SHOULDER = 0.26   FILM_BLACK_CLIP = 0.0   FILM_WHITE_CLIP = 0.04
```

**The complete model, K-free:**

> **`displayed_8bit = 255 · LinearToSrgb( FilmicToneCurve(L) )`**, where `L` is the linear
> scene-referred radiance arriving at the LUT after exposure
> (`PostProcessTonemap.usf:523` — `FinalLinearColor = SceneColor · OneOverPreExposure ·
> GlobalExposure · VignetteMask · LocalExposure`).

### 2.3 The model validates on the engine's own calibration point

`TonemapCommon.ush:185-186` sets `InMatch = 0.18`, `OutMatch = 0.18` — the curve is *required* to
map 0.18 → 0.18. That is a known-positive control I did not choose and cannot fudge:

```
ToeMatch       = -0.390277
StraightMatch  =  0.901641
ShoulderMatch  = -0.606186
filmic(0.18)   =  0.180000000      <-- EXACT
```

This check is **baked into the gate** as `selftest_tonemap()`, which raises if
`|filmic(0.18) − 0.18| > 1e-6`. A curve that cannot hit the engine's own calibration point has
no business predicting a crest luma.

### 2.4 The curve table, and where the shoulder is

| L (linear radiance) | displayed /255 | note |
|---|---|---|
| 0.050 | 43.66 | |
| 0.100 | 77.86 | slope 595 luma/unit |
| **0.180** | **117.65** | the calibration point |
| 0.275 | 150.00 | |
| 0.500 | 190.58 | |
| **0.745** | **210.00** | ⭐ **the target crest radiance** |
| 1.000 | 221.04 | |
| 2.000 | 238.81 | |
| **2.939** | **245.00** | ⭐ the crest **ceiling** |
| 5.189 | 251.00 | ⭐ the shipped crest |
| 10.137 | 255.00 | ⭐ **hard clip** |
| — | **259.43** | the curve's **asymptote** |

⛔ **Two things fall out of this table that change how `clipped_px` must be read.**

1. **The curve's ceiling is 259.43/255, not 255.** `FilmicToneMap` asymptotes to
   `1 + FilmWhiteClip = 1.04`, and `LinearToSrgb(1.04) = 1.0155`, so `259.43`. The displayed
   value therefore **exceeds** 255 in linear space and is only clamped by the 8-bit write.
2. **An 8-bit write does not read 255 until L ≥ 10.137.** So the prior lane's
   **`clipped_px = 1` beside `coreMax = 251.0`** is **not this curve saturating** — 251 is
   reachable at L = 5.19, far below the clip. That single pixel is a firefly somewhere else in
   the patch. ⛔ **"1 clipped pixel" was never evidence of saturation, and treating it as such
   would have been reading a noise pixel as a physical fact.**

⛔ **This is also why the 5×-slower probe was confounded, stated exactly.** With `coreMax` pinned
at 251 and one pixel at 255, both breath extremes land in the flat shoulder and clamp to the
**same** stored byte. The mean over the patch then **cannot** move whether or not `Time` ticks.
**The probe returns "still constant" on a perfectly HEALTHY material.** It is not a weak test; it
is a test whose answer is independent of the thing it claims to measure.

**Shoulder, located:** the slope falls from **252 luma/unit at L = 0.3** to **33.5 at L = 1.0**
to **9.46 at L = 2.0** to **1.25 at L = 5.8**. The knee is around **L ≈ 0.8–1.0**. The shipped
crest at **L = 5.19** is **5× past the knee**.

---

## 3. The target, computed

### 3.1 What has to be true

Criterion 1 is `(max − min)/mean` over the **on-eye core**. With the window sweeping
[0.55, 1.45] and `mean` the true time-average of the displayed luma over a breath cycle — **not**
the luma at the window midpoint, because the curve is concave and Jensen's inequality makes
those differ** — the requirements are:

- `(max − min)/mean` lands in **0.15 – 0.45**, aimed at **≈ 0.30** for robustness on both sides;
- the **crest stays below 245**, so it can never clip;
- and the crest must be **below 255 in the 8-bit write**, which per §2.4 means `L < 10.137`.

### 3.2 Solving K from the shipped reading

`K` is the exposure gain: the factor by which auto-exposure multiplies the emissive before the
curve. It is **not** derivable from the material and **not** in any config; it is a property of
the park at night. The one clean handle is the prior lane's own shipped observation:

> shipped `EyeEmissive = 4.0`, observed `coreMax = 251.0` on **30/30** samples.

`coreMax` is a maximum over the patch **and over time**, so it is the **crest**. The crest input
is `EyeEmissive × FlickerMax × K = 4.0 × 1.45 × K`. Inverting the curve:

```
F⁻¹(251.0/255) = 5.188835  ->  4.0 × 1.45 × K = 5.188835  ->  K = 0.894627
```

**Self-consistency check:** `F(4.0 × 1.45 × 0.894627) = 251.000`, against the observed 251.0.
Exact to three decimals.

### 3.3 ⛔ Why the prior lane's transfer numbers cannot be used instead

The brief offers "3.41 luma per emissive unit at 8.0 vs 26.62 at 0.5 — a 7.8× compression" as
the empirical curve. Testing it against the model:

```
ratio demanded        3.41 / 26.62                       = 0.128099
K forced by that ratio alone                               = 0.059695
predicted slopes at that K                               = 7.2243  and  56.3963
quoted                                                    = 3.41    and  26.62
predicted / quoted                                       = 2.118570 and 2.118570   <-- IDENTICAL
```

⛔ **Both are off by the same factor, 2.118570, to six significant figures.** That is the
signature of a measurement taken on a *different patch* and rescaled by a constant — not of a
different exposure. A wrong `K` would move the two numbers by *different* factors, because the
curve is nonlinear. **A single multiplicative constant cannot be absorbed into `K`, so this pair
carries no information about exposure.** It is consistent with the verdict document's own
finding that the patch in question was 98 % surround.

**Consequence:** the *ratio* 7.8× is real and is the compression; the *absolute* slopes are not
usable. `K` must be measured on the core. §4 does that, and reports it as
`exposure_gain.K_linear_per_emissive_unit` with its derivation attached.

### 3.4 The solve, under both candidate wirings

Two wirings are consistent with the bytes, and I did not pick one:

- **M1 "clamp-floored"** — `clamp(0.5 + 0.42·sin(2πft), 0.55, 1.45)`. This uses `R = 0.5` as the
  offset and `ConstB = 0.42` as the amplitude, which are both measured constants sitting
  unassigned. Its raw sine range is `[0.08, 0.92]`, so the **0.55 floor engages and the 1.45
  ceiling never does** — the effective window is **[0.55, 0.92], ratio 1.673**, not 2.636, and
  the breath spends ~38 % of each cycle clamped flat.
- **M2 "full-window"** — the modulation sweeps the whole `[0.55, 1.45]` window sinusoidally.

| `EyeEmissive` | M1 crest | M1 mean | M1 c1 | M2 crest | M2 mean | M2 c1 |
|---|---|---|---|---|---|---|
| 4.000 *(shipped)* | 246.46 | 241.10 | **0.0330** | 251.00 | 246.16 | **0.0508** |
| 1.000 | 213.68 | 204.24 | 0.1175 | 228.92 | 213.40 | 0.1839 |
| 0.700 | 198.12 | 176.91 | 0.1770 | 217.69 | 197.45 | 0.2577 |
| 0.575 | 187.44 | 163.44 | **0.2163** | 210.03 | 186.79 | **0.3102** |
| 0.400 | 163.50 | 136.62 | 0.2865 | 192.62 | 164.01 | 0.4162 |
| 0.300 | 141.79 | 115.17 | 0.3347 | 175.25 | 143.74 | 0.5010 |

**At `EyeEmissive = 0.575` the verdict is in band under BOTH wirings** — 0.216 and 0.310, either
side of the 0.30 target, both inside 0.15–0.45, and both crests (187.4, 210.0) far below 245.

**The robust window is `EyeEmissive ∈ [0.36, 0.82]`** — every value in it satisfies all three
constraints simultaneously under both wirings. That is the range to tune inside; 0.575 is its
comfortable middle.

**The K-free statement, which is what to write on the ticket:**

> **Required crest linear radiance `L = 0.745373`, i.e. displayed 210.0/255.**
> `EyeEmissive = L / (1.45 × K)` = 0.575 at the measured K = 0.894627.
> If K comes back different from the gate, **divide by the new K** — the radiance is the
> physical quantity and does not move.

---

## 4. The measurement script

`_staging/build/emissive_headroom_gate_v43.py` — **872 lines**, compiles clean
(`py_compile`), and its pure helpers are exercised offline by stubbing `unreal`, the harness and
the decoder. **Ten checks, all passing** (this is how three of the prior lane's nine traps were
caught in three seconds each instead of four minutes):

| check | result |
|---|---|
| tonemap control `filmic(0.18)` | **0.18** exactly — the engine's own calibration point |
| inverse round-trip at 251/245/210/150/64 | error **≤ 5.7e-14** |
| shipped-state consistency | `F(4.0×1.45×K) = 251.000` vs observed 251.0 |
| healthy breath (control) | c1 **0.3301 PASS** |
| saturated / dead LED (negative control) | c1 **0.0000 FAIL** — correctly rejected |
| surround-only patch | c1 **0.6796 FAIL** — cannot pass on level lighting |
| `patch_is_flat` | rejects spread 0.412 and `None`; accepts 0.004 |
| `eye_core_rect` | returns **4-tuples**, non-square — the square-default trap is not back |
| `derive_face_az` | `−90 → 0.0`, `180 → 270.0` — the editor-world/PIE split reproduces |
| checkpoint path ≠ polled path | asserted — a shared path kills the editor mid-run |

### 4.1 ⛔ The bug I found in my own first draft, and what it teaches

My first version called `H.load_level()` and read the threat from the **editor world**. That
would have measured the **wrong mesh**, and the reason is the single best finding in this
document:

> **The v43 swap happens in C++, at runtime, inside `BeginPlay`.**
>
> ```
> Source/GrandpaNight/GNThreat.cpp:901   TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");
> Source/GrandpaNight/GNThreat.cpp:916   else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))
> Source/GrandpaNight/GNThreat.cpp:920       MeshComp->SetSkeletalMesh(V43);
> Source/GrandpaNight/GNThreat.cpp:927-929   UE_LOG(..., TEXT("[GNLog] threat mesh swapped %s -> GN_Grandpa_v43; physics bodies now %d"), ...)
> Source/GrandpaNight/GNThreat.cpp:914   TEXT("[GNLog] threat mesh already v43, not swapping again")
> ```

So `BP_Threat.uasset` **legitimately still names the old mesh**. Measured, 77,735 bytes:

```
'GN_Grandpa'      occurrences = 8
'GN_Grandpa_v43'  occurrences = 0
```

and a scan of **every** `.uasset` under `Content\` finds the string `GN_Grandpa_v43` in exactly
**one** file — `GN_Grandpa_v43.uasset` itself. Not one asset references it.

⛔ **`BeginPlay` does not run in the editor world.** So:

- in **PIE** → v43 is loaded, and the brief is right;
- in a plain `-ExecutePythonScript` run → the **77,409,936-byte old `GN_Grandpa`** is loaded, and
  every number describes the wrong mesh.

This is the same species as the az-270 finding in the verdict document: **the earlier lane was
not wrong, it was measuring a different world.** AGENTS.md §4 currently records that `BP_Threat`
references `GN_Grandpa` and that "v43 is UNUSED" — that is **half right and now superseded**: the
Blueprint pointer *is* unused, and v43 *is* live, via C++. The script therefore:

1. **starts PIE** (`editor_play_simulate`, falling back to `editor_request_begin_play`), because
   Simulate-In-Editor is the entry point that survives a headless editor;
2. reads the mesh from the **`SkeletalMeshComponent`**, not the class default and not the
   Blueprint soft pointer — because `SetSkeletalMesh()` at `:920` changes the component, and
   reading the Blueprint would report the old mesh *even in PIE*;
3. **raises rather than emitting a receipt** if the runtime mesh is not v43, on the grounds that
   `:916`'s `LoadObject` can fail and log a Warning while leaving the old mesh in place.

### 4.2 Requirements from the brief, and how each is met

| requirement | how |
|---|---|
| locate the eye patch on **v43** at az 000 | `find_eye_pair` at `thr_frac = 0.60` over the aimed 200×200 head box, **re-located every sample**. `0.60` not `0.75`: at 0.75 only the brighter eye survives, because it sets the bar the dimmer one misses. Unit is a **cluster** (`cluster_blobs`, single-linkage at 9 px), not a blob — each eye is two lobes and the lobe gap is smaller than the eye gap. |
| verify the subject is present | `assert_subject_present()` **raises** on `frame max luma ≤ 1.0` and on `mean == 0` with a non-zero max. A frame with a black background and no subject has a defined mean of 0, so every ratio over it is arithmetic on nothing. This is the gate that would have voided the `lowE4` frame whose apparent `c1 = 0.431 "PASS"` survived until a human opened the PNG. |
| ≥ 24 samples spanning ≥ 2 breath cycles | `N_SAMPLES = 26`; `cycles_ok` and `samples_per_cycle` are **computed and reported**, never assumed. At the measured floor (~0.9 s/sample) that is ~23 s ≈ **5.1 cycles**. `period_estimate_marginal` fires below 6 samples/cycle. |
| report `coreMax` and `clipped_px` per sample | `coreMax_per_sample` and `clipped_px_per_sample` arrays in the receipt, plus the full per-sample record. |
| compute criterion 1 and criterion 4 | both, on the **bright-pixel** statistic of a **flat-verified** core (§4.3). |
| `CaptureViewport` costs ~0.656 s, so 0.5 s is below the floor | the interval is **derived from measured per-call cost** and printed as `sample_interval_s`, with `nominal_0p5s_below_floor` recorded explicitly. Nothing assumes 0.5 s. |
| PNG decode scales with the rect's **y** | rect-only decode via `png_fastpath.rect_field`, and the magnified crop is written **from the same rect** rather than re-decoded. No full-frame decode in the sampling loop. |
| the park depth lattice is a **chirp**, not periodic | **no FFT and no periodogram.** No period is claimed from the samples. The breath period in the receipt is the *authored* 4.54644 s from §1.4, labelled as such, and the sample count per cycle is reported so a marginal estimate is visible rather than hidden. |
| neutralise AA **and read it back** | `H.apply_neutral(...)`, which sets each cvar, reads it back, and **fails the run if any did not take** (`H.apply_neutral` docstring, `capture_eyes_gate_towerhome.py:1275-1296`). |
| the correct cvar is `r.AntiAliasingMethod`; `r.DefaultFeature.AntiAliasing` does not exist | `r.AntiAliasingMethod` is used. The gate **additionally asserts that
`r.DefaultFeature.AntiAliasing` reads `None`**, and raises if it is found set — pinning a cvar
that does not exist is a silent no-op, and the gate refuses to run in a state where someone has
tried. |

### 4.3 ⛔ Why the gating statistic is a *flat-verified core*, and what it can and cannot certify

The prior lesson is exact and it is an algebraic fact, not a tuning observation. With `mean ≤ max`:

```
criterion 1, (max−min)/mean ≤ 0.45   requires   min ≥ 0.550 · max
criterion 4, max/min        ≤ 1.50   requires   min ≥ 0.667 · max
```

⛔ **Both require *every* pixel in the patch to be bright.** So a 60×60 patch holding two eyes
also holds the dark hood between them, and it can satisfy c1 **only** by picking up the
surround's brightness — which is lit by the level, not by the emissive. That is precisely how
the 60×60 pair patch passed at **0.378** while the on-eye core nested inside it read **0.003**,
with the surround moving **63.29 %** and the eye core moving **0.476 %**.

The gate therefore refuses to report a criterion verdict on a non-flat patch:

- `measure_patch` splits the located core into **bright** pixels (`≥ 0.55 ×` the core's own max)
  and **dark**, and computes `flat_spread` across the bright ones only;
- `patch_is_flat` raises `INVALID` — **never `PASS`** — when `flat_spread > 0.06`;
- the reported statistic is over the **bright pixels**, and the dark-pixel count travels with it
  so a reader can see how much of the patch was excluded.

⛔ **And the honest limit, which no statistic in this file can lift:** a pass on a flat bright
core certifies **the emissive on that mesh at that exposure**, nothing else. It does **not**
certify the level's mask lighting (that was the pair patch's false claim), it does **not**
certify the other three levels, and it does **not** certify the material on any mesh other than
the one whose component was read. §5 is about what it still cannot reach.

### 4.4 The transfer-function sweep (optional, and it saves no asset)

`--with-emissive-sweep` sets the `EyeEmissive` scalar **in memory only**. The script calls no
`save_asset`, no `EditorAssetLibrary.save_*`, and writes nothing under `Content\`. It exists so
§3.3's open question — the true `K` — becomes a measurement instead of an inference. Without the
flag the gate runs at the shipped value and saves nothing either way.

---

## 5. The single-eye problem, stated honestly

With the clock running, Grandpa animates, **the eye leaves a fixed rect**, and a single-eye
verdict is **`UNVERIFIED`**. Three options, with their costs:

### (a) Track the eye per frame with a re-located patch — **CHOSEN, and the default**

Re-run `find_eye_pair` on every sample and rebuild the core rect from the located blob.

- **Cost:** ~0.1–0.2 s per sample of pure-Python decode on top of the capture floor, pushing the
  interval from ~0.9 s toward ~1.1 s. Over 26 samples that is ~29 s ≈ 6.4 cycles — still
  comfortably more than the 2 required.
- **Cost:** the rect is no longer constant, so it is no longer *exactly* the same pixels across
  the series. That is a real caveat and it is the price of measuring the right thing.
- **Why it is still the right call:** the alternative measures pixels that are demonstrably not
  the eye. A constant rect over a moving subject does not measure the subject.
- **The control that makes it honest:** the gate computes **both** the re-located core **and** a
  fixed 60×60 rect every sample. ⛔ **The gap between the two series IS the evidence that the eye
  moved.** If they agree, the eye was still and the re-location was unnecessary. If the fixed
  rect reads flat while the tracked core breathes, that is the bug the prior lane hit, caught by
  the instrument rather than by a human reading a PNG.

### (b) Pause the animation but not the game clock — **not possible, and here is why**

⛔ **`MaterialExpressionTime` cannot be paused independently of the game clock, and freezing the
actor cannot achieve the goal either.**

- The `Time` node's `Period` is **not overridden** — `Period` is absent from the name table
  (§1.4b) and `MaterialExpressionTime.h:24` defaults `bOverride_Period = false`. There is no
  `Period` to shorten and no per-material pause: the node samples the engine's global game time.
- `MaterialExpressionTime.h:20` does have `bIgnorePause`, so the node *can* be made to ignore a
  **global** pause (`APlayerController::SetPause` / `UGameplayStatics::SetGamePaused`). But a
  global pause also **stops the world tick**, which stops auto-exposure, which changes the
  exposure `K` — and `K` is precisely the quantity under measurement. Pausing to measure `K`
  destroys `K`.
- Freezing the **actor** (freeze animation / `CustomTimeDilation = 0`) stops the eye from
  moving, and it is the cheapest of the three. ⛔ **But it does not stop the eye from moving in
  the only sense that matters here** — the breath is a *material* animation on `Time`, and the
  Time node keeps advancing regardless of what the mesh is doing. So freezing the actor
  **solves the movement problem and leaves the breath running**, which is the opposite of what
  option (b) was for.

**What (b) would break, concretely:** freezing the actor removes the confound that the *mask
surround* also moves, so the surround stops contributing — that is genuinely valuable, and it is
the one thing (a) cannot fully do, because a re-located bright core still sits inside a surround
that the level lights. The honest recommendation is therefore **not (b) alone but (b) as an
ablation on top of (a)**: run (a) live, then re-run with the actor's time dilation at 0. If the
two agree, the surround is not contributing and the verdict is solid. Cost: one extra run, plus
a live gameplay behaviour that must be restored and verified.

### (c) Accept the two-eye statistic — **available, and it certifies the wrong thing**

The 60×60 both-eyes patch is cheap and stable and needs no per-frame re-location.

- ⛔ **What it cannot certify, stated plainly:** because it holds dark hood, it cannot satisfy c1
  by its own emissive. It passed at **0.378** on a core that was reading **0.003**. **A pass on
  the pair certifies the level's mask lighting, not the emission.** It is a test of the park's
  lighting, mislabelled as a test of the eyes.
- It also inherits the movement problem: the two eyes move in opposite directions under head
  animation, so their mean partially cancels the breath.

**Recommendation:** (a) as the primary, with (b)-as-ablation as the confirming run. (c) is
retained in the receipt **only** as a diagnostic column, explicitly labelled as *not* a criterion.

---

## 6. The acceptance criteria

Per AGENTS.md §4.1: **capture a PNG, open it with `read`, LOOK, describe what you see BEFORE
measuring.** A render nobody looked at is a render that did not happen.

### 6.1 The exact shot

| | |
|---|---|
| **Path** | `Research/evidence/emissive_headroom_v43/head_x6_settle.png` |
| **What** | the aimed **200×200 head box at 6×**, captured in **PIE**, after settle, before sampling |
| **Written by** | `emissive_headroom_gate_v43.py`, unconditionally, before the first sample |
| **Then** | `head_x6_gain3.png` — the same crop ÷ 3, which is the only honest way to check the top end |

⛔ **Why ÷3 and not the 8× series crops.** Dividing a *clipped* 8-bit value by 3 recovers
nothing — a stored 255 could have been 255 or 4000. The prior lane's `gate_head_x6_gain3.png`
was informative because the eye stopped clipping after the divide, which is a **statement about
the divide, not about the scene**. At the target value there must be **no clipped pixel in the
core at all**, and the gate's `clipped_px_per_sample` is the numeric form of that requirement.
**Look at the ÷3 image and confirm the lobes show internal gradient at 1× too** — if they only
resolve after the divide, the tuning has not landed.

### 6.2 What I saw in the committed reference crops, before measuring

`Research/evidence/eyes_flicker_e4_pie/gate_head_x6.png` — a frontal hooded face, almost
entirely black. Two eye clusters at equal height, each a **horizontally-elongated pair of
solid-white lobes** inside a dimmer grey halo; the viewer's-right eye brighter and larger. Faint
dark-maroon mottling across the mask field, a pale segmented rod arcing down the left (hood
rim), a dashed row of grey specks across the upper mask, scattered blue-white fireflies right of
centre.

`gate_head_x6_gain3.png` — the same crop ÷ 3: the lobes resolve into a **dim outer crescent plus
two bright inner lobes**, and the mask falls to near-black.

⛔ **The thing to notice, before any number is computed:** at 1× the lobes are **solid white
with no internal gradient**. That is the visual form of the arithmetic in §2.4 — a core sitting
at L = 5.19, five times past the knee. **The saturation is visible to the eye before it is
visible to a statistic, and the correct response is to look, not to sample harder.**

### 6.3 FAIL versus harness bug

⛔ **A criterion that can pass on a dead LED is not a criterion.** The prior lane noted the
numeric criteria all passed while the eyes were saturated. So each outcome is classified:

| outcome | classification | what it means |
|---|---|---|
| `coreMax` stays within ±2 of 251 for 30/30 samples **and** the ÷3 crop shows no internal gradient | **PRODUCT FAIL** | the tuning did not take. The eye is still saturated. Do not re-sample; re-check that the value was written. |
| c1 in band but `patch_is_flat` false on any sample | **INVALID** | not a pass and not a fail — the patch was not flat, so c1 is measuring the surround. Fix the locator. |
| any sample raises "SUBJECT ABSENT" | **HARNESS BUG** | camera off the eye, or PIE did not start, or the mesh is wrong. **No statistic may be quoted from that run.** |
| `mesh_is_v43` false | **HARNESS BUG** | `BeginPlay`'s swap failed (`:960` logs a Warning and stays put). Every number would describe the old mesh. |
| face azimuth delta > 1° | **HARNESS BUG** | aimed at the back of a head. |
| any AA cvar failed to read back | **HARNESS BUG** | frames are temporal reconstructions; drift is the instrument. |
| `cycles_ok` false or `samples_per_cycle` < 6 | **INCONCLUSIVE** | too few samples to see one breath. Not a fail, not a pass. |
| `clipped_px > 0` in the core | **PRODUCT FAIL** | per §2.4 a clipped pixel means `L ≥ 10.137`, i.e. the crest is ~13× over target. |
| core flat, c1 in band, crest < 245, c4 ≤ 1.50, cycles_ok | **PASS** | and **only** on v43, in PIE, at that exposure, on that level. |

### 6.4 The definition of done

1. `head_x6_settle.png` **looked at**, and the description written down **before** any number.
2. Core crest **< 245**, `clipped_px == 0` on every sample.
3. c1 in **0.15–0.45** on a flat-verified core, ideally **≈ 0.30**.
4. c4 **≤ 1.50**, and the minimum **not** set by an unconverged prefix — the verdict document's
   1.50114 failed by 0.076 % on a minimum from sample 2, ahead of a +1.570 step, and that
   fragility must not be repeated. **Drop nothing; report the sensitivity.**
5. ≥ 2 breath cycles, **≥ 6 samples/cycle**, `CaptureViewport` cost measured and reported.
6. Every cvar neutralised **and read back**; `r.DefaultFeature.AntiAliasing` confirmed absent.
7. The receipt's `exposure_gain.K` replaces the inferred 0.894627, and `EyeEmissive` is
   re-solved as `L / (1.45 × K)`.
8. **The fixed-rect and tracked-core series both present**, with the gap between them stated.

---

## 7. Corrections to the brief, collected

| # | brief says | measured | where |
|---|---|---|---|
| 1 | "if the project uses ACES, quote the ACES fit; if AgX, quote that" | **Filmic.** `Scene.cpp:440`. ACES is the *only* other enum member and AgX **does not exist in this build**. No `r.Tonemapper` override in 898 lines of `DefaultEngine.ini`. | §2.1 |
| 2 | `BreathAmp 0.42` | the **number** is right; it is a `Multiply` node's `ConstB` literal, **not** a named `ScalarParameter`. The name `BreathAmp` occurs zero times. | §1.3a |
| 3 | "the two Time→Sine chains with their frequency constants (period 4.5464 s)" | period **confirmed**: `ConstB = 1.38199997` = 2π/4.5464 → **f = 0.21995213 Hz, T = 4.546442 s**. But the frequency is on a `Multiply`, **not** on `Period` — `Period` is absent from the name table entirely. | §1.3b, §1.4 |
| 4 | "the `Clamp` Min/Max (`FlickerMin 0.55` / `FlickerMax 1.45`)" | the Clamp's **own** `MinDefault`/`MaxDefault` are **0.80 / 1.20**. 0.55/1.45 are two `ScalarParameter`s **wired into** the Clamp's Min/Max, which override the literals. Effective window 0.55–1.45 — the brief's number is right for the running material, wrong for the node. | §1.3c |
| 5 | "the prior lane measured 3.41 at 8.0 vs 26.62 at 0.5 — a 7.8× compression" | the **7.8× ratio is real**; the absolute slopes are **not usable** — they are the curve times one constant **2.118570**, identical on both, so they carry no information about exposure. | §3.3 |
| 6 | "`clipped_px = 1` … the eye saturates" | ⛔ **`clipped_px = 1` is not saturation.** The curve asymptotes to **259.43/255**; an 8-bit write reads 255 only at **L ≥ 10.137**, while the observed coreMax 251 sits at **L = 5.19**. That pixel is a firefly. | §2.4 |
| 7 | "Grandpa now uses `GN_Grandpa_v43`, swapped this session" | **correct, but not in the Blueprint.** `BP_Threat.uasset` has 8 `GN_Grandpa` and **0** `GN_Grandpa_v43`; the swap is C++ in `BeginPlay` (`GNThreat.cpp:901/916/920`) and therefore **PIE-only**. A non-PIE script measures the old 77 MB mesh. AGENTS.md §4's "v43 is UNUSED" is half right and now superseded. | §4.1 |
| 8 | `EyeEmissive 4.0`, `FlickerMin 0.55`, `FlickerMax 1.45` | **all three confirmed exactly**, at tag starts `0x0049D1`, `0x004AF5`, `0x004C70`. | §1.2 |
| 9 | — *(self-correction)* | ⛔ My first draft of §1.2 cited **12 wrong byte offsets out of 13**, because an offset measured from the type-index position was reported as a tag-relative one. Caught by a verification pass that returned `COUNT = 0`. All offsets re-derived from a raw hex dump. | §1.1 |

---

## 8. UNVERIFIED register

| # | claim | status |
|---|---|---|
| 1 | **K = 0.894627** | **UNVERIFIED.** Derived by assuming the observed `coreMax 251` is the breath **crest**. Reproduces 251.000 exactly, but if the true crest is a clamped plateau the whole target scales by `1/K`. §4.4 measures it. |
| 2 | **Which wiring is real** — M1 (clamp-floored, window [0.55, 0.92]) or M2 (full window [0.55, 1.45]) | **UNVERIFIED.** Both use measured constants; the export-level topology was not fully resolved. `ConstB = 45.8699989` and `ConstB = 0.0299999993` are **UNVERIFIED as to role**. The target 0.575 is in band under **both**, which is why it is safe to act on. |
| 3 | Whether a PostProcessVolume in any level overrides `TonemappingMethod` | **UNVERIFIED.** `Config\DefaultEngine.ini` has no `r.Tonemapper*` or `r.LUT.*` line, so the project default `Filmic` applies unless a volume overrides it. The gate should read `r.LUT.TonemappingMethod` live and record it — **not yet added**. |
| 4 | `GetDisplayGamma()` is exactly 2.2 at runtime | **UNVERIFIED**, assumed. It only sets `InverseGamma.Y = 2.2/2.2 = 1.0`; any other value changes step 7 and therefore the absolute calibration, though not the *shape*. Worth reading live. |
| 5 | That the eye is actually at az 000 **on v43's face geometry** | **PARTLY.** `RIG_FACE_AZ = +90.000` is independently confirmed for v43 by `GNThreat.cpp:888-892` ("measured on v43 itself, Route A +90.000 and Route B +90.000"). The `-90` PIE `rel_yaw` is from the prior lane's receipt and is **inherited, not re-measured here** — the gate re-derives it at runtime and fails on >1° disagreement. |
| 6 | The claim that v43's face has "two clean solid white eye slits" | **NOT RE-EXAMINED.** No editor access this lane. The committed crops in `eyes_flicker_e4_pie/` are the only visual evidence and they show **two lobes per eye**, not slits — worth reconciling. |
| 7 | v43's `PhysicsAsset` is assigned | **UNVERIFIED.** `GNThreat.cpp:947-951` warns and names `GNThreat.Collision.GrandpaMeshesCarryPhysics` as the owner. `GN_Grandpa_v43.uasset` was written 10-04 09:20, after the assignment described in `GNNThreatCollisionTests.cpp:1071-1079`, so it is likely resolved — not checked here. |
| 8 | Everything at the **Shipping target** | **UNVERIFIED.** All reasoning is Development Editor, Win64. |
| 9 | The other three levels, navmesh, cloth, RT, the menu soft-lock | **untouched**, not re-measured. |

---

## 9. What I did not do

No build. No test run. No editor launch. No MCP call. **No `.uasset` was written** — the
`EyeEmissive` sweep in §4.4 is in-memory only and calls no save. No `Config/` edit. No new file
outside the two named at the top.

Every number in §1 and §2 comes from a byte offset in `GN_Face.uasset` or a `file:line` in the
engine source, quoted above. Every number in §3 is arithmetic on §2's model, which validates on
the engine's own calibration point. **The one quantity I refused to inherit is `K`, and the one
I refused to guess is the graph topology** — both are handed to §4 as measurements instead.