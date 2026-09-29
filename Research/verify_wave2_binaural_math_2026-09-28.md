# W5 — Independent DSP verification of `GNSpatialDownmix` (wave 2, lane W5)

Date 2026-09-28 · read-only lane · module under review `Source/GrandpaNight/GNSpatialDownmix.cpp` (not edited, not built, editor not launched, MCP not touched).

**Headline: two constants are outright wrong — the one-pole coefficient `A = exp(−2πf/fs)` and the head radius `a = 0.12 m`.** The one-pole bug makes *both* low-passes (LFE 120 Hz, far-ear "shadow" 1600 Hz) near-pass-through: the nominal 120 Hz filter attenuates **0.27 dB at Nyquist** and has no −3 dB point anywhere in band. The head-radius bug compounds `a/c·sinθ` used in place of Woodworth's `a/c·(sinθ+θ)`, so the modelled ITD is **47 % too small** (0.350 ms vs 0.656 ms). Every latency figure in the module's comments is computed for filters and a model it did not build: self-consistent, wrong DSP.

## Primary sources (all fetched in full, not snippets)

- **[A52]** ATSC A/52:2018, `atsc.org/wp-content/uploads/2021/04/A52-2018.pdf` — downloaded, 271 pp, text extracted. §5.4.2.4/5 Tables 5.9/5.10 (p.22–23); §7.8 (p.74); §7.8.1 (p.75); §7.8.2 (p.78–79) + Tables 7.31/7.32; §8.1 encoder filtering (p.118); §E2.3.1.11 + §E3.9 (p.145); §A3 (p.128)
- **[BS775]** ITU-R BS.775-3 (2012-08), `itu.int/dms_pubrec/itu-r/rec/bs/R-REC-BS.775-3-201208-S!!PDF-E.pdf` — downloaded, 23 pp. Annex 4 Table 2 (p.8–9); Annex 5 (p.9); Annex 1 §5 (p.17–18) + Fig. 9 caption; §7 (p.20)
- **[WOOD]** Aaronson & Hartmann, *JASA* **135**(2):818–823 (2014), PMC3985894 — full text  ·  **[BRUEN]** Brughera, Koka, Tierney et al., *Front. Neurosci.* **8**:34 (2014), PMC3937989 — full text  ·  **[SHAW]** Shaw 1974 ILD data quoted in PMC4208940 — full text
- **[ENGINE]** `C:\Users\Ignat\UE5.8\UE_5.8\…\SignalProcessing\Private\ChannelMap.cpp` — read locally  ·  **[GRO]** Grothe 2010 *Physiol. Rev.* 90:981 — **UNVERIFIED**, not opened; nothing below depends on it  ·  **[LOUD]** Moore/Glasberg/Brickley 1997 in JASA **121**(3):1604 — abstract only (403), full text **UNVERIFIABLE**

---

## C22 — 7.1→stereo coefficients. **PARTIALLY REFUTED**

Claim: `L = 1.0·L + 1.0·C + 0.707·Ls + 0.707·Lb + 0.3162·LFE`.

- `0.3162 = 10^(−10/20)` ✔. `0.707 = −3.01 dB` for surrounds ✔ and **standard**: [A52] Table 5.10 `surmixlev '00' = 0.707 (−3 dB)`; [BS775] Annex 4 Table 2 `L' = 1.0000 L + 0.7071 C + 0.7071 Ls`.
- **REFUTED — centre at unity is not standard.** [A52] Table 5.9: `cmixlev '00' = 0.707 (−3.0 dB)`. 0.707 is the only coefficient either standard names, and no 1.0 appears in any downmix table. A documented creative deviation — but not "AC-3-derived".
- **REFUTED — admitting LFE is not the standard treatment, though −10 dB is a legal value.** [BS775] Annex 1 §5: *"Typically, the LFE channel is not included in the down-mix. (If it were included, it would likely overload the small stereo speakers…)"*; Fig. 9 caption *"…typically discards LFE channel."* [A52] §7.8: *"Downmixing of the lfe channel is optional. An ideal downmix would have the lfe channel reproduce at an acoustic level of **+10 dB** … any downmix coefficient may be used in practice. Care should be taken to assure that loudspeakers are not overdriven…"* [A52] §E2.3.1.11: `LFE mix level (dB) = 10 − lfemixlevcod`, valid **+10 … −21 dB** — so **−10 dB is code 20, inside the standardised range**, and is exactly the value that cancels BS.775 §7's *−10 dB recording offset* against its *+10 dB reproduction gain*. That is the module's real defence and it is a good one; it is not "the standard coefficient".
- **Infrasonic rumble is a filter risk, not a trim risk.** [BS775] §7 and [A52] §A3 put LFE at **20–120 Hz, <120 Hz bandwidth**; with the low-pass repaired, −10 dB cannot admit infrasonic energy because none exists in the source. As built, the LFE path is a DC block that passes everything else.

**Standard-compliant LFE treatment on a stereo fold: coefficient 0.0 (discard).**

## C23 — worst-case coherent gain. **ARITHMETIC CONFIRMED, CONCLUSION REFUTED**

Recomputed (48 kHz, all-in-phase): module `1 + 1 + 0.7071068·2 + 0.3162278 = 3.7304413` → **`+11.4352 dB`** (claim 3.7304 / +11.44 ✔). Engine table `1 + 0.707·3 = 3.1210` → `+9.8859 dB` (claim 3.1213 / +9.89 ✔). Delta **`+1.5493 dB`** (claim +1.55 ✔). Every number in C23 is right.

Wrong is treating +11.44 dB as acceptable and "+1.55 dB of headroom cost" as if headroom existed. **There is no headroom to spend.** [A52] §7.8.1 (p.75): *"Normalization is achieved by attenuating all downmix coefficients equally, such that the sum of coefficients used to create any single output channel never exceeds 1."* §7.8.2 (p.79): LoRo `×1/2.414 = 0.4143` (−7.65 dB); **LtRt `×1/3.121 = 0.3204` (−9.89 dB)**; *"If it is necessary to implement a mixdown to mono, a further scaling of 1/2 will have to be applied to the LoRo downmix coefficients to prevent overload of the mono sum of Lo+Ro."* The engine's 3.121 equals A/52's *own* worst-case number — a coincidence of the 7.1 layout, not a licence to skip `×0.3204`.

**Implication: apply a uniform `1/3.7304 = 0.2681` (−11.44 dB) to every non-binaural 2-output row.** A limiter is not the fix — a −11.4 dB threshold is an 11.4 dB lower ceiling on every transient. The mono check is worse: with C at unity `L+R` peaks at `4.4142` → `+12.90 dB`, which is why [A52] mandates the extra ×1/2.

## C24 — power-preserving ILD split. **FORMULA CONFIRMED, ARITHMETIC REFUTED, CHOICE DEFENSIBLE**

- `gNear = r/√(r²+1)`, `gFar = 1/√(r²+1)`, `r = 10^(ILD/20)`: correct, and `gNear/gFar = r` exactly ✔.
- **REFUTED — the gains are `−0.5150 dB` and `−9.5150 dB`, not −0.52 / −9.52** (`gNear = 0.9424353`, `gFar = 0.3343886`).
- **REFUTED — the power sum is `1.000000`, not `0.99966`.** The identity is algebraically exact: double precision gives `1.0000000000`, `float` gives exactly `1.0f`. `0.99966` is not reproducible under any rounding of these two numbers.
- **Is power preservation right for a binaural fold? Yes; neither alternative is better.** The two ear channels are not a mixture anything sums — they are two samples of one wavefront, and the auditory system does not add them. What the literature settles is that **binaural loudness summation is sub-additive**: *"a diotic sound is less than twice as loud as the same sound presented monaurally"* **[LOUD]**. A coherent-sum normalisation therefore *over*-estimates loudness by 3 dB at the midline. Power preservation is the conservative, conventional choice (same law as equal-power panning / SN3D Ambisonics). Kirchhoff–Helmholtz is not invoked and does not need to be.
- **The real, unclaimed modelling error: a single broadband ILD.** A head's ILD is strongly frequency dependent — *"<6 dB" below 500 Hz, "approximately 20 dB at 6 kHz for a 60° azimuth"* **[SHAW]**, the shadow *"most apparent above 2 kHz"*, the contralateral channel *"a low-pass filter with a cut-off frequency around 4 kHz"* (Møller 1995, JAES 43(5)). 9 dB broadband + a far-ear one-pole is crude but directionally right; the `IldDb·sinθ` scaling is **not** a standard pan law (equal-power is cos/sin).

## C25 — Woodworth ITD and head radius. **REFUTED — wrong formula, radius 37 % too large**

- **`ITD(θ) = (a/c)·sinθ` is not the Woodworth formula.** Woodworth's is `ITD(θ) = (a/c)·(sinθ + θ)` for `|θ| ≤ 90°`, `(a/c)·(sinθ + π − θ)` beyond, `θ` in radians **[WOOD] eq. 1a/1b**. Dropping `+θ` drops the creeping-wave arc, which is most of the path difference at lateral angles; `(a/c)·sinθ` is one third of the Rayleigh/Rschevkin low-frequency limit `ITD ≈ (3a/c)·sinθ` — a different model entirely.
- **REFUTED — `a = 0.12 m` is not a human head.** **[WOOD]**: *"the head radius a, which is **nominally 87.5 mm** (Hartley and Fry, 1921; Algazi et al., 2001)"*, valid only *"above about 4 kHz"*. **[BRUEN]**: *"Here a (**8.75 cm**) is the radius of the typical human head"*, Rayleigh LF limit `(3a/v)·sin 90° = 763 µs`; Kuhn 1977 raised `a` *"from 8.75 to 9.3 cm"* to match KEMAR — not to 12 cm.
- **Recomputed ITDs (c = 343 m/s, @48 kHz):**

| Pair | Module `a=0.12`, `a/c·sinθ` | Woodworth `a=0.0875` | Woodworth `a=0.0934` (Kuhn) |
|---|---|---|---|
| L/R (90°) | 0.3499 ms / 16.79 smp | **0.6558 ms / 31.48 smp** | 0.6999 ms / 33.6 smp |
| Ls/Rs (135°) | 0.2474 ms / 11.87 smp | **0.3807 ms / 18.28 smp** | — |
| Lb/Rb (150°) | 0.1749 ms / 8.40 smp | **0.2611 ms / 12.53 smp** | — |

- **Is 0.7 ms a realistic maximum ITD? Yes — and the module's argument for it is backwards.** The physical maximum is the measured/model head value: Woodworth 1938's sphere measured *"a maximum time delay of approximately 660 µs"* at 90° (*secondary page — UNVERIFIED against a primary*); **[BRUEN]** 763 µs Rayleigh limit, Blauert 1997 *"an upper limit of about 630 µs on useful ITDs"*; **[WOOD]** the Woodworth form *"seriously underestimates the ITD for 0.5 kHz. The error can be as large as 180 µs"*. 0.7 ms is a good ceiling — but the module argues it is unreachable without *"a 0.24 m head, a 48 cm wide head"*, and **that is false**: 0.7 ms is reached by the correct Woodworth formula at `a = 0.0934 m`. The clamp is right; its justification and the model that never approaches it are both wrong. `DelayRingSize = 64` / clamp 62 still fits (31.5 < 62) ✔.

## C26 — one-pole coefficient, group delay, LFE crossover. **REFUTED — worst bug in the module**

`LowPass()` (`GNSpatialDownmix.h:311`) is `State += A·(In − State)`, i.e. `H(z) = A/(1 − (1−A)z⁻¹)`. `OnePoleCoefficient()` (`.cpp:110`) returns `A = exp(−2πf/fs)`. **Wrong convention pair — it cancels into a pass-through.** DC gain is `A/A = 1` for any `A`, so `A` only sets the pole `b = 1 − A`. The correct coefficient is `A = 1 − exp(−2πf/fs)`.

| | module `A=exp(−2πf/fs)` | correct `A=1−exp(−2πf/fs)` |
|---|---|---|
| `A` @120 Hz | 0.9844148 (pole 0.0156) | 0.0155852 (pole 0.9844) |
| −3 dB frequency | **none below Nyquist** | **120.00 Hz (+0.002 %)** |
| gain at Nyquist | **−0.27 dB** | −42.1 dB |
| `A` @1600 Hz | 0.8110387 (pole 0.1890) | 0.1889613 (pole 0.8110) |
| −3 dB frequency | **18 370 Hz** | **1605.88 Hz (+0.368 %)** |
| gain at Nyquist | −3.32 dB | −19.6 dB |

- **"−3 dB point at the named corner to within 0.068 % / 0.14 %" is false for the implemented filter** (no −3 dB point at all at 120 Hz; 18.37 kHz at 1600 Hz). The correct coefficient gives +0.002 % and +0.368 % — the claim's error figures are wrong twice over.
- **Group delay `a/(1−a) = 63.2 samples = 1.316 ms` is arithmetically right and physically wrong.** The DC group delay of `A/(1−bz⁻¹)` is `(b−b²)/(1−2b+b²) = b/(1−b) = (1−A)/A` — the **reciprocal** of the expression in the comment. For the module's actual `A = 0.9844148` that is **0.0158 samples (0.33 µs)**, not 63.2. 63.163 samples / 1.3159 ms is the DC group delay of the *correct* 120 Hz one-pole, so the 1.666 ms budget (inside 512 frames = 10.67 ms) describes a filter that was not built. Corrected total: `0.6558 + 1.3159 = 1.972 ms`.
- **Is a single one-pole acceptable for LFE management? No, with a primary source.** [A52] §8.1: *"The lfe channel should be low-pass filtered at 120 Hz. A typical encoder would filter the lfe channel with an **8th order elliptic filter** with a cutoff frequency of 120 Hz."* A one-pole is 6 dB/oct, an 8th-order elliptic ≈48 dB/oct. A *fold* needs less than a codec does, but 6 dB/oct at 120 Hz still passes 30 dB of LFE at 3.8 kHz.
- **Is 120 Hz the correct default? Yes.** [A52] §A3: LFE is *"limited (<120 Hz) bandwidth"*; [BS775] §7: *"should be capable of handling signals in the range 20-120 Hz."* Keep 120 Hz; fix order and coefficient.

## C27 — engine table contents. **CONFIRMED, all three, local source and standard**

`ChannelMap.cpp` read locally: `:10-11` `// Tables based on Ac-3 down-mixing` ✔. `:29-30` `ToStereoMatrix`, L row `1.0f, 0.0f, 0.707f, 0.0f, 0.707f, 0.0f, 0.707f, 0.0f`, R row mirrored ⇒ **surrounds 0.707 = −3.012 dB ✔, centre ducked to 0.707 ✔, LFE column 0.0 ✔**. `:17` `ToMonoMatrix` LFE column `0.0f` ✔.

Against the standard, 0.707 on C and surrounds is exactly [A52] Tables 5.9/5.10 and [BS775] Annex 4 Table 2. **Discarding LFE is standard-compliant, not an engine simplification** — [BS775] Annex 1 §5 and [A52] §7.8 both make LFE inclusion optional, 0.0 being conventional. [ENGINE]'s one real deviation: its 7.1→stereo row applies the 3/2 `slev` of 0.707 to the extra back pair too, so its sum is 3.121 rather than A/52's 3/2 LoRo 2.414 — legitimate only with `×0.3204` attached, and **[ENGINE] applies no normalisation at all**, which is C23 restated.

## C28 — 1600 Hz head-shadow crossover. **REFUTED ON BEHAVIOUR, DEFENSIBLE ON FREQUENCY**

- **Frequency: at the low edge of the literature range, and defensible there.** The shadow/IID crossover is consistently 1.5–3 kHz: Begaault (NASA N94-33617) *"only frequencies above approximately **1.5 kHz** are shadowed"*; **[SHAW]** ILDs *"large for frequencies above **1500 Hz**"*, *"less than 6 dB"* below 500 Hz; **[GRO]** ~2 kHz (unopened; nothing depends on it); Møller 1995: contralateral channel *"low-pass filter with a cut-off frequency around 4 kHz"*. 1600 Hz is the right side to err on; the pinna notches that would justify a higher corner sit at 5–9 kHz.
- **Latency: arithmetic right, filter wrong.** For a *correctly built* 1600 Hz one-pole (`A = 0.1889613`, `b = 0.8110387`): `τ_DC = b/(1−b) = 4.2921 samples = 0.08942 ms` — the claim's 0.089 ms is **confirmed**. For the module's actual `A = 0.8110387`, `τ_DC = 0.233 samples (4.85 µs)`, −3 dB at 18.37 kHz, 3.3 dB total roll-off at Nyquist: a 0.089 ms budget for a filter that removes 3.3 dB.
- **The code calls it a "high-shelf" and builds a low-pass** (`.h:346` says one-pole low-pass; `.cpp:110` and the C28 claim say shelf). A low-pass is the correct shape for a head shadow, so the comment is the wrong one — but the mismatch is what makes a reader believe a 1600 Hz corner exists.

---

## Consolidated corrected coefficient table (ready to code)

**Stereo fold, 7.1 → 2 (LoRo family).** `L = 1.0·L + clev·C + slev·Ls + slev·Lb`; clev = slev = 0.7071. Row sums 3.1210 (LFE dropped) / 3.4372 (LFE at 0.3162) **before** normalisation.

- **Recommended default — standard, LFE discarded, with [A52]'s mandatory normalisation: multiply every entry by `0.3204`** → `L: 0.3204, 0, 0.2265, 0, 0.2265, 0, 0.2265, 0` (A/52 Table 7.32, 6-bit `20/64` and `14/64`); R row mirrored.
- **If the LFE bus must survive:** LFE entries `0.3162 × 0.2681 = 0.0847` (**−10 dB**, A/52 `lfemixlevcod = 20`) and normalise every row by `1/3.7304 = 0.2681` (−11.44 dB) per A/52 §7.8.1.
- **If the centre stays at unity** (creative deviation): row sum 3.7304, normalise `0.2681`, plus a further `×0.5` for any mono downcheck (`L+R` peak 4.4142 → +12.90 dB).
- **Never ship an unnormalised row.** 3.7304 of coherent gain on a 0 dBFS mix clips.

**Binaural pair gains (keep the power-preserving formula).** `gNear = r/√(r²+1)`, `gFar = 1/√(r²+1)`, `r = 10^(IldDb·Lateral/20)`, ILD 9.00 dB — power sum exactly 1.000000 in every case:

| Pair | lateral | effective ILD | gNear | gFar | ITD @48 kHz |
|---|---|---|---|---|---|
| L/R | 1.0 | 9.000 dB | 0.942435 (−0.515 dB) | 0.334389 (−9.515 dB) | 0.6558 ms / 31.48 smp |
| Ls/Rs | 0.7071068 | 6.364 dB | 0.871617 | 0.490285 | 0.3807 ms / 18.28 smp |
| Lb/Rb | 0.5 | 4.500 dB | 0.818531 | 0.574467 | 0.2611 ms / 12.53 smp |

Centre 1.0 / 1.0, no ITD. ITD = Woodworth `(a/c)·(sinθ+θ)`, `a = 0.0875` m, `c = 343` m/s, θ = 90/135/150°. None of the three reaches the 0.7 ms clamp (94 % at worst).

**One-pole — the single most important fix.** `A = 1 − exp(−2π·f/fs)` (invert `OnePoleCoefficient()`). Then 120 Hz → `A = 0.0155852`, −3 dB 120.00 Hz, `τ_DC = 63.16 smp / 1.316 ms`; 1600 Hz → `A = 0.1889613`, −3 dB 1605.9 Hz, `τ_DC = 4.292 smp / 0.0894 ms`. Group-delay expression in the comments must read `(1−A)/A`, not `A/(1−A)`. LFE fold slope: **two cascaded one-poles (12 dB/oct) minimum**; [A52] §8.1 names an 8th-order elliptic for the LFE bandwidth itself. Corrected worst-case added latency `0.6558 + 1.316 ≈ 1.97 ms` against 512 frames = 10.67 ms ✔.

**UNVERIFIED register:** [GRO] Grothe 2010 full text not opened. Woodworth 1938's 660 µs figure is cited only via a secondary page. The CIPIC/AES 2001 optimal-head-radius paper ("range 7.9–9.5 cm, mean 8.7 cm") downloaded but its text layer is a subset font with a broken cmap, so it is **not** relied on — [WOOD]'s "nominally 87.5 mm" carries the head radius.
