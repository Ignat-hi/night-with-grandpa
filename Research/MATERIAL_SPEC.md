# MATERIAL SPEC — Grandpa endoskeleton (todo #16, passes M / C / F / E)

**Lane:** Agent 6 (material + lighting spec). **Owner of this file only.**
**Date:** 2026-09-25. **Engine:** UE 5.8.3 (`++UE5+Release-5.8`, CL 58210709).
**Subject:** `/Game/GN_Character/GN_Grandpa` — SkeletalMesh, 3 material slots.

**Status of this document.** It is a *specification*, not a report. It does not modify
`Source\`, `Config\`, `Content\` or the `.uproject`. Nothing in it has been applied. Where a number
could not be measured on this machine it is marked `[PROPOSED]` (a design choice) or
`[TARGET — UNMEASURED]` (a threshold that needs a real run to confirm). No FPS or VRAM figure in
this file is invented.


> **CITATION FRESHNESS.** Citations into \Config\DefaultEngine.ini\ and \Config\DefaultScalability.ini\ were line-verified against the files on disk at 2026-09-26 00:20. \DefaultEngine.ini\ was last written 00:13:03 by another lane, so **re-verify line numbers before applying**; cvar *names* and *values* are unaffected.

**Marking convention used throughout:**

| Mark | Meaning |
|---|---|
| `[VERIFIED]` | read off disk, or out of engine source/binaries, this session. Evidence is cited. |
| `[PROPOSED]` | my design choice. Defensible, not measured. Change freely. |
| `[TARGET — UNMEASURED]` | an acceptance threshold that has never been observed. Needs a run. |
| `[BLOCKED]` | cannot be executed until a named other thing happens. |

---

## 0. THE HEADLINE: two of the three materials do not exist

The brief flagged `GN_Metal.uasset` and `GN_Cloth.uasset` as "suspiciously tiny and
byte-identical in size". They are worse than suspicious. **They are the empty placeholder materials
the FBX importer writes, and Passes M and C cannot be executed as written because there is nothing
to gate.**

### 0.1 Evidence `[VERIFIED]`

```
E:\GNight\Content\GN_Character\
  GN_Metal.uasset     4,963 B   2026-09-14 23:04:56
  GN_Cloth.uasset     4,963 B   2026-09-14 23:04:56
  GN_Face.uasset     20,113 B   2026-09-15 09:40:07
  GN_Grandpa.uasset  77,400,936 B  2026-09-14 23:04:55   <- the FBX import
  antag_eye_mask_4k.uasset 31,375 B 2026-09-15 09:40:07
```

**Byte-level comparison of the two suspects:**

| Test | Result |
|---|---|
| Size | identical: 4,963 B each |
| Differing bytes | **220 of 4,963 (4.4 %)** — name table + name occurrences only |
| First differing offset | 24 (`0x72` vs `0x0B`) — inside the package name/asset-name region |
| SHA256 `GN_Metal` | `8E8B5BEDBE80FDAB310DE95665284BD88884238F32D76A002026D2AC6F4C0183` |
| SHA256 `GN_Cloth` | `CBC4460DB4A465A37171838872A33A91FCDBE0E112556F04BC156B5AB391DB01` |

**Expression inventory, read out of the serialized asset name table:**

| Asset | `MaterialExpression*` classes present | Texture samples |
|---|---|---|
| `GN_Metal` | `MaterialExpressionVectorParameter` — **and nothing else** | **0** |
| `GN_Cloth` | `MaterialExpressionVectorParameter` — **and nothing else** | **0** |
| `GN_Face` | `Add`, `Clamp`, `Constant`, `LinearInterpolate`, `Multiply`, `ScalarParameter`, `Sine`, `TextureSample`, `Time` | **2** — `antag_face_4k`, `antag_eye_mask_4k` |

Both placeholders carry exactly one connected input: a `VectorParameter` named **`BaseColor`**.
Neither has Metallic, Roughness, Normal, Subsurface, Sheen or Emissive. Both are
`BLEND_Opaque` / `MSM_DefaultLit` / `MD_Surface` — engine defaults, untouched.

**Timestamp proof of provenance `[VERIFIED]`:** both are stamped `23:04:56`, the *same second* as
`GN_Grandpa.uasset` (`23:04:55`) and the four AnimSequences (`23:04:56`). They were written by the
FBX import transaction. `GN_Face` is stamped a day later, in the same second as
`antag_eye_mask_4k` — that is a hand-authored pass.

### 0.2 Verdict

> **`GN_Metal` and `GN_Cloth` ARE placeholders.** Not "possibly empty" — provably the importer's
> default one-node material, identical to each other except for their names.
>
> Consequence for `aaa_detail_execution_plan.md`: **Pass M (metal wear) and Pass C (cloth weave)
> have no substrate.** Their gates — rust 15–35 %, Δlum ≥ 0.15, ≥8 transitions, Sheen 0.35, ≥14
> holes — are currently measuring a flat untextured `BaseColor` vector. Every one of those metrics
> would fail for the trivial reason that the material has no content, and re-running them without
> building the graph first would produce a false negative.
>
> **Pass F (face) and Pass E (eyes) are the only passes with anything to measure**, and both are
> built on `GN_Face`, which is real.
>
> Fix: build the graphs first, capture the M0/C0 baselines **after** the build, then gate. The
> plan's step order is inverted for M and C.

### 0.3 The one-line answer to "what does a real one need"

`GN_Metal` must grow from 1 node / 0 textures to **≥ 9 nodes and 3 texture channels** (BaseColor,
a packed ORM or Roughness, Normal). `GN_Cloth` must grow from 1 node / 0 textures to **≥ 11 nodes,
3 textures, and `BLEND_Masked`**. A material that cannot express metallic/roughness/normal has no
surface, and a material with no surface cannot pass a detail gate. `[PROPOSED]`

---

## 0.4 HARD BLOCKER: none of the v43 geometry is in UE `[VERIFIED]`

Everything below describes the material **as it will be**, not as it is on screen today.

| Item | Timestamp | Consequence |
|---|---|---|
| `Art\GN_Grandpa.fbx` (exported to UE) | 2026-09-14 23:01:56 | 271,127 verts, v39-era |
| `Content\GN_Character\GN_Grandpa.uasset` | 2026-09-14 23:04:55 | **imported from that FBX** |
| `Art\WIP\GN_Endo_v43.blend` | 2026-09-25 23:41:30 | 25,999 verts / 40,977 faces |
| `Art\WIP\v43_*` renders | 2026-09-25 23:37:14 – 23:40:35 | shot 1–4 min **before** the blend save |

**The mesh in UE is v39-era. v43 has never been exported.** The Blender lane's new facts — Face
863 tris / Metal 7,452 / Cloth 32,662, cloth 2,430 → 17,034 verts, 101 hem faces deleted for
tatter, fold amplitude 10.2 / 10.8 / 14.0 mm, effective face albedo 0.80 → 0.056 — describe a scene
that **no UE asset contains**. All three material slots will be re-pointed at a different mesh, a
different vertex count, a different triangle distribution and a different UV layout.

`[BLOCKED]` Every pass in this spec requires, in order:
1. export `GN_Endo_v43.blend` → FBX,
2. re-import as the SkeletalMesh,
3. re-assign the three material slots,
4. **only then** capture baselines and gate.

Note the v43 renders predate the final `.blend` save by 1–4 minutes. The blend is authoritative for
values; the renders are the only imagery and are of a session that ended just before that save. Do
not treat `v43_B_fullbody.png` as proof of the final material state.

---

## 0.5 What the v43 renders actually show (native-vision read, 2026-09-25)

I read the four `v43_*` frames. They are **Blender studio-HDRI renders**, so they speak to
*materials* and not to *lighting*.

| Frame | What it shows | Reading |
|---|---|---|
| `v43_B_fullbody.png` | figure full-height, feet in frame | **The cloth fold field is real.** Vertical folds read down hood and cape; the hem is jagged/tattered. The Blender lane's cloth work landed. |
| `v43_B_fullbody.png` | the endoskeleton | **Rendering as polished white chrome.** No rust, no wear, no darkening. Pass M is not merely ungated — the current look is the *opposite* of the target (target is aged, dark, oxidised). |
| `v43_B_fullbody.png` | hood + cape surface | Reads as **smooth vinyl / leather**, not woven fabric. Folds present, **zero surface microdetail.** Consistent with `GN_Cloth` being a 1-node material. |
| `v43_D_face_material.png` | head closeup | The photo face reads well as elderly skin. **But the eyes are two flat white ovals, each sitting on a visibly hard-edged rectangular plate.** The oval is smaller than its plate, so you see rectangle + oval. |
| `v43_D_face_material.png` | mouth | A **grey horizontal bar with regular dashes** across the mouth. This is a painted plate in the face texture. |
| both | face value | The face is the brightest thing in frame — pale pink, roughly 0.5–0.7 apparent albedo. **The 0.056 darkening is not visible in any render.** `[PROPOSED]` treat as unproven until a render with the darken node is shot. |

### 0.6 The hood still reads as a cone `[VERIFIED by eye]`

`GRANDPA_VISUAL_QA.md` defect 4a called the hood "a smooth pointed cone". In v43 the hood has folds
now, so 4a is **partly** closed, but the silhouette is still a closed pointed shell — it reads as a
cowl, not cloth over a skull. This is a **geometry** problem, not a material one, and it is out of
this lane's scope. Flagged so it is not mistaken for a material defect.

---

## 1. SHARED RENDERER CONSTRAINTS — every material inherits these

All cvars in this section are `[VERIFIED]`. Verification method and the full tally are in
`LIGHTING_SPEC.md` §6; the short form is: found in `Engine\Source` as a `TAutoConsoleVariable`
argument or a `UPROPERTY meta=(ConsoleVariable=...)`, **and** present as a UTF-16LE literal in an
`UnrealEditor-*.dll` on this machine.

### 1.1 Substrate is ON, and layer support is OFF — hard constraint

| Setting | Value | Source |
|---|---|---|
| `r.Substrate` | `True` | `Config/DefaultEngine.ini:196` |
| `r.Substrate.EnableLayerSupport` | `False` | `Config/DefaultEngine.ini:204` |
| `r.Substrate.ProjectGBufferFormat` | `1` | `Config/DefaultEngine.ini:197` |
| `r.Substrate.ProjectClosuresPerPixel` | `4` | `Config/DefaultEngine.ini:198` |
| `r.Substrate.ProjectClosuresPerPixelOverride` | `0` | `Config/DefaultEngine.ini:199` |
| `r.Substrate.BytesPerPixel` | `80` | `Config/DefaultEngine.ini:200` |
| `r.Substrate.OpaqueMaterialRoughRefraction` | `False` | `Config/DefaultEngine.ini:201` |

**Consequences, and they are not negotiable in the material editor:**

1. **`SubstrateLayerBlend` cannot be used.** With `EnableLayerSupport=False` the layer-blend path
   is compiled out. The plan's "wet/dry material matrix" therefore **cannot** be a layer stack.
   It must be **scalar/parameter blends on one graph** — a `Lerp`/`Multiply` chain driven by a
   `ScalarParameter` named e.g. `Wetness`, not a second material and not a layer blend.
   *The plan does not currently say this and an applying lane will hit it immediately.*
2. **A 4-closure budget per pixel.** `ProjectClosuresPerPixel=4` is the per-pixel slab budget. A
   Substrate material that needs more than 4 closures will be silently clamped, not errored.
   Design each material to ≤ 4 closures and say which four.
3. `BytesPerPixel=80` is the GBuffer cost this project has accepted per pixel. Character pixels
   are a minority of screen, so this is affordable — but it is spent whether or not a material
   uses it.

### 1.2 Nanite is ON

| Setting | Value | Source |
|---|---|---|
| `r.Nanite.ProjectEnabled` | `True` | `Config/DefaultEngine.ini:111` |
| `r.Nanite.Foliage` | `True` | `Config/DefaultEngine.ini:231` |
| `bGenerateNaniteFallbackMeshes` | `True` | `Config/DefaultEngine.ini:20` |
| `r.Nanite.MaxPixelsPerEdge` | *(shipped default)* | registered in `Engine.dll` + `Renderer.dll` |

**For a 1.89 m skeletal character, `r.Nanite.MaxPixelsPerEdge` is effectively a non-lever.** At
1 unit = 1 m, a triangle edge of 2 cm projects to well under one pixel at any sane screen size, so
Nanite will not cluster this mesh aggressively and no tuning is warranted. `[PROPOSED]` leave it at
the shipped default. Do not add a per-material Nanite setting.

**Nanite + skeletal is a real risk to name.** The v43 cloth is 17,034 verts with fold amplitude of
10–14 mm. Nanite's cluster LOD works on *geometric* error, and 10 mm folds on a 2 cm-scale cloak
are right at the boundary where Nanite may cluster them away at distance. `[TARGET — UNMEASURED]`
The acceptance test is in §5.4 — it is a look-at test, not a number.

### 1.3 MegaLights is ON — and it changes what a material can rely on

`r.MegaLights.EnableForProject=True` (`Config/DefaultEngine.ini:96`). Its own ToolTip, quoted
verbatim from `Engine\Source\Runtime\Engine\Classes\Engine\RendererSettings.h:652`:

> *"Whether to use MegaLights by default, but this can still be overridden by Post Process Volumes,
> or disabled per-light. MegaLights uses stochastic sampling to render many shadow casting lights
> efficiently, with a consistent low GPU cost. **When MegaLights is enabled, other direct lighting
> algorithms like Deferred Shading will no longer be used, and other shadowing methods like Ray
> Traced Shadows, Distance Field Shadows and Shadow Maps will no longer be used. MegaLights
> requires Hardware Ray Tracing, and does not support Directional Lights.** Experimental feature."*

**What that means for these four materials, concretely:**

| Material property | Under MegaLights | Action |
|---|---|---|
| Roughness / Metallic / Normal | fully honoured — MegaLights is a *direct lighting* solution, not a shading-model change | none |
| Subsurface | honoured via the standard translucent path | none |
| Sheen (cloth) | honoured; Sheen is part of the BRDF, not the light path | none |
| Emissive | **this is the payoff.** MegaLights is the reason 8 point lights cost a consistent low GPU cost, which is what makes "emissive eyes are the only bright thing" affordable. | keep `EyeEmissive` high |
| Contact darkening / AO from lights | no Ray-Traced Shadows, no Distance Field Shadows. Occlusion comes from MegaLights' own light-tracing, not from a screen-space or DF pass. | do **not** author materials that depend on `DistanceFieldShadowing` for their read |

The last row is the one that bites. `Config/DefaultScalability.ini` sets `r.DistanceFieldShadowing=1`
at levels @2 and @3 (`DefaultScalability.ini:423, 461`), and `r.RayTracing.Shadows=True` at
`DefaultEngine.ini:98`. **Under MegaLights both of those are overridden and will not do what the
file implies.** They are not dead cvars — they are live cvars whose effect is superseded. Different
failure class, same trap shape. Flagged for the applying lane.

### 1.4 VRAM budget — the real number, and the brief's number is wrong

| Fact | Value | Source |
|---|---|---|
| Texture pool VRAM cap | `PoolSizeVRAMPercentage=70` | `Engine\Config\Windows\BaseWindowsEngine.ini:13` `[VERIFIED]` |
| `r.Streaming.LimitPoolSizeToVRAM` | `1` at @0/@1/@2, `0` at @3 | `Config/DefaultScalability.ini:512,523,537,553` `[VERIFIED]` |
| `r.Streaming.PoolSize` @2 (REFERENCE) | `800` MB | `Config/DefaultScalability.ini:539` `[VERIFIED]` |

> **⚠ CORRECTION to the brief.** The brief states "an 8 GB VRAM with a 4566 MB pool". That number
> does not reconcile with the engine. `70 % × 8192 MB = 5734 MB` is the *cap*; the shipped
> `PoolSize` at the REFERENCE tier is `800 MB`, which is the binding figure because it is the
> smaller of the two. I could not find `4566` anywhere in the config, the engine ini, or the
> scalability file, and I did not find a prior measurement that produced it.
> **Treat "4566 MB pool" as `UNVERIFIED` and superseded by `800 MB` + a 5734 MB ceiling.**
> §6 of `LIGHTING_SPEC.md` specifies the measurement that would settle it.

**What the 800 MB pool means for texture authoring.** Grandpa is the single highest-res asset in the
project and he is on screen constantly, so his textures want to be large. The number that governs
is not the pool, it is the pool *plus everything else* on an 8 GB card that also has to hold the
Lumen surface-cache atlas, the VSM physical page pool, the render-target pool and the framebuffers.
§1.5 turns the pool into a per-material texture budget.

### 1.5 Texture size budget `[PROPOSED]`, derived from §1.4

Target: **Grandpa's entire texture set ≤ 96 MB on disk at max mip, ≤ 24 MB resident at
`sg.TextureQuality` @2.** Reasoning: 800 MB pool ÷ 8 GB card. He is the only character, so he can
have a disproportionate share — but 96 MB max-mip keeps him under 12 % of the pool so that streaming
a 4K face in does not evict the whole environment mid-chase. `[PROPOSED]`

| Map | Size | Format | Max-mip | Why this size |
|---|---|---|---|---|
| `T_Face_BC` | 2048² | BC1 (sRGB) | 5.3 MB | **2048, not 4096 — see §2.1.** The source photo is 1080². |
| `T_Face_N` (pores) | 2048² | BC5 | 5.3 MB | Pores must be ≤ ~1 mm on a 180 mm face → 2048 across the face UV is ample. |
| `T_Face_Wrinkle` (packed) | 1024² | RG8 | 2.1 MB | Wrinkles are 5–20 mm features; 1024 is already generous. |
| `T_EyeMask` | 1024² | **R8 / BC4** | 0.7 MB | One channel. See §4 — **1024 not 4320.** |
| `T_Metal_BC` | 2048² | BC1 (sRGB) | 5.3 MB | Rust patches are 2–10 cm. |
| `T_Metal_RM` (rough+metal+rust packed) | 2048² | BC7 / RGBA | 5.3 MB | One texture, three channels — packs the ORM. |
| `T_Metal_N` | 2048² | BC5 | 5.3 MB | Pitting + scratches. |
| `T_Cloth_Weave_N` | 1024² | BC5 | 1.3 MB | Tiling micro-weave, §3.4. |
| `T_Cloth_Tatter` (mask+ring+noise packed) | 2048² | RGBA | 5.3 MB | Three channels for the tatter graph. |
| `T_Cloth_AO` (baked fold cavity) | 1024² | R8 | 0.7 MB | §3.4. |
| | | **TOTAL** | **≈ 37 MB** | Well inside the 96 MB envelope. |

**Deliberate decision: no 4096² texture anywhere on Grandpa.** The face source is 1080×1080. The
current `antag_face_4k.png` is 4320×4320 — a 4× upscale of it (§2.1). Authoring at 2048 from the
1080 master is a 1.9× upscale, which is inside the range where a bilinear/lanczos resample adds
nothing perceptible, and it costs a quarter of the memory and a quarter of the streaming pressure.
`[PROPOSED]`

---

---

## 2. `GN_Face` — skin, and the texture/graph split

**This material already exists and is real** (§0.1: 20,113 B, two texture samples, the eye chain's
node classes). It is the only one of the three with content.

### 2.1 GROUND FACT that changes the whole pass: the "4K" face is a 4× upscale `[VERIFIED]`

| File | Dimensions | Bytes | Note |
|---|---|---|---|
| `E:\GNight\antag.png` | **1080 × 1080** | 2,445,436 | the actual identity source |
| `Art\WIP\antag_landmarks.txt` | header reads `# 478 landmarks, image 1080x1080` | 12,215 | MediaPipe ran on the 1080 |
| `Art\WIP\antag_face_4k.png` | **4320 × 4320** | 12,640,359 | **= 1080 × 4 exactly** |
| `Art\WIP\antag_face_4k_v40_original.png` | 4320 × 4320 | 12,640,359 | byte-size twin |
| `Art\WIP\antag_face_4k_closed_backup.png` | 4320 × 4320 | 12,640,359 | byte-size twin |
| `Content\…\antag_face_4k.uasset` | — | 12,448,667 | the imported texture |

> **4320 = 1080 × 4. The 4K face contains no detail the 1080 did not have.** Every texel above
> 1080² is interpolated.
>
> **This directly invalidates two things the plan asks for:**
> - **F1 "pore detail normal derived from the photo itself"** — there are no pores in the source
>   to derive. A high-pass of a 4× upscale amplifies *interpolation artefacts*, not skin. The plan's
>   own F4 metric (forehead high-frequency variance ≥ 0.8× the photo) would be measured against the
>   same interpolated data, so it cannot detect the failure it is meant to catch.
> - **"wrinkle RMS +30 %"** — amplifying contrast on interpolated data amplifies the resampler.
>   The wrinkles in this face are real and large (nasolabial folds, forehead lines, neck bands) and
>   they survive the upscale perfectly well at 5–20 mm scale. **Amplify the wrinkles, not the pores.**
>
> `[PROPOSED]` **Drop the pore pass. Keep the wrinkle pass.** Pores at 1 mm on a 1080-wide face are
> 0.55 px — they were never in this photograph and cannot be recovered. A normal map claiming
> pores here is a lie the eye will not check but the texture budget will pay for.

### 2.2 The texture/graph split — be explicit, this is most of the work

| Concern | Where the work actually is | Split |
|---|---|---|
| Identity (who this is) | **texture** | `T_Face_BC` = the photo, unmodified in the low frequencies |
| Pores | ❌ **cut** — not in the source (§2.1) | — |
| Wrinkle depth | **texture bake** (cavity map) + 3 nodes in graph | bake `T_Face_Wrinkle`, graph does the multiply |
| Face darkening to 0.056 albedo | **3 nodes in graph** | one `Multiply` + one `ScalarParameter` |
| Wet/damp roughness | **graph only** | `Lerp` on roughness driven by a noise sample |
| SSS | **graph only** | shading model + 4 inputs |
| Emissive eyes | **graph only** (§4) | Time chain, no texture |
| Eye-region suppression | **graph only** | multiply BaseColor by `(1 − EyeMask)` |

**Roughly 80 % of Pass F is texture authoring, not material-graph work.** The plan's §2 (Pass F)
reads like a material-graph spec; it is mostly a paint job. An applying lane that opens the
material editor and starts wiring nodes will get nowhere.

### 2.3 Face darkening — the multiplier is **0.170**, not 0.070

The brief states "a multiply node at 0.070 was used in Blender". I measured the texture.

**Measurement `[VERIFIED]`, `antag_face_4k.png`, every 4th pixel, n = 1,166,400 samples:**

| Quantity | Value |
|---|---|
| Mean **linear** luminance, whole image | **0.3323** |
| Mean **linear** luminance, excluding the two painted eye boxes | **0.3290** |
| Max linear luminance sampled | **1.0000** (the pure-white paint — see §2.5) |

sRGB → linear per channel with the standard piecewise transfer function, then Rec.709 luma weights
(0.2126 / 0.7152 / 0.0722).

Now the arithmetic:

```
assumed  : 0.80 (a flat grey) x 0.070 = 0.056      <- where "0.056" came from
measured : 0.3290 (the real photo) x 0.070 = 0.0230   <- what a 0.070 node ACTUALLY produces
required : 0.3290 x F = 0.056   =>   F = 0.056 / 0.3290 = 0.1702
```

> **⚠ CORRECTION.** The `0.056` face-albedo target was derived by multiplying an *assumed* 0.80
> base by 0.070. The photo's real mean linear luminance is **0.3290**, not 0.80. A `FaceDarken`
> of 0.070 lands the face at **0.0230** — **2.4× darker than the stated 0.056 target**, and so dark
> that the Pearson identity gate (§2.6) becomes nearly impossible to pass, because the render is
> close to black and a near-black render correlates poorly with a bright reference.
>
> **The correct multiplier is `0.170` (skin), `0.169` (whole image).** `Config`-level precision:
> `FaceDarken = 0.170`.

**Node graph — face darkening (3 nodes):**

```
TextureSample(T_Face_BC, sRGB ON) ──┐
                                     ├─> Multiply ──> Multiply ──> BaseColor
ScalarParameter(FaceDarken = 0.170) ┘        ▲            │
                                          ScalarParameter  │
                                        (EyeSuppress = 0.05)
                                                     │
                              TextureSample(T_EyeMask, R) ─> OneMinus ─┘
```

The second `Multiply` is the eye-suppression term from §2.5 and is what stops the painted white
boxes from reading as pale plates. Without it, the eye pixels get `1.0 × 0.170 = 0.170` while the
surrounding skin gets `0.056` — a **3× brighter rectangle exactly where the eyes are**, i.e. the
opposite of the art direction.

### 2.4 Why the face must not wash out under Lumen `[PROPOSED]`

Three mechanisms, all in the graph:

1. **Albedo headroom.** At 0.056 mean albedo the face is a very dark reflector. Lumen's diffuse
   bounce is proportional to albedo, so a 0.056 face contributes almost nothing to the room — which
   is correct: *the antagonist should not be lighting the park.*
2. **Do not add specular on top of it.** `Specular` default 0.5 is fine, but a `Coat` on a wet face
   is the classic way a dark material turns into a bright one under a bright environment. The plan
   wants Coat 0.2–0.3 for "wet night skin". **Reduce to Coat 0.10 and gate it**, because the wet
   read can come from roughness modulation alone (§2.7) at a fraction of the specular cost.
   `[PROPOSED]`
3. **Exposure, not material, is the real control.** Under a sodium lamp the face is lit by one
   warm source; at 0.056 albedo it will read as a dark shape with a warm rim. That is the intent.
   If the face is washing out, the fix is in `LIGHTING_SPEC.md` §5 (exposure + the emissive budget),
   **not** in this material. Do not chase a lighting problem by darkening the albedo twice.

### 2.5 ⚠ The eyes are PAINTED OUT in the face texture `[VERIFIED]`

This is the single most important finding for `GN_Face` and it is not in any prior document.

Sampling `antag_face_4k.png` in the eye band, the dominant colour is **pure white**:

| Region | Value | Count (stride 2, y 2100–2400, x 1200–2800) |
|---|---|---|
| Eye band, dominant colour | **`255, 255, 255`** | **11,300** samples |
| next | `254,254,254` | 146 |
| skin | `109,69,55` / `108,69,55` | 33 / 21 |

Point samples inside the eye boxes: `(1400,2230) = 255,255,255`, `(1600,2280) = 255,255,255`,
`(2350,2290) = 255,255,255`, `(2500,2330) = 255,255,255`. Nearby cheek for contrast:
`(2400,2700) = 201,153,132`, `(1500,2650) = 155,112,97`.

Near-white bounding boxes in the face texture (stride-2 scan, threshold all channels ≥ 250):

| Box | x range | y range | Size |
|---|---|---|---|
| A (image-left) | 1266 … 1680 | 2166 … 2338 | 415 × 173 |
| B (image-right) | 2270 … 2686 | 2166 … 2338 | 417 × 173 |

**So: somebody painted both eyes flat white in the photo, as a rectangle, before the mesh was
built.** (Consistent with the `mouth_crop_PAINTED*.png` and `antag_face_4k_closed_backup.png`
files in `Art\WIP\`, and with the "closed eyes" filename.)

**Consequences:**

1. **There is no photographic eye for the emissive to sit in.** The mask does not need to be
   "re-aligned against the real eyes" — there are no real eyes left in the texture. It needs to be
   **re-authored against the anatomical eye sockets**, which is §4.
2. **The white box must be suppressed in BaseColor**, or it reads as a pale plate. Hence the
   `EyeSuppress` multiply in §2.3. Set it so that inside the eye mask, albedo is ≈ 0.05 of the
   surrounding skin — effectively black, so the emissive is the only signal. `EyeSuppress = 0.05`.
3. **The plan's E1 recipe is impossible as written.** `aaa_detail_execution_plan.md` §E1 says
   *"author `T_EyeMask_4K` from the existing GN_Face 4K texture: eye-white pixels = channels all
   > 0.92"*. That recipe *does* select the paint boxes — which is almost certainly how the crude
   ovals were produced in the first place. **Delete E1's recipe; replace it with §4.**

### 2.6 Identity correlation — the hard gate, and a bug in the snippet

**Requirement (unchanged):** Pearson correlation, 64×64 low-pass, render vs `antag.png` ≥ **0.90**,
and `corr_after ≥ corr_before − 0.02`.

**`[VERIFIED]` BUG: the plan's snippet cannot run.** `aaa_detail_execution_plan.md` line 36 reads
the reference as `E:\GNight\Art\antag.png`. **That file does not exist.** A full `E:\` search for
`antag*.png` returns:

```
E:\GNight\antag.png                      2,445,436 B   2026-09-13 06:02:08   <- the real one
E:\!projects\Game-4ThNight\antag.png    2,445,436 B   2026-09-13 06:02:08   <- a copy
E:\GNight\Art\WIP\antag_*.png           (the derived face/mask textures only)
```

> **The correct reference path is `E:\GNight\antag.png`.** `AGENTS.md` §3.2 has it right; the
> plan's snippet has it wrong. **The project's single hardest visual gate — the identity
> correlation — throws on the first line as written.** Fix the path before running the gate, or the
> gate silently looks like a failure of the art.

**Two more correctness notes on the metric:**

- The snippet downsamples both images to 64×64 by nearest-neighbour index arithmetic
  (`GetPixel(i*W/64, j*H/64)`). Against a **1080²** reference that is a 16.9× downsample; against
  the **4320²** face texture it would be 67.5×. **Compare the render against the 1080 master**, not
  the 4K upscale — otherwise the reference itself carries interpolation noise into the correlation.
- The metric uses `GetBrightness()`, which is the **HSL** lightness (a max-of-RGB-style quantity),
  **not** linear luminance. For a correlation on a 64×64 low-pass that is acceptable, but it is not
  what §2.3 measures. Do not compare a `GetBrightness` correlation against a linear-luminance
  albedo and expect them to agree.

**Framing precondition (from `GRANDPA_VISUAL_QA.md` §5.1, which this lane adopts):** the head must
fill **60–80 % of frame height** for the eyes/identity to be judgeable. A 17 %-height head is not
gateable at any correlation value.

### 2.7 Wrinkle enhancement — the pass that survives

**Bake (texture side), from the 1080 master:**

| Step | Value `[PROPOSED]` |
|---|---|
| Luminance | linearised Rec.709 from the 1080 master |
| Cavity | `Blur(gaussian, σ = 3 px)` then `L − L_blur` |
| Contrast | `ColorRamp` centred 0.5, stops −0.05 / +0.05, contrast 2.0 |
| Output | `T_Face_Wrinkle` — 1024², **R8**, baked over the face UV region only, multiplied by a face-UV-box mask so it can never spill onto the metal jaw or the hood |
| Low-frequency guarantee | the σ ≥ 16 low-frequency layer of the photo is **never touched** — the wrinkle multiply is applied to the high-pass band only |

**Graph (3 nodes):**

```
BaseColor = T_Face_BC * FaceDarken * EyeSuppress * Lerp(1.00, 0.78, T_Face_Wrinkle.R)
                                                 ^ wrinkle darkening 15-22 %, floor x0.75
WrinkleNormal = Bump(Height = T_Face_Wrinkle.R, Strength = 0.6)
```

**Why strength 0.6 and not 1.2** — the plan's own reasoning holds and I am not overriding it: 1.2
on a 70s-resolution photo reads as carved plastic. The wrinkle features here are 5–20 mm, which at
a 1024² bake over the face are 30–120 px wide. **0.6 is correct; 1.0 is the ceiling; 1.2 is a
defect.** `[PROPOSED]`

**Why this pass is now the *most* valuable detail work on the face** — per §2.1, pores are gone
from the data, so the wrinkles are the only remaining identity-bearing detail. And the acceptance
metric is measurable:

> **Acceptance `[TARGET — UNMEASURED]`:** local RMS contrast across a named wrinkle band (the
> nasolabial fold is the obvious candidate — it is present in the source photo and survives the
> upscale) must be **≥ +30 %** vs the F0 baseline. Measure as: take a 60×60 patch centred on the
> fold in the render, compute `stdev(luminance)`, compare to the same patch in the raw 1080 master.
> Ratio ≥ 1.30.

### 2.8 Subsurface and wet skin — the full input list

| Input | Value | Note |
|---|---|---|
| Shading Model | `Default Lit` **not** `Subsurface` | **change from the plan.** See below. |
| Subsurface Color | `(0.55, 0.18, 0.14)` | as specified — but it is **inactive** under Default Lit |
| Subsurface Weight | `0` | see below |
| Opacity | `1.0` | face is opaque; do not use the plan's `Opacity = 0.35 × mask` |
| Specular | `0.5` | |
| Coat Weight | `0.10` | reduced from the plan's 0.2–0.3, see §2.4 |
| Coat Roughness | `0.35` | |
| Roughness | `Lerp(0.35, 0.60, noise)` | mottled dampness, not uniform wet |
| Metallic | `0` | |
| Emissive | §4 chain | |

> **⚠ CORRECTION — the plan's Subsurface block is self-defeating and must be cut.**
> `aaa_detail_execution_plan.md` §F3 specifies *Shading Model: Subsurface (classic)*,
> `Subsurface Color = (0.55, 0.18, 0.14)`, and **`Opacity = 0.35 × BrightSkinMask`**. Two problems:
>
> 1. `Subsurface Color` only has an effect under the `Subsurface` shading model. `GN_Face` on disk is
>    `MSM_DefaultLit` `[VERIFIED]`. If you set the values but not the model, they do nothing.
> 2. **`Opacity 0.35` on a face makes it 65 % see-through.** At `r.Substrate=True` with
>    `ProjectGBufferFormat=1` and a separate-translucency path enabled
>    (`r.SeparateTranslucency=True`, `DefaultEngine.ini:116`), a 0.35-opacity face becomes a
>    translucent surface in a forward pass, loses the deferred shadow path, and gains a sorting
>    order dependency. On a horror antagonist whose entire read is "a solid dark shape", a
>    translucent face is a regression, not a feature.
>
> **The intent behind the SSS numbers was good** — blood under the skin, a nose and cheeks that
> read warm — but at **0.056 albedo** there is no energy for subsurface transport to move, so the
> effect would be invisible anyway. `[PROPOSED]` Keep `Default Lit`, keep `Subsurface Color` in the
> graph as a documented-intent parameter, wire nothing to it, and get the "not waxy, not plastic"
> read from **roughness + Coat 0.10** instead. If a subsurface look is ever genuinely wanted, it
> must be an **A/B with a native-vision frame**, not a config value.

### 2.9 `GN_Face` acceptance criteria

| # | Criterion | Threshold | Status |
|---|---|---|---|
| F4-1 | Identity Pearson corr, 64×64, render vs **`E:\GNight\antag.png`** | ≥ 0.90 **and** ≥ `corr_before − 0.02` | `[TARGET — UNMEASURED]`, blocked on §0.4 |
| F4-2 | No identity smear: forehead high-freq variance vs raw 1080 master | ≥ 0.8 × | `[PROPOSED]` metric; **the plan's version is void** — it compared against the same interpolated 4K, so it cannot detect upsampling artefacts. Re-point at the 1080. |
| F4-3 | Pores visible, cheek `transitions63` | 12–30 | ❌ **CUT** — no pore data exists (§2.1) |
| F4-4 | Wrinkle RMS, nasolabial band | ≥ +30 % | `[TARGET — UNMEASURED]` |
| F4-5 | Measured mean linear albedo of the face region in the render | 0.056 ± 0.008 | `[TARGET — UNMEASURED]`, computable once rendered |
| F4-6 | Eyes are the brightest thing on the character | eyes' mean luminance > face's mean luminance, at 2.5 m | `[TARGET — UNMEASURED]` |
| F4-7 | No visible rectangular plate around either eye | human-vision, native gate | `[VERIFIED]` currently **FAILING** — see `v43_D_face_material.png` |

---

---

## 3. `GN_Metal` — the endoskeleton

### 3.1 Verdict on the asset: it is a placeholder, and here is exactly what it is

Per §0: **1 node, 0 textures, 4,963 B, written by the FBX importer at 23:04:56.** There is no
metallic value, no roughness, no normal, no base colour texture. The single `VectorParameter` is
named `BaseColor` and the material is `BLEND_Opaque` / `MSM_DefaultLit`.

**What the Blender scene declares** (the Blender lane's v43 numbers): base 0.72 / 0.74 / 0.76,
metallic 0.9, **Metal 7,452 triangles of 40,977** — the largest non-cloth slot.

**What the v43 render shows:** polished white chrome, no oxidation, no wear. `[VERIFIED by eye,
v43_B_fullbody.png]`

> **The gap between "chrome" and the target is the whole pass.** The plan's acceptance gate
> (rust 15–35 %, Δlum ≥ 0.15) was written for a material that already had *some* surface variation.
> A mirror has Δlum ≈ 0 and rust% = 0. The gate is not "close to failing" — it is measuring an
> absent quantity.

### 3.2 The graph, fully specified

**Material settings:** `Blend Mode = Opaque` · `Shading Model = Default Lit` · `Used with
Skeletal Mesh = true` · `Two Sided = false` · `Nanite = true` · `Substrate = true`.

Closure budget (from §1.1, `ProjectClosuresPerPixel = 4`): **this material uses 2 of 4** — one
surface closure (metal) and one for the clear-coat-free specular lobe. Room to spare. `[PROPOSED]`

**BaseColor / Roughness / Metallic / Normal chain:**

| Node | Setting | Source |
|---|---|---|
| `TextureCoordinate` | UV0 | — |
| `TextureSample` `T_Metal_BC` | sRGB **on**, 2048² | BaseColor |
| `TextureSample` `T_Metal_RM` | sRGB **off**, 2048², **R = roughness, G = metallic, B = rust mask, A = ao** | packed |
| `TextureSample` `T_Metal_N` | sRGB **off**, 2048², BC5 | Normal |
| `Normal` | from `T_Metal_N` | — |

**Rust is a *channel*, not a colour swap.** The single most important structural decision in this
material: do **not** implement rust as `Lerp(baseGrey, rustColour, mask)`. Implement it as three
independent lookups off one packed map, so that rust can independently change colour, roughness
and metalness. That is what makes 15–35 % coverage read as corrosion rather than as a decal.

| Property | Expression | Rust at mask=0 | Rust at mask=1 |
|---|---|---|---|
| BaseColor | `Lerp(T_Metal_BC.rgb, RustColour, RustMask)` | as baked (0.72/0.74/0.76 family, darkened per §3.4) | `(0.21, 0.07, 0.04)` dark → `(0.42, 0.15, 0.07)` bright, varied by a second noise |
| Roughness | `Lerp(0.35, 0.85, RustMask)` | 0.35 worn clean | 0.85 matte |
| Metallic | `Lerp(0.90, 0.12, RustMask)` | 0.90 | **0.12 — rust is a dielectric, this is the whole point** |
| Normal | `T_Metal_N` | panel + pitting | pitting + flaking |

> `Metallic 0.12` on rust is the load-bearing value. An oxidised surface that is still 0.9 metallic
> reads as *orange-painted chrome*, which is the exact "toy" failure the plan's gate is trying to
> catch. The plan already had this right (`M2: Lerp(0.9, 0.12, RustM)`); it is recorded here
> because it is the number most likely to be "tidied" into 0.5 by someone who does not know why.

**Scalar parameters (Material Instance `MI_GN_Metal`):**

| Parameter | Default | Live-tunable in PIE |
|---|---|---|
| `RustAmount` | 1.00 | yes — the master rust-coverage dial, 0 = clean, 1 = as baked |
| `RustMetallicMin` | 0.12 | yes |
| `CleanRough` | 0.35 | yes |
| `RustRough` | 0.85 | yes |
| `EdgePolish` | 1.00 | yes — multiplier on the pointiness-gated polish |
| `ScratchGlint` | 0.35 | yes — the roughness *negative* the plan adds for flashlight sparkle |

### 3.3 The bakes, and where they must happen

**All four bakes must be done against the v43 mesh, after export** (§0.4). Baking against the
v39 mesh bakes a UV layout that is about to be thrown away.

| Bake | Output | Settings |
|---|---|---|
| Rust coverage | `T_Metal_RM.B` | `Noise A` scale 12 / detail 8 / rough 0.45 **+** `Noise C` scale 3 × 0.15 → `ColorRamp` **Constant** interp, stops 0.45 / 0.55. Constant interpolation is load-bearing: it gives hard-edged patches with irregular borders. Linear gives airbrushed blobs, which is the "toy" look. |
| Rust colour variation | into `T_Metal_BC` | `Noise B` scale 40 / detail 2 → `ColorRamp` linear, `(0.21,0.07,0.04)` → `(0.42,0.15,0.07)` |
| Speckle pits | `T_Metal_RM.B` multiply | `Noise B` `> 0.6` gated *inside* the rust mask only, 10 % darkening toward `(0.10,0.05,0.03)` |
| Pitting | `T_Metal_N` | `Voronoi F1` scale 28 / randomness 1.0 → `Distance` → `ColorRamp` **Constant** 0.25 / 0.35 → `Bump` strength **0.05**, distance 1 m |
| Scratches | `T_Metal_N` + `T_Metal_RM.R` | `Mapping` scale **(12, 0.25, 1)** then `Noise` scale 8 / detail 2 → `ColorRamp` **Constant** 0.50 / 0.52. The anisotropic mapping is what makes it a streak and not a blob. |
| Edge polish | `T_Metal_RM.R` | `Geometry → Pointiness` → `ColorRamp` **Constant** 0.55 / 0.75, then **multiply by the scratch mask** so polish is confined to edges |

**Pointiness fallback, and an honest warning.** The plan says "Pointiness needs mesh density —
271k verts qualifies." **v43 has 25,999 verts — a 10.4× reduction.** `[VERIFIED from the Blender
lane's v43 figures]` At 26k verts on a figure with 6–8 mm rods, per-vertex curvature is
meaningless: pointiness will be noise. **The fallback is not a fallback here, it is the primary
path** — use inverted AO (or bake the edge mask from the mesh's own curvature) and gate it by eye.
`[PROPOSED]` Plan B: bake the edge mask offline from the exported FBX's vertex normals, where
`dot(normal_a, normal_b)` between adjacent faces is computable at full precision regardless of
vertex budget.

**Panel lines** (skull cage + shoulder plates, not rods): `Brick` scale 8 / mortar 0.02 → 15 %
darken + `Bump` 0.03, masked by a vertex group. **The v43 rebuild changed the mesh, so the vertex
group must be re-painted.** `[BLOCKED on §0.4]`

### 3.4 ⚠ The base colour must come DOWN, not just rust

The Blender scene declares metal base 0.72 / 0.74 / 0.76. **That is far too bright for this game.**

Per `GRANDPA_VISUAL_QA.md` §2 defect 3 and the art direction the brief restates: *the emissive eyes
are the only bright thing on the character.* A 0.72–0.76 albedo metal is a bright grey object. Under
a sodium lamp at gameplay range it will read as the second-brightest thing on the model after the
eyes — and specular metal at 0.74 albedo also picks up every lamp and every wet reflection in the
park, which multiplies the problem.

| Zone | Albedo target `[PROPOSED]` | Rationale |
|---|---|---|
| Clean worn metal (panels, rods) | **0.16 / 0.165 / 0.175** | dark oxidised steel. Still clearly metal because *metallic = 0.9*, not because it is bright. |
| Rust | `(0.21,0.07,0.04)` → `(0.42,0.15,0.07)` unchanged | rust is genuinely more colourful than the steel around it; the contrast carries |
| Edge polish (pointiness-gated) | up to **0.34** | the only place metal is allowed to be bright, and only on edges |

> **The `0.72/0.74/0.76` → `0.16/0.165/0.175` change is a ~4.5× darkening and it is the single
> biggest visual lever in this pass.** Metal reads as metal from its *specular response*, not its
> diffuse albedo — a rough metal at 0.16 albedo under a point light still produces a bright specular
> highlight on exactly the edges that matter. This does not need to be argued; it needs one render
> to confirm. `[TARGET — UNMEASURED]` — gate is §3.5 metric 5.

**Lightweight anisotropy `[PROPOSED]`:** `r.AnisotropicMaterials` is `1` at `@2` and `@3` in
`Config/DefaultScalability.ini:949, 953` — the "wet-asphalt" path the project already wants.
Scratched metal is the textbook use. Leave `Anisotropic = 0` on the material for now (it needs a
tangent frame and a per-material tangent basis, and it is a second pass); note it as available.

### 3.5 `GN_Metal` acceptance criteria

Baseline capture (`gn16_m0_metal_before.png`) is meaningless against a 1-node placeholder — the
"before" is a mirror. **Rebuild the graph, save a new baseline, then gate.** The plan's thresholds
themselves are sound and are carried forward:

| # | Criterion | Threshold | Status |
|---|---|---|---|
| M3-1 | Rust coverage on the metal-region crop | **15 – 35 %** | `[TARGET — UNMEASURED]` |
| M3-2 | `|lum60(rust patch) − lum60(clean panel)|` | **≥ 0.15** | `[TARGET — UNMEASURED]` |
| M3-3 | `transitions63` across a rust patch | **≥ 8** | `[TARGET — UNMEASURED]` |
| M3-4 | Bright pixels (lum > 0.8) inside a 100×100 flat-panel sample | **≤ 3** — polish confined to edges | `[TARGET — UNMEASURED]` |
| M3-5 | **NEW** — mean linear albedo of the clean-metal region in the render | **0.15 – 0.19** | `[TARGET — UNMEASURED]`, verifies §3.4 |
| M3-6 | **NEW** — eyes vs metal luminance at 2.5 m | metal **<** face, both **<** eyes | `[TARGET — UNMEASURED]`, ties to F4-6 |
| M3-7 | Metal does not read as orange-painted chrome | native-vision gate | `[TARGET — UNMEASURED]`; specifically tests that `Metallic 0.12` on rust held |

### 3.6 Nanite / Substrate / tiers for `GN_Metal`

| Aspect | Answer |
|---|---|
| **Nanite** | Compatible. No per-material setting needed (§1.2). The concern is cluster LOD dropping the 6–8 mm rods at distance — that is a *look* gate, not a material one. |
| **Substrate** | Compliant. 2 of 4 closures (§3.2). No layer blend (§1.1). |
| **Low (`sg.*@0`)** | Material is identical. What changes is the light path: `r.MaterialQualityLevel=0`, `r.SSR.Quality=1` half-res, `r.Lumen.Reflections.Allow=0`, `r.VolumetricFog=0`, `r.DistanceFieldShadowing=0`. Practical effect on this material: **the wet specular that sells "old endoskeleton in a rainy park" is the first thing lost** — Lumen reflections off are. It will still read via direct specular. |
| **Medium (`@1`)** | Adds Lumen reflections on at `DownsampleFactor=2`. This is the tier where the metal starts to look right. |
| **Reference / High / Ultra (`@2`/`@3`)** | Full. `r.AnisotropicMaterials=1` at `@2`+ is available and unused. |
| **Where Substrate degenerates** | It does not, on this material. `EnableLayerSupport=False` (§1.1) removes *layer blending*, not the Substrate path. The metal graph has no layers, so nothing is lost. |

---

---

## 4. `GN_Cloth` — hood and cape

### 4.1 Verdict on the asset: it is a placeholder, and the Blender side was equally unbuilt

`GN_Cloth.uasset` — 1 node, 0 textures, 4,963 B, importer-written. `[VERIFIED]`
The plan's own note says the Blender material "had no texture at all (2 nodes)". Both facts agree:
**there is no cloth material on either side of the pipeline.**

The Blender lane, however, **has** delivered real cloth *geometry*: 2,430 → 17,034 verts, a 6-term
deterministic fold field, 101 hem faces deleted for tatter, amplitudes 10.2 mm crown / 10.8 mm
hood / **14.0 mm hem**, and **Cloth 32,662 of 40,977 triangles** — the largest slot by far. The
geometry is done. Only the surface is missing.

`[VERIFIED by eye, v43_B_fullbody.png]` The folds read. The hem is jagged. But the surface reads as
**smooth vinyl**, with zero weave, zero fuzz, zero fibre. That is exactly what a 1-node material
looks like on top of good folds.

### 4.2 Do the 10–14 mm folds need a normal map? — **No, and this matters**

The brief asks this directly. Answer: **the geometry carries them, and adding a fold normal map
would be a mistake.**

| Fold amplitude | Wavelength (approx, from the 6-term field) | Slope | Normal-map needed? |
|---|---|---|---|
| 10.2 mm crown | ~180 mm | `atan(10.2/90)` ≈ **6.5°** | **no** — 6.5° is a gentle slope; the mesh carries it |
| 10.8 mm hood | ~150 mm | `atan(10.8/75)` ≈ **8.2°** | **no** |
| 14.0 mm hem | ~110 mm | `atan(14/55)` ≈ **14.3°** | **no** |

Those are *shallow* slopes — well under 15°. A normal map is for detail **below** the geometry's
Nyquist limit, i.e. features under ~2–3 mm. A 10–14 mm fold is nearly an order of magnitude above
that and is already tessellated by the mesh. Adding a fold normal map on top would **double-count
the same geometry** and produce a flat-looking, over-detailed surface with no actual silhouette
change.

**What the folds need instead** is not more normal detail but **contact shading in the fold
valleys** — the AO/cavity term that makes a fold read as a fold. Two ways to get it, in order of
preference:

1. **Baked cavity/AO into the vertex colours or a `T_Cloth_AO` texture** `[PROPOSED]` — a 1024²
   R8 bake of the fold field's own curvature. Free, stable, and it survives Nanite clustering
   because it is a texture lookup rather than a screen-space effect.
2. **Lumen's mesh-SDF short-range AO.** `r.Lumen.ScreenProbeGather.ShortRangeAO.*` is on, but note
   `r.Lumen.TraceMeshSDFs.Allow=0` at `@2` (`DefaultScalability.ini:182`) and `=1` at `@3`
   (`:231`) — so on the REFERENCE tier the SDF trace is off and short-range AO leans on the depth
   buffer. Bake the cavity; do not depend on the runtime term for the primary read.

> **A folded surface with no cavity term is the "smooth vinyl" look. A folded surface with a cavity
> term is cloth.** That one missing term is worth more than any normal map.

### 4.3 The graph, fully specified

**Material settings — one change from the plan:**

| Setting | Value | Note |
|---|---|---|
| Blend Mode | **`Masked`** | as the plan specifies — required for the tatter alpha (§4.5) |
| `Opacity Mask` clip value | **0.33** `[PROPOSED]` | default; see the dither note below |
| Shading Model | `Default Lit` | |
| Two Sided | **`true`** | `[PROPOSED]` — **the plan omits this.** A cape seen from both sides with `Two Sided = false` will show back-faces culled and a hole in the silhouette. Mandatory for a cape. |
| Used with Skeletal Mesh | `true` | |
| Nanite | `true` | |

Closure budget: **1 of 4.** Nothing spare is being wasted.

**Full input list:**

| Input | Value | Source |
|---|---|---|
| BaseColor | `(0.035, 0.033, 0.040)` | as specified — keep, and see the note below |
| Roughness | `0.62 + (T_Cloth_Weave_N.R − 0.5) × 0.16` | → 0.54 … 0.70, i.e. 0.62 ± 0.08 |
| Roughness (frayed rim) | `Lerp(Roughness, 0.90, T_Cloth_Tatter.R)` | frayed fibres are matte |
| Specular | `0.35` | |
| Metallic | `0` | |
| Sheen Weight | **`0.35`** | as specified |
| Sheen Color | `(0.18, 0.17, 0.19)` | as specified |
| Sheen Roughness | **`0.55`** | as specified |
| Subsurface Weight | **`0`** | as specified. Correct. |
| Normal | `BlendAngleCorrectedNormals(CavityNormal, T_Cloth_Weave_N, tiling 8×)` | |
| `WeaveStrength` | `0.4` | scalar param |
| Opacity Mask | §4.5 | |

> **On the Sheen node names.** The plan marks these `[UNCITED: verify exact layer/node names in
> UE 5.8 material editor before wiring]`. I cannot verify node *labels* without launching the
> editor, and this lane is forbidden from doing so. What I can state: with
> `r.Substrate=True` (`DefaultEngine.ini:196`) the material editor's Principled BSDF exposes Sheen
> inputs, and `r.Substrate.EnableLayerSupport=False` means Sheen must be set **on the single
> Principled node, not as a separate Sheen layer**. `[PROPOSED]` Wire Sheen on the Principled
> inputs. **The applying lane must confirm the three input names in-editor before saving**, and
> this is the one item in this document that remains unverified.
>
> **The fallback is real and cheap** if Sheen is unavailable: `Fresnel(Exponent 2.2) ×
> (0.05, 0.048, 0.055) × RimGain 0.25` into BaseColor. At a 0.035 base colour, a Fresnel rim is the
> *only* thing that will ever separate the cloak from a black background, so if Sheen fails, the
> Fresnel is not optional — it is load-bearing.

> **On BaseColor `(0.035, 0.033, 0.040)`.** Keep it. But be aware of what it implies: at 0.035
> albedo the cloth contributes **essentially nothing** to Lumen's diffuse bounce — it is
> functionally a black hole in the lighting solution. That is correct for a black cloak, and it is
> also why the silhouette read depends entirely on **specular + sheen + rim**, not on diffuse. The
> consequence for the lighting spec is real: **the cloak will not self-illuminate from bounce, so
> it must be lit deliberately or it disappears.** See `LIGHTING_SPEC.md` §3.

### 4.4 Weave — the one texture that is worth authoring

| Property | Value |
|---|---|
| Bake source | `Wave` bands, direction X, scale 350, + `Wave` bands direction Y, same → `Multiply` → checker mask → `Bump` strength 0.12–0.15, distance 1 m |
| Output | `T_Cloth_Weave_N`, **1024², BC5, tiling** |
| Implied thread pitch | scale 350 on a ~1.9 m cloak → **~1.5 mm** |
| UE tiling | **8×** |
| `WeaveStrength` | 0.4 |

> **The 1.5 mm pitch is the whole design and the plan's own note is right:** it must read at
> closeup and **vanish at 2.5 m gameplay range.** Fabric microstructure that crawls at distance is
> worse than no microstructure. If the 8× tiling is ever increased, re-check the gameplay-range
> silhouette gate (C4-5) — that gate exists to catch exactly this.

**Licence note `[PROPOSED]`:** the plan offers ambientCG/PolyHaven as a CC0 alternative for the
weave. `Research\CLAIMS_LEDGER.md` row 11 is explicit that **nobody has read ambientCG's licence
text** and it must not be quoted. So: **procedural bake is the primary and licence-proof path**;
a CC0 download is a break-glass option that requires reading the licence page first, and this lane
did not do that. `[BLOCKED on someone fetching a JS-capable render of the licence page]`

### 4.5 Tatter and the masked alpha

**Geometry already provides the tears** (101 hem faces deleted, `[VERIFIED from the Blender lane]`).
The material only has to fray the **rims**, which costs zero geometry.

| Map | Channel | Content |
|---|---|---|
| `T_Cloth_Tatter` | **R** | hole interior mask — 1 inside a real hole |
| | **G** | rim ring mask — 1 in a 20 mm band around every hole and along the hem |
| | **B** | baked fibre noise, scale ~60, for stringy bite-marks |
| | **A** | unused / spare |
| `T_Cloth_AO` | R | fold cavity (§4.2) |

**Opacity mask expression:**

```
OpacityMask = Max( T_Cloth_Tatter.R ,                       // real geometric holes
                   T_Cloth_Tatter.G * Step(0.15, T_Cloth_Tatter.B) )   // frayed rim
```

> **Absolute rule, from the plan and worth repeating because it is invisible until it is wrong:**
> **UV-space or object-space noise only. Never `AbsoluteWorldPosition` noise on a skeletal mesh.**
> World-space noise slides across the surface every time a bone moves, which on a 24-bone character
> animating is a permanent shimmer artefact. This is not a style note; it is a correctness note.

**Two Masked-material costs the applying lane must know `[PROPOSED]`:**

1. **Masked materials do not write to the depth prepass by default.** The project has
   `r.EarlyZPass=3` (`DefaultEngine.ini:149`) and `r.EarlyZPassOnlyMaterialMasking=True` (`:150`),
   which is the setting that *permits* masked materials in the early-Z pass. Verify at runtime that
   the cape is in it; if it is not, overdraw on the largest mesh in the game goes up.
2. **Masked + `r.Substrate=True` + `ProjectGBufferFormat=1`** — Masked maps to the
   `MD_Surface` + masked path, not a translucent one, so the §2.8 problem does **not** apply here.
   Worth stating explicitly, because the two materials are often changed in the same sitting.

### 4.6 `GN_Cloth` acceptance criteria

| # | Criterion | Threshold | Status |
|---|---|---|---|
| C4-1 | Weave visible: `transitions63` along a shoulder row | **≥ 8** | `[TARGET — UNMEASURED]` |
| C4-2 | Not noise-mush: luminance `stdev` of a 60×60 hood patch | **0.008 – 0.05** | `[TARGET — UNMEASURED]` |
| C4-3 | Fray jaggedness: `transitions63` across one hole boundary | **≥ 4** | `[TARGET — UNMEASURED]` (clean cut = 1–2) |
| C4-4 | Holes intact across captures | **≥ 14** | `[VERIFIED]` Blender lane reports 101 hem faces deleted, so the geometric supply is there; the *count in frame* is `[TARGET — UNMEASURED]` |
| C4-5 | Gameplay-range silhouette at 2.5 m still reads as a tall threatening hooded figure | native-vision gate | `[TARGET — UNMEASURED]` |
| C4-6 | **NEW** — fold valleys are visibly darker than fold crests at 2.5 m | native-vision gate | `[TARGET — UNMEASURED]`, tests the §4.2 cavity term, the actual fix for "smooth vinyl" |
| C4-7 | **NEW** — cape has no back-face hole when the camera is behind the figure | native-vision gate | `[TARGET — UNMEASURED]`, tests the §4.3 `Two Sided` setting |
| C4-8 | **NEW** — no world-space noise crawl during Walk / Charge / Grab | native-vision gate in PIE | `[TARGET — UNMEASURED]`, tests the §4.5 rule |

### 4.7 Nanite / Substrate / tiers for `GN_Cloth`

| Aspect | Answer |
|---|---|
| **Nanite** | **This is the risk material.** 17,034 verts of cloth with 10–14 mm folds is the first thing Nanite clustering will simplify at distance, and the 101 deleted hem faces are a high-curvature silhouette detail. `[TARGET — UNMEASURED]` — gate C4-5/C4-6 at 2.5 m and at 8 m. If the hem tatters vanish, the fix is `r.Nanite.MaxPixelsPerEdge` or a LOD bias, not a material change. |
| **Substrate** | Compliant. 1 of 4 closures. No layers needed. |
| **Low (`@0`)** | Material unchanged. `r.MaterialQualityLevel=0` and — critically — `foliage.DensityScale=0.2` at `@0` (`DefaultScalability.ini:905`) means the park is nearly bald, so the cloak loses the tree-line silhouette it reads against. That is a *level* degradation, not a material one, but it changes what the material has to do. |
| **Medium (`@1`)** | `r.SSR.Quality=2` half-res + Lumen reflections on at `DownsampleFactor=2` — the first tier where the wet-cloak specular reads. |
| **Reference (`@2`)** | `r.VolumetricFog=1` (`DefaultScalability.ini:424`) is the tier where the cloak's silhouette can be separated by fog rather than only by rim light. This is the single most important setting for this material. |
| **High / Ultra (`@3`)** | Identical material. `r.HeterogeneousVolumes.MaxStepCount=256` at `@3` (`:889`) vs 96 at `@2` (`:855`) — better god-rays, so the cloak gets volumetric separation for free. |
| **Where Substrate degenerates** | Nowhere for this material. But note: `r.MaterialQualityLevel` drops 1 → 0 at `@0`, and **Sheen is a quality-level feature** — expect the Sheen 0.35 term to be the first thing to vanish on the Low tier. If the Low tier must keep the cloak readable, the Fresnel rim fallback (§4.3) is the insurance. `[PROPOSED]` |

---

---

## 5. THE EMISSIVE EYE CHAIN — re-authoring the mask

**Status: the chain is DONE and pixel-verified in principle; the MASK is wrong.** This section
re-specifies the mask against measurements, and corrects three claims in the brief.

### 5.1 What is actually on disk `[VERIFIED]`

| Asset | Size | Content |
|---|---|---|
| `Content\GN_Character\antag_eye_mask_4k.uasset` | 31,375 B | imported from the PNG below |
| `Art\WIP\antag_eye_mask_4k.png` | 101,480 B | **4320 × 4320, `Format24bppRgb`** — RGB, **no alpha channel** |
| `Art\WIP\antag_eye_mask.png` | 6,212 B | 1080 × 1080, `Format32bppArgb` — the earlier version |

`GN_Face` references both `antag_face_4k` and `antag_eye_mask_4k` and contains the node classes
`Time`, `Sine`, `Multiply`, `Add`, `Clamp`, `LinearInterpolate`, `Constant`, `ScalarParameter` — a
consistent partial implementation of the §E2 chain. `[VERIFIED]` The exact node wiring inside the
`.uasset` is not readable without the editor, so **treat the chain's completeness as
`UNVERIFIED` and re-check it in-editor.** `GRANDPA_VISUAL_QA.md` §1 independently reaches the same
conclusion: *"eyes emissive DONE (verified pixel-wise)" is **RETRACTED**.*

### 5.2 ⚠ CORRECTION 1 — the mask is NOT "offset from the real eyes"

The brief states the mask has "crude white ovals offset from the real eyes". **The offset claim is
false. I measured it.** Two independent geometries, both in the 4320 × 4320 texture space:

**Anatomical** — from `Art\WIP\antag_landmarks.txt` (MediaPipe 478, computed on the 1080 master,
multiplied by 4):

| Region | MediaPipe indices | bbox x | bbox y | size | centre | aspect |
|---|---|---|---|---|---|---|
| **R eye** (subject's right, image-left) | 33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246 | 1272 … 1683 | 2167 … 2307 | 411 × 140 | (1477.5, 2237) | 0.341 |
| **L eye** (subject's left, image-right) | 263,362,382,381,380,374,373,390,249,466,388,387,385,384,398 | 2270 … 2683 | 2200 … 2346 | 413 × 146 | (2476.5, 2273) | 0.354 |

**Mask blobs** — measured from `antag_eye_mask_4k.png`, threshold all channels ≥ 200, stride 2:

| Blob | bbox x | bbox y | size | centre | aspect | area |
|---|---|---|---|---|---|---|
| A (image-left) | 1308 … 1646 | 2184 … 2290 | **338 × 106** | (1477, 2237) | 0.314 | 7,132 |
| B (image-right) | 2312 … 2642 | 2216 … 2322 | **330 × 106** | (2477, 2269) | 0.321 | 6,972 |

**Delta:**

| | Centre offset | Width | Height | Aspect |
|---|---|---|---|---|
| Blob A vs R eye | **0.5 px** in x, **0 px** in y | 338 vs 411 = **−17.8 %** | 106 vs 140 = **−24.3 %** | 0.314 vs 0.341 |
| Blob B vs L eye | **0.5 px** in x, **4 px** in y | 330 vs 413 = **−20.1 %** | 106 vs 146 = **−27.4 %** | 0.321 vs 0.354 |

> **The mask is *correctly centred* — sub-pixel to 4 px at 4320 resolution, which is excellent
> placement work. The defect is SCALE and SHAPE, not registration:**
> - **~18–20 % too narrow** and **~24–27 % too short**,
> - and the shape is a **geometric ellipse**, where a palpebral fissure is an almond with a sharp
>   medial and lateral canthus.
>
> Anyone who "fixes the offset" will break the one thing that is right. **Do not move the mask.**
> Scale it, and re-shape it.

### 5.3 ⚠ CORRECTION 2 — there is no striped artifact at the mouth *in the mask*

The brief attributes "a striped artifact at the mouth" to `antag_eye_mask_4k.png`. **It is not
there.** A full-image scan of the mask at stride 6, threshold ≥ 40 on any channel, excluding the
two eye windows, returned:

```
non-black samples outside eye blobs: 0
non-black px in mouth band (y 3600..3900, x 1300..2500): 0
```

**The mask contains exactly two ellipses and nothing else.**

**The striped artifact is real — it is in the FACE texture, not the mask.** Measured in
`antag_face_4k.png`, the mouth band (landmarks 61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185) is at x 1462 … 2412, y 3632 … 3877 in 4320 space, and it carries a **grey horizontal bar with regular light dashes** — visible in `Art\WIP\v43_D_face_material.png` as a distinct plate across the mouth. The companion files `Research\mouth_crop_A/B/PAINTED/PAINTED_V2/PAINTED_V3.png` and `Art\WIP\antag_mouth_zone.png` are the paint experiments that produced it.

> **So the face texture has THREE painted plates: two white eye boxes and one striped mouth bar.**
> All three are in `GN_Face`'s base colour, and all three are visible in the v43 render. None of
> them is an eye mask problem. They are a face-texture cleanup task.

### 5.4 ⚠ CORRECTION 3 — and the real problem is bigger than either

**The eyes do not exist in the face texture.** They were painted flat `255,255,255` (§2.5). The
white boxes are 415 × 173 and 417 × 173 — **larger than the mask blobs** (338 × 106), which is
exactly why `v43_D_face_material.png` shows a *rectangle with a smaller oval on it*.

Three things follow, and all three are required:

1. **Delete the plan's §E1 recipe.** Thresholding the face texture for `> 0.92` white selects the
   paint boxes, not eyes. That recipe is what produced the ovals. It cannot be repaired, only
   replaced.
2. **Suppress the white boxes in BaseColor** — the `EyeSuppress` multiply in §2.3, set to `0.05`
   inside the mask. Without it the eye pixels sit at `0.170` against `0.056` of skin: a 3× brighter
   rectangle exactly where the eyes should be darkest.
3. **Author the mask from the landmarks, not from the photo.** The landmarks are the only surviving
   record of where the eyes were. They are precise to 0.1 px on a 1080 master.

### 5.5 The re-authoring recipe

**Build the mask from the landmark polygons. Do not threshold the face texture. Do not move it.**

| Step | Value | Note |
|---|---|---|
| 1 | Start from the **R eye** polygon (16 indices, §5.2) and the **L eye** polygon (15 indices) in 1080 space | this IS the palpebral fissure, measured, not drawn |
| 2 | **Inset by 1.5 mm** at 1080 scale ≈ **1.7 px** | the fissure outline includes the lid margin and lash line; the emissive should sit inside the opening, not on the lashes |
| 3 | Fill with a **lens/almond** shape: straight-line the upper and lower lid arcs, meet them at sharp canthi | this is the shape correction. An ellipse has no canthi. |
| 4 | **Radial falloff** from centre: solid to 55 % of the minor radius, then cosine-eased to 0 at 100 % | the plan's §E1 wanted a feather "to kill the flat-rectangle read"; the oval's actual defect is the *hard edge*, and a radial falloff is the right cure |
| 5 | Add a **socket occlusion term**: multiply by `smoothstep` of the local bone-depth so the socket rim darkens the outer 20 % | makes the eye sit *in* a socket instead of on the surface |
| 6 | Keep the **existing centres and the existing inter-eye tilt** | verified correct in §5.2 |
| 7 | Output **1024 × 1024, R8 (BC4)** | see §5.6 |
| 8 | Re-import over `antag_eye_mask_4k`, wire to the same `TextureSample` node | the `GN_Face` graph does not need restructuring |

**Measured target bboxes in 4320 space (for the applying lane to hit):**

| | x | y | size | centre |
|---|---|---|---|---|
| R eye emissive | 1278 … 1677 | 2171 … 2303 | **399 × 132** | (1477.5, 2237) |
| L eye emissive | 2275 … 2678 | 2204 … 2342 | **403 × 138** | (2476.5, 2273) |

(anatomical bbox, inset 6 px horizontally and 4 px vertically at 4320 scale = the §5.5 step-2 inset)

**A note on the eye-line tilt `[VERIFIED]`:** the anatomical centres sit at y = 2237 (image-left) and
y = 2273 (image-right) — the eye line is **not horizontal**, it is tilted by
`atan(36 / 999) = 2.06°`. The current mask reproduces this (2237 / 2269). **Keep it.** A
horizontally-symmetrical pair of glowing eyes is the single cheapest way to make a character read
as a mannequin, and the 2° is what stops it.

### 5.6 Mask texture size: 1024, not 4320 `[PROPOSED]`

The current mask is 4320 × 4320 in a 24 bpp RGB container — **three channels for a one-channel
signal**, and 4320² for a feature whose entire bounding box is 399 × 132 px.

| | Now | Proposed |
|---|---|---|
| Dimensions | 4320 × 4320 | **1024 × 1024** |
| Format | `Format24bppRgb` | **R8 / BC4** (grayscale) |
| Max-mip on disk | ~101 KB (PNG), 4320² in memory uncompressed | **0.7 MB** BC4, 0.35 MB at 512² |
| Emissive bbox coverage | 399 × 132 = 0.3 % of the image | 399 × 132 at 1024² = 95 × 31 px — still ample for a soft-edged glow |

**Dropping to R8/1024 saves ~2/3 of the memory and makes the falloff step (§5.5-4) cheap enough to
iterate on.** The emissive chain's `[Multiply 0.2]`/`[Clamp 0.8–1.2]` flickers a *scalar*; the mask
only needs to be smooth, not detailed. The one thing R8 loses is the ability to put anything in
G/B — nothing needs to be there.

### 5.7 The flicker chain — confirmed, and it survives the mask change

**`[PROPOSED]` values, carried forward from `aaa_detail_execution_plan.md` §E2. They are
mathematically sound and independent of the mask's content** — the mask is a multiplier on
`Emissive`, so re-authoring the mask cannot invalidate the time math. Only the *area* and *edge*
of the glow change.

```
[Time] ─> [Multiply 1.382]  ─> [Sin] ─> [Multiply 0.2] ─> [Add 1.0]        = Breath   0.80 … 1.20
[Time] ─> [Multiply 45.87]  ─> [Sin] ─> [Multiply 0.03]                      = Micro  ±0.03
[Add: Breath + Micro] ─> [Clamp(min 0.80, max 1.20)]                         = Flicker  <- hard clamp
[Emissive] = T_EyeMask.R * (1.00, 0.97, 0.90) * ScalarParam(EyeEmissive = 8.0) * Flicker
[L-eye only] [Time + 0.27] before the x45.87                                = 0.27 s desync
[Roughness] = Lerp(0.50, 0.05, T_EyeMask.R)                                  = wet glint
[Metallic]  = 0 in the eye zone
```

| Parameter | Value | Note |
|---|---|---|
| `EyeEmissive` | **8.0** | effective 6.4 – 9.6 with the 0.8–1.2 clamp |
| `BreathAmp` / `BreathSpeed` | 0.20 / 0.22 Hz | ≈ 13 breaths/min |
| `MicroAmp` / `MicroSpeed` | 0.03 / 7.3 Hz | |
| L-eye desync | +0.27 s | on the micro path only |
| Clamp | 0.80 … 1.20 | the hard clamp is what guarantees the breathing range |

**Why 8.0 is the right magnitude here, and this is the load-bearing link to `LIGHTING_SPEC.md`:**
the project's `r.Lumen.ScreenTracingSource=1` (`DefaultEngine.ini:94`) is
`ELumenScreenTracingSource::AntialiasedSceneColorWithTranslucency`, whose own comment says it
*"contains translucency and is prefiltered, **reducing Lumen's noise from small emissive
elements**"* (`RendererSettings.h:289-290`). **The project has already chosen the setting that keeps
a small bright emissive from fizzing in Lumen.** The eye glow is therefore not a noise risk — which
is fortunate, because two small bright emissives under a stochastic direct-lighting solver *is* the
classic noise source, and MegaLights (§1.3) is that solver.

**One addition `[PROPOSED]`:** add `[Multiply 0.15]` between the mask and `Emissive` driven by a
`smoothstep` of the socket-depth term from §5.5-5, so the glow is brightest at the centre of the
fissure and dies before the lid margin. Without it the re-shaped almond will have a visibly uniform
brightness across a shape that should be brightest in the middle.

### 5.8 Eye-chain acceptance criteria

| # | Criterion | Threshold | Status |
|---|---|---|---|
| E4-1 | Breathing visible: `(max − min) / mean` of eye-patch luminance over 12 captures at 0.5 s | **0.15 – 0.45** | `[TARGET — UNMEASURED]` |
| E4-2 | Not strobing: frame-to-frame `|Δ|` | **≤ 0.08** | `[TARGET — UNMEASURED]` |
| E4-3 | Periodic: sign changes in the Δ-series over 12 frames | **≥ 2** | `[TARGET — UNMEASURED]` |
| E4-4 | Range clamp held: `max/min` of eye luminance | **≤ 1.5** | `[TARGET — UNMEASURED]` |
| E4-5 | Eyes still read at 2.5 m | native-vision gate | `[TARGET — UNMEASURED]` |
| E4-6 | **NEW** — mask mask-conformance: emitted glow bbox vs §5.5 target bbox | within **±8 px** at 4320 space | `[PROPOSED]`, offline-checkable without rendering |
| E4-7 | **NEW** — no visible rectangular plate around either eye | native-vision gate | `[VERIFIED]` currently **FAILING** (§2.5) |
| E4-8 | **NEW** — the 2.06° eye-line tilt is preserved | eyes are not horizontally level | `[VERIFIED]` currently **PASSING** — do not regress it |
| E4-9 | **NEW** — mouth striped plate not visible at gameplay range | native-vision gate | `[VERIFIED]` currently **FAILING** (§5.3) |

---

---

## 6. EXECUTION ORDER — corrected

The plan's §5 order is right in spirit and wrong in two places. Corrected:

| Seq | Step | Gate | Change from the plan |
|---|---|---|---|
| **0** | **Export `GN_Endo_v43.blend` → FBX → re-import → re-assign the 3 material slots** | 24 bones, 4 anims, PhysicsAsset intact | **NEW — nothing below is valid without it** (§0.4) |
| **1** | **Delete the `GN_Face` base-colour paint plates**: white eye boxes ×2, striped mouth bar | `v43_D_face_material.png` shows no plate | **NEW** (§2.5, §5.3) |
| **2** | **Re-author `T_EyeMask` at 1024² R8 from the landmark polygons** | E4-6 offline | **NEW** (§5.5) |
| 3 | **`GN_Metal`: build the graph, then baseline, then gate** | M3-1…7 | **Baseline moves AFTER the build.** The plan's M0 is meaningless on a 1-node material. |
| 4 | **`GN_Cloth`: build the graph, then baseline, then gate** | C4-1…8 | Same inversion. |
| 5 | `GN_Face`: face darken (`FaceDarken 0.170`), eye suppress, wrinkle bake, cut the pore pass | F4-1,2,4,5,7 | §2.3, §2.7, §2.1 |
| 6 | `GN_Face`: confirm the §5.7 emissive chain in-editor, then flicker gate | E4-1…5, 8 | — |
| 7 | Full-suite static gate: front / POV / walk / grab / whisper at gameplay range, textured, correctly framed | native vision | `GRANDPA_VISUAL_QA.md` §5.4 shot list |
| 8 | Freeze materials. **Then** #15 Chaos Cloth, if it happens. | — | plan §5 constraint holds |

**Standing constraint carried forward unchanged:** after #15 lands, **no re-import of
`GN_Grandpa` without re-doing the cloth paint and re-running gates M3 and C4.** With v43 not yet
exported, the correct order is: export **once**, then do everything above against that single
import. There is currently no Chaos Cloth asset, so the constraint is not yet active — but the
export at seq 0 is exactly the moment it becomes active.

---

## 7. PROVENANCE AND LICENCE STATUS for this pass

| Item | Status |
|---|---|
| Face base colour | `antag.png` / `antag_face_4k.png` — **first-party**, no third-party skin asset. The plan's identity rule (**no external skin textures**) is **kept and is the right call.** `[VERIFIED]` |
| Eye mask | **must be re-authored from `antag_landmarks.txt`** — first-party, derived from the first-party photo. No external asset. |
| Metal rust / scratch references | the plan offers ambientCG CC0 as a *colour reference only*. `Research\CLAIMS_LEDGER.md` row 11: **nobody has read ambientCG's licence text; it must not be quoted.** → **Primary path is the procedural bake, which is licence-proof.** `[BLOCKED]` on the CC0 alternative. |
| Cloth weave | same. Procedural `Wave`-texture bake is primary. `[BLOCKED]` on the CC0 alternative. |
| Noise textures in-material | the plan's UE graphs use `Noise` nodes for the tatter fallback — **these are engine nodes, not assets. No licence question.** |

**Summary: with the procedural-bake primary path, this entire pass is licence-clean and needs no
third-party asset at all.** That is worth stating plainly, because `Research\ASSET_LICENSING_DECISION.md`
and §4 of `AGENTS.md` list provenance as a shipping blocker, and **todo #16 does not have to be one
of them.**

---

## 8. OPEN ITEMS THIS LANE COULD NOT CLOSE

| # | Item | Why | Who |
|---|---|---|---|
| 1 | Sheen input names in the UE 5.8 material editor | requires launching the editor — forbidden for this lane | applying lane, one look |
| 2 | Is the emissive chain in `GN_Face.uasset` complete? | node classes are visible in the name table, wiring is not | applying lane |
| 3 | Has the v43 export happened? | out of lane | Blender/editor lane |
| 4 | ambientCG licence text | needs a JS-capable fetch; three prior attempts failed at transport level (`CLAIMS_LEDGER` row 11) | research lane with a browser |
| 5 | Pointiness viability on 26k verts | §3.3 — needs the actual mesh in the editor | applying lane |
| 6 | Any FPS / VRAM number | **never measured.** See `LIGHTING_SPEC.md` §6. | applying lane |

---

## 9. WHAT THE PLAN GOT WRONG — index

Consolidated so a reader can check this lane's corrections in one place.

| # | `aaa_detail_execution_plan.md` says | Actually | § |
|---|---|---|---|
| 1 | Both metal and cloth materials may be placeholders | **Confirmed, and worse** — they are the FBX importer's 1-node defaults, and their size match is explained | 0 |
| 2 | Capture the M0/C0 baseline first, then build | Baselines on a 1-node material are meaningless — build first, then baseline | 6 |
| 3 | `GN_Cloth` roughness 0.85 | The **graph** wants 0.62 ± 0.08 weave variance; 0.85 is the frayed-rim value. Both are in §4.3, separately. | 4.3 |
| 4 | Shading Model `Subsurface`, `Opacity = 0.35 × mask` | Makes the face 65 % see-through. Cut. `Default Lit`, opacity 1. | 2.8 |
| 5 | Pore normal from a photo high-pass | The photo is a 4× upscale of 1080². There are no pores. Cut. | 2.1 |
| 6 | "Pointiness needs mesh density — 271k verts qualifies" | v43 has 25,999. Pointiness is noise at that budget. AO/curvature bake is the primary path. | 3.3 |
| 7 | E1: threshold the face texture for white to build the mask | The eyes are **painted white rectangles**; that recipe selects the paint, and is why the ovals look crude. Replace with landmark authoring. | 5.4 |
| 8 | Metal base 0.72/0.74/0.76 | ~4.5× too bright for a night game where the eyes must be the only bright thing. Propose 0.16/0.165/0.175. | 3.4 |
| 9 | Pearson reference = `E:\GNight\Art\antag.png` | That path does not exist. It is `E:\GNight\antag.png`. **The identity gate throws on line 1.** | 2.6 |
| 10 | Mask is "offset from the real eyes" | Measured: centres match to ≤ 4 px at 4320. The defect is scale (−18…−20 % w, −24…−27 % h) and shape. **Moving it would break what is right.** | 5.2 |
| 11 | Mask has "a striped artifact at the mouth" | The mask has **zero** content outside two ellipses. The stripe is a painted plate in the **face texture**. | 5.3 |
| 12 | `GN_Cloth` graph, no mention of Two Sided | A cape with `Two Sided = false` has a hole in its silhouette. Mandatory. | 4.3 |
| 13 | The 4-tier behaviour is not discussed at all | §3.6, §4.7 per material. | 3.6, 4.7 |
| 14 | No mention that `EnableLayerSupport=False` forbids layer blends | §1.1. The wet/dry matrix must be scalars. | 1.1 |

---

*End of `MATERIAL_SPEC.md`. Written 2026-09-25 by Agent 6. Every `[VERIFIED]` claim cites a file,
a line, or a measurement reproducible from this document. Nothing here was applied to the project.*
*Companion: `LIGHTING_SPEC.md`.*
