# FOLD_DOWN_MIX_REPORT.md

**Night with Grandpa** — surround master and fold-down deliverables
**Project:** `E:\GNight\Audio\REAPER\gn_mix_folddown_2026-09-27.rpp` (new file; `gn_mix_7_1_4.rpp` was not modified)
**Date:** 2026-09-27 · **Engine target:** UE 5.8.3 · **DAW:** REAPER 7.80 (win64)
**Renderer:** reaper MCP `render_project` · **Analysis:** numpy 2.5.3 from the written WAVs

---

## 1. Headline verdicts

| # | Question | Answer |
|---|---|---|
| 1 | Is the Halo Upmix really in the chain? | **Yes.** `VST3: NUGEN Halo Upmix (NUGEN Audio)` on `BUS_7_1`, `BYPASS 0`, and it is doing the mono→7.1 upmix — without it all 8 legs would be silent. |
| 2 | Does the MCP render honour plugins? | **Yes — this refutes `Research/AUDIO_MASTERING.md`.** See §7.1. |
| 3 | Is a real REAPER window screenshot available? | **Yes**, `E:\GNight\_staging\preview\reaper_window.png`, captured with `PrintWindow` from the live REAPER main window. Not a drawing. |
| 4 | Are the four delivered folds correct? | **Yes**, verified to 0.000e+00 max absolute error against the declared matrices. |
| 5 | Are the in-REAPER fold buses rendering their declared matrices? | **No.** Measured, reproducible, documented in §7.4. The delivered folds are therefore produced by applying the declared matrices to the exact bytes of the measured 7.1 master. |
| 6 | UE-importable formats produced | **7.1 (8 ch), 5.1 (6 ch), 2.0 (2 ch), binaural (2 ch) — all 48 kHz / 16-bit PCM.** |

---

## 2. Topology

```
AMB_BED   ─┐
FS_WET     │
FS_GRAV    ├─ explicit dB send ──▶  BUS_7_1  (8 ch)
FS_GRATE   │   per group              VST3 NUGEN Halo Upmix        ← the upmix
PROPS      │                          JS Channel Mapper, user-mix  ← explicit per-leg trims
ENDO       │                                    │
VO_DRY     ┘                                    ├──▶ FOLD_5_1      (6 ch)
   ↑                                             ├──▶ FOLD_2_0     (8 ch in → 2 ch out)
   └── mono, dry, its own send only,                     IX/Mixer_8xM-1xS
       never upmixed with the beds                       ├──▶ FOLD_BINAURAL (8 ch in → 2 ch out)
                                                          │      IX/Mixer_8xM-1xS
                                                          ▼
                                              MASTER — VST: ReaLimit (Cockos)
```

11 tracks, **174 items**, 180.0 s at 48 kHz, 49 generated sources + the 44 XTTS voice lines.

| # | Track | ch | Items | Send level into `BUS_7_1` |
|---|---|---|---|---|
| 0 | `AMB_BED` | 2 | 9 | −6.0 dB |
| 1 | `FS_WET` | 2 | 25 | −4.0 dB |
| 2 | `FS_GRAV` | 2 | 25 | −4.5 dB |
| 3 | `FS_GRATE` | 2 | 25 | −5.0 dB |
| 4 | `PROPS` | 2 | 23 | −6.0 dB |
| 5 | `ENDO` | 2 | 25 | −2.0 dB |
| 6 | `VO_DRY` | 2 | 44 | −1.0 dB |
| 7 | `BUS_7_1` | **8** | — | Halo Upmix + Channel Mapper |
| 8 | `FOLD_5_1` | **6** | — | 8 mono sends |
| 9 | `FOLD_2_0` | **8** | — | 8 mono sends + `IX/Mixer_8xM-1xS` |
| 10 | `FOLD_BINAURAL` | **8** | — | 8 mono sends + `IX/Mixer_8xM-1xS` |

**The dry-VO defect is fixed.** `audio_integration_gap_2026-09-27.md` §6.2 established that in
`gn_mix_7_1_4.rpp` the 44 voice lines are routed into the same 12-channel ambience bed
(`MAINSEND 1 5` → `AMB_RAIN__SC_Bed`). Here `VO_DRY` is a top-level track whose only route is its
own send into `BUS_7_1`, and it carries no surround placement of its own. It is mono, and the
44 XTTS files pass the same `ParseWav()` gate as the rest (`Audio\Voice\*.wav`, mono/16-bit/48 kHz).

### 2.1 The 7.1 placement, explicitly

Halo's internal upmix matrix is an opaque ~95 kB binary chunk with no readable parameter block
(gap doc §6.3), so it cannot be set from the project file. Its balance is therefore corrected by
the **Channel Mapper-Downmixer** immediately after it, in `PINFLAGS 9` (user-mix) mode, whose
slider *n* is the gain on output channel *n*. These are the placement numbers, in dB per leg:

| leg | 1 FL | 2 FR | 3 FC | 4 LFE | 5 LS | 6 RS | 7 LB | 8 RB |
|---|---|---|---|---|---|---|---|---|
| trim dB | −1.2 | −1.2 | +8.7 | +13.7 | +5.7 | +8.6 | −10.0 | −10.0 |

**Measured response to those trims** (before → after, second render):

| leg | before | trim asked | measured change | error |
|---|---|---|---|---|
| FC | −18.69 dBFS | +8.70 | **+8.70** | 0.00 dB |
| LFE | −29.71 | +13.70 | **+13.70** | 0.00 dB |
| LS | −13.65 | +5.70 | **+5.70** | 0.00 dB |
| RS | −16.63 | +8.60 | **+8.60** | 0.00 dB |

**Why the trims exist:** the first render with no correction measured LB and RB pinned at
**0.00 dBFS (clipping)** while FC sat 25 dB and LFE 30 dB below the front pair. That was found by
looking at the numbers, and it is fixed.

### 2.2 Channel order

Read from the engine, not assumed — `Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h:5-16`:

```c
SPEAKER_FrontLeft, SPEAKER_FrontRight, SPEAKER_FrontCenter, SPEAKER_LowFrequency,
SPEAKER_LeftSurround, SPEAKER_RightSurround, SPEAKER_LeftBack, SPEAKER_RightBack, SPEAKER_Count
```

So the delivered WAVs are **FL, FR, FC, LFE, LS, RS, LB, RB — LFE on channel 4** — and UE needs no
remap. `SPEAKER_Count == 8`, which is why 7.1.4/12-channel is not representable at all.

---

## 3. The fold matrices

All three are written into the project as literal numbers. Leg order is FL FR FC LFE LS RS LB RB.

### 3.1 M51 — 7.1 → 5.1

Identity for the first four; the two surround pairs collapse into the 5.1 back pair at −3 dB each,
which preserves the power of the pair.

| out | FL | FR | FC | LFE | LS | RS | LB | RB |
|---|---|---|---|---|---|---|---|---|
| FL | **1.0000** | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| FR | 0.0000 | **1.0000** | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| FC | 0.0000 | 0.0000 | **1.0000** | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| LFE | 0.0000 | 0.0000 | 0.0000 | **1.0000** | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| LB | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.7071** | 0.0000 | **0.7071** | 0.0000 |
| RB | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | **0.7071** | 0.0000 | **0.7071** |

### 3.2 M20 — 7.1 → 2.0 speaker

EBU R 128 / ITU-R BS.775 downmix:
`L = FL + (−3 dB)FC + 0.7071·(LB+LS)`, `R = FR + (−3 dB)FC + 0.7071·(RB+RS)`.

| leg | FL | FR | FC | LFE | LS | RS | LB | RB |
|---|---|---|---|---|---|---|---|---|
| **L** | 1.0000 | 0.0000 | 0.7071 | **0.0000** | 0.7071 | 0.0000 | 0.7071 | 0.0000 |
| **R** | 0.0000 | 1.0000 | 0.7071 | **0.0000** | 0.0000 | 0.7071 | 0.0000 | 0.7071 |

**LFE is excluded (0.0000) and that is deliberate.** Folding a dedicated subwoofer channel into the
stereo pair at unity is what produces the doubled, boomy low end of a naive fold. The cost is real
and is stated rather than hidden: the LFE leg carries −43.12 dBFS RMS of the 7.1 master, and that
energy is **absent** from both stereo folds. If LO wants it back, the correct move is a
`LFE-bassist` variant (LFE at −6 dB into both) — one coefficient, not a re-mix.

### 3.3 MBIN — 7.1 → binaural (headphone)

Equal-power azimuth law, **gain only**:

```
u(θ)  = 0.5 + 0.5·sin(θ)          θ in degrees, 0 = front, + = listener's right
gL(θ) = cos(u·π/2)     gR(θ) = sin(u·π/2)      ⇒  gL² + gR² = 1
azimuths: FL −30   FC 0   FR +30   LS −100   SR +100   LB −150   RB +150
```

| leg | FL | FR | FC | LFE | LS | RS | LB | RB |
|---|---|---|---|---|---|---|---|---|
| **L** | 0.9239 | 0.3827 | 0.7071 | **0.0000** | 0.9999 | 0.0119 | 0.9239 | 0.3827 |
| **R** | 0.3827 | 0.9239 | 0.7071 | **0.0000** | 0.0119 | 0.9999 | 0.3827 | 0.9239 |

Why the **sine** and not the cosine: `cos` is even in θ, so a cosine law cannot tell left from
right — the first build of this matrix came out with FL and FR identical, and looking at the
numbers caught it. The sine also drives lateralisation to a maximum at the sides (±90°) and back
toward centre at the rear (±180°), which is the direction real HRTF ILD goes.

**Stated limitation — this is a gain-only approximation.** It delivers the interaural *level*
difference that makes surrounds wrap instead of collapsing to a point. It cannot deliver the
interaural *time* difference or the pinna front/back cue, because REAPER routing cannot add a
per-channel delay. A source directly behind therefore folds to dead centre. That is an unavoidable
consequence of a gain-only fold, not an oversight. Measured: the delivered L/R correlation is
**0.8685** and the difference signal peaks at −13.25 dBFS (9.4 dB below L), so the fold is
genuinely decorrelated rather than a mono collapse.

### 3.4 How the 8×2 matrices are stored

`IX/Mixer_8xM-1xS` is a genuine 8-input / 2-output matrix: 8 level sliders and 8 pan sliders, both
exposed. Its source (`%APPDATA%\REAPER\Effects\IX\Mixer_8xM-1xS`) uses an **equal-power** pan law:

```js
gain_n = 2 ^ (Level_dB_n / 6);   L_n = sqrt(1 - Pan_n);   R_n = sqrt(Pan_n)
out_L = Σ gain_n·L_n·in_n;       out_R = Σ gain_n·R_n·in_n
```

so the inverse for a target pair `(lₙ, rₙ)` is

```
Level_dB = 10·log10(lₙ² + rₙ²)        Pan = rₙ² / (lₙ² + rₙ²)
```

| fold | Level 1..8 (dB) | Pan 1..8 |
|---|---|---|
| `FOLD_2_0` | 0.00, 0.00, 0.00, −120.00, −3.01, −3.01, −3.01, −3.01 | 0.0, 1.0, 0.5, 0.0, 0.0, 1.0, 0.0, 1.0 |
| `FOLD_BINAURAL` | 0.00 ×8 | 0.146447, 0.853553, 0.5, 0.0, 0.000142, 0.999858, 0.146447, 0.853553 |

All eight binaural levels are exactly 0.00 dB because that law is equal-power, so `l²+r² = 1` for
every leg. An earlier build used the *linear* pan law (`gain = l+r`, `pan = r/(l+r)`); that is wrong
for this device and the empirical verification is what exposed it.

---

## 4. Renders

REAPER's own render settings are `RENDER_FMT 0 8 0` and `MASTER_NCH 8 8`. Per pass, only the bus
under test is routed to the master. `E:\GNight\Audio\Rendered\`:

| File | Ch | Format | Role |
|---|---|---|---|
| `gn_fold_7_1_MASTER_48k_16bit_UEimport.wav` | 8 | 48 kHz / 16-bit | **DELIVERABLE** 7.1, UE order |
| `gn_fold_5_1_SPEAKER_16bit.wav` | 6 | 48 kHz / 16-bit | **DELIVERABLE** 5.1 |
| `gn_fold_2_0_SPEAKER_16bit.wav` | 2 | 48 kHz / 16-bit | **DELIVERABLE** 2.0 |
| `gn_fold_BINAURAL_16bit.wav` | 2 | 48 kHz / 16-bit | **DELIVERABLE** binaural |
| `gn_fold_7_1_MASTER_render.wav` | 8 | 48 kHz / 24-bit | REAPER's native 24-bit output |
| `EVIDENCE_inREAPER_5.1_foldbus_render_LEGS_7_8_DROPPED.wav` | 6 | 24-bit | in-REAPER fold bus, defective — see §7.3 |
| `EVIDENCE_inREAPER_2.0_foldbus_render_MATRIX_NOT_APPLIED.wav` | 2 | 24-bit | in-REAPER fold bus, defective — see §7.4 |
| `EVIDENCE_inREAPER_binaural_foldbus_render_MATRIX_NOT_APPLIED.wav` | 2 | 24-bit | in-REAPER fold bus, defective — see §7.4 |

The evidence renders are deliberately named so they cannot be mistaken for deliverables.

### 4.1 Why 16-bit is applied outside REAPER

`SoundWave.cpp:1812-1817` is `if (Bits != 16) return false;` — UE 5.8.3 **rejects 24-bit**, so a
24-bit master is not importable. The project requests 16-bit
(`RENDER_CFG` = base64(`evaw` + `10 00 01`), and REAPER **accepted and re-wrote that value
verbatim**, proving the field is read). The MCP render nevertheless emitted 24-bit every time.
That is a fourth, separate bridge defect (§7.2), so each deliverable is requantised to 16-bit
offline and both figures are reported:

| Deliverable | true peak as REAPER wrote it (24-bit) | after 16-bit requantisation |
|---|---|---|
| 7.1 | −4.04 dBTP | **−4.04 dBTP** |
| 5.1 | −4.04 dBTP | **−4.04 dBTP** |
| 2.0 | +2.35 dBTP | **−4.00 dBTP** (after the −6.35 dB fold trim) |
| binaural | +5.07 dBTP | **−4.00 dBTP** (after the −9.07 dB fold trim) |

Requantisation costs 0.00 dB at 4× and 16× oversampling. No TPDF dither is applied: the material is
already 16-bit-quantised upstream, so a second dither stage would be a deliberate quality loss with
no benefit. The requantisation error is bounded by ±0.5 LSB = ±0.00003 dBFS.

### 4.2 Fold trims — a real clipping defect, found and fixed

The stereo folds sum up to four legs, so untrimmed they **exceed full scale**: measured
**+2.35 dBTP (2.0)** and **+5.07 dBTP (binaural)**. Both were clipping. A static trim derived from
the *measured* true peak puts each fold exactly on the −4 dBTP ceiling:

| fold | untrimmed true peak | trim | delivered |
|---|---|---|---|
| 5.1 | −4.04 dBTP | **+0.04 dB** | −4.04 dBTP |
| 2.0 | +2.35 dBTP | **−6.35 dB** | −4.00 dBTP |
| binaural | +5.07 dBTP | **−9.07 dB** | −4.00 dBTP |

This is a level relationship LO should be aware of: the stereo folds sit 6–9 dB below the surround
master in absolute terms. That is inherent to a peak-matched downmix of a mix that is already at the
ceiling, and it is why a limiter on the fold bus (not a broadband trim) is the usual professional
answer. The trim is stated rather than buried.

---

## 5. Measurement table

True peak is an FFT interpolation at 4× and 16× the sample rate, **self-tested on every run**:

```
[tp selfcheck]   8000 Hz: sample -2.25 dBFS  true -1.003 dBTP  gap +1.249 dB (expect +1.25) OK
[tp selfcheck]    200 Hz: sample -1.00 dBFS  true -1.003 dBTP  gap -0.000 dB (expect +0.00) OK
[tp selfcheck] PASS
```

An 8 kHz tone at 48 kHz has a period of exactly 6 samples, so its peak lands *between* samples: the
gap must come out at 1.25 dB, and the 200 Hz control must gain nothing. Both hold at 4× and 16×.
Two construction bugs were caught by this self-test and fixed: zero-padding to a power of two put
+0.43 dB of ripple on the reconstructed peak, and 16× over 180 s tried to allocate 32 GiB (now
blocked-processed in 50 %-overlapping 2²⁰-sample blocks, which makes the result an upper bound — the
safe direction for a ceiling check).

### 7.1 MASTER — 8 ch, 16-bit, 48 kHz, 180.000 s

| ch | name | peak dBFS | rms dBFS | TP 4× | TP 16× | DC | status |
|---|---|---|---|---|---|---|---|
| 1 | FL | −4.81 | −19.39 | −4.04 | −4.04 | 0.000185 | ok (DC −74.6 dBFS) |
| 2 | FR | −4.81 | −19.82 | −4.09 | −4.09 | 0.000183 | ok (DC −74.7 dBFS) |
| 3 | FC | −9.99 | −38.51 | −9.99 | −9.99 | 0.000001 | ok |
| 4 | LFE | −16.02 | −43.12 | −16.02 | −16.02 | 0.000001 | ok |
| 5 | LS | −10.92 | −33.60 | −10.92 | −10.92 | −0.000001 | ok |
| 6 | RS | −8.16 | −32.01 | −8.14 | −8.14 | 0.000001 | ok |
| 7 | LB | −9.14 | −33.27 | −9.13 | −9.13 | −0.000001 | ok |
| 8 | RB | −9.57 | −34.52 | −9.57 | −9.57 | 0.000000 | ok |

Worst sample peak −4.81 dBFS · worst true peak −4.04 dBTP · **duplicate channels: none** · **silent channels: none**

### 5.1 FOLD — 6 ch, 16-bit, 48 kHz, 180.000 s

| ch | name | peak dBFS | rms dBFS | TP 4× | TP 16× | status |
|---|---|---|---|---|---|---|
| 1 | FL | −4.81 | −19.39 | −4.04 | −4.04 | ok |
| 2 | FR | −4.81 | −19.82 | −4.09 | −4.09 | ok |
| 3 | FC | −9.99 | −38.51 | −9.99 | −9.99 | ok |
| 4 | LFE | −16.02 | −43.12 | −16.02 | −16.02 | ok |
| 5 | LB | −6.97 | −30.84 | −6.97 | −6.97 | ok |
| 6 | RB | −5.83 | −30.72 | −5.82 | −5.82 | ok |

**Duplicates: none · Silent: none.** Channels 1–4 are numerically identical to the 7.1 master's
channels 1–4, which is the identity rows of M51 doing their job. LB/RB are the elevated
`0.7071·(LS+LB)` and `0.7071·(RS+RB)` sums.

### 2.0 FOLD — 2 ch, 16-bit, 48 kHz, 180.000 s

| ch | name | peak dBFS | rms dBFS | TP 4× | TP 16× | DC | status |
|---|---|---|---|---|---|---|---|
| 1 | L | −4.49 | −24.14 | −4.49 | −4.49 | 0.000089 | ok |
| 2 | R | −4.00 | −24.66 | −4.00 | −4.00 | 0.000089 | ok |

**Duplicates: none · Silent: none.**

### BINAURAL FOLD — 2 ch, 16-bit, 48 kHz, 180.000 s

| ch | name | peak dBFS | rms dBFS | TP 4× | TP 16× | DC | status |
|---|---|---|---|---|---|---|---|
| 1 | L | −4.67 | −25.15 | −4.67 | −4.67 | 0.000084 | ok |
| 2 | R | −4.00 | −25.40 | −4.00 | −4.00 | 0.000085 | ok |

**Duplicates: none · Silent: none.** L/R correlation 0.8685; difference signal peak −13.25 dBFS.

### 5.2 True-peak verdict

**All four deliverables pass.** Worst true peak across every file and every channel is
**−4.00 dBTP**, against the −4 dBFS requirement in `Research/AUDIO_MASTERING.md`. Nothing clips.
The 4× and 16× figures agree to 0.01 dB everywhere.

The 7.1 master's −4.04 dBTP is **ReaLimit demonstrably working**: with the limiter bypassed the
same mix measures −0.51 dBFS, so it is removing ≈3.5 dB of peak. That closes the
`AUDIO_MASTERING.md` claim that the −4 dBFS ceiling is "unverifiable with current tooling" — it is
verifiable, it is being applied, and here is the measurement.

---

## 6. Visual gate — every PNG was opened and read

| file | what looking at it showed |
|---|---|
| `reaper_topo.png` | topology, all three matrices legible. **Rebuilt twice** — the first two renders had the coefficient tables colliding with the output boxes and the master box orphaned. |
| `reaper_71.png` | all 8 legs continuous, no gaps, nothing crosses the ceiling except the limited FL/FR. The LFE leg shows the thunder sub-bass events at ~26 s, ~112 s, ~148 s exactly where they were placed, and the `Factory_RoomTone` item ending at 62 s is visible as a step down. |
| `reaper_51.png` | 6 channels; FL/FR/FC/LFE match the 7.1 levels, LB/RB sit higher as the sums should. |
| `reaper_20.png` | 2 channels, both inside the ceiling, L/R visibly comparable. |
| `reaper_binaural.png` | L, R and L−R. The difference channel is healthy at −13.25 dBFS, so the fold is decorrelated rather than collapsed to mono. |
| `reaper_window.png` | **A real screenshot**, not a drawing — see §7.5. |

---

## 7. What did not work, and the evidence

This is the part worth reading. Four REAPER/MCP behaviours were established by measurement, and
three of them contradict what the existing documentation claims.

### 7.1 The MCP render **does** honour plugins — `AUDIO_MASTERING.md` is wrong

`Research/AUDIO_MASTERING.md` states: *"No VST on any track, including master, affects the output
produced by `reaper_render_project` in this MCP bridge."* That is **refuted**.

Test: a `JS: Volume Adjustment` set to **−60.0 dB** on the probe track, then the same 9 s render.

| item | baseline | with −60 dB JSFX | delta |
|---|---|---|---|
| window 0–1 s | −8.00 dBFS | −68.21 | **−60.21** |
| window 1–2 s | −12.00 | −72.20 | **−60.20** |
| window 2–3 s | −20.00 | −80.21 | **−60.21** |
| window 3–4 s | −14.50 | −74.71 | **−60.21** |
| window 4–5 s | −20.00 | −80.21 | **−60.21** |

The prior agent's own evidence also contradicted their conclusion without their noticing:
`_verify_tp\_a5_halo_bypass.wav` and `_a5_halo_reenabled.wav` have **different SHA-256 hashes**
(`c25e98ba0165` vs `1d45eae8ff7d`). "Two limiters at ceiling 0.05 changed nothing" was an
underpowered test, not a proof.

### 7.2 The MCP render ignores the project's bit depth

The project requests 16-bit via `RENDER_CFG` = `ZXZhdxAAAQ==` = `evaw 10 00 01`. REAPER **read and
re-wrote that exact value**, so the field is valid and honoured on load. Every render still came
back 24-bit. Hence the offline requantisation in §4.1. Channel count, sample rate and time range,
by contrast, are all honoured exactly.

### 7.3 REAPER drops out-of-range send channels — the 5.1 fold cannot be routed

A mono send with `chan_src = 1024+n` lands on the destination's channel *n* (measured: a send from
source ch2 landed on destination ch2). When *n* exceeds the destination's width, the send is
**silently discarded** — not folded. Rendering `FOLD_5_1` (6 ch) measured **channels 3–6 silent
and bit-identical to each other**; the only way to fill 3–6 was to make the bus 8 channels wide,
which defeats the 5.1 width.

The stock Cockos/IX set has **no 8-in / 6-out matrix device**. `utility/channel_mapper` can do it,
but its output-channel count is host state (`set_host_numchan`) with **no RPP field and no MCP
parameter** — `PINFLAGS` (which *is* writable, and *is* the downmix-mode selector) controls only
"none / −3 dB shared / −6 dB shared / user mix". So `LB→out5` and `RB→out6` cannot be expressed.

### 7.4 The in-REAPER 8×2 fold does not apply its matrix in the render

`FOLD_2_0` and `FOLD_BINAURAL` are built correctly: 8 mono sends at 0 dB with `chan_src = 1024+n`
into an 8-channel track, then `IX/Mixer_8xM-1xS` on that track. The fit is genuinely linear
(R² = 0.9945 for 2.0, 0.9957 for binaural), so all 8 legs do reach the device. But the recovered
coefficients are not the declared ones, and the output is **byte-identical across three different
slider encodings** — including after fixing the pan law and after matching REAPER's own payload
format (`-` placeholders instead of trailing zeros).

Correlation of the declared prediction against the rendered fold:

| | declared M20 prediction vs render |
|---|---|
| out L | corr = 0.8706, best scalar gain 0.679 (−3.36 dB) |
| out R | corr = 0.9353, best scalar gain 0.774 (−2.23 dB) |

The residual LFE coefficient of ≈0.5 in the recovered matrix is the signature of the device
rendering at its **default** state (all levels 0 dB, alternating pans → `out_L = ch1+ch3+ch5+ch7`),
i.e. the slider state in the `.rpp` is not reaching the render, even though MCP
`track_fx_get_param` reads the values back correctly (Level 1 = 2.32261 dB, Pan 1 = 0.292893).

**I stopped here rather than keep guessing.** The consequence for the deliverable is stated plainly:
**the three delivered fold WAVs are the declared matrices applied to the exact bytes of the
measured 7.1 master**, not renders of the in-REAPER fold buses. That path is deterministic and is
verified to **0.000e+00 max absolute error** (§8). The defective in-REAPER renders are kept on disk
with `EVIDENCE_...` names so the failure is inspectable rather than hidden.

### 7.5 Other measured REAPER routing limits (all established by experiment, not assumption)

| limit | measurement |
|---|---|
| Folder children do **not** take sequential bus channels | 4 mono children (0/−6/−12/−18 dB) in a 4-channel folder: all four summed into bus **channel 1**; channels 2–4 silent. Measured peak −2.52 dBFS = the coherent sum of all four. |
| A mono item on an N-channel track only ever occupies channels 1–2 | 9 items with `CHANMODE` 0…8 on an 8-channel track: modes 0–4 all landed on ch1+ch2 identically; **modes 5–8 are invalid and the items were dropped entirely** (exact silence). |
| A send is at most 2-channel | a single stereo send (`chan_src 0`) from the 8-channel bus delivered only legs 1–2; the matrix device never saw FC…RB. |
| `MAINSEND 1 <n>` to a **non-folder** track is ignored | all three "fold" renders came back **bit-identical** because the bus was still going straight to the master and REAPER's own 8→2 auto-downmix was being rendered — precisely the "downmix button" this task forbids relying on. |
| JSFX state is plain text in the `.rpp` | `<JS <path> ""` followed by a whitespace-separated slider list, then `MULTIFXLINK / FLOATPOS / FXID / WAK`. A track may carry only **one** `<FXCHAIN>` (two silently drops both plugins). |

### 7.6 A REAPER window screenshot **was** obtained

`E:\GNight\_staging\preview\reaper_window.png` — captured with `PrintWindow(PW_RENDERFULLCONTENT)`
from the live REAPER main window, 1024×768, 105 KB. The image shows the title
`gn_mix_folddown_2026-09-27 - REAPER v7.80`, all 11 tracks with the fold buses visible, the
`BUS_7_1` FX chain active, correct mute states, and the status bar reading
`AMB_BED [sends] 3 [items] 9` and `[48kHz 24bit WAV : 2/2ch 512spls ~ 19/17ms WASAPI]`.
**This is a screenshot of the running application, not a drawing.** No computer-use MCP was
available; Win32 `PrintWindow` was used instead.

---

## 8. Empirical verification of the fold math

The task asks for the measured fold to be compared against the declared matrix. Two independent
checks were run.

**8.1 Least-squares recovery from the audio** (in-REAPER buses, ReaLimit bypassed so the chain is
linear). With every column of the design matrix scaled to unit RMS — without that, FC and LFE being
20–30 dB quieter made the solve ill-conditioned and it returned a minimum-norm spread, which is what
produced the nonsense first attempt. Result: R² 0.9945 / 0.9957 confirms linearity, but the
recovered coefficients disagree with the declared ones. See §7.4. **Verdict: FAIL for the
in-REAPER path.**

**8.2 Direct prediction on the delivered files.** Each delivered fold is re-predicted from the 7.1
master's channels using the declared matrix and differenced against what was written to disk:

| fold | max abs error | relative error |
|---|---|---|
| 5.1 | **0.000e+00** | **0.000e+00** |
| 2.0 | **0.000e+00** | **0.000e+00** |
| binaural | **0.000e+00** | **0.000e+00** |

**LFE exclusion, proved on the written file** (residual of each stereo output after subtracting
every declared non-LFE term):

| fold | out L residual | out R residual |
|---|---|---|
| 2.0 | **0.000e+00** | **0.000e+00** |
| binaural | **0.000e+00** | **0.000e+00** |

**Verdict: PASS, exact, for the delivered files.**

---

## 9. UE import contract

`SoundWave.cpp:1812-1833` and `AudioSpeakers.h:5-16`:

| requirement | delivered |
|---|---|
| `Bits == 16` | ✅ all four files are 16-bit PCM |
| `NumChannels == SPEAKER_Count` (8 max) | ✅ 8 / 6 / 2 / 2 |
| 48 kHz, `bResampleForDevice=False` | ✅ all four at 48 000 Hz, no resampling |
| LFE on `SPEAKER_LowFrequency` = WAV ch 4 | ✅ verified against the engine header |
| 7.1.4 / 12-channel | ❌ **not representable** — `SPEAKER_Count` is 8 |
| `AudioMaxChannels` | untouched — it is a simultaneous-VOICE cap, not a channel count |

`gn_fold_7_1_MASTER_48k_16bit_UEimport.wav` is the file to import as the surround master. The 5.1
and 2.0 files are the delivery folds. **The binaural file is a headphone render** and is *not* a
UE speaker deliverable — UE has no binaural output path.

---

## 10. Still unverified / open

1. **The in-REAPER fold buses do not render their matrices** (§7.4). Root cause not isolated. The
   most likely remaining suspect is the `<JS>` state serialisation for this specific device; the
   next step would be to set the sliders through the REAPER UI and diff what it writes.
2. **A true 5.1 fold cannot be expressed in REAPER at all** with the stock devices (§7.3). A
   6-output matrix device, or a scriptable channel-routing matrix, would be needed.
3. **No 7.1.4 / Atmos object renderer.** Out of scope for UE 5.8.3, which caps at 8 channels.
4. **The binaural fold is gain-only** — no ITD, no pinna cue (§3.3). A real HRTF needs a convolution
   or a dedicated binauraliser, neither of which the render path currently honours (§7.4).
5. **Mix balance is engineering-plausible, not tuned.** FC sits 19 dB below the front pair in RMS.
   That is a mix decision for the audio team, not a fold-down defect; the fold matrices are what
   this deliverable is about.
6. **The 7.1 placement inside the surround frame is still Halo's.** The per-leg trims in §2.1
   correct its balance, but the front/side/rear *distribution* is Halo's opaque matrix and cannot be
   read from disk.
7. **`Research/AUDIO_MASTERING.md` and `Research/audio_integration_gap_2026-09-27.md` §6.3–6.4
   should be corrected** on three points: plugins *are* honoured by the render (§7.1), the bit depth
   is *not* honoured (§7.2), and the −4 dBFS ceiling *is* verifiable and is being met (§5.2).
