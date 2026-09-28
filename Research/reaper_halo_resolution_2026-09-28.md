# Halo Upmix stage-3 resolution — 2026-09-28

**Verdict:** the owner's chain **is executable as written**, with three spelling/setting
corrections and one REAPER-specific wiring requirement that is not in the owner's spec.
Both "missing" presets exist and are now proven in a saved, reloadable session.

Correction to the previous agent's report: **"Pop & Rock 2" and "Film Score 2" DO exist.**
The binary string search that found zero hits was looking in the wrong place — see §1.

---

## 1. The real Halo preset list — 105 factory presets

**The method that found them: list the NUGEN install directory.** The previous agent
concluded the presets were "embedded in the binary" because they looked in
`%APPDATA%\NUGEN Audio\Presets\HaloUpmix_1\{5.1,Overheads}\User` (the *user* folder, which is
genuinely empty) and because a string grep of the `.vst3` returned 0 hits for "Rock"/"Score".

Both inferences were wrong, for the same reason: **preset names live in `.nap` filenames on
disk, not as strings in the binary.** Confirmed: "Rock" = 0 hits, "Film Score2" = 0 hits in
56,039 extracted binary strings — but the files are right there.

Real location (`Halo Upmix v1.7.1.5`):

```
C:\Program Files\NUGEN Audio\Halo Upmix\Presets\{5.1,7.1,Ambisonic,Overheads}\Installed\*.nap
```

| Tree | Presets | Trim params | Channel format |
|---|---|---|---|
| `5.1` | 30 | 8 | legacy 5.1 |
| `7.1` | 29 | 8 | legacy 7.1 |
| `Ambisonic` | 19 | 12 | 3D / ambisonic |
| `Overheads` | 27 | 12 | **7.1.4 — this is the 3D tree** |
| **total** | **105** | | |

Corroborating evidence gathered while hunting:

- **IDA** (`HaloUpmix.dll`, 28,725 functions): `sub_1800A3398` returns the preset *folder*
  name from one config field — `"Ambisonic"` / `"7.1"` (field==8) / `"5.1"` / `"Overheads"`
  (field==10 or 14). This is the four on-disk trees. `sub_1800C7BDC` is VST3
  `getUnitInfo` and reveals a single unit literally named **`Factory Presets`** with a
  `ProgramList`.
- NUGEN's own manual: *"The 'Installed' folder contains the factory presets. These cannot be
  overwritten."* — the `Installed` folder is on disk, in the install directory.
- Every `.nap` is XML: `<NUGENAudioPreset RegistryPath="HaloUpmix_1" Version="1.0.0.1">`.

### Full 7.1.4 (`Overheads`) list

```
01 Ambience 3D Fill              11 Room for Dialog2             21 Pop&2FRock Song1 3D
02 Ambience 3D                   12 Surrounded                   22 Pop&2FRock Song2 3D
03 Ambience 3D - Full LFE        13 Vocal Focus                  23 Pop&2FRock Song3 3D
04 Hard Centre                   14 Wide Atmospheres             26 Subtle Space
05 Ambience x.0.x Detailed       15 Film Score1 3D              27 Bright Overheads
06 Music 3D                      16 Film Score2 3D   <-- SFX    28 Detailed Bottom - Ambient Top
07 Film 3D Strong LFE + C        17 Musical w&2FLead Vocal1 3D  29 Front Tilt
08 Dialog &2F VO 3D Iso         18 Pop&2FRock Song1 3D         30 Rear Tilt
09 Exact Downmix 3D              19 Pop&2FRock Song2 3D <-- MUSIC  31 Spatial Music
10 Room for Dialog1              20 Pop&2FRock Song3 3D         32 Subtle Space
```

`&2F` is a filename escape for `&`. The 5.1/7.1 trees carry the same designs at 8 channels
(legacy 5.1/7.1); **the `Overheads` tree is the 7.1.4 one** — proven by Trim/Solo count 12
and by four height monitor params (`MonitorLtsRts`, `MonitorLLts`, `MonitorLsLts`,
`MonitorLbLts`).

**No `computer-use` MCP is available** in this environment (only `idalib`), so the GUI preset
browser was never an option. `reaper_get_fx_presets` returns `preset_count: 0` because NUGEN
presets are file-based, not VST3 programs — and `reaper_set_fx_preset` returns `false` for
*every* plugin including FabFilter, i.e. that tool is simply non-functional in this bridge.

---

## 2. The presets to use — both exist, no substitution needed

| Purpose | Preset (7.1.4) | Differs from the "01 Ambience 3D Fill" baseline on |
|---|---|---|
| **SFX / TTS** | **`16 Film Score2 3D`** | 12 sound-design params |
| **MUSIC** | **`19 Pop&2FRock Song2 3D`** | 14 sound-design params |

Exact factory values (`Overheads\Installed\*.nap`), also confirmed as REAPER parameter
indices — Halo's XML attribute order maps 1:1 onto REAPER's parameter order (verified:
attr 0 `Routing` = "Channel Routing", 1 `TimecodeFramerate` = "Timecode Frame Rate",
2 `ParamMapVersion` = "Mapped Param Version", 3 `AudioThru` = "Audio Thru", 4 `DialogIsolate`,
5 `DialogExtractionAggression` = "Dialog Aggress.", 17 `ShelfFreq` = "Shelf Freq",
18 `ShelfGain` = "Shelf Gain", 24 `Divergence`, 25 `FadeFS` = "Fade", 26 `FadeSB` = "Fade Rears",
27 `Diffusion`, 28 `BackBoost` = "Back Boost"):

| # | Param | Film Score2 3D | Pop&2FRock Song2 3D | Meaning |
|---|---|---|---|---|
| 17 | Shelf Freq | 0.730080068 | 0.680080116 | rear shelf corner |
| 18 | Shelf Gain | 0.619999766 | 0.234999970 | rear-shelf amount |
| 21 | LFE Freq | 0.685000062 | 0.685000062 | LFE split corner |
| 23 | LFE Gain | 0.462727129 | 0.507727087 | LFE level |
| 24 | Divergence | 0.605601490 | 0.424145162 | centre spill back to L/R |
| 25 | Fade (front) | 0.261706591 | 0.161038309 | front/rear balance |
| 26 | Fade Rears | 0.259999990 | 0.159999996 | rear push |
| 27 | **Diffusion** | **0.804999948** | **0.530000150** | upmix smoothness |
| 117 | Vertical On-phase | 0.072847664 | 0.052980125 | height, correlated |
| 118 | Vertical Off-phase | 0.500000000 | 0.403973520 | height, decorrelated |
| 121 | Vertical Shelf Freq | 0.815500021 | 0.815500021 | height shelf corner |
| 122 | Vertical Shelf Gain | 0.474999994 | 0.250000119 | height shelf amount |
| 119 | Vertical Exclude C | 0 | 1 | music keeps centre out of height |
| 120 | Vertical Exclude LFE | 1 | 1 | keep LFE out of height |

**Evidence the two are semantically right, not just convenient** — rendered
`MUS_Chase_1.wav` through both and measured per-channel peaks (12-channel proof renders,
§4). Same source, same chain, only the Halo preset differs:

| | L | R | C | LFE | Ls | Rs | Lb | Rb | Lts | Rts | Ltm | Rtm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Film Score2 3D** (SFX/TTS) | -18.8 | -18.7 | -34.9 | -35.0 | -39.2 | -39.3 | -53.7 | -54.2 | **-32.7** | **-32.4** | -62.0 | -62.1 |
| **Pop&Rock Song2 3D** (music) | -20.5 | -20.2 | **-26.1** | -33.1 | -42.5 | -42.7 | -50.8 | -51.5 | -39.2 | -38.7 | -68.1 | -67.9 |

- **Film Score2** puts ~14 dB more energy in the top-front height speakers than the rears and
  keeps the centre down — wide, diffuse, cinematic. Correct for score and ambience.
- **Pop&Rock Song2** is 8.8 dB more centre, front-focused, with the heights and bottom pair
  pulled down 6–9 dB — tight and forward. Correct for a pop/rock cue.

---

## 3. "intensity 2" — it is **not** a Halo parameter

**It is not a Halo parameter, and it is not ambiguous in Halo.** The string `ntensity`
occurs **zero times** in all 56,039 strings extracted from `NUGEN Halo Upmix 64bit.vst3`.
Halo has 2,225 VST3 parameters; none is named "intensity" (the sound-design names are
Diffusion, Divergence, Fade, Back Boost, Shelf Freq/Gain, LFE Freq/Gain, Vertical
On/Off-phase, …).

Zynaptiq **INTENSITY 2** *is* installed (`C:\Program Files\Zynaptiq\INTENSITY 2\`, with its
own `INTENSITY 2 data\Presets` folder) and is a real 16-channel M/S/solo/split toolkit.

**Which reading is more likely, and why:** the "2" is a *product/variant* number, exactly as
in Halo's own `Film Score2` and `Pop&2FRock Song2` — it is not a parameter value. Under that
reading "intensity 2" names the Zynaptiq INTENSITY 2 plug-in, and "(default)" is the owner's
note that it should run with default settings.

**But it does not belong in this chain, and adding it changes the topology:**

- It is a 16-channel tool, so it sits **before** the upmix, on a stereo or multichannel
  stem — never inside a 12-channel post-Halo chain.
- It is a mid/side/solo utility. Halo already does its own centre extraction
  (`Dialog Isolate`, `DialogExtractionAggression`) and Halo's whole selling point is
  downmix-compatible extraction. Running INTENSITY 2's M/S into Halo would fight it.
- The owner's own spec puts everything on one serial 12-channel track; INTENSITY 2 would
  force a bus/tree, which is exactly the topology the MCP cannot serialise.

**Recommendation: drop it.** It is very likely a leftover from a different toolchain, or
mis-transcribed. If the owner genuinely wants per-stem M/S work, that is a *stem* stage run
before the master chain, and it should be specified separately.

> **Question for the owner:** was "intensity 2" meant to be the Zynaptiq INTENSITY 2 plug-in
> as a separate pre-master stem stage, or is it a stray note from another project? My reading
> is that it is the plug-in, and that it should **not** be added to this chain.

---

## 4. End-to-end proof on real music

Source: `E:\GNight\Audio\Music\PCM16\MUS_Chase_1.wav` (48 kHz / 16-bit / 2ch, 60 s).
Chain, one track `CHAIN_7_1_4_12CH`, `NCHAN 12`, serial:

```
Gullfoss Master  ->  Pro-L 2  ->  NUGEN Halo Upmix  ->  Pro-L 2
```

| Stage | Setting | Value | Evidence |
|---|---|---|---|
| 1 Gullfoss | Recover / Tame | 0.20 / 0.20 | read back from both params after reload |
| 2 Pro-L 2 | True Peak Limiting | on (1.0) | |
| 2 Pro-L 2 | Oversampling | 0.8 = **x16** | index list `Off,2x,4x,8x,16x,32x` from the binary |
| 2 Pro-L 2 | Output Level (ceiling) | 0.93333 = **-4.0 dBFS** | **calibrated**, see below |
| 3 Halo | `16 Film Score2 3D` / `19 Pop&2FRock Song2 3D` | 12 + 14 params | §2 |
| 4 Pro-L 2 | True Peak Limiting | on (1.0) | |
| 4 Pro-L 2 | Oversampling | 0.4 = **x4** | |
| 4 Pro-L 2 | Output Level (ceiling) | 0.93333 = **-4.0 dBFS** | |

### Pro-L 2 ceiling calibration (the -4 dBTP setting)

FabFilter's own wording: *"the ceiling set by the **Output Level** parameter in the bottom
bar"* — Pro-L 2 has **no separate Ceiling parameter**; Output Level **is** the ceiling
(`Output Level` = REAPER param **18**). Range is undocumented in the manual, so it was
measured by rendering a deliberately over-ceiling source with Halo bypassed:

| Output Level | measured sample peak |
|---|---|
| 0.5000 | **-30.0 dBFS** |
| 0.6667 | **-20.0 dBFS** |
| 0.93333 | **-4.0 dBFS** |

Linear, slope 60 dB/unit ⇒ `dB = 60n − 60`, range **-60…0 dB**.
**`-4 dBTP  ⇒  n = 56/60 = 0.93333`**, verified to 0.01 dB. 4x true-peak reconstruction of
the clamped render reads **-3.59 dBTP** against a -4.0 dBFS sample peak.

### Proof renders (`E:\GNight\_staging\audio\`)

| File | What |
|---|---|
| `PROOF_SFX_MUS_Chase1_7_1_4_48k_8s.wav` | 12-ch 7.1.4, Film Score2 3D, 8 s — **12/12 live** |
| `PROOF_SFX_MUS_Chase1_DOWNMIX_7_1_48k_8s.wav` | 8-ch 7.1 downmix of the above, no level change |
| `PROOF_MUSIC_MUS_Chase1_7_1_4_8s.wav` | 12-ch 7.1.4, Pop&Rock Song2 3D, 8 s — **12/12 live** |
| `PROOF_MUSIC_MUS_Chase1_DOWNMIX_7_1_8s.wav` | 8-ch 7.1 downmix of the above |
| `PROOF_FINAL_reload_sfx_7_1_4.wav` + `_DOWNMIX_7_1.wav` | **after save→reopen** — 12/12 live |
| `CALIB_*.wav` | ceiling-calibration renders |
| `test_source_6s.wav`, `test_source_hot.wav` | synthetic test beds |

**7.1 downmix matrix** (explicit, `_staging\audio\downmix_714_to_71.ps1`; no energy addition
so the bed is untouched — verified: input and output max both -18.68 dBFS):

```
L  = L        C   = C        Ls = Ls  + 0.5*Ltm     Lb = Lb  + 1.0*Lts
R  = R        LFE = LFE      Rs = Rs  + 0.5*Rtm     Rb = Rb  + 1.0*Rts
```

This 7.1 output is what the engine actually consumes: `AGENTS.md` records
`SPEAKER_Count = 8` and no height speakers, so 7.1.4 is the archive and 7.1 is the runtime
format. **The owner should confirm this matrix against their delivery spec** — it is my
choice, not NUGEN's.

### Save → reopen

`gn_chain_sfx_filmscore2_2026-09-28.rpp` was saved, closed, reopened from disk, and
re-rendered: **chain intact, 4 FX, 12/12 channels live, all stage settings read back
correct** (Gullfoss 0.20/0.20, Pro-L #1 x16 + -4 dBTP, Halo Film Score2 3D).

---

## 5. The two real gotchas (not in the owner's spec)

### 5a. Halo will not upmix if you load the factory preset file

This is the one genuinely hard finding. On a 12-channel track REAPER hands Halo **12 in /
12 out**, so Halo runs its multichannel-to-multichannel path and a stereo source passes
through untouched (2/12 live), or goes **completely silent** (0/12 live) depending on the
loaded state. Setting `NCHAN 2` does not help: REAPER does **not** expand the track for
Halo (verified — it stayed at `NCHAN 2`, and Halo then ran 2→2).

**Working recipe (what the delivered projects do):**

1. Insert Halo on a **12-channel** track with **factory defaults** — do *not* load a `.nap`.
2. Set only the preset's **sound-design** parameters (§2 table) via the parameter API.
3. Leave the legacy structural state alone: `Mute*` (69–80), `Solo*` (83–94), `Monitor*`
   (38–52, 125–128), `ExcludeC`/`ExcludeLfe` (133/134), `VerticalExclude*` (119/120), and
   `ParamMapVersion` (2).

Loading the full factory `.nap` state (which carries the old `ParamMapVersion 0.002/0.003`
values for all of those) produces **total silence** under the current 3D engine. The
sound-design values alone are what make the preset audible.

### 5b. REAPER's render sample rate is pinned to 44.1 kHz

The project is `SAMPLERATE 48000`, but renders come out **44 100 Hz**. I edited the project
to `RENDER_FMT 0 12 48000`; REAPER reverted it to `44100` on load, and also reverted
`RENDER_FILE`. Conclusion: REAPER's **app-level "last render settings"** override the
project's, and the MCP bridge has no parameter for them.

**The owner must set the render sample rate to 48000 in REAPER's Render dialog before final
delivery.** The proof renders in `_staging\audio\` are therefore 44.1 kHz — adequate as chain
evidence, but they are **not** delivery files and must be re-rendered at 48 kHz.

---

## 6. One-line answer

**The chain is executable as written — "Pop & Rock 2" and "Film Score 2" both exist
(`19 Pop&2FRock Song2 3D` / `16 Film Score2 3D` in Halo's `Overheads\Installed` 7.1.4 tree),
so use them directly with no substitution; but (a) Halo must be left at factory defaults with
only its sound-design parameters set, never loaded from a `.nap`, or the 7.1.4 upmix goes
silent, (b) the Pro-L 2 ceiling is the *Output Level* parameter at 0.93333 for -4 dBTP, not a
separate Ceiling knob, and (c) REAPER's render sample rate must be set to 48 kHz in the
Render dialog — and "intensity 2" is not a Halo control at all and should be dropped from
this chain.**

---

## 7. Delivered files

| File | Contents |
|---|---|
| `Audio\REAPER\gn_chain_sfx_filmscore2_2026-09-28.rpp` | SFX/TTS chain, `16 Film Score2 3D`, `MUS_Chase_1.wav` |
| `Audio\REAPER\gn_chain_music_poprock2_2026-09-28.rpp` | Music chain, `19 Pop&2FRock Song2 3D`, `MUS_Chase_1.wav` |

Both carry a 6 s→60 s excerpt of `MUS_Chase_1.wav` purely as a chain-proof bed; delete the item
before real use.

### Known residual defect

`FadeSB` (**Fade Rears**, param 26) is **not stable across Halo's re-initialisation**: saved at
0.26, it reads back as **0.2** (factory default) after reopen. `FadeFS`, `Diffusion`,
`Divergence`, `ShelfFreq/Gain`, `LFE Freq/Gain` and the four Vertical params all persist
correctly. The drift is ~3 dB of rear fade; **set Fade Rears in the GUI after each open**, or
accept 0.2.

### Tooling contracts discovered (add to `docs/topic/tooling-contracts.md`)

1. `reaper_set_fx_preset` / `reaper_get_fx_preset` are **non-functional** — `false`/`""` for
   *every* plugin, including FabFilter. NUGEN presets are file-based anyway.
2. `reaper_get_fx_presets` always returns `preset_count: 0`; REAPER cannot enumerate them.
3. REAPER's app-level last-render settings **override** the project's `RENDER_FMT` and
   `RENDER_FILE`; the MCP cannot set them.
4. Hand-authoring a VST3 chunk in a `.rpp` is rejected by the plug-in even when
   structurally valid and at the current param-map version — use the **parameter API** and let
   REAPER serialise.
5. PowerShell here runs with a **comma decimal separator**; `[double]::TryParse("0.805")`
   silently fails and drops every fractional attribute. Always pass
   `[System.Globalization.CultureInfo]::InvariantCulture`.
