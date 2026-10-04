# Emissive headroom — gate verification and target computation

**Date:** 2026-10-04
**Lane:** WRITE LANE + BUILD, compile-optional
**Files owned and touched:** `Content\GN_Character\GN_Face.uasset` (**NOT written** — see §2),
`_staging\build\emissive_headroom_gate_v43.py` (verified + repaired),
`Research\emissive_headroom_result_2026-10-04.md` (this file).

---

## 1. Bottom line

**The module does not link, so no editor work was possible, so no value was applied and no
receipt was emitted.** The build failure is real, reproduced here, and rooted in another lane's
half-landed change — not in anything this lane owns.

Everything that does **not** need the editor was done, and two of the brief's premises turned out
to be wrong:

| The brief said | Measured | Verdict |
|---|---|---|
| The gate's ten offline checks pass, including a dead-LED control | The dead-LED "control" was a **print statement** in a **different, older file** that exercised a **different gate** | **REFUTED** |
| Committed crops show the lobes as **solid white with no internal gradient** | At the shipped `EyeEmissive 4.00` the committed ladder crop peaks at **251 with 0 pixels at 255** and a **47 % within-lobe spread** | **REFUTED** |
| `K = 0.894627` is UNVERIFIED and must be measured | Confirmed UNVERIFIED, and the reason is stronger than given: at the shipped value the breath spans **11.2 luma** of a 251 peak, giving K a **±19 %** tolerance | **CONFIRMED, quantified** |
| Tonemapper is Filmic; `clipped_px = 1` is a firefly | `filmic(0.18) = 0.180000000000`; asymptote **259.4325**; true 255 needs **L ≥ 10.137** | **CONFIRMED** |
| Robust window 0.36–0.82, target 0.575, crest 187–210 | Band **0.369–0.821**; predicted crest at 0.575 = **187.44–210.03** | **REPRODUCED** |

---

## 2. Pre-flight — `BP_Threat.uasset` is untouched

Verified before and after all work:

```
Hash : 109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D
Bytes: 77735
```

Exact match on both halves. This lane never opened it for writing.

---

## 3. Build — RED, reproduced, and root-caused (not this lane's files)

No editor was running, so the Live Coding mutex was free and this is not the §2.3 trap.

```
E:\GNight\.buildfix\build-msvc.ps1
  -> Result: Failed (OtherCompilationError)
  -> Total execution time: 20.46 seconds
  -> 27 error lines, ALL in E:\GNight\Source\GrandpaNight\GNMenuSystem.cpp
Receipt: _staging\emissive_lane_build.log
```

**Root cause, with evidence.** The errors look like namespace collisions but are not:

- `GNMenuSystem.cpp:463-464` switches on `EGNSettingKind::Nanite` and `::PathTracing`.
  **`GNMenuSystem.h`'s `EGNSettingKind` ends at `Reflex`** — there is no `Nanite` and no
  `PathTracing` enumerator. MSVC reports a missing enumerator as `C2838 illegal qualified name`
  plus `C2882 illegal use of namespace identifier` (it concludes the enum is a *namespace*), and
  `C2046 illegal case` / `C2043 illegal break` are the cascade.
- `GNMenuSystem.cpp:1813` uses `EGNSettingBlocker::NotInThisBuild`. **`NotInThisBuild` appears in
  no header in the module at all** (`C2065 undeclared identifier`).
- `GNMenuSystem.cpp:1755` and `:1959` call `UGNGameUserSettings::IsNaniteEnabled` /
  `SetNaniteEnabled`. **`GNGameUserSettings.h` has neither** — it has `IsPathTracingAvailable()`
  at `:587` and nothing Nanite-shaped. (`C2039`.)

Checked and **rejected** as a cause: `#define Nanite` / `PathTracing` / `NotInThisBuild` do not
exist in `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` (searched `*.h`, `*.inl`, `^\s*#\s*define\s+<name>\b`).
So this is not a macro collision.

**A menu/settings lane has written rows and toggle logic into `GNMenuSystem.cpp` without adding
the matching enumerators to `GNMenuSystem.h` or the accessors to `GNGameUserSettings.h`.** Not
fixed here: `GNMenuSystem.*` and `GNGameUserSettings.h` are not this lane's, and AGENTS.md §2.1.4
is explicit that two agents must never write the same file — a rule this project has already
broken twice.

**Consequence, stated plainly:** the editor cannot be opened, so tasks 2, 3, 5 and 6 of the brief
are **not done**. No `EyeEmissive` was applied. No `K` was measured. No per-sample `coreMax` /
`clipped_px` exists. No acceptance image exists. No test-suite count is reported, because none was
measured.

---

## 4. Task 1 — the gate's controls: REFUTED

`_staging\build\emissive_headroom_gate_v43.py` was 872 lines / 40 334 B, and there is **no result
JSON and no `Research\evidence\emissive_headroom_v43\` directory** — i.e. **the gate has never
been run.**

### 4.1 The dead-LED control was not a control

The brief's "ten offline checks … including a dead-LED negative control" does not exist in this
gate. It is in `offline_dryrun_gate.py`, which:

- is a **different file**, written 2026-10-03 23:30, a day before the gate (04.10 12:51);
- exercises **`eyes_flicker_gate_e4_pie.py`**, not this gate (`:33`);
- never imports or `exec`s `emissive_headroom_gate_v43.py`;
- and whose "control" is a **`print`**, at `:127-134`:

  ```python
  print("\n  stats_of on a FLAT 16-sample series (expected: c1 ~0, 'dead LED' FAIL):")
  print("    n=%d  c1=%s  verdict=%s  turning_points=%d" % (...))
  ```

  There is no `assert`. Had `c1_verdict` returned `PASS` on a flat series, that script would have
  printed happily and exited 0. Its own comment even concedes the limit: *"what this proves is
  that the two functions run, that the arithmetic does not raise… **It is NOT evidence about the
  material.**"*

### 4.2 Criterion 4 passed on a dead LED — measured

Using the gate's own `stats_of` / `c4_of` / `verdict_c4` on a flat 26-sample series:

```
FLAT series (a DEAD LED):
  c1 = 0.000000 -> FAIL   (below the 0.15 floor)
  c4 = 1.000000 -> PASS   (<= the 1.50 ceiling)      <-- the defect
```

`max/min ≤ 1.50` is **trivially satisfied by a signal that never moves**, so criterion 4 as
written certified the exact failure it exists to catch. Criterion 1 was safe only by luck: a flat
series gives `c1 = 0`, which happens to fall below the 0.15 floor.

### 4.3 Every command-line flag was a silent no-op

`parse_argv()` built a local dict `a` and returned it; `main()` called `parse_argv()` bare and
discarded the result. So `--out`, `--samples` and `--with-emissive-sweep` were parsed and ignored,
with no warning. There is also **no sweep implementation anywhere in the file** — the flag
promised a capability that was never written. And `--with-emissive-sweep` was documented in the
usage block while `main()` printed a reassuring "(running WITHOUT --with-emissive-sweep…)" that
was therefore true regardless of what was passed.

### 4.4 The solver shipped the band's lower EDGE

The solver scanned `E` upward and `break` on the **first** value satisfying criterion 1. That is
the band's lower edge, which sits **on** the criterion-1 floor. Reproduced at `K = 0.894627`:

```
robust band            = 0.369 .. 0.821   (453 steps)
first match (what it ships) = 0.369      <-- 0.019 above the floor
centre of the band          = 0.595
brief's target              = 0.575
```

Shipping `0.369` would put the value where any measurement noise fails. The band centre is the
right answer and is what the repaired solver returns.

### 4.5 The `finally` block could hide the failure it was cleaning up after

`threat`, `w` and `before` were assigned inside the `try` and referenced in `finally`. Every early
raise — *"MCP never answered"*, *"the antagonist never appeared"*, *"camera read-back failed"* —
reached `finally` with those names unbound and raised `NameError`, **replacing** the real diagnosis.

### 4.6 Also found

- The crest was taken from `bright_mean` only. The quantity that must stay under 245 is the
  **brightest single pixel**; a `bright_mean` of 200 with one pixel at 255 still clips.
- The gate's own docstring (`:63`) instructs the operator to launch via
  `_staging\build\launch_emissive_headroom_v43.ps1`. **That file does not exist.**

### 4.7 What the gate got RIGHT (kept)

Worth recording, because it is real work and it is the reason the repairs were surgical:

- **PIE is correctly mandatory**, with the right reason: the v43 swap is in `BeginPlay`, so a
  non-PIE run measures the old mesh. It reads the mesh from the **component** (not the Blueprint
  soft pointer) and **raises rather than emitting a receipt** if it is not v43.
- The **flat-patch precondition** is right and necessary: `min ≥ 0.55·max` is satisfiable only by
  a spatially flat patch, which is exactly why a 60×60 two-eye patch passed at 0.378 while the eye
  core nested inside it read 0.003.
- **Subject presence is asserted before any statistic** — the guard against the all-black `lowE4`
  frame that produced an apparent c1 = 0.431 "PASS".
- The **tonemap model is correct and self-validating**, and the `blue-correct` / `glow` /
  desaturation no-op arguments for a neutral input are sound.
- The decision **not to use FFT on the park depth lattice** (it is a chirp, not a periodic signal).

---

## 5. Repairs made to the gate

`_staging\build\emissive_headroom_gate_v43.py`: 872 → **1 420 lines**. Parses; `run()` and `main()`
are still generators. No editor-facing code path was restructured.

1. **Real offline self-test** — `--selftest`, pure, no editor / PIE / MCP / asset. **17 real
   assertions**, all of which can fail.
2. **A dead-LED control that actually fails** — asserts that both criteria **FAIL** on a flat
   series, *and* separately asserts that the **ungated** criterion 4 **PASSES**, which documents
   the defect as a standing regression guard.
3. **Liveness precondition** — `is_live()`, `max/min ≥ 1.02`, gating both verdicts.
4. **`K` is measured, not inherited** — `fit_exposure_gain()` (§6).
5. **Solver returns the band CENTRE** — `solve_target_band()`, with margins reported. Band kept
   **verbatim 0.15–0.45**; asserted, not assumed.
6. **Crest reported two ways** — `bright_mean` *and* `coreMax`, with the ceiling gated on the
   brightest pixel, plus per-sample `coreMax` / `clipped_px` and the list of offending samples.
7. **`argv` writes through to `ARGS`** instead of a discarded copy.
8. **`finally` can no longer raise `NameError`** — the three names are bound before the `try`.
9. Per-sample `t_rel` recorded, because the K fit needs each sample's phase.
10. Offsets section replaced with the measured raw-dump derivation (§7).

---

## 6. `K` — still UNVERIFIED, with the reason now quantified

`K` is **not measured**. It cannot be, without the editor. The gate now *measures* it when run;
it has not been run.

**Why the prior `0.894627` must not be inherited — two independent reasons.**

*Reason one (structural).* It is `luma255_inverse(observed_crest) / (EyeEmissive × FlickerMax)`:
a single-point inversion with **zero degrees of freedom**. It reproduces whatever crest it was
built from *by construction*, so it can never contradict the observation and therefore cannot be
evidence. Reproduced: the model maps `4.0 × 1.45 × 0.894627` to **251.0000** exactly, and inverting
251 gives `0.89462672`. Self-consistent, and worth nothing as a check.

*Reason two (conditioning) — this is new.* At the shipped value the whole breath occupies a tiny
slice of the curve's shoulder:

| EyeEmissive | L range (window 0.58–1.42) | luma span | K tolerance at ±1 luma |
|---|---|---|---|
| 4.00 (shipped) | 2.075 – 5.083 | **11.20** | **±19.03 %** |
| 0.575 (target) | 0.298 – 0.731 | **52.36** | **±4.04 %** |

The same 2.45× range in `L` buys **4.7× more luma response** down on the straight section. At
4.00 a ±1 luma reading error — the *smallest the 8-bit format allows* — moves K by 19 %. Inverting
a curve that flat has essentially unbounded gain. The measured `c1` at 4.00 is **0.033**
(clamp-floored) / **0.051** (full-window): the breath spans 251 → 238.

**The fit that replaces it.** `luma255()` is strictly monotone, so un-invert each observed luma to
the radiance the tonemapper actually saw, and the model becomes *linear* in `K`:

```
L_i = E · K · W(t_i),     W(t) = 1.0 + a·sin(ω t + φ)
K(a,φ) = Σ x_i L_i / Σ x_i²,     x_i = E · (1 + a·sin(ω t_i + φ))
```

Closed form — no iteration, no initial guess to bias it. Grid over the two genuinely unknown
breath parameters (amplitude `a`, phase `φ`; `a` is unknown because `BreathAmp` is a `Multiply`
node's `ConstB` and `φ` because the capture loop's phase against the material's `Time` is not
observable), take the minimum-SSE point, and report the tolerance from refitting the whole series
shifted by ±1 luma. **All N samples are used, and nothing assumes a sample landed on the peak** —
which is precisely the assumption the single-point inversion could not survive.

Validated against a planted `K`: recovers `0.894627` from synthetic data as `0.895841` (0.14 %
error, consistent with 8-bit quantisation over an 11.2-unit span).

**Protocol when the build is green:** measure at 4.00 (expect a loose interval), apply, then
**re-measure at the new value** where the same breath spans 52 luma. Two independent `K` estimates
from two different `EyeEmissive`. Agreement is what makes it a measurement.

---

## 7. `GN_Face.uasset` — offsets re-derived from a raw hex dump

Finding 6 required re-derivation rather than inheritance. Done, with the project's **own**
cross-validated name-table locator (`scan_umap_meshes.find_name_table`, seven non-circular rules,
refuses a lucky decode), which reported `NameCount=143 NameOffset=544 ident_frac=1.000
folder=/Game/GN_Character/GN_Face` — so the table is proven before use.

The FloatProperty tag layout, read out of the dump:

```
tag+0  Name.ComparisonIndex = 34 ("DefaultValue")     tag+8  Type = 49 ("FloatProperty")
tag+16 ArrayDim = 0      <-- ZERO, not 1             tag+20 Size = 4
tag+24 Flags = 0x00                                 tag+25 value = float32
```

ⓔ **`ArrayDim` is 0.** A walker that filters on `ArrayDim == 1` finds *nothing at all* in a file
that contains all three parameters — the most likely way to "prove" them absent. That is exactly
what my first pass did.

**The three tags are `DefaultValue`, not the parameter names.** Each belongs to a ScalarParameter
whose own `ParameterName` tag sits **29 bytes LATER**:

```
0x0049D1  DefaultValue 4.00   |  0x0049EE  ParameterName "EyeEmissive"   (+29)
0x004AF5  DefaultValue 0.55   |  0x004B12  ParameterName "FlickerMin"    (+29)
0x004C70  DefaultValue 1.45   |  0x004C8D  ParameterName "FlickerMax"    (+29)
```

3/3 identical `+29` spacing makes the binding certain, and **the brief's offsets and labels are
confirmed correct**. The `PN + 29` pairing — not "the Nth `DefaultValue`" — is the safe handle;
there are exactly 3 such tags, so ordinal alone is not safe.

ⓔ **A wrong instrument nearly re-rooted the whole task.** Binding each `DefaultValue` to the
*nearest preceding* `ParameterName` yields a clean one-parameter shift (`0x4AF5 → "EyeEmissive"`,
`0x4C70 → "FlickerMin"`), which would have made **`EyeEmissive = 0.55`, not 4.0** — silently
re-rooting the entire target computation on the wrong parameter. "Nearest preceding" is wrong
because the reflected property order puts `DefaultValue` *before* `ParameterName`. It was caught by
noticing the perfectly regular `-29` spacing, not by the scan itself.

`BreathAmp` is **absent** from the name table and `Period` occurs **0 times** — both of the
brief's finding-4 claims, now measured.

**The offsets were not used to write.** A `.uasset` is written through the editor so the package
stays self-consistent; a byte patch does not do that. The write site is now *known* rather than
guessed.

---

## 8. The saturation claim, measured and REFUTED

The brief states the committed reference crops show the lobes as **solid white with no internal
gradient**. Measured across the committed ladder (`Research/evidence/eyes_emissive_ladder/`, each
crop 27×27 = an ~3×3 source at 8×), using the project's `png_fastpath`:

| EyeEmissive | peak | px at 255 | within-lobe spread | reading |
|---|---|---|---|---|
| 0.50 | 178 | 0 | 0.412 | gradient |
| 0.75 | 197 | 0 | 0.489 | gradient |
| 1.00 | 214 | 0 | 0.433 | gradient |
| 1.50 | 226 | 0 | 0.494 | gradient |
| 2.25 | 235 | 0 | 0.431 | gradient |
| 3.00 | 248 | 0 | 0.437 | gradient |
| **4.00 (shipped)** | **251** | **0** | **0.469** | **gradient, not clipped** |
| 5.00 | 254 | 0 | 0.485 | gradient |
| 6.00 | 255 | 9 | 0.462 | clipped *and* gradient |
| 8.00 | 255 | 9 | 0.497 | clipped *and* gradient |

**At the shipped value the lobes are not solid white.** Peak 251, **zero** pixels at 255, and a
47 % within-lobe spread. Only 2 of 10 rungs contain any 255 at all, and even those keep a ~0.47
spread — so "solid white, no gradient" does not describe them at any rung.

My own eye description of `Research/evidence/face_yaw_correction/pie_az000_eyes_x8.png`
(840×488), **stated before measuring**: two eye pairs, each of two bright lobes; the lobes are
*not* uniformly saturated — each has a near-white core with a visible grey falloff halo; the right
eye's lobes are brighter and more crisply defined than the left's; the surrounding hood is a very
dark reddish-brown (faint maroon, not pure black) with dim grey-blue out-of-focus highlights near
the edges.

**This changes the diagnosis.** The defect at `EyeEmissive 4.00` is **not** hard clipping of the
lobe. It is **Filmic compression in the shoulder**: the lobe sits at L ≈ 2.1–5.1 where `d(luma)/dL`
is tiny, so the entire breath collapses into 11 luma of an already-pale lobe. Saturation and
invisibility are different defects with different fixes, and conflating them would have sent the
change to the wrong place. Moving to ≈0.575 walks the lobe off the shoulder and back down the
straight section, which is why a 7× reduction in the parameter buys real luma response.

**Provenance caveat:** these crops carry no recorded mesh. The ladder lane is
`eyes_emissive_ladder_pie.py` (PIE), but whether the v43 `BeginPlay` swap had landed when they
were taken is **UNVERIFIED** — so they are evidence about the *luminance ladder*, not about the
shipped antagonist. And each is a **single frame**, so auto-exposure has not adapted
(`Research/CAPTURE_EXPOSURE_ARTIFACT.md`): absolute luma is not a claim about the lit scene. The
*within-crop* spread is, being a ratio inside one exposure state.

---

## 9. The target, independently reproduced

Using the verified Filmic model and the measured `GN_Face` values (`EyeEmissive 4.00`,
window `0.55–1.45`, `ω = 1.38199997` → period **4.546442 s**):

```
filmic(0.18)            = 0.180000000000     (engine's own calibration point)
8-bit asymptote         = 259.4325 / 255
L for a TRUE 255 clip   = 10.13738
shipped crest at 4.00   = 251.00             -> BREACHES the 245 ceiling
robust band             = 0.369 .. 0.821    (band kept verbatim 0.15..0.45)
band centre             = 0.595
predicted crest @0.575  = 187.44 (clamp-floored) .. 210.03 (full-window)   ceiling 245
predicted trough @0.575 = 152.09 .. 177.62
```

Both figures in the brief (`187–210`, window `0.36–0.82`) reproduce. The brief's `0.575` sits
`0.020` below the geometric centre `0.595` and well inside the window, so it is a valid choice;
**once `K` is measured in-engine, prefer the solver's own centre**, since the band moves with `K`.

The shipped value is confirmed to breach the crest ceiling (251 ≥ 245), so the lane has a real
subject.

---

## 10. Offline self-test — 17/17, all real assertions

Receipt: `_staging/build/emissive_headroom_v43_selftest.json`. No editor, no PIE, no MCP, no asset.

```
[PASS] tonemap control filmic(0.18)==0.18                    got 0.180000000000
[PASS] curve asymptote > 255 (so 255 needs L>=10.1)           asymptote 259.4325
[PASS] luma255/luma255_inverse round-trip                    back 3.700000000
[PASS] dead-LED: liveness says NOT live                      max/min = 1.00000 < 1.020
[PASS] dead-LED: criterion 1 FAILS
[PASS] dead-LED: criterion 4 FAILS (this is the one that used to PASS)
[PASS] dead-LED: ungated criterion 4 would have PASSED       PASS on c4=1.0000
[PASS] breathing series: liveness says LIVE                  max/min = 1.04675
[PASS] K fit recovers a planted K                            planted 0.894627 -> 0.895841
[PASS] K tolerance at the shipped value is reported and finite   rel 0.19032, span 11.20
[PASS] K tolerance at the TARGET is TIGHTER                     0.19032 -> 0.04039, span 11.20 -> 52.36
[PASS] solver returns a value inside its own band            centre 0.595, band 0.369..0.821
[PASS] solver centre has margin ABOVE the criterion-1 floor  margin 0.0594
[PASS] solver keeps the band verbatim (0.15..0.45 NOT widened)
[PASS] solver centre keeps the predicted crest under the ceiling   189.4..211.4 < 245
[PASS] shipped EyeEmissive 4.0 really does breach the crest ceiling   251.00 >= 245
[PASS] non-flat core is INVALID, never a pass                spread 0.6300 > 0.06
VERDICT: PASS
```

**These checks found two real bugs in the repair itself**, which is the point of having them:

- `is_live()` was written as `max/min >= 0.02`. A dead signal has `max/min = 1.0` — the *smallest*
  possible value — so every series passed and a dead LED read as **LIVE**. Caught by the control.
- The `K` interval collapsed to zero width, because its tolerance was *relative* to the best SSE
  and the synthetic data is noiseless (`0 × 1.05 = 0` keeps one cell). Replaced with a ±1-luma
  refit, which is the physically right tolerance for an 8-bit reading.

---

## 11. Task 4 — the single-eye problem, and what tracking does and does not buy

Option **(a), per-frame eye tracking, is implemented**: `locate_eye()` re-clusters the eye blobs
inside the aimed head box on every sample, and `eye_core_rect()` then measures a small flat core at
the located centroid. The fixed-rect series is still computed beside it, and each sample records
`eye_xy`, so **the gap between the tracked and fixed series is the evidence that the eye moved** —
if the tracked series breathes and the fixed one does not, that difference is the eye's motion over
the flat patch.

**Why (b) is impossible**, and the brief's reasoning checks out: `bIgnorePause` responds only to a
*global* pause, which also stops auto-exposure — destroying the very `K` being measured — and
freezing the *actor* does not touch a `Time`-driven material.

**What (c), the two-eye statistic, still cannot certify — and it is worth being blunt:**

> A two-eye patch satisfies `min ≥ 0.55·max` only if it is **spatially flat**, which a rect
> containing two eyes and the dark hood between them never is. The prior pass at **0.378** on such
> a patch is therefore not evidence about the emission at all; the eye core nested inside it read
> **0.003**. That is a **level-mask-lighting** statistic. It cannot certify that *the eye* breathes,
> because it is dominated by pixels that are not the eye.

The repaired gate therefore refuses to report a criterion verdict on a non-flat patch
(`patch_is_flat`, `FLAT_SPREAD_MAX = 0.06`) — a pass on a non-flat patch is `INVALID`, never a pass.

**And even (a) does not close the single-eye case.** With the clock running, he animates and the
eye leaves the fixed patch; per-frame tracking keeps the eye *in* the measurement, but it means
**each sample's patch is a different set of surface texels** — the boot is animating under the
measurement, so the statistic mixes breath with boot rotation and with which lobe of which eye
landed under the rect. Two samples of the "same eye" are not strictly comparable. The
tracked-vs-fixed gap proves the eye moved; it does **not** convert a single-eye series into a
two-eye-quality measurement, and it does not remove the texel-mixing term. **The single-eye verdict
stays UNVERIFIED**, and only a second, independent eye does not fix that — two eyes on one head at
two azimuths would.

---

## 12. What remains UNVERIFIED

| # | Item | Why |
|---|---|---|
| 1 | **`K`** | Needs the editor. The fit is implemented and validated against a planted value, but has never seen a real frame. The brief's `0.894627` stays **UNVERIFIED**. |
| 2 | **`EyeEmissive = 0.575` applied and cold-verified** | **Not applied.** `GN_Face.uasset` is untouched (21 187 B). Requires the editor. |
| 3 | **Per-sample `coreMax` / `clipped_px`** | No capture possible. The gate reports both, gated on `coreMax`, with the offending sample indices listed. |
| 4 | **Criterion 1 and 4 verdicts on real frames** | No frames. |
| 5 | **Whether the crest stayed below 245** | **Unknown in-engine.** Predicted 187–210 at 0.575 and confirmed 251 (a breach) at 4.00. **Prediction is not a receipt.** |
| 6 | **`Research/evidence/emissive_headroom_v43/head_x6_settle.png`** | **Not produced.** A render nobody committed is a render that did not happen; this one did not happen either. |
| 7 | **Breath sweep** | **Not done, not attempted.** `BreathAmp` is absent from the name table (measured) — it is a `Multiply` node's `ConstB` and cannot be swept or read without the editor. `Period` occurs **0** times. Amplitude and phase remain **fitted, not known**. |
| 8 | **v43 mesh receipt** | Requires PIE. The gate raises rather than emitting a receipt if the runtime mesh is not v43 — that branch is **unexercised**. |
| 9 | **Test suite** | **No count reported.** The module does not link, so no run was made. `-nullrhi` would additionally break `FVertexBuffer::IsInitialized()`, so this needed RHI up. |
| 10 | **Ladder crops' mesh** | Whether v43 had landed is unverified, so §8 is evidence about the luminance ladder only. |
| 11 | **The `no-gradient` premise** | Refuted for the committed crops (§8). It was not re-checked against a fresh capture, which does not exist. |
| 12 | **Unrepaired** | `launch_emissive_headroom_v43.ps1` still does not exist; a generic launcher must be supplied by whoever can run the editor. |

---

## 13. To finish this, in order

1. The owning lane completes `GNMenuSystem.h` (add `Nanite`/`PathTracing` to `EGNSettingKind`,
   `NotInThisBuild` to `EGNSettingBlocker`) and `GNGameUserSettings.h` (`IsNaniteEnabled`,
   `SetNaniteEnabled`). Until then **nothing** in this project can open the editor.
2. Kill the editor → `E:\GNight\.buildfix\build-msvc.ps1` → confirm `Result: Succeeded`.
3. Run the gate once at the shipped `4.00` for the loose `K` interval and the baseline series.
4. Apply `0.575` **through the editor**, then **relaunch a fresh editor process** and re-run —
   in-process success is not evidence.
5. Re-run for the tight `K`. Two independent estimates must agree before the target is trusted.
6. `open` `head_x6_settle.png` with `read` and **describe it before measuring it**. Commit it.
7. `_staging\run_suite.ps1 -Tag emissive -Rhi`, and check the echoed filter for truncation.