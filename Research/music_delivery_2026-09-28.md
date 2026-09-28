# Music delivery — 2026-09-28

**Status: all three problems closed. 12/12 files are valid 48 kHz / 16-bit engine
assets, every file is at or below −4.5 dBTP, and the 4 seamless loops are still
byte-identical at the wrap.**

Manifest: [`Audio/Music/MUSIC_MANIFEST.md`](../Audio/Music/MUSIC_MANIFEST.md) ·
Evidence: `Audio/Music/_build/_delivery.json`, `_selfcheck.txt`
Tool: `Audio/Music/_build/deliver_engine.py`

Paths written by this pass, and nothing else:
`Audio/Music/PCM16/` (12 files) · `Audio/Music/LOSSY_TIER_OGG/` (12 files) ·
`Audio/Music/MUSIC_MANIFEST.md` · `Audio/Music/_build/` ·
`Research/music_delivery_2026-09-28.md`

**C++ sources, the UE editor, `Config/`, `Audio\Voice\`, `Audio\Voice_Upgrade\`,
`Audio\Rendered\`, `Audio\Raw\`, `Audio\REAPER\` and the 49 SFX in
`Audio\Generated\` were not modified.** The 24-bit masters in `Audio\Music\` were read
and re-verified but **not written** — sizes and `LastWriteTime` are unchanged.

---

## 1. The three problems, closed

| # | Problem | Outcome |
|---|---|---|
| 1 | 24-bit rejected by the engine | 12 × 16-bit / 48 kHz / stereo PCM delivered to `PCM16\`, and **the premise is partly wrong — see §5** |
| 2 | Level violation | Every file ≤ **−4.5 dBTP**; ceiling is −4.0, so 0.5 dB of margin. Worst case `MUS_Chase_2` **+0.53 → −4.50 dBTP** (−5.03 dB) |
| 3 | Mastering ownership | Only format and gain staging touched. **No EQ, no compression, no limiter, no loudness normalisation.** The REAPER chain is untouched and still owns mastering |

**True peak, not sample peak.** Method: exact bandlimited oversampling at **16×**,
the project's own corrected implementation moved from
`_staging/audio/measure_audio.py:85-107`. Cross-checked against ffmpeg
`ebur128=peak=true` (ITU-R BS.1770-4) on all 12 delivered files:
**max |delta| = 0.040 dB**, every non-zero delta explained by ffmpeg printing one
decimal.

The distinction is load-bearing, not pedantry. Sample peak says 12 of 12 files are
under 0 dBFS; true peak says **5 are at or above 0 dBTP and one is above full scale**:

| File | Sample peak | True peak | Inter-sample overshoot |
|---|---|---|---|
| `STG_Jumpscare` | −0.00 dBFS | **+0.28 dBTP** | 0.28 dB |
| `CS_INTRO_Arrival` | −0.00 dBFS | **+0.01 dBTP** | 0.01 dB |
| `CS_MIDPOINT_Discovery` | −0.00 dBFS | **+0.01 dBTP** | 0.01 dB |
| `MUS_Chase_1` | −0.00 dBFS | **+0.03 dBTP** | 0.03 dB |
| `MUS_Chase_2` | −0.00 dBFS | **+0.53 dBTP** | **0.53 dB** |

---

## 2. Per-file result

Full table with RMS, byte sizes and OGG figures is in `MUSIC_MANIFEST.md` §3.

| File | Delivered | TP before | TP after | Gain | Seam |
|---|---|---|---|---|---|
| `MUS_Chase_2` | 48000/16/2 | **+0.53** | **−4.50** | −5.03 | n/a |
| `STG_Jumpscare` | 48000/16/2 | **+0.28** | **−4.50** | −4.78 | n/a |
| `MUS_Chase_1` | 48000/16/2 | **+0.03** | **−4.50** | −4.53 | n/a |
| `CS_INTRO_Arrival` | 48000/16/2 | **+0.01** | **−4.50** | −4.51 | n/a |
| `CS_MIDPOINT_Discovery` | 48000/16/2 | **+0.01** | **−4.50** | −4.51 | n/a |
| `MUS_Ambient_Factory` | 48000/16/2 | −0.03 | **−4.50** | −4.47 | **0.0 exact** |
| `CS_FINALE_Escape_Dawn` | 48000/16/2 | −0.88 | **−4.50** | −3.62 | **0.0 exact** |
| `MUS_Menu_Title` | 48000/16/2 | −0.24 | **−4.50** | −4.26 | **0.0 exact** |
| `MUS_Ambient_Park` | 48000/16/2 | −1.12 | **−4.50** | −3.38 | **0.0 exact** |
| `STG_Win_Dawn` | 48000/16/2 | −3.92 | **−4.50** | −0.58 | n/a |
| `STG_Death` | 48000/16/2 | −13.27 | **−13.27** | **0.00** | n/a |
| `STG_Lose` | 48000/16/2 | −7.06 | **−7.06** | **0.00** | n/a |

`STG_Death` and `STG_Lose` get **no gain** — they were already under the ceiling.
Gain is reduction-only by design: raising a quiet file would change the relative
balance, which is a mastering decision belonging to the REAPER chain. The 11 dB RMS
spread the generation report flagged is therefore deliberately preserved.

Dither: **TPDF, ±1 LSB, applied before quantisation**, fixed seed per filename. The
24 → 16 reduction makes it near-inaudible on its own, but the ambience beds drop to
near-silence between events, which is exactly where undithered truncation buzzes.

---

## 3. The 4 loops are still seamless

**First and last frame byte-identical in all four delivered files. Diff = `0.0`.**

| File | Loop point | First = last frame (int16) | Max abs diff | Crossfade err |
|---|---|---|---|---|
| `MUS_Menu_Title` | 76.000 s → 0.0 s | `[59, 49]` | **0.0** | 1.474 LSB |
| `MUS_Ambient_Park` | 86.000 s → 0.0 s | `[−433, −137]` | **0.0** | 1.479 LSB |
| `MUS_Ambient_Factory` | 86.000 s → 0.0 s | `[2677, 2639]` | **0.0** | 1.490 LSB |
| `CS_FINALE_Escape_Dawn` | 86.000 s → 0.0 s | `[1372, −4410]` | **0.0** | 1.494 LSB |

### Why the crossfade had to be re-applied — and why it did not need rebuilding

`postprocess.py:90` created the seam by snapping the final sample onto the first:
`looped[-1] = looped[0]`. **Dither destroys exactly that property**, because two
independent noise streams leave different noise on the first and last frame.
Measured divergence before repair: **7.88e-06 to 3.51e-05**, under 1.1 LSB.

So after gain + dither the same snap is re-applied. It is the precise inverse of the
operation that created the seam, and it restores the same property by the same
mechanism.

**The 4 s equal-power crossfade itself was not re-derived, and that was the right
call.** The requirement is seam == 0.0, and the crossfade was already verified.
Re-running `wrap_loop` would have *changed* a known-good artefact to satisfy a
criterion it already met. Instead the crossfade is shown to be intact: the delivered
head matches the source head scaled by the applied gain to within **1.5 LSB**,
which is dither plus rounding and nothing else. Frame counts are unchanged
(3 648 000 and 4 128 000), so the loop points are still 76.0 s and 86.0 s.

Verified three ways: the tool's float comparison, a raw `int16` comparison with no
FFT and no dB arithmetic, and the source masters' own pre-existing property.

On import, enable **looping**. Loop point is end-of-file → sample 0, so
`Loop Start = 0`, `Loop Count = 0`.

---

## 4. The lossy tier, and the engine-side implication

### Produced

`LOSSY_TIER_OGG\*.ogg` — 12 files, **122–239 kbps** (mean ≈ 158), stereo 48 kHz,
ffmpeg native vorbis, target-bitrate mode `-b:a 192k`. 10.9 MiB against 109.2 MiB
of PCM16 — **9.99× smaller**.

Each was decoded back to 16-bit and re-measured: **all 12 stay under the ceiling**,
worst `CS_MIDPOINT_Discovery` at −4.24 dBTP. A lossy codec did not push anything back
over −4.0, which is worth knowing rather than assuming.

### The brief's framing needs one correction, and it is important

**The `.ogg` files cannot be imported.** `FWaveModInfo::IsFormatSupported()`
(`Engine/Source/Runtime/Engine/Private/Audio.cpp:2216-2223`) accepts only `PCM`,
`ADPCM`, `DVI_ADPCM`, `IEEE_FLOAT`, `OODLE_WAVE`. Ogg Vorbis is not a
`WAVE_INFO_FORMAT_*` tag at all. Handing an `.ogg` to the SoundWave importer will
fail, not import.

**The engine's lossy tier is made at cook time, from the WAV.** The chain, with lines:

1. `Engine/Config/BaseEngine.ini:1780` — `+AllWaveFormats=OGG`.
2. `Engine/Source/Runtime/Engine/Private/AudioDerivedData.cpp:210` —
   `FPCU::AppendHash(SoundWaveHash, TEXT("QLT"), InWave.GetCompressionQuality());`
   The quality value is hashed into the **DerivedDataCache key**.
3. `Engine/Source/Developer/AudioFormatOgg/Private/AudioFormatOgg.cpp:79-84` —
   `QualityInfo.Quality * VORBIS_QUALITY_MODIFIER / 100.0f` (0.85) →
   `vorbis_encode_init_vbr(...)`, inside `FAudioFormatOgg::Cook()`.
4. `Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:427-429` — the property
   itself: *"Platform agnostic compression quality. 1..100 with 1 being best
   compression and 100 being best quality. ADPCM and PCM sound asset compression
   types ignore this parameter."*

**So: import `PCM16\*.wav` twice, as two separate `SoundWave` assets, differing only
in the compression setting.** This confirms the brief's conclusion — two separate
imported assets, not a runtime setting — and the code shows exactly why: codec and
quality are baked into the DDC key and the cooked payload. Tier 0 PCM ignores
`CompressionQuality` entirely, consistent with being lossless.

### Do not use the OGG sizes as an engine prediction

The engine uses **libvorbis**. These files were made by ffmpeg's **native** vorbis
encoder — neither ffmpeg on this machine has `libvorbis`. Different encoder,
different result. Treat the set as an A/B reference and a rough size guide.

Worth checking on a real cook: ffmpeg native at VBR q=0.85 (the encoder-side analogue
of `CompressionQuality = 100`) yields only **31–53 kbps** on this material
(`kbps_vbr_q085` in `_delivery.json`). If the engine's libvorbis behaves like ffmpeg
VBR rather than like `-b:a`, the real engine tier will be far below 192 kbps. Budget
from a real cook, not from these files.

---

## 5. Findings that correct the brief or the existing docs

**a) "The engine REJECTS 24-bit" — not a hard failure on this machine.**
`SoundFactory.cpp:392` does require 16-bit, but the `else` branch is guarded by
`WITH_SNDFILE_IO`, and on Win64 that is **1**
(`AudioEditor.Build.cs:97`). So `SoundFactory.cpp:394-411` runs
`Audio::SoundFileUtils::ConvertAudioToWav` and converts 24 → 16 at import.
The hard error `"Only 16 bit WAV source files are supported on this editor platform."`
(`SoundFactory.cpp:419`) only fires in the `WITH_SNDFILE_IO = 0` build.

24-bit was therefore never an import *blocker* — it was an **uncontrolled** one: the
conversion would happen inside libsndfile rather than at a declared, measured,
reproducible point, and it is not recorded in the asset's provenance. Delivering
16-bit is still correct and matches the project's declared contract
(`DefaultEngine.ini:616`), but the reason is control, not capability.

**b) `DefaultEngine.ini:622` has the `CompressionQuality` scale backwards.**
The comment says *"1 = BEST QUALITY"*. `SoundWave.h:427` says *"1 being best
compression and 100 being best quality."* They are opposite. Anyone following the
config comment will set the worst possible value. I do not own `Config/` and did not
change it; **this should be corrected.**

**c) "10 of 12 cues sit at or above 0 dBTP" is not what the files measure.**
Measured: **5 of 12** are at or above 0 dBTP (§1). The companion figure in the same
sentence is correct — exactly **5** files have samples within 1 LSB of full scale
(`CS_MIDPOINT_Discovery` has 7, the other four have 1 each), and **0** samples in all
12 files sit at the full-scale code `0x800000`. The generation report's own wording
also says "Four files" while listing five. The 10 appears to be a count of files
*reading* `−0.00` in a 2-decimal table, which is a different thing from being at or
above 0 dBTP.

**d) A 24-bit "samples ≥ 0 dBFS" probe is vacuous.** Full scale in 24-bit is exactly
1.0, reachable only by code `0x800000`, so such a count is 0 by construction. The
useful figure is samples within 1 LSB of full scale, which is what (c) reports.

---

## 6. Validation — how the measurement was trusted

`selfcheck()` runs **before anything is written** and aborts the whole delivery on
failure. It did catch two real problems, both recorded rather than quietly fixed.

| Case | Result |
|---|---|
| **T-A** 24-bit sign extension | **Exact** on 7 probes including `0x800000` (full-scale negative) and `0xFFFFFF` (−1 LSB). Probe peak reads **0.000000000 dBFS** — the previous verifier's bug class (zero-extending bit 23) is specifically ruled out |
| **T-B** analytic true peak | 8 kHz gap +1.249 dB (want +1.25); 200 Hz and 3 kHz at 90° phase both gap 0.000 |
| **T-B2** crest-offset sweep | Offsets 0.00/0.10/0.25/0.40/0.50 sample all read **−6.000 dBTP** while the sample peak sags. A sample-peak meter fails this by up to 37 dB |
| **T-B3** 997 Hz, non-periodic | **Caught a bug in my own test, not the tool** — see below |
| **T-C** chunked == single-block | Delta **0.00015 dB** over 8 blocks |
| **T-D** 4×…64× convergence | Spread **0.0002 dB** on real music |
| **T-E** gain arithmetic | −5.123 dB applied → reported peak moved by −5.1230 dB |
| **T-F** 16-bit round trip | Pass |

**T-B3 is worth keeping.** The first version of this suite asserted 997 Hz
(EBU Tech 3341 test 1a) at −6.00 dBFS should show 0.00 dB inter-sample gap. It read
**+1.06 dB**, and the tool looked wrong. The tool was right and the *test* was wrong:
12 000 samples at 997 Hz is **249.25 cycles**, so the transform's periodic extension
has a 0.25-cycle step and the bandlimited interpolant Gibbs-rings. Since 997 is
prime and gcd(997, 48000) = 1, the smallest periodic window is **47 856 000 samples
(997 s)** — 997 Hz is simply not DFT-reproducible, and EBU 3341 test 1a is an
analogue/DAC measurement.

The fix made the tool better, not just the test: **block edges are now always
excluded** (8192 samples ≈ 171 ms, shrinking for short signals), not only when
chunking. T-C then proves the answer is independent of chunking.

**Regression against the previous lane.** My sample-peak and RMS figures reproduce
`music_generation_2026-09-28.md` §2 **exactly on all 12 files** (peaks
−0.89/−0.00/−0.00/−0.03/−1.12/−0.00/−0.00/−0.35/−13.28/−0.00/−7.06/−3.92; RMS
−18.72/−17.54/−18.83/−17.63/−24.07/−16.36/−17.94/−17.59/−28.06/−22.64/−28.17/−24.81).
Independent agreement, plus the brief's own +0.53 dBTP worst case, which my tool
reproduced to 0.01 dB. Three unrelated measurements converging on one number is why
the true-peak figures are worth quoting.

**A third, independent check** via the project's own stdlib-only
`.tools/audio/measure_wav.py` on `PCM16\MUS_Chase_2.wav`: 48000 Hz, 16-bit, 2ch,
block align 4, 60.0000 s, `RIFF size ok: True`, sample peak −5.026 dBFS (matching the
applied gain exactly), integrated −20.98 LUFS, LRA 16.82 LU.

**Gates, all PASS, exit code 0:** all ≤ −4.0 dBTP · 4 loops seam 0.0 exact ·
measured==predicted gain within 0.0010 dB · engine import gate PCM/16/48k/stereo
×12 · OGG encoded 12/12 · OGG decoded under ceiling · ffmpeg cross-check 0.040 dB.

**Determinism, verified by two full runs:** `PCM16` **0 of 12 SHA-256 differ**.
A first attempt seeded dither from Python's `hash()`, which is **salted by
`PYTHONHASHSEED`** and returned `2810140313620200246` then `-5322956558582039446`
for the same filename — so the delivery was silently irreproducible for several runs
before it was caught and replaced with `zlib.crc32`. The OGG files differ in 80
bytes per run: offsets 14-17 and 22-25 of each Ogg page, the random **stream serial
number** and its **CRC**, which ffmpeg's muxer generates per invocation. The audio
payload is bit-identical — confirmed by decoding two runs to PCM and comparing
SHA-256.

---

## 7. What was not done, and what is still open

**Not done, by design.** No REAPER chain work — the Halo preset blocker is not mine
and this pass does not attempt it. No EQ, compression, limiting or loudness
normalisation. No REAPER/Gullfoss/Pro-L 2 anything. No changes to
`AUDIO_SOURCES.md` (12 rows still owed there, §7.3 of the generation report), to
`Content\`, or to the editor. No C++ changes. **Musical quality remains
UNVERIFIED** — nothing has been listened to, and nothing in this pass makes it more
or less likely.

**Cannot be verified here, and why.** The files have not been imported into the
editor — the editor is out of scope for this lane, and PIE has never run on this
machine at all (`AGENTS.md` §4). So "the engine accepts these" is established from
source (`SoundFactory.cpp:392`, `:426`, `Audio.cpp:2216-2223`) and from the container
gate asserted on the delivered bytes, **not** from a successful import. That step
needs one manual import of `PCM16\MUS_Menu_Title.wav`.

**Open items for the owner.**

1. **Correct `DefaultEngine.ini:622`** — the `CompressionQuality` scale is inverted
   versus `SoundWave.h:427`. Not my file; not changed.
2. **Decide the lossy tier properly.** Import `PCM16\*.wav` a second time as a
   separate asset with an OGG compression setting, then measure a real cook before
   budgeting. Do not import the `.ogg` files.
3. **Import only `PCM16\`, never the parent folder** — a recursive import of
   `Audio\Music\` will pick up the 24-bit masters.
4. **Nobody has listened to these.** That is still the top blocker, and
   `MUS_Menu_Title` plus the `Chase_1`→`Chase_2` pair remain the first-listen
   targets. `STG_Jumpscare` is 5.120 s rather than the 4 s requested — trim if not
   wanted.
5. **The two cutscene bed names are invented** from `GDD.md` §11 one-liners, not
   authored cue names. Rename when the cutscenes are actually authored.
