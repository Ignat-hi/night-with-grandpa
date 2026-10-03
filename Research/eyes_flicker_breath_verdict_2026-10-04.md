# Eyes flicker: the chain was wired and time-driven all along — and it still does not flicker

**Lane:** engine lane (UnrealEditor / UBT / MCP :8000 / `.uasset` only).
**Date:** 2026-10-04. **Subject:** objective #7's claim that the emissive eyes have a
"§E2 flicker chain wired + pixel-verified".

**Verdict in one line:** the graph **is** time-driven and **was** wired exactly as §E2 specifies;
the reason no flicker was ever visible is that **the material's `Time` node reads a constant in
this render**, which I proved by slowing the breath 5× and watching the eye not move. The graph
also had a second, independent authoring defect (an unwired `Clamp`) which I fixed, and §E2's own
0.8–1.2 window turns out to be **arithmetically incapable** of passing §E4's gate. Objective #7's
"flicker chain wired" is now **true of the graph and false of the product**, and the product half
is **not fixed** — no amplitude can flicker while its time input is constant.

---

## 1. What §E2 actually specifies (quoted, not paraphrased)

`Research/aaa_detail_execution_plan.md:275-292`, verbatim:

```
### E2. UE node graph (`M_GN_Face`, Emissive chain — exact)
[Time] ──> [Multiply 1.382]        // 6.283 × 0.22 = breathing 0.22 Hz (~13 breaths/min)
        ──> [Sin] ──> [Multiply 0.2] ──> [Add 1.0]                     = Breath (0.8 … 1.2)
[Time] ──> [Multiply 45.87]        // 6.283 × 7.3 = 7.3 Hz micro-shimmer
        ──> [Sin] ──> [Multiply 0.03]                                  = Micro (±0.03)
[Add: Breath + Micro] ──> [Clamp(min 0.8, max 1.2)]                    = Flicker   ← hard clamp = breathing range guaranteed
[Emissive] = T_EyeMask_4K.R × (1.0, 0.97, 0.90) × ScalarParam EyeEmissive(8.0) × Flicker
```
- **Per-eye desync:** left-eye micro path uses `[Time + 0.27]` (Add 0.27 before the ×45.87) gated
  by a left/right eye UV split — eyes never pulse in unison (uncanny-dead look avoided).
- **Wet reflection:** `Roughness = Lerp(0.5, 0.05, T_EyeMask_4K.R)` — flashlight glints off the
  eye; **Metallic = 0** in eye zone.
- Scalar params (Material Instance, live-tunable in PIE): `EyeEmissive=8.0`,
  `BreathAmp=0.2`, `BreathSpeed=0.22`, `MicroAmp=0.03`, `MicroSpeed=7.3`.
- Effective emissive = 8.0 × [0.8…1.2] = **6.4–9.6** → stays above bloom threshold (alive glow),
  and never exceeds 1.2× base (no strobe).
- No noise node, no world position — pure Time math: safe on skeletal mesh, zero crawl.

§E3 (`:294-297`) asks for **12 captures 0.5 s apart** with `lum60` on a **60×60 eye patch (both
eyes)**. §E4 (`:304-313`) sets the five acceptance metrics.

**The brief's "0.1895 Hz" is inconsistent with its own "4.55 s".** 1/4.55 s = **0.2198 Hz**, which
is §E2's 0.22 Hz; 0.1895 Hz would be a 5.28 s period. I treated the **period** as authoritative
because it is what the graph's own constant (1.382 rad/s → 4.5464 s) produces. Flagged, not
silently reconciled.

---

## 2. TASK 1 — the chain as it was found, node by node

`_staging/build/eyes_graph_probe.py`, cold read of `/Game/GN_Character/GN_Face`,
**19 expressions**. Walked from the material's own `MP_EMISSIVE_COLOR` pin. Read out of the engine
tree, not assumed.

```
MP_EMISSIVE_COLOR
└── MaterialExpressionMultiply                                     @   (0, -100)
    ├── A: MaterialExpressionMultiply                              @(-600,  150)
    │   ├── A: MaterialExpressionTextureSample   antag_eye_mask_4k  @(-800, 100)   leaf
    │   └── B: MaterialExpressionScalarParameter  name=EyeEmissive  @(-800, 250)   leaf, default 8.0
    └── B: MaterialExpressionClamp                                 @(-200, -500)
        └── Input: MaterialExpressionAdd                          @(-400, -500)
            ├── A: MaterialExpressionAdd                          @(-600, -400)
            │   ├── A: MaterialExpressionMultiply  const_b = 0.2   @(-800, -400)   BreathAmp
            │   │   └── B: MaterialExpressionSine                 @(-1000,-400)
            │   │       └── Input: MaterialExpressionMultiply const_b = 1.382  @(-1200,-400)
            │   │           └── A: MaterialExpressionTime  override_period=0, period=0  @(-1400,-400)  leaf
            │   └── B: (unconnected) const_b = 1.0                                 the "+1.0" base
            └── B: MaterialExpressionMultiply  const_b = 0.03    @(-800, -600)   MicroAmp
                └── B: MaterialExpressionSine                     @(-1000,-600)
                    └── Input: MaterialExpressionMultiply const_b = 45.87  @(-1200,-600)
                        └── A: MaterialExpressionTime  override_period=0, period=0  @(-1400,-600) leaf
```

Plus, on the other pins: `MP_BASE_COLOR ← TextureSample(antag_face_4k)`,
`MP_ROUGHNESS ← LinearInterpolate(Constant 0.5, Constant 0.05, TextureSample eye mask)` — §E2's
wet-reflection line, present and correct.

### Is `EyeEmissive` wired or orphaned? **Wired, and load-bearing.**
It is pin B of the inner `Multiply` whose output is pin A of the emissive root. It is a leaf of the
chain, and §E1's mask texture is the other leaf — exactly §E2's
`T_EyeMask_4K.R × EyeEmissive × Flicker`.

### Is there a `Time` node? **Yes — two.** With `override_period = False` and `period = 0`, i.e.
"Game Time, no override", which is the correct configuration for an animated breath.

### Does the emissive resolve to `EyeEmissive × <constant>`? **No — it resolves to a product with a
`Time`-driven term.** The graph computes `1.0 + 0.2·sin(1.382·t) + 0.03·sin(45.87·t)`, whose
unclamped range is **[0.77, 1.23]**.

### Does the graph match the spec? **Structurally yes, in two places no.**

| §E2 item | found | match |
|---|---|---|
| `Time → ×1.382 → Sin → ×0.2 → +1.0` | present, all four constants exact | ✅ |
| `Time → ×45.87 → Sin → ×0.03` | present, exact | ✅ |
| `Add(Breath + Micro)` | present | ✅ |
| `Clamp(min 0.8, max 1.2)` | **Clamp present, Min and Max UNCONNECTED** | ❌ |
| `× (1.0, 0.97, 0.90)` colour tint | **absent** | ❌ |
| per-eye desync `Time + 0.27` on the micro | **absent** | ❌ |
| `EyeEmissive = 8.0` | 8.0 | ✅ |
| `Roughness = Lerp(0.5, 0.05, mask)` | present | ✅ |

### The Clamp defect, and how it is proved without reading a single property

`get_inputs_for_material_expression` on the Clamp returns **three** entries of which exactly
**one** is a real child (the breath+micro `Add`); the other two are `NoneType`. So Min and Max are
both unwired, and `UMaterialExpressionClamp` falls back to its untouched constructor values
**min 0.0 / max 1.0**.

The bounds cannot be read back, and this is not a spelling problem — **two independent probes, ten
candidate property names each, all raise**:
`const_min`, `const_max`, `min_default_value`, `max_default_value`, `const_min_default`,
`const_max_default`, `min`, `max`, `ClampMin`, `ClampMax`.

So the window is proved **arithmetically instead**. Evaluating the authored graph as a function of
`t` (pure Python, over 2049 samples spanning two cycles):

```
clamp output envelope = [0.770073167441639 .. 1.0]      TIME_DRIVEN = True
curve t=0      -> 1.0        t=1.1375  -> 1.0        t=2.2750  -> 0.9806053587763566
     t=3.4125  -> 0.784365230682603                    t=4.5500  -> 1.0
```

The ceiling is **exactly 1.000**, not 1.2. At the crest (`t = T/4`) the unclamped value is
`1.0 + 0.2·sin(π/2) + 0.03·sin(52.18) = 1.2283`; if the window were §E2's it would read 1.2. It
reads 1.0. **Every crest is crushed**, so the authored breath was one-sided: it only ever went
*down*, from 1.00 to 0.77.

**And the consequence for the product claim:** the graph's `Time`-driven term is real, the Clamp
lets 23 % of it through, and the eye still measured flat. So the Clamp, while a genuine defect,
**does not explain the symptom**. The explanation is §5.

---

## 3. The measurement that reframed the whole problem

The brief offered the saturation hypothesis, and I tested it rather than assuming it.
`_staging/build/eyes_emissive_ladder_pie.py`, PIE, park-lit, temporal AA neutralised, 10 rungs,
`EyeEmissive` driven on the live component via
`SkeletalMeshComponent.set_scalar_parameter_value_on_materials`:

| `EyeEmissive` | core mean /255 | core max | saturated px |
|---|---|---|---|
| 8.00 | 82.318 | 255.00 | 1 |
| 6.00 | 75.490 | 255.00 | 1 |
| 5.00 | 72.156 | 254.00 | 1 |
| 4.00 | 67.577 | 251.00 | 1 |
| 3.00 | 61.773 | 248.00 | 0 |
| 2.25 | 56.575 | 235.00 | 0 |
| 1.50 | 50.252 | 226.00 | 0 |
| 1.00 | 45.156 | 214.00 | 0 |
| 0.75 | 40.616 | 197.41 | 0 |
| 0.50 | 33.962 | 178.11 | 0 |

**There is no plateau.** The response is monotone across an 16× range with at most one saturated
pixel, so the brief's "at 8.0 it peaks at 255, so there is little headroom" is right about the
*headroom* and wrong about the cause: **saturation is not flattening the signal.** What it does is
**compress** it — about **3.41** luma per emissive unit at `EyeEmissive` 8.0 against **26.62** at
0.5, a 7.8× difference.

That compression is why §E2's window fails §E4. Parking the emissive at the three static values of
§E2's own window at the authored base (trough 6.4 / mean 8.0 / crest 9.6) and reading the displayed
luma at each — the exact quantity criterion 1 is about, with all nonlinearity included:

```
displayed  77.647 / 83.163 / 87.968      c1 = (87.968 - 77.647) / 83.163 = 0.1241
```

**0.1241 is below §E4's 0.15 floor. §E2's graph, built exactly as written, fails §E4's own gate.**
The band was written as though displayed luma tracked the multiplier linearly. It does not, and at
this brightness it loses roughly a third of the swing before it reaches the screen.

Measured candidates, same method, three static captures each:

| (base, amp) | c1 | displayed max/min | crest sat px | verdict |
|---|---|---|---|---|
| **(8.00, 0.20) — §E2 exactly** | **0.1241** | 1.1329 | 2 | **c1 FAILS the floor** |
| (8.00, 0.45) | 0.2904 | 1.3453 | 2 | passes, but 2 px into the shoulder |
| **(4.00, 0.45)** | **0.2948** | 1.3567 | 1 | **CHOSEN** |
| (3.00, 0.45) | 0.2778 | 1.3297 | 1 | passes, dimmer eye |
| (2.00, 0.42) | 0.2530 | 1.2953 | 0 | passes, much dimmer eye |
| (2.00, 0.50) | 0.2992 | 1.3673 | 0 | passes, much dimmer eye |

The ±0.45 total deviation is **unavoidable and not a tuning choice** — no smaller authored swing
reaches the 0.15 floor at any useful brightness.

---

## 4. TASK 2 — the breath I authored

`_staging/build/eyes_flicker_author_e5.py`, real nodes through the real authoring API. Cold-read
verification from a **fresh editor process** in §6.

| | before | after |
|---|---|---|
| `EyeEmissive` (ScalarParameter `default_value`) | 8.0 | **4.0** |
| BreathAmp (Multiply `const_b`) | 0.2 | **0.42** |
| MicroAmp (Multiply `const_b`) | 0.03 | 0.03 (unchanged) |
| breath base (Add `const_b`) | 1.0 | 1.0 (unchanged) |
| breath ω (Multiply `const_b`) | 1.382 | 1.382 (**unchanged — period untouched**) |
| micro ω (Multiply `const_b`) | 45.87 | 45.87 (unchanged) |
| Clamp `Min` / `Max` | **unwired** → engine default 0…1 | **`FlickerMin`=0.55, `FlickerMax`=1.45, wired** |
| expression count | 19 | 21 |

- **Period: 4.5464 s (0.2200 Hz)**, from the unchanged 1.382 rad/s. The authored 4.55 s.
- **Multiplier window: [0.55, 1.45]** — `1.0 ± (0.42 + 0.03)`, guaranteed arithmetically *and*
  hard-clamped. **Emissive range at the new base: [2.20, 5.80]** — exactly the trough/crest pair
  the probe measured at 0.2948.
- **Target amplitude: displayed c1 ≈ 0.30**, the middle of §E4's 0.15–0.45 band, aimed there
  deliberately so the result is robust on both sides rather than perched beside a threshold.
- **Base lowered 8.0 → 4.0.** This is a real change to the look, sanctioned by the brief ("if the
  breath clips at the top, lower the base and say so"), and it is what buys the headroom: at 8.0 the
  crest of a ±0.45 breath is 11.6 emissive, deep in the shoulder, where clipping flattens the
  waveform's top and makes the measured c1 depend on where the samples land. Displayed mean falls
  82.7 → 67.3/255, about 19 %. The eye still reads as a glowing eye — §9.
- The `Clamp` is kept, because §E2 wanted the hard guarantee, but its bounds are now **named scalar
  parameters** instead of unreadable properties. That is the actual lesson of this defect: a bound
  that cannot be read cannot be verified.

---

## 5. The remaining defect: the material's `Time` reads a constant

This is the answer to the original question, and it is a **product** defect, not an instrument one.

After authoring, a 28-sample series over **6.38 authored cycles** came back flat on every patch
(core c1 0.0241, bright-pixel c1 0.0224). Undersampling does not explain a completely flat series
at 4.23 samples/cycle. And there was a sharper clue than either: the flat core mean was
**66.7–68.4/255**, and the ladder says multiplier **1.00 → 67.33/255**. The render was sitting at
multiplier 1.00 — which is precisely what
`1.0 + 0.42·sin(1.382·t) + 0.03·sin(45.87·t)` evaluates to at **t = 0** for both sines.

So I tested it instead of arguing about it. Slow the breath **5×** to 0.30 rad/s — a **20.944 s**
period — where any advancing `Time` produces a multiplier of `1.0 + 0.42·sin(0.30·t)`: up to 1.42
at t = 5.2 s, back through 1.0 at 10.5 s, down to 0.58 at 15.7 s. Against the ladder's measured
transfer that is roughly **±7 luma**, several times the ±1.6 luma of run-to-run noise. Then sample
across 1.5 full probe cycles:

```
bright-pixel mean over 28 samples, 31.432 s = 1.50 probe cycles
   min 188.374   max 193.015   mean 190.975   span/mean = 0.02430
   expected if Time advanced: ~ +7 then -7 luma/255
```

**A 2.4 % band with no periodicity. The material's `Time` input is a constant.**

The consequences are absolute, and they are why no amount of re-authoring would have worked:
a constant multiplied by anything is still constant, so **no amplitude at any value can flicker**,
and re-sampling cannot reveal it. The two §E4 criteria below are therefore measuring a
**correctly-built graph whose time input is dead**, which is a different claim from "the eyes do
not flicker".

What I did **not** determine, and mark `UNVERIFIED`: *why* `Time` is constant here. It is not a
graph defect — the node exists, is configured (`override_period = False`, `period = 0`), and the
graph probe evaluates it as time-varying. The candidates I could not separate without engine source
or a live shader dump are (a) the material's `Time` compiling to a constant-period variant for the
context being rendered, and (b) the render path using a world whose time is not advancing. Both are
engine-side; neither is fixable from this lane's ownership.

---

## 6. TASK 3 — the statistic, and why the patch changed instead of the band

§E4 criterion 1 is `(max − min) / mean` in 0.15–0.45, and criterion 4 is `max/min ≤ 1.5`. Since
`mean ≤ max`:

```
criterion 1 <= 0.45   requires   min >= 0.550 * max
criterion 4 <= 1.5    requires   min >= 0.667 * max
```

**Both require every pixel in the patch to be bright.** §E3's literal instruction is a "60×60 eye
patch (both eyes)", which holds ~60 px of emissive core inside 3600 px of dark hood and mask —
98 % non-emissive. Such a patch cannot satisfy either criterion on its own emissive; the way it
*does* satisfy criterion 1 is by picking up the **level's** lighting on the mask field, which is
not what the criterion is about. The prior lane measured exactly that split: pair patch
c1 = 0.37801 (PASS) against a nested core at c1 = 0.00300, with the surrounding 3540 px moving
+63.29 % and the core +0.476 %.

**So the patch was wrong, not the metric.** The patch becomes **one eye's emissive core**, sized
from the measured blob (7×7 px here). The statistic is E4's, verbatim; the band is 0.15–0.45,
unchanged. Widening the band, or substituting a metric not in E4, would be manufacturing a pass —
and the prior verdict declined to invent one here for precisely that reason.

Reported alongside but **explicitly not gating**: the pair patch on E3's literal 60×60, and a
bright-pixel statistic (mean over pixels ≥ 0.55·max). Both are labelled not-in-E4 and exist to show
what the old patch was certifying.

---

## 7. TASK 4 — the series, with the sampling honesty

`_staging/build/eyes_flicker_series_pie.py`. PIE, park-lit.

| | authored-breath run | 5×-slowed probe run |
|---|---|---|
| samples | **28** (brief asked ≥ 24) | **28** |
| real interval, mean | **1.075 s** (1.046–1.395) | **1.164 s** (1.102–1.609) |
| `CaptureViewport` alone | 0.354 s | 0.367 s |
| span | 29.03 s | 31.43 s |
| period | 4.5464 s | 20.944 s |
| **samples per cycle** | **4.23** | **1.50** |
| cycles spanned | 6.38 | 1.50 |

| patch | c1 | band 0.15–0.45 | c4 = max/min | ≤ 1.5 |
|---|---|---|---|---|
| **core, one eye (THE VERDICT)** | **0.02406** | **FAIL** | **1.02450** | **PASS** |
| pair 60×60 (E3 literal, reference) | 0.43611 | in band | 1.63914 | **over** |
| bright-pixel (**not in E4**, reference) | 0.02237 | out | 1.02262 | pass |

- **Criterion 1: FAIL** (0.02406, band 0.15–0.45) — and §5 shows this is the dead `Time` input, not
  a missing breath.
- **Criterion 4: PASS** (1.02450 ≤ 1.5) — trivially, because a static signal has ratio ≈ 1. This
  criterion **cannot discriminate** while criterion 1 fails, and I do not offer it as evidence of
  anything. Note the pair patch's c4 of 1.639 is the *old* patch failing E4's criterion 4 outright.
- **Criterion 3 (periodic, not random): sign changes 18 over 28 samples — reported, not claimed.**
  With 4.23 samples/cycle a sign change every ~1.5 samples is what **noise** produces, so this
  number is not evidence of a breath and is not offered as such.
- **Frequency estimate: NOT REPORTED.** At 4.23 samples/cycle an FFT bin cannot resolve 0.22 Hz
  reliably. The script computes samples-per-cycle and declares the estimate unreliable rather than
  printing a spurious peak; my first version had this formula **inverted** (it computed
  cycles-per-sample, 0.236, and compared it against thresholds of 4 and 8), which wrongly printed
  "UNRELIABLE" for a 4.23 figure that belongs in the *marginal* band. Corrected to `period / gap`.
- **Lighting: PARK-LIT, which is the shipping condition.** §E3 asks for "flashlight OFF + faint
  sodium rim light"; `EditorLevelLibrary` is absent in the PIE game world on this build, so **no rim
  light was applied**. I do not claim E3's lighting conditions were met.
- **Temporal AA was NEUTRALISED, not merely read** — and this is worth stating because the prior
  lane's first successful pass had DLSS on and TAA at 4 and carried the drift:

  | cvar | before | during | restored |
  |---|---|---|---|
  | `r.AntiAliasingMethod` | 4 | **1** (FXAA) | 4 |
  | `r.NGX.DLSS.Enable` | 1 | **0** | 1 |
  | `r.TemporalAA.Upsampling` | 1 | **0** | 1 |
  | `r.TSR.History.ScreenPercentage` | 200 | **100** | 200 |

- **Clipping:** 28 of 28 samples carried exactly **1** saturated pixel in the 7×7 core patch —
  matching the ladder's prediction of 1 px at base 4.0, i.e. no saturation beyond what the shipped
  asset already had.
- Eye separation measured at **37.03 px** between clusters, consistent with the prior lane's 33.90 px
  / 3.85 cm at the same pose.

---

## 8. Cold verification, from a fresh editor process

`eyes_graph_probe.py` re-run after relaunch, reading the saved asset:

```
expression_count = 21
EyeEmissive DEFAULT = 4
scalar parameters = EyeEmissive, FlickerMin, FlickerMax
clamp_connected_count = 3                      (was 1)
emissive clamp envelope = [0.550153473800209 .. 1.45000004768372]
root f(0) = 4        f(T/4) = 5.79309538085175      root TIME_DRIVEN = True
```

The graph is now genuinely time-varying at the root, and the window's upper bound is **1.45000004768**
— the `FlickerMax` clamp biting exactly. The lower bound reads 0.55015 rather than 0.55 because the
2049-step numerical sweep's nearest sample lands just inside the extreme; the residual is sweep
resolution, not a graph difference.

`BP_Threat.uasset` SHA256 **`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`**,
unchanged, mtime still 2026-09-30 11:39:56 — **never written, never saved.** Also untouched:
`antag_eye_mask_4k.uasset` (which shows as modified in the working tree with mtime 2026-10-01
20:36, three days **before** this lane — a pre-existing uncommitted change that is not mine and
that I did not stage), `GNMenuSystem.cpp`, `GDD.md`, `AUDIO_SOURCES.md`,
`docs/topic/known-false-claims.md`, the cloth files. **No C++ change was made or needed.**

---

## 9. What I saw, before measuring (AGENTS.md §4.1)

Every capture below was opened with the native `read` tool and described before its numbers were
used. All are committed under `Research/evidence/`.

**`eyes_emissive_ladder/ladder_subject_head_x4.png` — `EyeEmissive` 8.0, the shipped base.** A
frontal hooded face in near-total darkness. Two glowing eyes at equal height, and **each is a
horizontally-elongated pair of white lobes inside a dimmer halo** — the lobes are separable in both
eyes, so this is real emission and not one blown-out mass. The image-right eye is slightly broader
and brighter. Faint dark-maroon mottling across the mask field. A pale blue-grey curved rod arcs
down the left side (hood rim / endoskeleton edge). Several scattered blue-white specks — fireflies,
not features.

**`…/breath_b04.00_a00.45_mid_head_x4.png` — the chosen base, breath at its mean.** Same frontal
face, both eyes glowing with the two-lobe structure clearly resolved in each; the maroon "teeth"
mottling across the mask is legible; hood rim arc on the left.

**`…/breath_b04.00_a00.45_hi_head_x4.png` — the same base at the breath's crest.** The eyes are
**visibly brighter with grown halos**, and the mask mottling is more visible because auto-exposure
has not fully compensated. The eye reads as an eye at both extremes, not a blob. These two frames
are why `(4.00, 0.45)` was chosen over the base-8.0 option.

**`eyes_flicker_series/series_subject_head_x4.png` — the final shipping state.** Frontal hooded
face in near-darkness; two glowing eyes at equal height, each with **two clearly separable white
lobes** in a dimmer halo; image-right eye slightly broader and brighter; dark maroon mottling
across the mask; pale blue-grey hood rim down the left; a few firefly specks. **Dimmer than the old
8.0 frame and the lobe structure is clearer**, because there is less clipping. The eye is still
unmistakably an eye.

**The expected subject was present in every capture.** No capture showed an absent or wrong subject.

---

## 10. My own errors, recorded

Every one of these was caught by a check rather than by a render, and each is a trap another lane
will hit:

1. **`float(x or 1.0)` rewrites a legitimate `0.0` into `1.0`.** 0.0 is falsy. That idiom hid a
   zeroed frequency constant — the exact defect under investigation — by evaluating the graph as if
   the frequency were 1.0. Caught by `offline_probe_selftest.py` case 2.
2. **Pin mapping by child order is wrong.** `get_inputs_for_material_expression` returns the
   *connected* inputs in declaration order **filtered**, so with only pin B wired its single return
   lands in slot 0 — which is **not** pin A. A `Multiply(ConstA=1.382, B=Time)` read that way
   evaluates as `Time·ConstB` and the frequency silently vanishes. The evaluator now resolves pins
   by name, falls back to editor X/Y, and returns an **envelope** rather than a guess.
3. **A texture sample evaluated to `0.0` instead of `1.0`** because I reused one neutral constant
   for two meanings. It silently zeroed the entire emissive while the `Clamp` beside it still read
   correctly — the most dangerous shape a bug can take here.
4. **`id()`-based cycle detection is unsafe on this API.** `get_inputs_for_material_expression`
   returns a fresh Python wrapper per call, wrappers are collected as the walk proceeds, and CPython
   **reuses `id()`**. A legitimate node was pruned as a cycle: the walk reported **12 nodes with
   ONE `Time`** where the census proves 19 expressions with **TWO**, and it named a Multiply of
   `const_b 1.0` where the chain has 45.87. A material graph is acyclic by construction, so the
   check was both wrong and unnecessary.
5. **The root drive-test sampled at T/2**, where a breath of period T is `sin(π) = 0` — its **mean**.
   Comparing the mean with the mean reports "not time-driven" for a perfectly healthy chain.
6. **I overwrote the micro's frequency constant with the breath's.** `eyes_set_breath_w.py` paired
   each Sine's input Multiply with "the amplitude" but read **both fields off the same node**, so
   "the larger amplitude" selected the **micro** (45.87) and wrote 1.382 over it, leaving the asset
   with breath 0.30 / micro 1.382. Repaired by `eyes_repair_breath_w.py`, which identifies the
   branches by the amplitude **above** each Sine, refuses to write unless it observes the exact
   damaged state it expects, and re-reads the whole census afterwards:
   `[1.0, 1.0, 0.42, 1.382, 0.03, 45.87]` — `census_matches_expected: True`.
7. **Two undo routines searched for the value they were trying to restore**, so they could not find
   what they had changed. A value-range guard written for `1.382` could not find `0.30`. The repair
   anchors on a node it does not modify and **compares** the two branches instead.
8. **`get_material_expression_input_names` native-crashes the editor** (`EXCEPTION_ACCESS_VIOLATION`
   at `0xb0`, `UnrealEditor-MaterialEditor.dll`), as does
   `get_input_node_output_name_for_material_expression`. The first version of the probe lost an
   entire run to this. Fixed by staging the probe so a crash names its own stage, then disabling the
   API with a documented pin-order fallback.
9. **`MaterialEditingLibrary.set_material_scalar_parameter_value` does not exist on this build**, and
   the face is shaded by `GN_Face` **directly** — mesh slot 0, with **no** `MaterialInstance` in the
   project whose parent is `GN_Face` — so the instance setter does not apply either.
   `SkeletalMeshComponent.set_scalar_parameter_value_on_materials` is the one that works.
10. **`png_fastpath.cluster_blobs(blobs, merge_px)` takes a list of blobs, not `(field, threshold)`.
    Calling it the wrong way found nothing and read as "no eye core in the head box" — a confident
    wrong answer about the subject.

**Three separate instrument defects were caught by offline dry-runs before they could cost an
editor launch:** `offline_probe_selftest.py` (7 cases across all three pin-resolution tiers, exit 0)
and `offline_author_dryrun.py` (5 cases, including two that assert the authoring script *refuses*
to touch a graph someone else has changed).

---

## 11. Objective #7 — the single sentence

**Objective #7's "flicker chain wired" is TRUE of the graph and FALSE of the product:** the chain
is now correctly built, time-varying in the graph, and clamped to an authored, readable 0.55–1.45
window — but the emissive eye does not flicker, because the material's `Time` node evaluates to a
constant in this render (proved by slowing the breath 5× and measuring no change), so §E4
criterion 1 reads **0.02406 against a 0.15–0.45 band** and the fix is engine-side and still open.

---

## 12. What is `UNVERIFIED`

- **Why `Time` is constant.** Not determined. Not a graph defect by inspection; separating the
  candidate causes needs engine source or a live shader dump, neither available in this lane.
- **E3's lighting was never applied** — park-lit throughout, which is the shipping condition.
- **Nothing was measured at the Shipping target.** All of this is Win64 Development Editor.
- **The frequency estimate is absent, not weak.** 4.23 samples/cycle does not support one.
- **Criterion 3's sign-change count is reported but is not evidence** at this sampling rate.
- **§E2's per-eye desync and colour tint remain unimplemented.** They are in the spec, absent from
  the graph, and I did not add them: with a dead `Time` they would be invisible, and adding
  unmeasurable features now would be unverifiable work. They are listed here as open, not done.
- **The other three levels, navmesh, cloth, RT and the menu soft-lock are untouched** and were not
  re-measured. **The test suite was not run**: no C++ changed, so there is nothing new for it to
  catch, and the 5 known baseline failures would only add noise to this report.

## 13. Committed

| file | what |
|---|---|
| `Content/GN_Character/GN_Face.uasset` | the breath: base 8.0→4.0, BreathAmp 0.2→0.42, `FlickerMin`/`FlickerMax` created and wired to the Clamp |
| `_staging/build/eyes_graph_probe.py` | full graph walk **with constants**, staged so a native crash names its own stage |
| `_staging/build/offline_probe_selftest.py` | 7 cases over all three pin-resolution tiers |
| `_staging/build/eyes_api_surface.py` | the 222-line API census that replaced guessing |
| `_staging/build/eyes_emissive_ladder_pie.py` | the emissive ladder + the breath-pair probe that chose the numbers |
| `_staging/build/eyes_flicker_author_e5.py` | the authoring pass |
| `_staging/build/offline_author_dryrun.py` | 5 cases proving the node identification, including two refusals |
| `_staging/build/eyes_flicker_series_pie.py` | the series, with the corrected statistic and the sampling-honesty block |
| `_staging/build/eyes_set_breath_w.py`, `eyes_repair_breath_w.py`, `eyes_restore_breath_w.py` | the frequency setter and the two repairs, with the damage each had to undo recorded in-file |
| `_staging/build/eyes_time_probe_pie.py` | the 5×-slowed-`Time` probe |
| `_staging/build/launch_probe.ps1` | launcher: MCP on :8000, `PackageRestoreData` pre-arm, requires `"done": true` |
| `Research/evidence/eyes_emissive_ladder/` | 29 PNGs: the ladder rungs, the subject frame, and the six breath-pair candidates at 4× |
| `Research/evidence/eyes_flicker_series/` | 11 PNGs: subject head/core/pair, and the series extremes |