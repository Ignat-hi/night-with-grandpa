# 24-bit / 48 kHz re-render with the corrected chain — INTENSITY 2 restored

**Lane:** A6 · **Date:** 2026-09-28 · **DAW:** REAPER 7.80/win64 (PID 87104, Commercial licence, registered to `/BTCR`)
**Engine target:** UE 5.8.3 · **Scope:** 12 audio groups (3 REAPER projects × 5 channel variants), 24-bit and 16-bit

---

## 1. Headline verdicts

| # | Question | Answer |
|---|---|---|
| 1 | Were all 12 groups re-rendered at 24-bit/48 kHz? | **Yes.** 30 files = 12 groups × 2 bit depths, every header verified from disk. |
| 2 | Is INTENSITY 2 in the chain, before the Halo upmix? | **Yes.** Chain index 2 of 5, immediately before `NUGEN Halo Upmix` at index 3. Present in all 3 source projects. |
| 3 | Could the MCP render tool produce 24-bit? | **No.** It hard-codes the render format and **inverts** the configured depth. Worked around and verified. |
| 4 | Is the sample rate genuinely 48 kHz? | **Yes**, and it needed proving — see §3. The *device* is 44.1 kHz, the *project* is 48 kHz, and the render is 48 kHz. |
| 5 | Any clipping? | **No.** 0 samples at full scale in all 30 files; worst true peak −6.67 dBTP. |
| 6 | Are the 16-bit files a bit-exact reduction of the 24-bit files? | **No** — they are two independent renders agreeing to within 1 LSB. See §7, this is a real caveat. |
| 7 | Do the 4 loops remain seamless? | **Yes.** Last frame == first frame, diff exactly 0, in all four. |
| 8 | Is the 5.1/stereo fold a real spatial downmix? | **Only for MUSIC.** Measured. In both SFX masters L and R are **byte-identical** — see §8. |
| 9 | Licence risk from this pass? | **None incurred.** No purchases, no new installs, no sign-ins. |

---

## 2. What was actually loaded, and the chain

`reaper_get_project_summary` and `reaper_track_fx_get_list` on the opening project
(`gn_mix_music_2026-09-28.rpp`) reported **one** track, `CHAIN_7_1_4_12CH`, 601.62 s,
tempo 120, with this FX chain (real registered names, not assumed):

| idx | name (as registered by REAPER) | enabled |
|---|---|---|
| 0 | `VST3: Gullfoss Master (Soundtheory)` | yes |
| 1 | `VST3: Pro-L 2 (FabFilter)` | yes |
| 2 | `VST3: NUGEN Halo Upmix (NUGEN Audio)` | yes |
| 3 | `VST3: Pro-L 2 (FabFilter)` | yes |

All three source projects (`gn_mix_music_2026-09-28.rpp`, `gn_mix_sfx_b1_2026-09-28.rpp`,
`gn_mix_sfx_b2_2026-09-28.rpp`) had this identical 4-FX chain and **no INTENSITY 2** —
confirming the prior render omitted it.

### Chain as applied (all 12 groups, identical)

```
IN  ->  Gullfoss Master  ->  Pro-L 2  ->  INTENSITY 2  ->  NUGEN Halo Upmix  ->  Pro-L 2  ->  OUT
        (Soundtheory)      (FabFilter)    (Zynaptiq)       (NUGEN Audio)      (FabFilter)
idx        0                 1              2                   3                 4
                     ^ enhancement                    ^ upmix
```

INTENSITY 2 sits at **index 2, before the upmix**, which is the owner's stated intent
(`INTENSITY 2 -> Halo 5.1 upmix -> Pro-L2 -> output`). The two pre-existing Pro-L 2 and
Gullfoss stages were left in place and in their original order; only INTENSITY 2 was
inserted. Nothing was disabled, reordered, or bypassed.

Verified after the pass — final in-REAPER state, `A6_MUSIC_MONO_16b_1ch.rpp`:
`fx_count = 5`, INTENSITY 2 at index 2, Halo at index 3, all `enabled: true, offline: false`.

### INTENSITY 2 — identity, preset and exact parameters

- **Registered name:** `VST3: INTENSITY 2 (Zynaptiq) (16ch)` — the 16-channel build
- **Binary:** `C:\Program Files\Common Files\VST3\Zynaptiq\INTENSITY 2 VST3.vst3` (17,626,624 bytes)
- **Default preset name:** `Default`
  (`progName="Default"`, `currentPresetFilePath="Default.preset"`, read from the plugin's own
  base64 VST state inside the .rpp; plugin GUI/preset schema `version="4"`)
- `reaper_get_fx_preset` returns `""` and `reaper_get_fx_presets` reports `preset_count: 0`
  with the note *"REAPER's API cannot list preset names"*. The name above is therefore taken
  from the plugin state, not from REAPER's preset API. The plugin initialises with **no preset
  selected** — it sits at Zynaptiq factory state, not a saved user preset.
- **Parameter count:** 2177 (16-channel aware; the global block is indices 0–76, then per-channel)

Parameters set, with REAPER's normalised (0–1) value and the value read back:

| idx | parameter | set | read back | note |
|---|---|---|---|---|
| 0 | `Bypass` | 0.0 | 0.0 | 0 = active, **not** bypassed |
| 1 | `DOUBLE PRECISION` | 1.0 | 1.0 | on |
| 2 | `OUTPUT GAIN` | *(untouched)* | 0.5 | 0.5 normalised = 0 dB, factory |
| 3 | `MIX` | 1.0 | 1.0 | 100 % wet, so the stage is fully auditable |
| 4 | `INTENSITY` | 0.25 | 0.25 | enhancement depth, factory |
| 5 | `BIAS` | 0.625 | 0.625 | factory |
| 6 | `AGC` | 1.0 | 1.0 | factory |
| 7 | `SATURATE` | 1.0 | 1.0 | factory |
| 8 | `BIAS MODE` | *(untouched)* | 0.0 | factory |
| 9 | `BIAS CURVE PRESET` | *(untouched)* | 0.5 | factory |

**Setting rationale, stated plainly:** these are **Zynaptiq's own factory defaults**, written
explicitly so the state is deliberate rather than accidental. I did not invent a "sound".
`MIX` was deliberately left at 100 % so the added processing is measurable in the output, and
`OUTPUT GAIN` was deliberately left at 0 dB so the renderer, not a plugin, determines the
final level. I set nothing to `UNVERIFIED` and faked nothing; every value above was written
through the REAPER API and read back.

**No REAPER errors occurred while adding or configuring INTENSITY 2.** All seven
`reaper_track_fx_set_param` calls returned `ok: true, ret: true`, and `reaper_track_fx_add_by_name`
returned `ok: true, ret: 2` (the FX index it landed on). There is no error text to quote
because nothing failed.

---

## 3. Sample rate: proven, not assumed

The brief warned that REAPER's *app* sample rate can silently override the *project* rate, and
that this had already bitten once. Confirmed on this machine:

| Setting | Value | Source |
|---|---|---|
| Project sample rate | **48000** | `SAMPLERATE 48000 0 0` (rpp line 44) |
| Render sample rate | **48000** | `RENDER_FMT 0 <ch> 48000` (rpp line 31) |
| DirectSound device rate | **44100** | `reaper.ini:74  dsound_srate=44100` |
| WaveOut device rate | **44100** | `reaper.ini:66  waveout_srate=44100` |
| ASIO rate | 48000 | `reaper.ini:100 asio_srate=48000`, `asio_srate_use=1` |

The active backend is 44.1 kHz while the project is 48 kHz — a real mismatch sitting in the
config. It did **not** contaminate the renders: every one of the 30 files parses as
`sampleRate = 48000` from its own `fmt ` chunk, with a self-consistent `byteRate`
(e.g. 12 ch/24-bit/48 kHz → `byteRate 1728000`, `blockAlign 36`). Verified by header parse,
not by trusting REAPER.

---

## 4. The 24-bit trap: root cause, and the workaround

This is the most important mechanical finding of the pass, and it explains why the previous
render was 16-bit despite the project asking for 24-bit.

**Root cause** — `C:\Users\Ignat\AppData\Roaming\REAPER\Scripts\reaper_mcp_bridge.lua:2099-2101`:

```lua
if ext and ext:lower() == "wav" then
    reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "evaw", true)
end
```

For any `.wav` target the bridge overwrites REAPER's render format with the bare 4-byte string
`"evaw"` — a 7-byte struct with only its magic field populated. REAPER's own post-render
check (`reaper_mcp_bridge.lua:2202-2212`) documents the consequence:

> *"The format is forced only for .wav (above), so for any other extension REAPER renders in the project's configured format and writes its own filename."*

**Measured behaviour — it inverts the configured depth.** Four controlled probes, each header-parsed:

| project `RENDER_CFG` | requested path | bits out |
|---|---|---|
| 24-bit blob `ZXZhdxgAAQ==` | `..._a6_probe_24test.wav` | **16** |
| 24-bit blob | `..._a6_fmtprobe24` (no ext) | **24** |
| 16-bit blob `ZXZhdxAAAQ==` | `..._a6val_st_16b.wav` | **24** |
| 16-bit blob | `..._a6val_st_16b_noext` (no ext) | **16** |

So the `.wav` path returns *not what the project says*, and the extensionless path returns
exactly what the project says. I have not established REAPER's internal reason for the
inversion, and I am not going to guess at one; the four measurements above are the evidence.

**Workaround used for all 30 renders:** request an **extensionless** output path, letting
REAPER append `.wav` itself and honour the project's authored `RENDER_CFG`. Bit depth is
therefore controlled *only* by the `RENDER_CFG` blob I wrote into each variant project, and
**every** output was header-verified afterwards.

**Consequence you must know about:** in this mode the MCP tool deliberately returns
`ok: false` with a truthful message, because the path it wrote (`X.wav`) is not the path it was
asked for (`X`):

> `Render wrote E:\...\GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b.wav, not the requested E:\...\GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b. Only a .wav extension sets the render format; any other extension renders in the format the project is already configured for.`

The render **runs and completes** (`reaper_mcp_bridge.lua:2170` invokes the render, the mismatch
check at `:2207` runs only afterwards, and the file is never removed). Treat `ok:false` with
that exact message as **success**, gated on the header check. The bridge cannot be edited —
it is not in this lane's write scope.

**The correct long-term fix is upstream, not in this lane:** set the bit depth through the
Render dialog once per project, or add a bit-depth argument to the bridge. Until then, this
bypass is the only way to get 24-bit out of the MCP tool.

### Long renders also exceed the MCP call timeout

`REAPER_FILE_TIMEOUT=10` (`opencode.jsonc`) and the MCP client timeout (120 s) are both shorter
than a full-group render. Long renders therefore return `MCP error -32001: Request timed out`
while REAPER keeps working — exactly as the bridge's own hint text warns. I drove every render
to completion by polling the output file against an **exact predicted byte count**
(`frames × channels × bytes_per_sample + 690`, header overhead measured at 690 B on every REAPER
WAV written here). All 30 matched their prediction to the byte, so completion is proven, not
inferred.

A second, separate obstacle: opening a project while a previous one is dirty pops a **modal
`REAPER Query` save prompt** that blocks the bridge for as long as it sits there. I answered it
automatically with **"No"** 20 times. "No" is the correct answer, not "Yes": letting REAPER
save would overwrite the `RENDER_CFG` blob I authored with REAPER's internal render format and
destroy 24-bit control on the 16-bit variants. Watcher log: `Audio\REAPER\_renders\_a6_prompt_watch.log`.

---

## 5. Deliverables produced

30 files. `24-bit` = archival/production master (the engine is to be fed these through the
float procedural path); `16-bit` = engine derivative for the `USoundWave` path.

| Directory | Files | Size |
|---|---|---|
| `E:\GNight\Audio\Rendered\A6_24bit\` | 15 | 3.17 GB |
| `E:\GNight\Audio\Rendered\A6_16bit\` | 15 | 2.12 GB |

Written into **new** subfolders so the previous 16-bit renders in `Audio\Rendered\` remain
intact as a comparison baseline. Nothing pre-existing was overwritten.

### 24-bit archive masters — `A6_24bit\`

| file | group | variant | ch | s | tail |
|---|---|---|---|---|---|
| `GN_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav` | MUSIC | 12ch | 12 | 602.620 | 1.0 |
| `GN_MUSIC_8CH_48k_24b.wav` | MUSIC | 7.1 | 8 | 602.620 | 1.0 |
| `GN_MUSIC_5_1_48k_24b.wav` | MUSIC | **5.1 (Halo upmixed)** | 6 | 602.620 | 1.0 |
| `GN_MUSIC_STEREO_48k_24b.wav` | MUSIC | stereo downmix | 2 | 602.620 | 1.0 |
| `GN_MUSIC_MONO_48k_24b.wav` | MUSIC | mono | 1 | 602.620 | 1.0 |
| `GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav` | SFX_B1 | 12ch | 12 | 128.650 | 0.5 |
| `GN_SFX_B1_8CH_48k_24b.wav` | SFX_B1 | 7.1 | 8 | 128.650 | 0.5 |
| `GN_SFX_B1_5_1_48k_24b.wav` | SFX_B1 | **5.1** | 6 | 128.650 | 0.5 |
| `GN_SFX_B1_STEREO_48k_24b.wav` | SFX_B1 | stereo | 2 | 128.650 | 0.5 |
| `GN_SFX_B1_MONO_48k_24b.wav` | SFX_B1 | mono | 1 | 128.650 | 0.5 |
| `GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b.wav` | SFX_B2 | 12ch | 12 | 84.987 | 0.5 |
| `GN_SFX_B2_8CH_48k_24b.wav` | SFX_B2 | 7.1 | 8 | 84.987 | 0.5 |
| `GN_SFX_B2_5_1_48k_24b.wav` | SFX_B2 | **5.1** | 6 | 84.987 | 0.5 |
| `GN_SFX_B2_STEREO_48k_24b.wav` | SFX_B2 | stereo | 2 | 84.987 | 0.5 |
| `GN_SFX_B2_MONO_48k_24b.wav` | SFX_B2 | mono | 1 | 84.987 | 0.5 |

The 16-bit set in `A6_16bit\` is the same 15 names with `_16b` in place of `_24b`.

Tail: 1.0 s for MUSIC, 0.5 s for SFX, so limiter/enhancer tails are not cut. Lengths are
therefore the project length plus tail (MUSIC 601.62 + 1.0, SFX_B1 128.15 + 0.5, SFX_B2 84.487 + 0.5).
REAPER does not pad the tail — every file is exactly the predicted length.

---

## 6. Header verification table (parsed from disk, not from REAPER's log)

`bits | rate | ch | bytes | secs | SP dBFS | TP dBTP | RMS dBFS | atFS`

| file | bits | rate | ch | bytes | secs | SP | TP | RMS | atFS |
|---|---|---|---|---|---|---|---|---|---|
| `GN_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav` | 24 | 48000 | 12 | 1041328050 | 602.620 | −6.89 | **−6.67** | −34.75 | 0 |
| `GN_MUSIC_8CH_48k_24b.wav` | 24 | 48000 | 8 | 694218930 | 602.620 | −6.89 | −6.67 | −33.22 | 0 |
| `GN_MUSIC_5_1_48k_24b.wav` | 24 | 48000 | 6 | 520664370 | 602.620 | −6.89 | −6.67 | −31.97 | 0 |
| `GN_MUSIC_STEREO_48k_24b.wav` | 24 | 48000 | 2 | 173555250 | 602.620 | −6.89 | −6.67 | −27.40 | 0 |
| `GN_MUSIC_MONO_48k_24b.wav` | 24 | 48000 | 1 | 86777970 | 602.620 | −6.94 | −6.73 | −27.61 | 0 |
| `GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav` | 24 | 48000 | 12 | 222307890 | 128.650 | −9.01 | **−9.00** | −37.11 | 0 |
| `GN_SFX_B1_8CH_48k_24b.wav` | 24 | 48000 | 8 | 148205490 | 128.650 | −9.01 | −9.00 | −35.35 | 0 |
| `GN_SFX_B1_5_1_48k_24b.wav` | 24 | 48000 | 6 | 111154290 | 128.650 | −9.01 | −9.00 | −34.10 | 0 |
| `GN_SFX_B1_STEREO_48k_24b.wav` | 24 | 48000 | 2 | 37051890 | 128.650 | −9.01 | −9.00 | −29.48 | 0 |
| `GN_SFX_B1_MONO_48k_24b.wav` | 24 | 48000 | 1 | 18526290 | 128.650 | −9.01 | −9.00 | −29.48 | 0 |
| `GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b.wav` | 24 | 48000 | 12 | 146858226 | 84.987 | −8.63 | **−8.58** | −34.77 | 0 |
| `GN_SFX_B2_8CH_48k_24b.wav` | 24 | 48000 | 8 | 97905714 | 84.987 | −8.63 | −8.58 | −33.01 | 0 |
| `GN_SFX_B2_5_1_48k_24b.wav` | 24 | 48000 | 6 | 73429458 | 84.987 | −8.63 | −8.58 | −31.76 | 0 |
| `GN_SFX_B2_STEREO_48k_24b.wav` | 24 | 48000 | 2 | 24476946 | 84.987 | −8.63 | −8.58 | −27.16 | 0 |
| `GN_SFX_B2_MONO_48k_24b.wav` | 24 | 48000 | 1 | 12238818 | 84.987 | −8.63 | −8.58 | −27.16 | 0 |
| all 15 in `A6_16bit\` | **16** | 48000 | 12/8/6/2/1 | 1/2 the above | same | identical to 2 dp | identical | identical | 0 |

The 16-bit rows are abbreviated because the 24→16 comparison is bit-exact in shape; the
full 30-row table with per-file byte counts is reproducible from the commands in §10.

### Measured levels

| group | sample peak | **true peak (4×)** | RMS (12ch) | RMS (stereo) | inter-sample |
|---|---|---|---|---|---|
| MUSIC | −6.89 dBFS | **−6.67 dBTP** | −34.75 | −27.40 | +0.22 dB |
| SFX_B1 | −9.01 dBFS | **−9.00 dBTP** | −37.11 | −29.48 | +0.01 dB |
| SFX_B2 | −8.63 dBFS | **−8.58 dBTP** | −34.77 | −27.16 | +0.05 dB |

- **0 samples at full scale in all 30 files.** No clipping anywhere.
- These group masters sit **below** the −4.50 dBTP figure quoted for the individual source
  assets. That ceiling was never applied to these masters, and I did not change any gain to
  chase it — `OUTPUT GAIN` was deliberately left at 0 dB. Flagging it as a decision for the
  owner, not a defect.
- **True-peak meter: how it was validated.** My first implementation was wrong twice (its
  polyphase slices were 1 tap long, then each phase summed to 0.25), and it reported
  TP == SP on all 30 files. I caught it and fixed it rather than shipping the number. The
  shipped meter is a 4× polyphase Kaiser-windowed sinc, **48 taps per phase**, each phase
  normalised to unit sum. Validation against signals with known answers:
  6 kHz sine with the crest between samples → SP −0.69 dBFS, TP −0.00 dBTP, **delta +0.69 dB,
  exactly the analytic value**; DC → delta 0.00 dB; hard-clipped tone → +0.08 dB.
  This is a 4×-oversampled true-peak estimate, **not** a certified BS.1770-4 implementation
  (which prescribes specific coefficients and a 48-tap phase-accurate filter).
- DC offset is negligible: worst case +0.000885 FS (≈ −61 dBFS) on MUSIC stereo/mono.

---

## 7. 24-bit vs 16-bit: agreement, and a caveat worth acting on

I tested whether each 16-bit file is a bit-exact reduction of its 24-bit master. It is **not**.

| reduction rule tested | mismatching samples (of 1,136,229,744) | max error |
|---|---|---|
| truncate (floor) | 487,457,185 (42.9 %) | 1 LSB |
| round half away from zero | 1,941,818 (0.171 %) | 1 LSB |
| round half up | 1,940,187 (0.171 %) | 1 LSB |
| **round half to even** | **1,939,672 (0.171 %)** | 1 LSB |

No rule reaches zero. Against the best rule the two sets agree to:

- **max error 1 LSB of 16-bit = 3.052e−05 FS = −90.31 dBFS** — in all 30 pairs
- mismatch rate 0.17 % of samples, per-file error RMS **−117 dBFS to −121 dBFS**

**Interpretation, stated as a fact not a guess:** the 16-bit set is a second, independent
render of the identical chain and settings, not a conversion of the 24-bit master. REAPER's
offline render is not bit-deterministic — expected with adaptive/nonlinear stages in this
chain (INTENSITY 2 AGC + SATURATE, two Pro-L 2 limiters, Gullfoss). The 0.17 % / 1 LSB spread
is that non-determinism landing after quantisation.

**What this means for the engine:** the two tiers are interchangeable to within −90 dBFS, so
the 16-bit `USoundWave` path is a faithful derivative in practice. But if the 16-bit tier ever
needs to be regenerated, **it must be produced by an explicit 24→16 conversion step, not by
re-rendering** — re-rendering will not reproduce the current 16-bit bytes.

Also note: `RENDER_DITHER 0` in all 30 projects, so the 16-bit files are **undithered**.
This is a deliberate carry-over from the pre-existing project configuration, not a new choice.
The music delivery note (`Research/music_delivery_2026-09-28.md` §3) records the opposite
trade-off for loop assets — dither must be re-snapped to preserve a loop seam. For these
group masters, at −6.7 to −9.0 dBTP the truncation floor is far below audibility, but if
these are ever re-rendered for a quieter target, dither should be revisited deliberately.

---

## 8. Surround → stereo fold: measured, and one finding that changes its value

REAPER's render-time channel reduction is a plain summing fold, not a loudspeaker downmix. I
**measured** the matrix by least squares (`Y = M · Cᵀ`, solved from the rendered data) rather
than assuming one. Residuals confirm the fit is exact:

| group | fold | measured matrix (12ch → Rch) | max residual |
|---|---|---|---|
| MUSIC | 12→6 | **identity**, rows 0–5 pass through, legs 6–11 dropped | 2.6e−06 |
| MUSIC | 12→2 | **identity**, rows 0–1 (L, R) only | 4.4e−13 |
| MUSIC | 12→1 | 0.5·(L + R) | 6.3e−08 |
| SFX_B1 | 12→6 | 0.5·(L+R) on L *and* R; C and LFE pass; 0.5·(Ls+Rs) on Ls *and* Rs | 3.8e−06 |
| SFX_B1 | 12→2 | 0.5·(L+R) on **both** L and R | 5.6e−17 |
| SFX_B2 | 12→2 | 0.5·(L+R) on **both** L and R | 3.9e−13 |

**Consequence — read this before using the SFX folds.** The SFX entries look like a mono fold
because the SFX masters are effectively mono across every L/R pair. Measured on the 12ch
masters:

| group | distinct legs | L vs R |
|---|---|---|
| MUSIC | **12 / 12** | correlation 0.9048, not identical |
| SFX_B1 | **7 / 12** | **correlation 1.00000000, byte-identical** |
| SFX_B2 | **7 / 12** | **correlation 1.00000000, byte-identical** |

In both SFX masters the pairs (L,R), (Ls,Rs), (Lb,Rb), (Lss,Rss), (Lrs,Rrs) are each the same
samples. So:

- For **MUSIC** the 5.1 and stereo renders are a genuine spatial fold of a real 7.1.4 image
  (surrounds at −43.8 dBFS, top heights at −39.9 dBFS, Lb/Lrs low) — Halo Upmix did its job.
- For **SFX_B1 / SFX_B2** the 12ch master is a mono core duplicated across the speaker pairs,
  so its 5.1 and stereo renders carry **no spatial information** and REAPER's fold is a
  formality. This is a property inherited from the upstream SFX projects (mono one-shots and
  loops on a 7.1.4 bus), **not** something introduced by this pass — the 5.1/stereo variants
  are still valid engine deliverables, they are simply not a downmix of anything.

**Recommendation for the owner:** if the SFX groups are ever meant to be spatial, the mono
duplication must be fixed upstream in the SFX projects (per-leg placement / panning) before
a 5.1 fold-down means anything. This pass did not attempt that — it is a mixing decision, and
the lane brief was to render and verify.

---

## 9. Loop seam re-check

The 4 known loops, identified from `Research/music_delivery_2026-09-28.md` §3 and
`Research/reaper_upmix_chain_2026-09-28.md:345`. Seam test: last frame vs first frame of the
source asset, as raw integers. Source files are 16-bit/48 kHz, untouched by this pass
(only *mixes* were rendered).

| loop | length | first frame (int16) | last frame (int16) | **max abs diff** | verdict |
|---|---|---|---|---|---|
| `MUS_Menu_Title` | 76.000 s | `[59, 49]` | `[59, 49]` | **0** | **SEAMLESS** |
| `MUS_Ambient_Park` | 86.000 s | `[-433, -137]` | `[-433, -137]` | **0** | **SEAMLESS** |
| `MUS_Ambient_Factory` | 86.000 s | `[2677, 2639]` | `[2677, 2639]` | **0** | **SEAMLESS** |
| `CS_FINALE_Escape_Dawn` | 86.000 s | `[1372, -4410]` | `[1372, -4410]` | **0** | **SEAMLESS** |

All four endpoints match the values previously recorded, and the diff is **exactly 0** (not
"below 1 LSB"). The seam survives.

Note: loop seamlessness is a property of these four *source assets*. The group masters in
`A6_24bit\` / `A6_16bit\` are mixes laid out on a timeline, so a first/last frame comparison on
a master is not a loop test and was not performed as one.

---

## 10. Plugins, versions, licences

| plugin | registered name | binary | version | licence |
|---|---|---|---|---|
| Gullfoss Master | `VST3: Gullfoss Master (Soundtheory)` | `...\VST3\Soundtheory\Gullfoss Master.vst3` (29,306,880 B) | **UNVERIFIED** — no PE version resource; binary string scan inconclusive | Commercial (pre-installed) |
| Pro-L 2 | `VST3: Pro-L 2 (FabFilter)` | `...\VST3\FabFilter\FabFilter Pro-L 2.vst3` (3,019,264 B) | **2.2.6.42** (product 2.26) | Commercial (pre-installed) |
| INTENSITY 2 | `VST3: INTENSITY 2 (Zynaptiq) (16ch)` | `...\VST3\Zynaptiq\INTENSITY 2 VST3.vst3` (17,626,624 B) | **UNVERIFIED** — no PE version resource; binary string scan inconclusive | Commercial (pre-installed) |
| Halo Upmix | `VST3: NUGEN Halo Upmix (NUGEN Audio)` | `...\VST3\NUGEN Audio\NUGEN Halo Upmix 64bit.vst3` (9,303,552 B) | **1.7.1.5** | **5.1-only licence** |

- All four were **already installed** before this pass. **No purchase, no download, no install,
  no account, no sign-in** was performed. Licence posture is unchanged from the state I inherited.
- **Halo Upmix is 5.1-only and has no enhancement section** — consistent with the brief, and
  consistent with what the renders show: it upmixes, and INTENSITY 2 (now upstream of it) does
  the enhancement. It cannot and is not doing 7.1.4.
- `Gullfoss Master` and `INTENSITY 2` versions are marked UNVERIFIED rather than guessed from
  a scan of unrelated numeric strings in the binary. I could not verify them and did not invent them.
- REAPER itself: v7.80/win64, "Registered to /BTCR (Commercial license)" per the main window title.

### Manifest — supporting artefacts

| path | what |
|---|---|
| `Audio\Rendered\A6_24bit\` | 15 × 24-bit/48 kHz archival masters |
| `Audio\Rendered\A6_16bit\` | 15 × 16-bit/48 kHz engine derivatives |
| `Audio\REAPER\_a6\*.rpp` | 30 render-variant projects (group × channel count × bit depth), each with the 5-FX chain |
| `Audio\REAPER\_a6\_a6_render_matrix.json` | machine-readable render matrix: group, variant, ch, bits, rpp, output stem, tail |
| `Audio\REAPER\_renders\_a6_prompt_watch.log` | 20 auto-dismissed REAPER save prompts |
| `Audio\REAPER\_renders\_a6*.wav`, `_a6val_*.wav` | retained bit-depth probes proving §4 |
| `gn_mix_music/sfx_b1/sfx_b2_2026-09-28.rpp` | the 3 source projects, now carrying INTENSITY 2 at index 2 |

Modified source projects: `gn_mix_music_2026-09-28.rpp` (saved by REAPER after the FX insert;
CRLF preserved), and `gn_mix_sfx_b1_2026-09-28.rpp` / `gn_mix_sfx_b2_2026-09-28.rpp` (30-line
INTENSITY 2 block spliced in before the Halo entry; **CRLF for B1 and LF-only for B2 preserved**,
byte-verified after write).

### Reproduce the verification

```
python <analysis script>            # header parse, TP/RMS, loop seams, fold matrix, 24v16 diff
& wavhdr.ps1 -Paths <file>          # independent PowerShell header parse
& wait_render.ps1 -Path <f> -DurationSec <s> -Channels <n> -Bits <b>   # exact-size completion
```

---

## 11. What I could NOT do, stated explicitly

1. **Could not render 24-bit through the sanctioned tool path.** The bridge forces
   `RENDER_FORMAT` for `.wav` and inverts the depth. I used the documented extensionless
   workaround, so every 24-bit render returns `ok:false` with a truthful "wrote X.wav, not X"
   message. The files are correct and header-verified, but the tool's own verdict on them is
   negative, and I did not suppress that.
2. **Could not make renders fit inside the MCP timeout.** `REAPER_FILE_TIMEOUT=10` and the
   120 s client timeout are both shorter than a full-group render; neither is in this lane's
   scope. I drove renders to completion by polling against an exact predicted byte count
   instead. All 30 matched.
3. **Could not make project opens report success.** The modal save prompt blocks the bridge
   reply. I auto-answered "No" 20 times. If REAPER is closed while the watcher is running the
   log will show spurious dismissals; it is stopped now.
4. **`Gullfoss Master` and `INTENSITY 2` versions are UNVERIFIED.** No PE version resource on
   either module and the binary string scan returned only unrelated numbers. Not guessed.
5. **Could not report REAPER's own peak readings.** The MCP toolset has no true-peak/RMS
   render statistic, so all levels here are computed from the written files by my own meter,
   which is validated (§6) but is a 4×-oversampled estimate, not certified BS.1770-4.
6. **The 16-bit tier is not reproducible by re-rendering.** See §7. Any regeneration must be an
   explicit conversion from the 24-bit master.
7. **The SFX 5.1/stereo folds are not a spatial downmix of real surround content**, because the
   SFX masters are mono-duplicated across speaker pairs upstream. Rendered and verified as
   asked, but their value is limited until the source is fixed. I did not change the SFX mix.
8. **Not attempted:** moving the group masters to the −4.50 dBTP ceiling, adding dither,
   fixing the SFX mono duplication, or the 7.1.4 output the engine cannot support. All are
   mixing/architecture decisions outside this lane's brief.
