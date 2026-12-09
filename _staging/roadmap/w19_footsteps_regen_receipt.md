# Footsteps regen lane — receipt (roadmap Q8, reproducibility half)

**Date:** 2026-12-09
**Lane:** footsteps-regen
**Brief:** make `.tools/audio/sfx2_gen.py` reproduce its own 2026-09-28
`Footstep_StandingWater_01..06` delivery, or prove it cannot be made deterministic and
record what a re-render would require. Import, `Content/`, the editor and UBT are out of scope.
**Tool:** `_staging/roadmap/w19_footsteps_measure.py` (measure / regen / compare / legacy /
corrected / probe / diff).
**Scratch outputs:** `_staging/roadmap/w19_footsteps_scratch/` (never `Audio/`).
**Shipped WAVs touched: 0** — re-verified after every run against the 2026-12-07 `repro.json`
disk hashes (0 changed).

---

## 1. Verdict

**Fixed, and the six regenerate byte-identically — 16-bit delivery and 24-bit master, sha256
equal, through the generator's own `save()` chain.**

The cause is not nondeterminism. The 2026-09-28 delivery was generated while `plosh()` and
`squelch()` carried the `peak_gain=0.0` bug that the current source's own comments document:
each helper consumed its random draws, then the whole layer was multiplied by zero. The
delivered six therefore contain the splash body, the droplet tail and the foot-leaving thump,
but **no soft-contact layer and no squelch**. Between Sep-28 and the current file (mtime
2026-12-06 21:48:44) that bug was fixed, so the current recipe renders different audio.

`sfx2_gen.py` now makes the delivered recipe explicit and reproducible:
`footstep_standing_water(i, seed=None, delivered_recipe=True)` — default reproduces the
shipment exactly; `delivered_recipe=False` renders the corrected (audible contact + squelch)
layers and is proven byte-identical to the pre-fix current render, so no existing behaviour
was changed.

---

## 2. Measured — the six files

Command: `python -B _staging/roadmap/w19_footsteps_measure.py measure`

Delivered tree `E:\GNight\Audio\Generated\SFX_Batch2\` (48 kHz / 16-bit / mono; true peak via
`gen_audio.true_peak_dbtp`, 16× FFT oversampling):

| File | Frames | Dur (s) | SR | Ch | Bits | Peak dBFS | RMS dBFS | True pk dBTP | Clips | Bytes | sha256 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Footstep_StandingWater_01 | 30 715 | 0.640 | 48000 | 1 | 16 | −9.00 | −28.61 | −8.70 | 0 | 61 474 | `290ebbcc8dddd0fcf83aebdd7651dabd14997f15ae482b7240cb0bdd2282646e` |
| Footstep_StandingWater_02 | 32 091 | 0.669 | 48000 | 1 | 16 | −9.00 | −27.57 | −8.43 | 0 | 64 226 | `f7073aa515b5f4bf00a6d1f6b87920128821e3439e79252ec6d8c0fedb236535` |
| Footstep_StandingWater_03 | 36 676 | 0.764 | 48000 | 1 | 16 | −9.00 | −28.50 | −9.00 | 0 | 73 396 | `e6078ac83874f0255864e303b2fc0f3abd8741b4a6785cd9e955dfc8d015dcad` |
| Footstep_StandingWater_04 | 35 710 | 0.744 | 48000 | 1 | 16 | −9.00 | −30.33 | −8.79 | 0 | 71 464 | `7d9db4e00f4c00d74d842405b0c47205af29c1545bd34426620dc9d823ac8e97` |
| Footstep_StandingWater_05 | 31 972 | 0.666 | 48000 | 1 | 16 | −9.00 | −30.31 | −8.89 | 0 | 63 988 | `47f6862d3d88181d6beb6858e16db9d808f85a7ed6555960b5cb99d6f4414ccb` |
| Footstep_StandingWater_06 | 33 836 | 0.705 | 48000 | 1 | 16 | −9.00 | −29.20 | −8.91 | 0 | 67 716 | `4523611bf98dc231ab45b99ea31212168565af7b1a523e573a7cf9639cbba24d` |

Tree identity, measured this pass:

| Tree | Format | Relation to `Audio/Generated` |
|---|---|---|
| `Audio/Mastered_dcfix/Generated/SFX_Batch2/` (shipped tree) | 48 k / 16 / mono | sha256 equal for **5 of 6**; `_04` differs on **every sample**, max **12 LSB**, RMS **12.0 LSB** (peak −9.01 vs −9.00) — a mastering-pass gain trim, not damage |
| `Audio/Mastered/Generated/SFX_Batch2/` | 48 k / 16 / mono | sha256 equal to `Audio/Generated` for all six |
| `Audio/Mastered_714/Generated/SFX_Batch2/` | 48 k / 24 / mono | a different, quieter master lane (peak −16.7…−18.5 dBFS); not the shipped tree |
| `Audio/Generated/SFX_Batch2/_master24/` | 48 k / 24 / mono | the pre-dither masters of the delivered six (measured peak/RMS equal to the 16-bit files) |

Contract check: 6/6 satisfy 48 000 Hz / mono / 16-bit / 0 clipped. Every true peak is
≤ −8.43 dBTP, i.e. more than 3 dB under the batch's −5.0 dBTP ceiling.

---

## 3. Cause — what changed, with evidence

### 3.1 The current generator's output differs, and the difference is structured

Pre-fix `sfx2_gen.py` sha256 `60997b706ab22caf0ba4de271eba4e9002d11721bde0b86c71023ab490e582cf`.
Rendered to scratch with the pre-fix source, against the delivered 16-bit files:

| File | max diff (LSB16) | RMS diff (LSB16) | differing samples / total |
|---|---|---|---|
| _01 | 10 509 | 1 088.1 | 17 666 / 30 715 |
| _02 | 10 724 | 1 085.3 | 19 192 / 32 091 |
| _03 | 8 605 | 796.7 | 16 206 / 36 676 |
| _04 | 10 827 | 1 031.0 | 20 001 / 35 710 |
| _05 | 9 508 | 888.1 | 21 516 / 31 972 |
| _06 | 9 949 | 940.2 | 21 197 / 33 836 |

Frame counts are identical, so the seed and the duration draw are right. Per-50 ms forensics on
every file show the **late windows (≥ 0.30 s) at correlation 1.000000 with a per-file CONSTANT
gain offset** (e.g. `_05` −1.9 dB at 0.30/0.40/0.50/0.55/0.60; `_06` −1.2 dB; `_01` −1.3 dB).
Identical waveform + constant gain means the **RNG stream is unchanged** and those layers
(droplet tail, foot-leaving thump) are synthesised identically; the global offset is only the
different peak-normalisation factor. The divergence is therefore confined to the early mix —
and §3.3 shows it is exactly the two layers `plosh()` / `squelch()` build, not draw order and
not the splash generator (whose draws and filter are unchanged).

### 3.2 The source documents the exact mechanism

`plosh()` (`.tools/audio/sfx2_gen.py:492-505`) and `squelch()` (`:508-523`) both carry the same
comment: *"peak_gain 0.0 zeroed the filter"*. In `eq_shape()` (`:136-145`) the transfer function
is seeded as `H = np.full(..., peak_gain)`, so `peak_gain=0.0` returns an all-zero layer — while
still consuming every random draw made before it. That is precisely the observable signature
(identical RNG stream, missing energy in the two layers those helpers build).

### 3.3 Experiment: zeroing those two layers reproduces the shipment exactly

Probe mode renders the six with the helpers' outputs multiplied by zero (the helpers are still
called, so the draw sequence is untouched), then compares against the shipped 24-bit masters:

| Variant | Result vs shipped 24-bit masters |
|---|---|
| current recipe | fails: max ≈ 2.2–2.8 M LSB24, corr 0.64–0.84 |
| **zero `plosh` + zero `squelch`** | **exact on all six: 30 715 / 32 091 / 36 676 / 35 710 / 31 972 / 33 836 samples equal, max diff 0, corr 1.000000** |
| zero `plosh` only | fails (max ≈ 2.2–2.8 M LSB24) |
| zero `squelch` only | fails (max ≈ 1.2–1.8 M LSB24) |

Both layers must be zeroed. The 2026-09-28 delivery is therefore the current recipe **minus**
the soft-contact layer and **minus** the squelch.

### 3.4 The same holds through the real delivery chain

Pre-fix, with both helpers zeroed and `save()` doing normalize → fade → true-peak trim → TPDF
dither → 16-bit RIFF, **all six 16-bit WAVs and all six 24-bit masters matched sha256**. That
proves the cause is the recipe change alone — dither, header, normalisation and the 24-bit
master path were already exact.

### 3.5 Why the old source cannot be recovered (and why it does not block the fix)

`sfx2_gen.py` is untracked (`.gitignore` excludes `.tools/`), mtime 2026-12-06 21:48:44, and the
only `sfx2_gen` bytecode (`__pycache__/sfx2_gen.cpython-313.pyc`) has a PEP-552 header pointing
at that same 2026-12-06 source (mtime 21:48:44, size 83 882 = the pre-fix file). No Sep-28 copy
exists. The exact Sep-28 source text is therefore unrecoverable — but the fix does not need it:
the delivery's behaviour is proven exactly, sample for sample, and the current comments name the
mechanism.

---

## 4. Fix — what changed in `sfx2_gen.py`

Post-fix sha256 `cc881f8610be90e2b2bcb49414153e9e2c739ce56b87a562080fd6610fa824ee`.

1. **`footstep_standing_water(i, seed=None, delivered_recipe=True)`** (`:1230`). Docstring now
   records the measured finding: the delivered six have no contact and no squelch; the default
   reproduces them byte-identically; `delivered_recipe=False` is the corrected sound and does
   not match the shipment (an owner decision, not a tooling one).
2. **Contact layer** (`:1274-1278`): the `plosh()` result is stored, multiplied by zero under
   `delivered_recipe`, then mixed. `plosh()` is still called first, so RNG draws are identical.
3. **Squelch layer** (`:1293-1302`): same treatment via `squelch()`; the `r.uniform(0.45, 0.72)`
   draw still happens **before** the `squelch()` call, preserving the original evaluation order.
4. **`build()`** (`:1592-1605`) calls `footstep_standing_water(i, delivered_recipe=True)`
   explicitly, with a comment explaining why the default exists: a full generator run must never
   silently replace the delivered set with different audio. The recorded `note` now states the
   delivered recipe truthfully instead of claiming a squelch the shipped files do not contain.

No other function, helper or signature changed. `plosh()`/`squelch()` themselves are untouched;
they are used only by this function.

---

## 5. Verification output

### 5.1 Delivered recipe through the real API — byte identity

`python -B _staging/roadmap/w19_footsteps_measure.py legacy` (scratch dir
`_staging/roadmap/w19_footsteps_scratch/legacy`):

| File | 16-bit sha256 (first 8 … last 8) disk = repro | 24-bit master sha256 (first 8 … last 8) disk = repro |
|---|---|---|
| _01 | `290ebbcc … 2282646e` = `290ebbcc … 2282646e` **EQUAL** | `9dd444b8 … 8b47973e` = `9dd444b8 … 8b47973e` **EQUAL** |
| _02 | `f7073aa5 … db236535` = `f7073aa5 … db236535` **EQUAL** | `73b84d24 … 614545ad` = `73b84d24 … 614545ad` **EQUAL** |
| _03 | `e6078ac8 … d015dcad` = `e6078ac8 … d015dcad` **EQUAL** | `eb70580c … 6f2519b5` = `eb70580c … 6f2519b5` **EQUAL** |
| _04 | `7d9db4e0 … 23ac8e97` = `7d9db4e0 … 23ac8e97` **EQUAL** | `a10b1371 … 29280872` = `a10b1371 … 29280872` **EQUAL** |
| _05 | `47f6862d … f4414ccb` = `47f6862d … f4414ccb` **EQUAL** | `8992fd8d … b57561a8` = `8992fd8d … b57561a8` **EQUAL** |
| _06 | `4523611b … 9cbba24d` = `4523611b … 9cbba24d` **EQUAL** | `3ef5b9e4 … 8c6b60e6` = `3ef5b9e4 … 8c6b60e6` **EQUAL** |

### 5.2 Default path — sample-level equality

`python -B _staging/roadmap/w19_footsteps_measure.py regen compare`:

```
name                       same  maxdiffLSB   rmsdiffLSB  samplesdiff   frames    bytes
Footstep_StandingWater_01  YES          0.0          0.0            0    30715    61474
Footstep_StandingWater_02  YES          0.0          0.0            0    32091    64226
Footstep_StandingWater_03  YES          0.0          0.0            0    36676    73396
Footstep_StandingWater_04  YES          0.0          0.0            0    35710    71464
Footstep_StandingWater_05  YES          0.0          0.0            0    31972    63988
Footstep_StandingWater_06  YES          0.0          0.0            0    33836    67716
```

### 5.3 Corrected path — no regression

`delivered_recipe=False` compared against the render made from the pre-fix source (archived at
`_staging/roadmap/w19_footsteps_scratch/_pre_fix_current/`; its file `_01` sha256 began
`f6281a90…`, matching the pre-fix `repro.json`): **exact on all six, 0 LSB24 difference,
correlation 1.000000**. The fix changed only the delivered path.

### 5.4 Shipped files untouched

All six `Audio/Generated/SFX_Batch2/Footstep_StandingWater_*.wav` hashes still equal the
2026-12-07 `repro.json` disk hashes (0 changed). No `Content/`, `Audio/`, `Intermediate/` or
editor path was written. `sfx2_results.json` / `sfx2_verify.json` were not rewritten (the
generator's `main()` was never run; only `save()` under redirected `OUT`/`MASTER24`).

---

## 6. Product finding for the import lane (important)

The six shipped WAVs are **not the sound the recipe's design paragraph describes**. They have:

- splash body (8–22 ms rise, decaying wet noise) — present;
- droplet tail — present;
- foot-leaving low thump — present;
- **soft contact layer — silent (zeroed)**;
- **the squelch at 55–125 ms — silent (zeroed)**.

The design text calls the squelch *"the identifying event"* of a puddle footstep
(`sfx2_gen.py:1241-1244`), and `Research/sfx_batch2_2026-09-28.md:304` repeats it — but the
delivered audio never contained it. The prior lane labelled the 0.06–0.24 s difference "the
squelch region"; that region is actually the splash tail — the squelch layer was silent in the
delivery. The byte-exact zeroed-layer reproduction settles what is actually in the files.

Two valid paths, and the choice is the owner's:

1. **Import the shipped six as-is** (preserve the delivered sound). They satisfy the format
   contract and are already mastered. The puddle set will be wet-splash footsteps without a
   discrete squelch.
2. **Re-render with `delivered_recipe=False` and re-master before importing** (the intended
   design). This changes the audio of all six; it needs the mastering pass repeated and a new
   import, and it makes the six differ from the files in the shipment.

Net: reproducibility is solved either way; which audio the game gets is a sound decision, not
a blocker.

---

## 7. Residual / UNVERIFIED

- **The exact Sep-28 source text is unrecoverable** (untracked file, no backup, no old `.pyc`).
  The *behaviour* (both helper layers zeroed) is proven to byte level; the precise source line
  that produced the zero is inferred from the current file's own comments (`peak_gain=0.0`), not
  read from the old file.
- **Only the six StandingWater files are certified by this lane.** A full `sfx2_gen.py main()`
  run regenerates 19 batch-2 files; the earlier lane measured `Clock_Tick` and `Flashlight_Click`
  as byte-identical but `Player_Breath_Idle` as failing (high-pass fix). Those remain outside
  this brief and are **not** fixed here. Do not run `main()` expecting a clean batch-wide diff.
- **The `Mastered_dcfix` `_04` file differs from `Audio/Generated` by a constant ≈12 LSB**
  (peak −9.01 vs −9.00) on every sample — a mastering trim. The other five are sha256-equal
  across both trees. If the import lane cares which tree it sourced, `_04` is the only file where
  the choice is observable.
- **No listening test.** Everything above is measurement and byte comparison; "sounds right" is
  still unproven for both the delivered and the corrected recipe.
- A stale `__pycache__/sfx2_gen.cpython-313.pyc` (header still points at the pre-fix source
  mtime/size) remains on disk. Python invalidates it by mtime/size on next import; it was left
  untouched because `.tools/audio/__pycache__` is outside this lane's owned paths.

---

## 8. Files and commands

| Path | Role |
|---|---|
| `.tools/audio/sfx2_gen.py` | changed: `delivered_recipe` parameter, contact/squelch zeroing, build() call, truthful note (post-fix sha256 `cc881f86…`) |
| `_staging/roadmap/w19_footsteps_measure.py` | measurement / regeneration / probe tool (modes `measure`, `regen`, `compare`, `legacy`, `corrected`, `probe`, `diff`) |
| `_staging/roadmap/w19_footsteps_scratch/` | scratch renders: default-path 16/24-bit, `legacy/` (delivered recipe), `_pre_fix_current/` (pre-fix current render, regression reference) |
| `_staging/roadmap/w19_footsteps_measure.json` | last run's machine-readable measurements |
| `Audio/Generated/SFX_Batch2/Footstep_StandingWater_01..06.wav` + `_master24/` | read-only reference; sha256 unchanged |

Commands run (all bounded, `C:\Program Files\Python313\python.exe`, `-B` for no bytecode writes):

```
python -B _staging/roadmap/w19_footsteps_measure.py all
python -B _staging/roadmap/w19_footsteps_measure.py diff
python -B _staging/roadmap/w19_footsteps_measure.py probe
python -B _staging/roadmap/w19_footsteps_measure.py legacy
python -B _staging/roadmap/w19_footsteps_measure.py regen
python -B _staging/roadmap/w19_footsteps_measure.py compare
python -B _staging/roadmap/w19_footsteps_measure.py corrected
```

No editor, UBT, MCP, `Content/`, or `Intermediate/` was touched. Nothing was committed or pushed.
