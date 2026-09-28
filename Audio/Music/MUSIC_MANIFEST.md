# MUSIC_MANIFEST.md

**Engine delivery manifest for the 12 generated music cues.**
Produced 2026-09-28 by `Audio\Music\_build\deliver_engine.py`.
Machine evidence: `Audio\Music\_build\_delivery.json`, `Audio\Music\_build\_selfcheck.txt`.

**Read this before importing anything.** See §1.

---

## 1. What to import, and what not to

| Path | What it is | Import it? |
|---|---|---|
| `Audio\Music\*.wav` | **24-bit masters.** Lossless source of record. **Untouched by this pass** — byte sizes and timestamps unchanged. | **NO** |
| `Audio\Music\PCM16\*.wav` | **16-bit / 48 kHz delivery masters.** This is the engine import source. | **YES — these 12** |
| `Audio\Music\LOSSY_TIER_OGG\*.ogg` | OGG Vorbis reference renders. | **NO — see §6** |
| `Audio\Music\_build\` | Tool and raw JSON evidence. | **NO** |

If you do a recursive folder import of `Audio\Music\`, it **will** try to import the
24-bit masters in the parent. Select only `PCM16\`.

`DefaultEngine.ini:632` sets `DefaultAudioCompressionType=PCM`, so the imported asset
is lossless by default. That is tier 0.

---

## 2. Contract

| Property | Value | Source |
|---|---|---|
| Sample rate | 48 000 Hz | `DefaultEngine.ini:636` `AudioMixerSampleRate=48000` |
| Bit depth | 16 | `SoundFactory.cpp:392` requires `pBitsPerSample == 16` |
| Channels | 2 | `SoundFactory.cpp:569` rejects unsupported channel counts |
| Format tag | PCM (1) | `Audio.cpp:2216` `IsFormatSupported()` |
| True-peak ceiling | −4.0 dBTP | `DefaultEngine.ini` |
| **Delivered ceiling** | **−4.5 dBTP** (0.5 dB safety margin) | this pass |
| Dither | TPDF, ±1 LSB, before quantisation | this pass |

Delivered containers were re-read from disk and checked against all four of those
conditions. 12/12 pass (`engine_import_gate_ok` in `_delivery.json`).

---

## 3. Per-file table

All values measured on the **bytes actually on disk**, re-read after writing — the
convention stated in `Audio\Generated\MANIFEST.md:52`. True peak is 16× oversampled
(§4). "Before" is the 24-bit master; "after" is the delivered 16-bit file.

| File | Original | Delivered | TP before | TP after | RMS after | Gain | Δ | Duration | PCM16 bytes | OGG bytes |
|---|---|---|---|---|---|---|---|---|---|---|
| `CS_FINALE_Escape_Dawn.wav` | 48000/24/2 | 48000/16/2 | −0.88 | **−4.50** | −22.34 | −3.62 | −3.62 | 86.000 s | 16 512 044 | 1 464 112 |
| `CS_INTRO_Arrival.wav` | 48000/24/2 | 48000/16/2 | +0.01 | **−4.50** | −22.05 | −4.51 | −4.51 | 60.000 s | 11 520 044 | 1 277 111 |
| `CS_MIDPOINT_Discovery.wav` | 48000/24/2 | 48000/16/2 | +0.01 | **−4.50** | −23.35 | −4.51 | −4.51 | 45.000 s | 8 640 044 | 933 024 |
| `MUS_Ambient_Factory.wav` | 48000/24/2 | 48000/16/2 | −0.03 | **−4.50** | −22.10 | −4.47 | −4.47 | 86.000 s | 16 512 044 | 1 442 867 |
| `MUS_Ambient_Park.wav` | 48000/24/2 | 48000/16/2 | −1.12 | **−4.50** | −27.45 | −3.38 | −3.38 | 86.000 s | 16 512 044 | 1 404 215 |
| `MUS_Chase_1.wav` | 48000/24/2 | 48000/16/2 | +0.03 | **−4.50** | −20.89 | −4.53 | −4.53 | 60.000 s | 11 520 044 | 1 532 949 |
| `MUS_Chase_2.wav` | 48000/24/2 | 48000/16/2 | **+0.53** | **−4.50** | −22.97 | −5.03 | −5.03 | 60.000 s | 11 520 044 | 1 558 764 |
| `MUS_Menu_Title.wav` | 48000/24/2 | 48000/16/2 | −0.24 | **−4.50** | −21.85 | −4.26 | −4.26 | 76.000 s | 14 592 044 | 1 159 942 |
| `STG_Death.wav` | 48000/24/2 | 48000/16/2 | −13.27 | **−13.27** | −28.06 | 0.00 | 0.00 | 8.000 s | 1 536 044 | 124 210 |
| `STG_Jumpscare.wav` | 48000/24/2 | 48000/16/2 | +0.28 | **−4.50** | −27.42 | −4.78 | −4.78 | 5.120 s | 983 084 | 152 795 |
| `STG_Lose.wav` | 48000/24/2 | 48000/16/2 | −7.06 | **−7.06** | −28.17 | 0.00 | 0.00 | 10.000 s | 1 920 044 | 184 114 |
| `STG_Win_Dawn.wav` | 48000/24/2 | 48000/16/2 | −3.92 | **−4.50** | −25.39 | −0.58 | −0.58 | 14.000 s | 2 688 044 | 219 525 |

**Every file is at or below −4.5 dBTP. 12/12 under the −4.0 dBTP ceiling.**
Totals: 16-bit **109.2 MiB**, OGG **10.9 MiB** (9.99× smaller).

### Gain policy: reduction only, never an increase

`STG_Death` and `STG_Lose` get **0.00 dB** — they were already under the ceiling and
raising them would change the relative balance. That is a mastering decision and
belongs to the REAPER chain, not to this pass. The 11 dB RMS spread the generation
report flagged is therefore **deliberately untouched**.

---

## 4. How true peak was measured

**Method: exact bandlimited oversampling.** The half-spectrum of an unpadded `rfft`
is *copied* into a longer transform and multiplied by the oversampling factor L to
restore unity gain, then the peak of the reconstruction is taken. This is the
project's own corrected implementation, moved from `_staging\audio\measure_audio.py:85-107`.

- **Primary L = 16.** Not 4: `Audio\Generated\MANIFEST.md:148` records that a 4× grid
  was measured and found able to miss a true peak. A convergence sweep at
  4/8/16/32/64× on real material spans **0.0002 dB**.
- **Not sample peak.** The gap matters: `STG_Jumpscare` sample peak reads
  −0.00 dBFS but its true peak is **+0.28 dBTP**. `MUS_Chase_2` is the extreme case,
  0.53 dB of pure inter-sample overshoot. A sample-peak rule would have passed all
  12 files.
- **Not the 4× linear interpolation** in `.tools\audio\measure_wav.py:193-206`.

Deliberately *not* reproduced: the zero-padded variant in
`_staging\audio\gen_audio.py:67-93`, which `measure_audio.py:86-93` documents as
over-reporting by ~0.43 dB.

### Independent cross-check

ffmpeg `ebur128=peak=true` (ITU-R BS.1770-4) on all 12 delivered files:
**max |delta| = 0.040 dB**, and every non-zero delta is on a file where ffmpeg
printed one decimal (`−7.1` vs `−7.06`). Two unrelated implementations of the same
standard agreeing to within its print precision.

### Tool validation — `_build\_selfcheck.txt`, runs before any file is written

| Case | What it pins down |
|---|---|
| T-A | 24-bit sign extension, exact on 7 probes incl. `0x800000` (full-scale negative) and `0xFFFFFF` (−1 LSB). Probe reads **0.000000000 dBFS**, not the +6.02 dBFS the previous verifier produced. |
| T-B | Analytic true peak: 8 kHz (crest between samples, gap +1.25 dB), 200 Hz, 3 kHz at 90° phase. |
| T-B2 | Crest-offset sweep 0.00/0.10/0.25/0.40/0.50 sample. True peak reads −6.000 dBTP at every offset while the sample peak sags — a sample-peak meter fails this by up to 37 dB. |
| T-B3 | 997 Hz over 249.25 cycles — non-periodic, so it rings. **A test bug found here, not a tool bug:** the first version of this suite expected 0.00 dB gap and read +1.06 dB. |
| T-C | Chunked measurement == single-block transform, delta 0.00015 dB. |
| T-D | 4×…64× convergence on real music. |
| T-E | A −5.123 dB gain moves the reported peak by exactly −5.1230 dB. |
| T-F | 16-bit write/read round trip. |

**T-B3 is a real accuracy limit, recorded rather than hidden.** The interpolant
reconstructs a *circular* signal, so a discontinuity at a block edge Gibbs-rings.
997 Hz over 12000 samples holds 249.25 cycles, and because 997 is prime and
gcd(997, 48000) = 1, no usable window makes it periodic — EBU Tech 3341 test 1a is an
analogue/DAC measurement, not a DFT reconstruction. Mitigation: edges are **always**
excluded (8192 samples, ~171 ms, shrinking for short signals), and T-C proves the
result is independent of chunking.

---

## 5. Loops — 4 files, seam preserved

The four seamless loops are **byte-identical on first and last frame in the delivered
16-bit files.** Diff = `0.0` exactly, not "small".

| File | Loop point | First frame = last frame | Max abs diff | Crossfade region error |
|---|---|---|---|---|
| `MUS_Menu_Title.wav` | 76.000 s → wraps to 0.0 s | `[59, 49]` int16 | **0.0** | 1.474 LSB |
| `MUS_Ambient_Park.wav` | 86.000 s → wraps to 0.0 s | `[−433, −137]` int16 | **0.0** | 1.479 LSB |
| `MUS_Ambient_Factory.wav` | 86.000 s → wraps to 0.0 s | `[2677, 2639]` int16 | **0.0** | 1.490 LSB |
| `CS_FINALE_Escape_Dawn.wav` | 86.000 s → wraps to 0.0 s | `[1372, −4410]` int16 | **0.0** | 1.494 LSB |

Verified three independent ways: the tool's own float comparison, a raw `int16`
array comparison with no FFT and no dB arithmetic, and the source files' own
pre-existing property.

### Why the snap had to be re-applied

`postprocess.py:90` established the seam by snapping the final sample onto the first
(`looped[-1] = looped[0]`). **Dither destroys that**, because two independent noise
streams give the first and last frame different noise. Measured pre-snap
divergence: 7.88e-06 to 3.51e-05, i.e. under 1.1 LSB.

So after gain + dither, the same snap is re-applied — the exact inverse of the
operation that created it. The 4 s equal-power crossfade is untouched: the delivered
head matches the source head scaled by the applied gain to within **1.5 LSB**, which
is dither + rounding and nothing else.

**Not re-deriving the crossfade was a deliberate choice.** The requirement is seam
== 0.0, and re-running the wrap would have *changed* a verified artefact. Re-applying
the snap restores the same property by the same mechanism.

When you import these, set **looping on** in the SoundWave import dialog; the loop
point is the end of the file wrapping to sample 0, so `Loop Start = 0`,
`Loop Count = 0` (meaning "to end").

---

## 6. The lossy tier

### What was produced

`LOSSY_TIER_OGG\*.ogg` — 12 files, **122–239 kbps** (mean ≈ 158), stereo 48 kHz,
encoded with ffmpeg's native vorbis encoder in target-bitrate mode (`-b:a 192k`).
Not sample-exact CBR: the encoder lands 122–239 kbps depending on content.

Each was decoded back to 16-bit and re-measured. **All 12 stay under the ceiling**,
worst case `CS_MIDPOINT_Discovery` at −4.24 dBTP — a lossy codec did not push
anything back over −4.0.

### Engine-side implication — and a correction to the brief

**The `.ogg` files are NOT import sources.** `FWaveModInfo::IsFormatSupported()`
(`Audio.cpp:2216-2223`) accepts only `PCM`, `ADPCM`, `DVI_ADPCM`, `IEEE_FLOAT`,
`OODLE_WAVE`. Ogg Vorbis is not a `WAVE_INFO_FORMAT_*` tag at all. Handing `.ogg`
to the SoundWave importer will not work.

**The engine's lossy tier is produced at cook time, not by importing OGG.** The chain:

1. `BaseEngine.ini:1780` `+AllWaveFormats=OGG` — OGG is an available platform format.
2. `AudioDerivedData.cpp:210` — `FPCU::AppendHash(SoundWaveHash, TEXT("QLT"), InWave.GetCompressionQuality());`
   The quality value is hashed into the **DerivedDataCache key**.
3. `AudioFormatOgg.cpp:79-84` — `QualityInfo.Quality * 0.85 / 100.0` →
   `vorbis_encode_init_vbr(...)`, inside `FAudioFormatOgg::Cook()`.

So: **import `PCM16\*.wav` twice**, as two separate `SoundWave` assets, differing only
in the compression setting (tier 0 PCM; tier 1 OGG). Both cook from the same
lossless source, so they cannot drift apart. This confirms the brief's "two separate
imported assets, not a runtime setting", and the code shows *why* — the codec choice
and its quality are baked into the DDC key and the cooked payload.

`SoundWave.h:427` — "Platform agnostic compression quality. 1..100 with **1 being best
compression and 100 being best quality**. ADPCM and PCM sound asset compression types
**ignore this parameter**." Tier 0 PCM therefore ignores `CompressionQuality` entirely,
which is consistent with it being lossless.

### Do not copy the `LOSSY_TIER_OGG` numbers as an engine prediction

The engine uses **libvorbis**; these files were made by ffmpeg's **native** vorbis
encoder. Different encoders, different results. Treat the OGG set as an A/B reference
and a rough size guide only. Measured VBR q=0.85 in the same native encoder runs
31–53 kbps (`kbps_vbr_q085` in `_delivery.json`) — if the engine's libvorbis behaves
like ffmpeg's VBR rather than like `-b:a`, the real engine tier will be far smaller
than 192 kbps, and that is worth checking on a real cook before budgeting.

---

## 7. Reproduction

```
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\Audio\Music\_build\deliver_engine.py
```

Idempotent, and deterministic. Dither seeds are `crc32(filename)` + a fixed base
(`DITHER_SEED_BASE = 19790100`).

**Two runs, verified:**

| Tier | Result |
|---|---|
| `PCM16\*.wav` | **0 of 12 files differ.** All 12 SHA-256 identical across independent runs. |
| `LOSSY_TIER_OGG\*.ogg` | Audio payload **bit-identical** (verified by decoding two runs to PCM and comparing SHA-256). The container files differ in 80 bytes: offsets 14-17 and 22-25 of each Ogg page, i.e. the **random stream serial number** and its **CRC**, which ffmpeg's muxer generates per invocation. No audio information is affected. |

> A bug worth recording, because it was live for several runs before it was caught:
> the first version seeded dither from Python's `hash()`. That is **salted by
> `PYTHONHASHSEED`**, so it returned a different value in every process
> (`hash('MUS_Chase_2')` gave `2810140313620200246` and then
> `-5322956558582039446`) and the delivery was silently irreproducible. Replaced with
> `zlib.crc32`. A claim of reproducibility that was never hashed is not a claim.

Exit code 0 means every gate passed. Requires ffmpeg for the OGG tier only; if
ffmpeg is absent the 16-bit tier still completes and `ogg.ok` is `false` with the
reason recorded.

ffmpeg used: `C:\Program Files\Topaz Labs LLC\Topaz Video AI\ffmpeg.exe` (7.1). A
second copy exists at `C:\Users\Ignat\AppData\Local\CapCut\Apps\8.7.0.3685\ffmpeg.exe`
(20.5); neither has `libvorbis`, so both use the native vorbis encoder. Note
`-strict -2` must be passed as an **output** option — before `-i` it is ignored and
ffmpeg writes a 0-byte file while reporting "Experimental feature".
