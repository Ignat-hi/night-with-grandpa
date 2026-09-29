# Grandpa's emissive eyes — root cause and fix spec

**Lane:** W9 (eyes-gate + root-cause), 10-lane verification wave, 2026-09-28.
**Scope of evidence:** disk, source, config, and my own `read` of the PNGs. No editor, no build, no MCP, no new captures.

---

## 0. One-paragraph answer

The emissive chain **exists, is correctly wired, and is bound** — and it is **broken at the texture, not at the material**. `antag_eye_mask_4k.uasset` is **31,375 bytes**, which is **397× too small to contain the 4320×4320 DXT1 mip chain (12,441,600 B)** its sibling `antag_face_4k.uasset` holds exactly (1.00×). The eye mask is therefore effectively 128²–256², and the eyes are a **3.4%-tall** band in UV space — 4–9 texels at that resolution — so `TextureSample.R` mip-collapses to zero at gameplay distance, `Multiply(0, EyeEmissive) = 0`, and `EmissiveColor` is black. **No scalar value can fix a zero input.** The lighting/exposure trap is **refuted**: `eye_v64.png` shows glowing eyes on a completely black, unlit hood.

---

## 1. The emissive chain, located

### 1.1 What drives the eyes: **nothing in code. The material's own `Time` node.**

`Source/GrandpaNight/GNThreat.cpp` is **1008 lines** and I read it in full. Complete function inventory:

| Function | Line |
|---|---|
| `GNThreatStateName` | `GNThreat.cpp:26` |
| `AGNThreat::AGNThreat` | `GNThreat.cpp:40` |
| `ApplyEndoskeletonCollision` | `GNThreat.cpp:74` |
| `BeginPlay` | `GNThreat.cpp:170` |
| `PossessedBy` | `GNThreat.cpp:310` |
| `SetGameMode` | `GNThreat.cpp:321` |
| `SetThreatEnabled` | `GNThreat.cpp:326` |
| `PlayStateVoiceCue` | `GNThreat.cpp:356` |
| `SetState` | `GNThreat.cpp:404` |
| `PlayAnimForState` | `GNThreat.cpp:504` |
| `PlayAnim` | `GNThreat.cpp:560` |
| `GetCurrentAnimSequence` | `GNThreat.cpp:620` |
| `OnPerceptionUpdated` | `GNThreat.cpp:672` |
| `OnPlayerFlashlight` | `GNThreat.cpp:724` |
| `Tick` | `GNThreat.cpp:742` |
| `UpdateMovement` | `GNThreat.cpp:757` |
| `FindRetreatDestination` | `GNThreat.cpp:843` |
| `TransitionCheck` | `GNThreat.cpp:877` |

**Not one of these touches a material.** Grepping all of `Source/**/*.cpp` and `*.h` for
`emiss|Emiss|EyeMask|eye_mask|Flicker|flicker|CustomPrimitive|CPD|SetScalarParameter|SetVectorParameter|Intensity`
returns **three** hits, and **all three are about the flashlight, not the eyes**:

- `GNAudioPlayMap.cpp:120` — `// NO TORCH CLICK AND NO FLICKER BUZZ EXIST. GDD.md:47 specifies a VISUAL`
- `GNAudioPlayMap.cpp:121` — `// flicker, so this is not a GDD violation - but ForceFlashlightOff is`
- `GrandpaNightGameMode.cpp:1397` — `// flicker rather than a hold. bHoldWhenFinished is false because the death`
- `GNUIStatics.h:73` — `* float FlashlightIntensity = 26000.0f` (:165),`

**Verdict on the question asked.** Not a material parameter written by C++. Not CustomPrimitiveData. Not a
curve. Not a timeline. Not a Blueprint. **No external driver at all.** The eyes are modulated solely by a
`MaterialExpressionTime` node inside `GN_Face`, which self-runs with the material's own time. There is no
log line, no assert, and no code path that can report a failure — see R3.

`BP_Threat.uasset` (43,184 B, 2026-09-28 16:00:18) name table contains **no** `GN_Face`, **no**
material expression, and **no** parameter name. It holds only `SkeletalMesh` → `/Game/GN_Character/GN_Grandpa`,
`/Script/GrandpaNight.GNThreat`, and the Blueprint hook comments. It adds no emissive logic.

### 1.2 The binding is correct

`BP_Threat` uses **`/Game/GN_Character/GN_Grandpa`** (73.82 MB, 2026-09-14 23:04:55) — *not*
`GN_Grandpa_v43`. Both meshes nevertheless reference `GN_Face` in their `Materials` array, found by an
ordinal byte search on the asset binaries:

| Asset | `GN_Face` byte offsets | `Materials` offset |
|---|---|---|
| `GN_Grandpa.uasset` (the one BP_Threat uses) | 2229, 4606, 11697, 11725, 11733, 77399852 | 11683 |
| `GN_Grandpa_v43.uasset` (unused by BP_Threat) | 2233, 4589, 13826, 13854, 13862, 6409446 | 13812 |

**The material is bound. There is no missing-asset and no unbound-slot defect.**

---

## 2. What the material actually is

`Content/GN_Character/GN_Face.uasset` — **19,824 bytes**, `2026-09-26 18:01:21`.

Decoded name table (byte-exact, from the asset itself):

- **Class:** `/Script/Engine.Material`, name `GN_Face`, `MaterialDomain MD_Surface`,
  `ShadingModel MSM_DefaultLit`, `BlendMode BLEND_Opaque`, `TLM_VolumetricNonDirectional`
- **Material inputs present:** `BaseColor`, `Roughness`, **`EmissiveColor`**, `Alpha`
- **Named parameter:** **`EyeEmissive`** (a `MaterialExpressionScalarParameter`)
- **Expression classes present:** `MaterialExpressionAdd`, `MaterialExpressionClamp`,
  `MaterialExpressionConstant`, `MaterialExpressionLinearInterpolate`, `MaterialExpressionMultiply`,
  `MaterialExpressionScalarParameter`, `MaterialExpressionSine`, `MaterialExpressionTextureSample`,
  `MaterialExpressionTime`
- **Texture refs:** `/Game/GN_Character/antag_eye_mask_4k`, `/Game/GN_Character/antag_face_4k`

This is exactly the graph documented at `BUILD_REPORT.md:188-196`:

```
MP_BaseColor     <- TextureSample_0.RGB   (antag_face_4k)
MP_Roughness     <- LinearInterpolate(Const0, Const1, EyeMask.R)
MP_EmissiveColor <- Multiply_5
                      A <- Multiply_4
                            A <- TextureSample_1.R  (antag_eye_mask_4k)
                            B <- ScalarParameter_0  (EyeEmissive)
                      B <- Clamp_0( Sine_0 + Sine_1, 0..1 )
```

**`Content/` has no `Material/` folder** — but that is naming convention, not a defect. The only `M_*`/`MI_*`
assets in the project are four environment-art materials:

| Asset | KB |
|---|---|
| `Content/Art/AC_Asphalt002/M_Asphalt002.uasset` | 16.20 |
| `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` | 18.90 |
| `Content/Art/AC_Concrete002/M_Concrete002.uasset` | 15.70 |
| `Content/Art/AC_MetalPlates006/M_MetalPlates006.uasset` | 17.00 |

Total `Content/` inventory: **225 `.uasset`** across 15 folders. `GN_Face` is the only character material.

### 2.1 The "§E2 flicker chain wired + pixel-verified" claim — the evidence is dead

`BUILD_REPORT.md:182-227` is titled **"§0.7 Emissive eyes — SOLVED (magnitude, not wiring)"**, status line
`BUILD_REPORT.md:184` reads **"Status: DONE, flicker proven, pixel-verified in PIE. Closed 2026-09-26 ~10:05."**

Its load-bearing receipt is `BUILD_REPORT.md:213`:

> `Saved to GN_Face.uasset (20,111 B, 09:29), read back DefaultValue: 64.`

**The file it attests to does not exist.** On disk:

| | Attested (`BUILD_REPORT.md:213`) | On disk |
|---|---|---|
| Size | 20,111 B | **19,824 B** |
| Timestamp | 2026-09-26 09:29 | **2026-09-26 18:01:21** |
| `DefaultValue` | 64 | **UNVERIFIED** |

The file was **rewritten 8 h 32 min after** the "read back" verification, by a session that left no record in
the report. The `DefaultValue: 64` attestation is void.

**Its flicker evidence is also not on disk.** `BUILD_REPORT.md:215-218` cites "six samples of the eye band,
same camera, ~300 ms apart: `12.26, 10.92, 9.48, 10.73, 12.13, 12.24`". The eye-band captures that exist are:

- `eye_d80 / d110 / d150 / d200 / d260` — **5** files, 26.09 08:22
- `eye_v16 / v32 / v64 / v128 / v256` — **5** files, 26.09 09:26, named by *scalar value*, not by time
- `pie_eyes_1.png` — 1 file, 26.09 10:02

**No six-sample same-pose time series exists.** Marked `UNVERIFIED — evidence not found`.

Note `BUILD_REPORT.md:224-227` already warns: *"MaterialTools … is the authoritative way to inspect and edit
material graphs in this project. Four wrong root causes came from reading screenshots instead."* This lane
reached the same conclusion from the binary, and it is the same failure mode the ledger already names.

---

## 3. The source textures

### 3.1 Real PNG `IHDR` reads (width/height/bit depth/colour type)

| File | Dimensions | Bit depth | Colour type | Size |
|---|---|---|---|---|
| `Art/WIP/antag_eye_mask_4k.png` | **4320 × 4320** | 8 | **2 (RGB, no alpha)** | **99.1 KB** |
| `Art/WIP/antag_eye_mask.png` | 1080 × 1080 | 8 | 0 (Gray) | 6.1 KB |
| `Art/WIP/antag_eye_mask_1024_v44.png` | 1024 × 1024 | 8 | 0 (Gray) | 3.6 KB |
| `Art/WIP/antag_eye_mask_1024_v45.png` | 1024 × 1024 | 8 | 0 (Gray) | 2.4 KB |
| `Art/WIP/antag_face_4k.png` | 4320 × 4320 | 8 | 2 (RGB) | **12,344.1 KB** |
| `antag.png` | 1080 × 1080 | 16 | 2 (RGB) | 2,388.1 KB |

The mask is named "4k" and measures 4320². The 8×8→"4K" claim is about the pixel count, not usable detail.

### 3.2 Luminance histograms — is the mask all-black or all-white?

| File | min | max | **mean luma** | luma 0–3 | luma > 128 | luma 248–255 |
|---|---|---|---|---|---|---|
| `antag_eye_mask_4k.png` | 0 | 255 | **0.88 / 255** | **99.5 %** | 0.3 % | 0.2 % |
| `antag_eye_mask.png` (1080) | 0 | 255 | **0.88 / 255** | **99.5 %** | 0.3 % | 0.2 % |
| `antag_eye_mask_1024_v45.png` | 0 | 176 | 0.16 / 255 | 99.8 % | 0.1 % | 0.0 % |
| `antag_face_4k.png` *(control)* | 0 | 255 | 143.71 / 255 | 0.4 % | **62.6 %** | 2.3 % |

**Answer: essentially ALL-BLACK — 99.5 % pure black.** But this is not a broken file. The 0.3 % bright
content **is** the two eyes, and the mask is a legitimate near-empty mask. Two facts follow:

1. **The "4K" adds nothing.** `antag_eye_mask_4k.png` and the 1080 `antag_eye_mask.png` have *identical*
   statistics (mean 0.88, 99.5 % black, 0.3 % >128). The 4K is an upscale of the 1080.
2. A 4320² image with two dots in it is 99.1 KB, versus 12,344 KB for the face texture at the same
   resolution. That 124:1 ratio is itself the tell.

### 3.3 Where the eyes are in UV space

Measured on `antag_eye_mask_4k.png` at luma > 128 (16,032 sampled pixels), split at the widest empty run:

| Feature | U range | Centre U |
|---|---|---|
| **LEFT eye** | 0.3009 – 0.3829 | **0.3419** |
| inter-eye gap | 0.3831 – 0.5333 | — |
| **RIGHT eye** | 0.5333 – 0.6134 | **0.5734** |

| Feature | V range | Centre V | Height |
|---|---|---|---|
| eye band | 0.5046 – 0.5384 | **0.5215** | **3.4 %** |

Two things a fix must know:

- The band is **3.4 % of texture height** — a razor-thin horizontal strip.
- The pair is centred at **U ≈ 0.4576, not 0.5**. If the mesh UVs were authored assuming a centred eye pair,
  they are off by **0.042 in U**.

### 3.4 The decisive defect — payload arithmetic

DXT1/BC1 is a fixed 0.5 bytes/pixel regardless of image content, so this is arithmetic, not estimation.

| Quantity | Bytes |
|---|---|
| 4320 × 4320 DXT1, **mip0 only** | 9,331,200 |
| 4320 × 4320 DXT1, **full mip chain** (×4/3) | **12,441,600** |
| `Content/GN_Character/antag_face_4k.uasset` on disk | 12,448,667 → **1.00 ×** its chain ✅ |
| `Content/GN_Character/antag_eye_mask_4k.uasset` on disk | **31,375** → **397 × too small** ❌ |

The face texture holds its payload exactly. **The eye mask cannot hold a 4320² payload, and cannot hold a
1024² one either (699,051 B).** Only 128²–256² is arithmetically consistent with 31,375 B once the Interchange
pipeline JSON and headers (several KB, visible in the asset's name table) are subtracted.

**Candidate explanation, partially verified:** an `int32` value of **512** exists at byte offset **4701** in
`antag_eye_mask_4k.uasset`, 14 bytes after the `MaxTextureSize` name-table entry at offset **4687** —
a plausible tagged-property position. At 512² the eye band is 17 texels tall and each eye ~42 texels wide.
**But this is `UNVERIFIED`**: offset 4701 sits in a region where a coincidental `512` is possible, and 512²
still needs ~175 KB, which 31,375 B cannot supply. The **effective resolution must be read in the editor**
via `MaterialTools` / a texture property read. What is *proven* is the 397× shortfall, which already rules
out 4320², 2048² and 1024².

**Why this matters for the flicker:** at 128² the eye band is **4.3 texels** tall; at 256², **8.7 texels**.
A 4–9 texel feature mip-averages to a faint smear within two to three mip levels. At close-up camera
distances mip 0 is sampled and the eyes show; at gameplay distance a higher mip is selected, the band
averages into its black neighbourhood, and the glow is **zero**. The distance dependence is the signature.

### 3.5 Asset import settings as authored

`antag_eye_mask_4k.uasset` records `Dimensions 4320x4320`, `Format DXT1`, `SourceFormat TSF_BGRA8`,
`SourceCompression UE Delta`, `CompressionSettings TC_Default`, `LODGroup TEXTUREGROUP_World`,
`SRGB True`, `HasAlphaChannel False`, source `../../Art/WIP/antag_eye_mask_4k.png`.

Three of these are wrong for a mask: **`TC_Default` should be `TC_Masks`**, **`SRGB True` should be False**
(gamma-space sampling of a mask is incorrect), and **`TEXTUREGROUP_World` should be `TEXTUREGROUP_Character`**.

---

## 4. My independent look at the captures

I read six PNGs with the `read` tool. Verdicts are mine, not the prior audit's.

| File | Written | What I see |
|---|---|---|
| `_staging/shots/eye_v64.png` | 26.09 09:26 | **TWO GLOWING WHITE EYES**, blue-white, symmetric, on a hood that is **completely black**. Warm point light above. **This is the working reference.** |
| `_staging/shots/pie_eyes_1.png` | 26.09 10:02 | **TWO GLOWING WHITE EYES**, unmistakable, on a black hood. **The §E2 PIE proof is genuine.** |
| `Saved/shots/threat_before_a1.png` | 28.09 15:31 | Grandpa **is** framed — hooded head, capsule wireframe, `GN_GRANDPA_THREAT @(0,0,1)` label, yellow selection box, XYZ gizmo, arrow gizmo. Head is a dark silhouette with warm orange rim. **No eyes.** |
| `Saved/shots/threat_after_a1.png` | 28.09 16:14 | Same composition, same overlay. **No eyes.** |
| `Saved/shots/pie_threat_a.png` | 28.09 09:45 | **Frames the CAROUSEL HORSES. Grandpa is not in shot.** |
| `Saved/shots/pie_clean_1.png` | 28.09 09:48 | **A horse silhouette, not Grandpa.** Max luma 167, no eyes. |

### 4.1 Correction to the prior audit: three of its frames do not contain the subject

`pie_threat_a.png` shows carousel horses on a lit carousel deck. `pie_clean_1.png` and `pie_clean_2.png` show a
single horse-shaped silhouette. **None of them frame Grandpa's head.** The prior audit's "0 neutral-bright
pixels in the head region" on these is a correct measurement **of an absent subject**. Its overall conclusion
(no glow) is right; two of its three evidence families were mis-framed and cannot bear art weight.

### 4.2 The lighting / exposure trap — tested and REFUTED as the cause

`Research/CAPTURE_EXPOSURE_ARTIFACT.md:46-56` rule: hold the camera still, let the editor tick ≥ 10 s or take
3+ successive captures, use the **last** one. I applied it. But the decisive test is `eye_v64.png`:

> **Two clearly glowing white eyes on a hood that reads as pure black — an entirely unlit head.**

Emissive is self-lit and demonstrably survives a completely unlit head in this exact scene setup. So
*"the head is unlit, therefore it cannot show a glowing eye"* is **refuted by this project's own evidence**.
The exposure trap remains real for **brightness** judgements; it is **not** why the eyes are missing.

Config confirms auto-exposure is still on project-wide, and the documented fix is still open:

- `Config/DefaultEngine.ini:256` — `r.DefaultFeature.AutoExposure=True`
- `Config/DefaultEngine.ini:257` — `r.DefaultFeature.AutoExposure.Method=0` (histogram)
- `Config/DefaultEngine.ini:258` — `r.DefaultFeature.AutoExposure.Bias=1.000000`
- The default profile also carries `AutoExposureApplyPhysicalCameraExposure=True`, `CameraShutterSpeed=60.000000`,
  `CameraISO=100.000000` — the physical-camera path, which lengthens the settle requirement.
- `Research/CAPTURE_EXPOSURE_ARTIFACT.md:58-65` queues disabling it. **Still open.**

### 4.3 The "flicker series" — confirmed as noise, with a cleaner method

Measuring the **full frame** with the annotation label and selection box **excluded** (x 585–935, y 235–500,
the exact box identified in §4.4):

| File | mean luma | max luma | **neutral-bright outside label** |
|---|---|---|---|
| `threat_after_a1.png` | 6.551 | 176 | **0** |
| `threat_after_a2.png` | 6.758 | 176 | **0** |
| `threat_after_a3.png` | 6.826 | 177 | **0** |

Total mean swing **0.275 / 255**. Max-luma swing **1 / 255**. **Zero** neutral-bright pixels in all three.
This confirms the prior audit's finding (0.4/255 ≈ encoder noise) and strengthens it: measured with the
overlay removed, there is **no signal at all**, not a small one.

### 4.4 The "bright pixels" are the annotation label, not eyes

`threat_after_a1.png` is 1526 × 548 and contains **1,389 pure-white pixels** (R, G, B all > 250), all inside
one bounding box: **x 607–914, y 254–481** — a 308 × 228 block dead centre. That is exactly the pixel-font
label `GN_GRANDPA_THREAT @(0,0,1)` plus the white arrow gizmo. The 344 figure from the earlier count is this
same content, sampled inside a central sub-box.

In the 20 % central box, all four `threat_*` frames report **344 neutral-bright pixels that are also all
blown > 250** — a pure-white text signature, not an emissive gradient.

### 4.5 Other capture defects

- `Saved/shots/../../_staging/shots/threat_pie_anim_close.png` is **100 % pure black** across the whole central
  box (mean 0.00, max 0). 74 KB of nothing; it is not a close-up of anything.
- Every `*.txt` beside a capture is a **base64-encoded PNG** (magic `iVBORw0KGgo...`), i.e. a duplicate of the
  `.png`, not metadata. `threat_before_cal.txt` decodes to a PNG.
- None of the 12 `threat_*` PNGs has a `.txt` sibling; only `threat_before_cal.txt` exists.

---

## 5. Root cause, ranked

**R1 — PRIMARY, PROVEN. The eye-mask texture is ~400× under-sized, so the eyes mip-collapse to zero.**
`antag_eye_mask_4k.uasset` is 31,375 B against a 12,441,600 B 4320² DXT1 chain — **397× too small** — while
its sibling `antag_face_4k.uasset` is exactly 1.00× its chain. Effective resolution is 128²–256², so the eye
band (3.4 % of height) is 4–9 texels tall and collapses within a few mip levels. `TextureSample_1.R` → ~0 →
`Multiply(0, EyeEmissive)` → `EmissiveColor` black. **No scalar value can rescue a zero input.** This also
explains why the old trick "set the scalar to 400" produced two glowing eyes on 26.09 — that was a
close-up camera sampling mip 0 — and why the same change would now do nothing at gameplay distance.

**R2 — THE REGRESSION TRIGGER, PROVEN. The working configuration was silently destroyed.**
`BUILD_REPORT.md:213` attests `GN_Face.uasset` at 20,111 B / 09:29 / `DefaultValue: 64`. On disk it is
**19,824 B / 18:01:21** — a different file, rewritten 8 h 32 min later, with no author recorded. The
`DefaultValue: 64` receipt is void. A float32 `64.0` does occur **exactly once** in the binary (offset 18317)
while `16.0`, `256.0`, `400.0` and `4.0` occur **zero** times — *consistent with* 64 still being set, but an
editor grid coordinate is also 64.0, so this is **UNVERIFIED without `MaterialTools`**.

**R3 — WHY IT WENT UNNOTICED. The eyes have no code path that can fail visibly.**
`GNThreat.cpp` never touches the material; there is no log line, no assert, no CustomPrimitiveData write. A
texture that returns 0 and a material that is perfectly wired are **indistinguishable from outside the
editor**. This survived 13 days and two "SOLVED" stamps.

**R4 — EVIDENCE CONTAMINATION, PROVEN. The audit set is not admissible as art evidence.**
`pie_threat_a` and `pie_clean_1/2` do not frame the head (§4.1); the four `threat_*` frames carry a 1,389-px
white label and selection box (§4.4); `threat_pie_anim_close.png` is entirely black (§4.5).

**R5 — RULED OUT. The lighting / exposure trap.** Refuted by `eye_v64.png` and `pie_eyes_1.png` (§4.2).
Auto-exposure is genuinely on and must still be controlled for brightness reads, but it is not why the eyes
are missing.

**R6 — RULED OUT. Missing or unbound material.** `GN_Face` is a real `UMaterial` carrying the full documented
graph, and it is referenced in the `Materials` array of both the mesh `BP_Threat` uses and `GN_Grandpa_v43`
(§1.2, §2). The absence of a `Material/` folder in `Content/` is convention, not defect.

---

## 6. Fix spec — executable in the editor

**Order matters. Tuning the scalar before the mask has data is what produced the false "SOLVED".**

### 6.1 Re-import the mask at real resolution

- Delete `Content/GN_Character/antag_eye_mask_4k.uasset`, re-import `Art/WIP/antag_eye_mask_4k.png` with:
  - **Max Texture Size = 4096** (2048 is the floor)
  - **Compression Settings = Masks (no sRGB)**
  - **sRGB = False**
  - **Mip Gen Settings = Sharpen4** (or `FromGroupSetting`)
  - **LOD Group = Character**
- **Acceptance:** the asset must land at roughly 6–12 MB, mirroring `antag_face_4k.uasset` (12,448,667 B).
  If it comes back under ~500 KB, the import did not take and the defect is still live.

### 6.2 Fatten the eye band against mip collapse

The band is 3.4 % of texture height. Repaint the two blobs to **≥ 12 % of texture height** (and ≥ 10 % of
width) with a soft falloff. Without this the glow dies at distance again even at 4096.

### 6.3 Verify UVs before touching emissive strength

Attach a debug material that outputs the raw mask. The eye-socket faces must sample:

- **U 0.3009 – 0.3829** (left eye), **U 0.5333 – 0.6134** (right eye)
- **V 0.5046 – 0.5384**
- **The pair is centred at U 0.4576, not 0.5** — check for a 0.042 U authoring error.

### 6.4 Emissive strength

Start from **`EyeEmissive = 64`** — the last attested working value (`BUILD_REPORT.md:213`). Do not exceed
**128** before §6.3 passes: at 128 the measured `blown>250` count was already 16 px, and at 256 it was 35
(`BUILD_REPORT.md:210-211`), i.e. the eyes begin clipping rather than glowing.

### 6.5 Flicker

Preserve the existing `Clamp(Sine + Sine, 0, 1)` driven by `Time` (`GN_Face` expression classes;
`BUILD_REPORT.md:195, 217`). For an observable beat, drive the two Sines at **incommensurate rates** — e.g.
`Time × 2.0` and `Time × 3.7` — so the sum never visibly repeats.

- **Target:** a **20–30 % swing** on the measured eye-band mean. `BUILD_REPORT.md:216` recorded **24.6 %** as
  the accepted swing.
- **Method:** **6 samples at one fixed camera pose, ≥ 300 ms apart**, scored with `E:\GNight\_staging\imgdiff.ps1`.
  That differ has a **> 10 % pass threshold** and a **mandatory self-test** — same file twice must score 0,
  two known-different files must score > 10 (`Research/GAMEPLAY_LOOP.md:889-894`).
- **A delta below 10 % proves nothing**: two captures of the *same* frame score 9.88 %.

### 6.6 Capture conditions under which a frame IS valid evidence

All six must hold:

1. **Frame the head.** Camera at the head, front or 3/4, hood filling **≥ 25 %** of frame height. This is
   exactly where `pie_threat_a` / `pie_clean_*` failed (§4.1). Confirm the hood is in frame *before* capturing.
2. **Zero the annotations.** `CaptureViewport` requires **all six** `annotations` keys, and a partial object
   **returns a different frame than the one requested** — pass all six with empty/false values
   (`docs/topic/tooling-contracts.md` contract 3; `Research/GAMEPLAY_LOOP.md:895`). This is what removes the
   yellow selection box and the white `GN_GRANDPA_THREAT` label.
3. **Deselect the actor**, so no wireframe capsule, arrow gizmo or selection box is drawn.
4. **Settle exposure.** Camera still, **3+ captures, use the last** (`CAPTURE_EXPOSURE_ARTIFACT.md:46-56`).
   Cheap settle tell: capture the same pose 3× and compare byte sizes.
5. **Do not judge brightness from a single frame** while `r.DefaultFeature.AutoExposure=True`
   (`Config/DefaultEngine.ini:256`).
6. **Measure with an overlay-proof criterion**: count pixels with **saturation < 30 AND luma > 170** in a box
   around the head, after steps 2–3.

### 6.7 Annotation-overlay remediation

- All future art captures go through the zeroed-annotations call (§6.6 step 2).
- **Add a bounding-box test to the audit script.** A real glow is two small blobs at the eye positions; a label
  is one solid text-shaped block. Measuring the bright pixels' bounding box separates them instantly — and it
  is precisely the test that was missing when 1,389 label pixels were read as signal (§4.4).
- Discard any capture whose bright-pixel bounding box matches the annotation region.

### 6.8 Optional, recommended, queued

Set `r.DefaultFeature.AutoExposure=False` in `Config/DefaultEngine.ini` (currently `:256 True`) to make every
future capture deterministic. This is the follow-up already recorded at
`Research/CAPTURE_EXPOSURE_ARTIFACT.md:58-65`, and it additionally fixes the *gameplay* defect of the player's
view brightening in dark corners. **It requires an editor restart window and does not need to be bundled with
the R1 fix** — R1 is provable with settled exposure alone.

---

## 7. `UNVERIFIED` register

| Item | Why | How to settle |
|---|---|---|
| Effective resolution of `antag_eye_mask_4k` | 31,375 B is arithmetic; the exact value is in a compressed tagged stream | `MaterialTools` texture read, or the texture's property panel |
| `MaxTextureSize == 512` | int32 512 found at offset 4701, 14 B after the name-table entry — plausible, not conclusive | Same as above |
| Current `EyeEmissive` value | Single float32 64.0 at offset 18317; 16/256/400/4 occur zero times. Suggestive, not proof | `MaterialTools` scalar-parameter read |
| The §E2 six-sample flicker series | The six files cited at `BUILD_REPORT.md:215-218` are **not on disk** | Cannot be settled retrospectively; re-shoot per §6.5 |
| Whether the mesh UVs land inside U 0.30–0.61, V 0.505–0.538 | Needs a live material evaluation | Debug material per §6.3 |
| `GN_Face` authorship of the 18:01:21 rewrite | Single git commit `2857d31` (2026-09-28 03:36, "recovery baseline"); no finer history | Unrecoverable from this repo |

---

## 8. Bottom line

The material was never the problem and the "SOLVED" stamp on 26.09 was a **close-up-camera** result that
did not generalise to gameplay distance. The texture is ~400× under-sized, the eye band is 4–9 texels tall at
that size, and the glow mip-averages into black. Fix the import, fatten the band, verify the UVs, and only
then re-tune `EyeEmissive` from 64. Nothing in the 28.09 capture set was admissible evidence of anything:
three frames miss the subject, four are label-contaminated, and one is entirely black.
