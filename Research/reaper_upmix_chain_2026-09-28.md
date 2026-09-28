# REAPER mastering / upmix chain — preparation and verification

**Project:** Night with Grandpa (`E:\GNight`) · **Engine target:** UE 5.8.3 · **Date:** 2026-09-28
**Scope of this wave:** make the owner's chain possible and verify it. **No upmix was rendered.
No existing `.wav` was modified.** `Audio\Rendered\` timestamps are all still 2026-09-27.
**Companion template:** `E:\GNight\Audio\REAPER\gn_master_chain_2026-09-28.rpp` (new file, opens clean)

---

## 1. Headline verdicts

| # | Question | Answer |
|---|---|---|
| 1 | Are all four plugins installed? | **Yes.** Six VST3 binaries on disk, all four needed plugins present. |
| 2 | Did the plugin cache lie about it? | **Yes — and I nearly believed it.** Gullfoss and INTENSITY 2 were absent from `reaper-vstplugins64.ini`. A fresh REAPER launch added all four entries. **The cache is stale, not authoritative.** |
| 3 | Can REAPER instantiate them? | **Yes, all six.** Every instance returned `offline: false` and reported a parameter count. |
| 4 | Gullfoss "Recover" and "Tame" — one control or two? | **Two separate parameters** (indices 0 and 1), each normalised 0–1. Both are parameters, **not presets**, and there is **no single "mix" control**. Both set to 0.20 and verified to survive save + reload. |
| 5 | Do the two named Halo presets exist? | **No. Neither one exists anywhere on this machine.** "Rock" and "Score" occur **zero times** in the Halo binary, and neither string occurs in **any** of the 19 installed VST3 plugins. **This is the blocker.** |
| 6 | Is "Gentle & Musical" the right Pro-L 2 preset name? | **No — it is "Gentle and Musical"** (spelled out). Typing the ampersand version fails. |
| 7 | Is "intensity 2" unambiguous? | **No.** Zynaptiq **INTENSITY 2** is installed (16-ch, 69 presets) and is the most likely referent, but **no Halo parameter or preset is named "intensity"**. Not wired in. Left for the owner. |
| 8 | Can Pro-L 2 (stage 4) run on a 7.1.4 bus? | **Yes — verified.** All four plugins load and run on a 12-channel track. This was the biggest structural risk and it is cleared. |
| 9 | Can a 7.1.4 asset be imported into UE at all? | **No.** `SPEAKER_Count == 8`. Must render 7.1.4 *and* a ≤8-channel version. See §7. |
| 10 | Is the material ready for the chain? | **Not yet.** All 12 music cues are **24-bit**, which the engine rejects outright. **10 of 12** are **at or over 0 dBTP**. See §6. |

---

## 2. Plugin inventory — verified, with real paths

All under `C:\Program Files\Common Files\VST3\`. REAPER uses the Windows default VST3 path; there is
no `vst_path` override in `REAPER.ini`, and `C:\Program Files\REAPER (x64)\Plugins\FX` contains
**only Cockos JSFX/VSTs** — no third-party plugins there.

| Role | File on disk | Size | Version | REAPER name | VST3 ID | Ch | Params |
|---|---|---|---|---|---|---|---|
| Stage 1 | `Soundtheory\Gullfoss Master.vst3` | 27.95 MB | n/a | `VST3: Gullfoss Master (Soundtheory)` | `1213712131{F2AEE70D00DE4F4E536E6454474C466D}` | — | 13 |
| — | `Soundtheory\Gullfoss.vst3` | 12.80 MB | n/a | `VST3: Gullfoss (Soundtheory)` | `1717040701{F2AEE70D00DE4F4E536E6454474C4653}` | — | 13 |
| — | `Soundtheory\Gullfoss Live.vst3` | 12.41 MB | n/a | `VST3: Gullfoss Live (Soundtheory)` | `1196934512{F2AEE70D00DE4F4E536E6454474C466C}` | — | 13 |
| Stage 2/4 | `FabFilter\FabFilter Pro-L 2.vst3` | 2.88 MB | **2.2.6.42** | `VST3: Pro-L 2 (FabFilter)` | `1938458649{AFD92F729A0447B7B5E8D1D568DEA985}` | — | 172 |
| Stage 3 | `NUGEN Audio\NUGEN Halo Upmix 64bit.vst3` | 8.87 MB | **1.7.1.5** (built Jun 22 2023) | `VST3: NUGEN Halo Upmix (NUGEN Audio)` | `1422640546{0CDBB66985D548A94E47415555505830}` | — | 2225 |
| Stage 3? | `Zynaptiq\INTENSITY 2 VST3.vst3` | 16.81 MB | n/a | `VST3: INTENSITY 2 (Zynaptiq) (16ch)` | `862038868{B071BE4E2B8543868D853AD574B67CBA}` | **16** | 2177 |

All six are valid **x64** PEs (PE machine `0x8664`). Full FabFilter suite is installed (14 plugins).

### 2.1 The cache-lie, documented

Before launching REAPER, `%APPDATA%\REAPER\reaper-vstplugins64.ini` listed Halo Upmix and the 14
FabFilter plugins but **no Gullfoss and no INTENSITY 2** — even though all four files were on disk
with timestamps *older* than the cached FabFilter entries (Gullfoss 2025-11-07, INTENSITY 2 2025-06-22
vs Pro-L 2 2026-06-30). That pattern argues REAPER had scanned after the FabFilter install and still
failed on the other two.

I checked rather than inferred. Launching REAPER on a new project forced a rescan, and the diff
against the pre-launch cache:

```
INTENSITY_2_VST3.vst3=...,INTENSITY 2 (Zynaptiq) (16ch)                       =>  added
Gullfoss_Live.vst3=...,Gullfoss Live (Soundtheory)                            =>  added
Gullfoss_Master.vst3=...,Gullfoss Master (Soundtheory)                         =>  added
Gullfoss.vst3=...,Gullfoss (Soundtheory)                                      =>  added
```

Both differences were `=>` (present in the new cache only). **All four load fine.** The three
Soundtheory binaries also report an *empty* version resource, which looked like a second red flag and
also turned out to be harmless. **Lesson: judge a plugin by instantiating it, not by the cache and not
by its version stamp.**

### 2.2 Instantiation proof

Each plugin was added to its own track via the REAPER API by resolved name. All returned index `0`
and all report `offline: false`, `fx_count: 1`:

```
VST3: Gullfoss (Soundtheory)               offline:false
VST3: Gullfoss Master (Soundtheory)        offline:false
VST3: Gullfoss Live (Soundtheory)          offline:false
VST3: NUGEN Halo Upmix (NUGEN Audio)       offline:false
VST3: INTENSITY 2 (Zynaptiq) (16ch)        offline:false
VST3: Pro-L 2 (FabFilter)                  offline:false
```

**Licence state:** `NaLog.log` shows Halo Upmix v1.7.1.5 loaded with `host = 'reaper'` and contains
**no** activation/expiry/licence-failure line. Corroborated by the prior wave: `FOLD_DOWN_MIX_REPORT.md`
§1 verdict 1 measured 8 non-silent legs from Halo and stated that without it all legs would be
silent. **Halo is processing audio.** (`ERROR: failed to load PodCom library` is NUGEN's optional
helper, not a licence failure.)

### 2.3 REAPER's UI language is Russian

The live REAPER showed its confirm dialogs as **Да / Нет / Отмена**. This matters: anyone reading the
GUI to verify a preset name will see Russian chrome, and the plugin preset names themselves are English.
It also cost me one round-trip — a modal "Save unsaved project before closing?" blocked the bridge
until dismissed via Win32 `BM_CLICK`.

---

## 3. Preset audit — the hard part of this wave

REAPER's API **cannot list preset names** through this MCP (`get_fx_presets` returns only a *count*
and says so). And `set_fx_preset` is **broken**: I ran a control.

| call | preset asked for | result |
|---|---|---|
| `set_fx_preset` Pro-L 2 | `Safe` | `ret: false` |
| `set_fx_preset` Halo | `Pop & Rock 2` | `ret: false` |
| `set_fx_preset` INTENSITY 2 | `Mainly Mono` — **verified to exist on disk** | `ret: false` |

The control also failed, so `ret: false` carries **no information**. I did not use it as evidence.
I read preset names out of the plugin binaries instead (FabFilter and NUGEN embed their factory
presets as blobs), and cross-checked against the preset files actually on disk.

### 3.1 What exists

| Named item | Exists? | Evidence |
|---|---|---|
| Gullfoss **Recover** | **YES** | Parameter index 0, range 0.0–1.0, read back `0.0` |
| Gullfoss **Tame** | **YES** | Parameter index 1, range 0.0–1.0, read back `0.0` |
| Gullfoss presets | **0 presets** | `get_fx_presets` → `preset_count: 0`. Recover/Tame are *parameters*. |
| Pro-L 2 **Safe** | **YES** | `Safe.ffp` present in the Pro-L 2 binary's embedded preset table |
| Pro-L 2 **Gentle & Musical** | **YES, but misnamed** | Actual string is **`Gentle and Musical.ffp`**. Exactly **1** occurrence in the whole machine. |
| Pro-L 2 preset count | **128** | `get_fx_presets` → `preset_count: 128` (28 unique `.ffp` names recovered) |
| INTENSITY 2 presets | **69, on disk** | `Basics` 23 · `M-S` 7 · `Starting Points` 15 · `V1 Presets` 24, plus `Default` |
| Halo preset folders | **2, both empty** | `%APPDATA%\NUGEN Audio\Presets\HaloUpmix_1\{5.1, Overheads}\User\` — no files |

### 3.2 What does NOT exist — the blocker

`"Pop & Rock 2"` and `"Film Score 2"` **are in no installed plugin.** Exact-substring counts:

| search string | Halo Upmix | across all 19 installed VST3 |
|---|---|---|
| `Pop & Rock` | **0** | **0** |
| `Pop and Rock` | **0** | **0** |
| `Rock` | **0** | — |
| `Film Score` | **0** | **0** |
| `Score` | **0** | — |
| `Jazz` / `Classical` / `Ambient` / `Cinematic` / `Orchestral` | **0** | — |
| `Gentle and Musical` | 0 | **1** (Pro-L 2 only) |

"Rock" and "Score" occurring **zero** times in an 8.87 MB binary is conclusive — the strings are not
present in any form, so this is not a case of a preset being renamed or nested. No NUGEN preset files
are on disk, and Halo's own preset folders are empty, so the factory set is inside the binary.

I could not identify which product those two names belong to. A web search for the exact strings
returned nothing, and NUGEN's own manual (which does document
`%AppData%\NUGEN Audio\Presets\HaloUpmix_1`) lists no genre presets either. **I am not going to
invent substitutes.** §8 states what the owner has to decide.

### 3.3 "intensity 2" — genuinely ambiguous

The chain reads *"...Halo Upmix... **Pop & Rock 2** for MUSIC, **Film Score 2** for SFX and TTS,
**intensity 2** (default)"*. Two readings:

1. **Zynaptiq INTENSITY 2**, a separate 16-channel stereo-shaping plugin. It *is* installed, and its
   presence next to Halo in the same VST3 folder is suggestive. Its 69 presets are mixing/mid-side
   tools (`Mainly Mono`, `11 General Purpose Master`, `Slightly Wider`) — plausible for a master
   chain, but nothing resembling a genre split.
2. **A Halo Upmix setting named "intensity"** — no such parameter or preset exists in Halo v1.7.1.5.

Reading 1 is far more likely but **not confirmed**, so INTENSITY 2 is **not wired into the template**.
Adding a wrong plugin to a master chain is exactly the kind of unrequested "improvement" that costs
a re-render.

### 3.4 Gullfoss has three variants — pick deliberately

`Gullfoss`, `Gullfoss Master` and `Gullfoss Live` all expose the same 13 parameters. The owner said
*"Gullfoss **master**"*, so the template uses **`Gullfoss Master.vst3`**. Recording the choice because
picking the wrong binary would change the sound silently — all three load, all three are 13-param.

The 13 parameters, in order: `Recover`(0) `Tame`(1) `Bias`(2) `Brighten`(3) `Boost`(4) `Above`(5)
`Below`(6) `Gain`(7) `Bypass`(8) `Sidechain`(9) `Bypass`(10) `Wet`(11) `Delta`(12). Indices 0 and 1
are the two the owner named, and they are the first two in the chain's intent — "Recover and Tame at
20%" = **two knobs at 0.20 each**.

---

## 4. The chain — exact specification

Author's order, verbatim. Nothing added, removed, or reordered.

| Stage | Plugin | Setting | Track / slot |
|---|---|---|---|
| 1 | `VST3: Gullfoss Master (Soundtheory)` | **Recover 0.20, Tame 0.20** (two params) | `FX 0` |
| 2 | `VST3: Pro-L 2 (FabFilter)` | True Peak **−4 dBTP**, oversample **x16**, preset **Safe → Gentle and Musical** | `FX 1` |
| 3 | `VST3: NUGEN Halo Upmix (NUGEN Audio)` | output **7.1.4**; **"Pop & Rock 2"** for MUSIC, **"Film Score 2"** for SFX/TTS; **intensity 2** | `FX 2` |
| 4 | `VST3: Pro-L 2 (FabFilter)` | True Peak **−4 dBTP**, oversample **x4**, preset **Safe → Gentle and Musical** | `FX 3` |

### 4.1 Topology decision, and why

The chain is built as **one 12-channel track carrying one serial FX chain**, not as a set of busses
joined by sends. This is a deliberate response to a measured defect (§6.1): **sends created through
this REAPER MCP bridge are not serialised into the `.rpp`.** A single-track chain needs no sends at
all, and it also happens to match the author's four-step order more literally than a bus tree would.

```
track  CHAIN_7_1_4_12CH   NCHAN 12
   FX 0  Gullfoss Master   Recover 0.20 / Tame 0.20
   FX 1  Pro-L 2           -4 dBTP, x16
   FX 2  Halo Upmix        -> 7.1.4
   FX 3  Pro-L 2           -4 dBTP, x4
        |
   master, MASTER_NCH 12 12
```

`NCHAN 12` + `MASTER_NCH 12 12` are **required**. All four plugins were re-verified on the 12-channel
track after a save and reload: `offline: false` ×4. Gullfoss, being stereo, acts on channels 1–2 and
leaves the height channels untouched; Halo is what fills all 12.

### 4.2 Build steps for the next wave

The template already has stages 1–4 loaded with the right order, the right plugins, `NCHAN 12`, and
Gullfoss at 0.20/0.20. To use it:

1. Open `E:\GNight\Audio\REAPER\gn_master_chain_2026-09-28.rpp`.
2. Set the sample rate to **48000** and confirm **no resampling** on export (`RENDER_RESAMPLE 3 0 0`).
3. Drop the source item(s) onto `CHAIN_7_1_4_12CH`. **Music and SFX/TTS are mono/stereo sources** —
   §6.2 shows every SFX and voice file is mono. Halo takes mono input.
4. In **Halo Upmix**, set the output format to **7.1.4** (`LPX 7.1.4` / `PT 7.1.4` are both in its
   format list) and resolve the §8 preset question.
5. In **Pro-L 2 at FX 1** and **FX 3**: set Style/preset to **Safe**, then the preset to
   **Gentle and Musical**; set the **True Peak** ceiling to **−4 dB**; set oversampling **x16** at
   FX 1 and **x4** at FX 3.
6. Render pass **A** (archival): 12-channel lossless → `Audio\Rendered\_WIP_7_1_4_MASTER_ARCHIVE.wav`
   (already wired as the render path).
7. Render pass **B** (engine): switch only Halo's output format to **7.1** (8 ch) and render again.
   §7 recommends doing this rather than folding 12 → 8, because it is a native Halo render.
8. Fold down to 5.1 / 2.0 **offline**, from the 7.1 master's exact bytes. §6.1 explains why the
   in-REAPER fold buses must not be trusted.

**Do not re-run the limiter over the existing `Audio\Rendered\` masters** — they are already at the
ceiling (§6.2). That would be double limiting.

---

## 5. What the 7.1.4 stage can and cannot do

Halo's embedded format list (read out of the binary) includes, among others:
`5.0`, `5.0 Film`, `6.0`, `6.0 Music`, `6.1`, `6.1 Music`, `7.0`, `7.0 SDDS`, `2.1.2`, `7.0.2`,
`1st/2nd/3rd Order Ambisonic`, `LR 5.1.2 / 7.1.2 / 5.1.4 / 7.1.4`, `PT 5.1.2 / 7.1.2 / 5.1.4 / 7.1.4`,
`LPX 7.1.2 / 7.1.4`, `NM 7.1.2 / 7.1.4`, `LRC`, `LCRS`, `3.1`, `4.0`, `4.1`, `Stereo`, `Mono`.

**Halo genuinely supports 7.1.4 output.** The obstacle is the engine, not the plugin.

---

## 6. Measurements

Tool: `E:\GNight\_staging\audio\measure_audio.py` (read-only; uses the project venv
`E:\GNight\.tools\mp-venv\Scripts\python.exe`, numpy 2.5.3). Raw output in
`E:\GNight\_staging\audio\measure_{music,rendered,sfx_tts}.txt` + `measurements_*.json`.

**The true-peak measurement self-tests on every run** and aborts rather than publishing if it fails:

```
[tp selfcheck] 8000 Hz -2.25 dBFS  sample -3.499  true -2.250  gap +1.249  (expect +1.25 / -2.25) OK
[tp selfcheck]  200 Hz -1.00 dBFS  sample -1.000  true -1.000  gap +0.000  (expect  0.00 / -1.00) OK
[tp selfcheck] 3000 Hz 90deg       sample -6.000  true -6.000  gap +0.000  (expect  0.00 / -6.00) OK
[tp selfcheck] PASS (3/3)
```

Two implementation bugs were caught by that self-test and fixed, and both are worth recording because
the second one is a trap:

1. Zero-padding **before** the `rfft` widens the spectral support, so the upsampled result aliases and
   overshoots the true peak by **+0.43 dB**. Correct method: `rfft` the *unpadded* signal, replicate
   those `n/2+1` bins, zero-fill above.
2. Forcing the whole spectrum to real-valued to fix the DC and Nyquist bins destroys the interior
   complex bins and drives the result to −238 dBTP. Only the two edge bins may be made real.

Bug 1 is the same **+0.43 dB** that `FOLD_DOWN_MIX_REPORT.md` §5 records as having been hit before.
It is reproducible and it is a real artefact class, not a one-off.

**Cross-validation:** my numbers independently reproduce the prior wave's table — 7.1 worst true peak
**−4.04 dBTP**, 5.1 **−4.04**, 2.0 **−4.00**, binaural **−4.00**, binaural L/R correlation **0.8685**,
and the 5.1 defect (below). Two independent implementations agreeing to 0.01 dB.

### 6.1 Tooling defects found in this wave

| # | defect | evidence |
|---|---|---|
| 1 | **MCP-created sends are not serialised.** | `create_send(0→1)` → `ret: 0`; `get_track_num_sends(0)` → `1`; after `save_project` the track block contained **zero** `SEND` elements. The send existed in memory and vanished from disk. |
| 2 | **The prior session's dB sends are absent too.** | `gn_mix_folddown_2026-09-27.rpp` and `gn_mix_7_1_4.rpp` contain **no** `SEND` lines at all, only `MAINSEND`. Yet `FOLD_DOWN_MIX_REPORT.md` §2 documents "explicit dB send per group into `BUS_7_1`". Those sends are not in the saved file. Consistent with defect 1 — the routing was never persisted. |
| 3 | **`set_fx_preset` always returns `ret: false`.** | Control with a preset verified on disk (`Mainly Mono`) also failed. Unusable for verification. |
| 4 | **`get_fx_presets` cannot list names.** | Returns a count only, with a note saying so. |
| 5 | **`>` comments in the RPP header silently destroy the project.** | Comments inserted after `<REAPER_PROJECT …>` made REAPER open the file with **0 tracks** while the file still contained 1 `<TRACK>` and 4 `<VST>`. A literal `<SEND>` inside a comment was also consumed as a real element. Comments belong at the **end** of the file. |
| 6 | **A modal dialog silently blocks the bridge.** | "Save unsaved project before closing?" (Russian UI) froze all MCP calls; timeouts only, no error. |

### 6.2 Existing `Audio\Rendered\` masters — already at the ceiling

8 files, 48 kHz, 180.000 s, no silent channels, no duplicate channels (except the deliberate
`EVIDENCE_` defect file, below).

| file | ch | bits | worst peak | worst TP | limiter work vs −4 dBTP |
|---|---|---|---|---|---|
| `gn_fold_7_1_MASTER_48k_16bit_UEimport.wav` | 8 | 16 | −4.81 | **−4.04** | 0.04 dB — idle |
| `gn_fold_7_1_MASTER_render.wav` | 8 | 24 | −4.81 | **−4.04** | 0.04 dB — idle |
| `gn_fold_5_1_SPEAKER_16bit.wav` | 6 | 16 | −4.81 | **−4.04** | 0.04 dB — idle |
| `gn_fold_2_0_SPEAKER_16bit.wav` | 2 | 16 | −4.00 | **−4.00** | 0.00 dB — idle |
| `gn_fold_BINAURAL_16bit.wav` | 2 | 16 | −4.00 | **−4.00** | 0.00 dB — idle |
| `EVIDENCE_inREAPER_2.0_…MATRIX_NOT_APPLIED.wav` | 2 | 24 | −4.81 | −4.08 | defective, see prior §7.4 |
| `EVIDENCE_inREAPER_binaural_…MATRIX_NOT_APPLIED.wav` | 2 | 24 | −4.81 | −4.06 | defective, see prior §7.4 |
| `EVIDENCE_inREAPER_5.1_…LEGS_7_8_DROPPED.wav` | 6 | 24 | −4.81 | −4.07 | **channels 3–6 are digital silence** (peak −∞) and are bit-identical to each other |

**Consequence: these are already limited** (by ReaLimit, per the prior report). Running the new
−4 dBTP Pro-L 2 stage over them is **double limiting** and will audibly flatten transients. **Feed
the chain from `Audio\Music\`, `Audio\Generated\` and `Audio\Voice\`, never from `Audio\Rendered\`.**

I independently confirmed the prior 5.1 defect: channels 3, 4, 5, 6 measure `peak = −∞` and every
pair among them is byte-identical. `FOLD_DOWN_MIX_REPORT.md` §7.3 is correct.

### 6.3 `Audio\Music\` — 12 cues, and this is where the work is

**All 12 are 48 kHz, stereo, and 24-bit.** `_postprocess.json` confirms it. **The engine rejects
24-bit**, so none of these can be imported as they stand — they must be requantised to 16-bit by
the chain's own 16-bit render, not re-encoded by hand.

| cue | dur | peak | **TP 4×** | clipped samples ≥0 dBFS | gain reduction to reach −4 dBTP |
|---|---|---|---|---|---|
| `MUS_Chase_2.wav` | 60.0 s | −0.00 | **+0.53** | 1 | **4.53 dB** ← worst |
| `STG_Jumpscare.wav` | 5.1 s | −0.00 | **+0.27** | 1 | 4.27 dB |
| `MUS_Chase_1.wav` | 60.0 s | −0.00 | **+0.03** | 1 | 4.03 dB |
| `CS_INTRO_Arrival.wav` | 60.0 s | −0.00 | **+0.01** | 1 | 4.01 dB |
| `CS_MIDPOINT_Discovery.wav` | 45.0 s | −0.00 | **+0.01** | 7 | 4.01 dB |
| `MUS_Ambient_Factory.wav` | 86.0 s | −0.03 | **−0.03** | 0 | 3.97 dB |
| `MUS_Menu_Title.wav` | 76.0 s | −0.35 | **−0.25** | 0 | 3.75 dB |
| `CS_FINALE_Escape_Dawn.wav` | 86.0 s | −0.89 | **−0.88** | 0 | 3.12 dB |
| `MUS_Ambient_Park.wav` | 86.0 s | −1.12 | **−1.12** | 0 | 2.88 dB |
| `STG_Win_Dawn.wav` | 14.0 s | −3.92 | **−3.92** | 0 | 0.08 dB |
| `STG_Lose.wav` | 10.0 s | −7.06 | −7.06 | 0 | none — 3.06 dB headroom |
| `STG_Death.wav` | 8.0 s | −13.28 | −13.27 | 0 | none — 9.27 dB headroom |

**10 of 12 sit at or over the −4 dBTP ceiling** (`STG_Win_Dawn` at −3.92 dBTP needs only 0.08 dB, but
it is over the line). **5 of those 10 contain actual samples at ≥ 0 dBFS** — they are already clipped
*before* any limiter runs, so the limiter is repairing damage, not preventing it. `MUS_Chase_2` needs
4.53 dB of gain reduction, the heaviest load in the project.

Crest factors of 14.8–22.6 dB mean the −4 dBTP ceiling is a low-duty, safety-limiting job, not heavy
squashing — good, and worth stating because 4.5 dB of static gain on a +0.5 dBTP master is the
alternative.

**Two things the next wave must not miss:**

- **DC offset is high and systematic.** Every cue carries **+0.0006 … +0.0025** (≈ **−64 … −52 dBFS**).
  That is far above the folds in §6.2 (≤ 0.00019). It is consistent across all 12, so it originates
  upstream in the synthesis, not in the mastering chain. A DC-blocking high-pass before the limiter
  is worth considering — but that is a change to the owner's chain, so it is flagged, not applied.
- **Four cues are loopable and must stay seamless**: `MUS_Ambient_Factory`, `MUS_Menu_Title`,
  `MUS_Ambient_Park`, `CS_FINALE_Escape_Dawn` — each 86/76/86/86 s with a **4.0 s crossfade** and a
  loop point at the very end (`_postprocess.json`). Limiting the loop point region asymmetrically will
  make the seam audible. The owner's stage-1/2/3/4 chain is level-dependent (Gullfoss is dynamic, the
  two limiters are dynamic), so **render across the loop boundary** rather than trimming per pass.

### 6.4 SFX and TTS — the "Film Score 2" branch

**Every one of the 49 `Audio\Generated\` SFX and all 44 `Audio\Voice\` files are MONO, 16-bit,
48 kHz.** There is no stereo source outside `Audio\Music\`, so the mono→7.1.4 path is the normal case
and Halo handles it (the prior wave upmixed 8 legs from a mono send).

- **`Audio\Voice\` (44 files):** all peak at **exactly −1.41 dBFS** (true peaks −1.33 … −1.41) — a
  uniform XTTS peak-normalisation target. A −4 dBTP stage therefore applies a **flat ≈2.6 dB trim** to
  all 44, which is transparent. No limiter character at all.
- **`Audio\Generated\` (49 files):** peaks −5.00 … −26.00 dBFS. The loudest is `Distant_Thunder_Close`
  at **−5.00 dBTP**, so a −4 dBTP stage is **completely idle on every SFX file**. Nothing to limit.

**Concurrency note, 2026-09-28 ~08:27.** A separate agent lane began rewriting files in
`Audio\Voice\` while this wave was running (a new `Audio\Voice_Upgrade\` directory appeared in
`git status`). This wave only ever opened audio `"rb"`; it wrote no `.wav` and rendered nothing.
Because the voice numbers were taken across that boundary I **re-measured** `Audio\Voice\` afterwards:
all 44 files still peak at exactly −1.41 dBFS, so the figure above stands
(`measure_voice_recheck.txt`). Re-check it before the next wave if that lane has moved again.

Nothing in SFX/TTS is at risk of clipping. The whole limiting problem is music.

---

## 7. In-engine delivery options, with channel counts

### 7.1 The engine ceiling, verified at source

| constraint | source | value |
|---|---|---|
| Max channels per asset | `Engine/…/Public/Audio/AudioSpeakers.h:5-16` | `SPEAKER_FrontLeft … SPEAKER_RightBack`, **`SPEAKER_Count` = 8** |
| Multichannel read hard requirement | `Engine/…/Private/SoundWave.cpp:1823` | `check(ChannelOffsets.Num() == SPEAKER_Count);` |
| Bit depth | `SoundWave.cpp:1812-1817` | `if (16 != *WaveModInfo.pBitsPerSample) return false;` → **16-bit only** |
| Multichannel order | `SoundWave.cpp:1789-1799` | `DefaultChannelOrder[SPEAKER_Count]` = FL, FR, FC, **LFE**, LS, RS, LB, RB — **LFE on channel 4** |

`AudioMaxChannels=32` (`Config/DefaultEngine.ini:26`) is **not** a channel-layout control. It reaches
`FMixerDeviceSettings::MaxChannels` at `Runtime/AudioMixerCore/Private/AudioMixer.cpp:1262-1265`, and
the mixer **logs it by the name "Max Channels (voices)"** at `AudioMixerDevice.cpp:2107-2113`. Its
struct comment in `Classes/Sound/AudioSettings.h:87-90` is *"The number of audio channels that can be
used at once"*, defaulting to 32. So it is a **simultaneous-voice cap**, exactly as stated — and
separately irrelevant to a single asset's layout. *(Do not confuse it with the same-named
`STAT_AudioMaxChannels` at `AudioDevice.cpp:4909`, which is the legacy device's channel count.)*

### 7.2 The options

| # | Option | Ch | UE-importable? | Notes |
|---|---|---|---|---|
| **A** | **7.1 speaker, 16-bit/48 k** | **8** | ✅ | Native Halo render. **Recommended primary.** Already proven: the prior wave produced and verified this exact file. |
| **B** | 5.1, 16-bit/48 k | 6 | ✅ | Fold from 7.1. Prior fold verified exact (max abs error 0.000e+00). |
| **C** | 2.0 stereo, 16-bit/48 k | 2 | ✅ | For players with no surround. Must be peak-matched; expect −6 to −9 dB below A (prior report §4.2). |
| **D** | **7.1.4 master, 12 ch** | **12** | ❌ **IMPOSSIBLE** | `SPEAKER_Count` is 8; the `check()` at `:1823` fails. **Archival / REAPER only.** |
| **E** | 1st-order ambisonic bed | 4 | ⚠️ unverified | `bIsAmbisonics` exists (`SoundWave.h:718-722`) and routes to a Master Ambisonics Submix. But the project sets `SpatializationPlugin=Resonance Audio` (discontinued by Google) and I found no engine-side statement of the supported channel count. **2nd-order (9 ch) would break the 8-channel rule anyway.** Not recommended. |
| **F** | Split 7.1.4 into per-speaker-group assets (8-ch core + height group) | 8 + n | ⚠️ awkward | The height group has no UE speaker to land on; it would have to be re-folded into LS/RS/LB/RB in-engine, which is what option A already does at render time. **Strictly worse than A.** |

**No option delivers 7.1.4 to the engine. That is a hard engine limit, not a packaging problem.**

### 7.3 Recommendation — render the chain twice, do not fold 12 → 8

Render the identical chain twice and change only Halo's output format:

- **Pass A — archival:** Halo → **7.1.4**, 12 ch, lossless. This is the owner's real 7.1.4 master.
  It is preserved, it is the thing worth keeping, and it is the input for any future Atmos/Atmos-style
  deliverable. It is **not** an engine asset.
- **Pass B — engine:** Halo → **7.1**, 8 ch, 16-bit, 48 kHz. **This is the UE import.**

Why native rather than folding 12 → 8: Halo computes the height placement itself, so a native 7.1
render keeps its own chosen distribution, whereas folding after the fact invents a height→back
coefficient that nobody mixed against. The prior wave already had to bolt on a Channel Mapper
correction because Halo's balance came out with LB/RB clipping and FC 25 dB down — better to let Halo
target 7.1 directly than to inherit a 7.1.4 render's balance and then correct it.

**Delivery set = A (8 ch) + B (6 ch) + C (2 ch).** Keep D (12 ch) in `Audio\Rendered\` for the
record. Do not ship the binaural fold — UE has no binaural output path (prior report §9).

### 7.4 Lossless masters, lossless in-engine, and a selectable lossy tier

All three of the owner's requirements are already satisfiable, and the lossless half is **already
configured**:

| requirement | mechanism | status |
|---|---|---|
| **Lossless masters** | Render pass A as 32-bit float / 24-bit WAV, plus the untouched sources. Never re-quantise a master. | ✅ by construction |
| **Lossless in-engine** | `Config/DefaultEngine.ini:632` → `DefaultAudioCompressionType=PCM` under `[/script/Engine.AudioSettings]`. `PCM` is documented as *"Uncompressed audio … extremely cheap to decode"* (`AudioSettings.h:65-66`). Reinforced by `bAllowPCMBufferGen=True` (`:598`) and `bResampleForDevice=False` (`:35`) with `MaxSampleRate=48000` (`:36`) so nothing resamples. | ✅ **already in place** |
| **Selectable lossy tier** | Same key, `EDefaultAudioCompressionType` (`AudioSettings.h:56-76`): `BinkAudio`, `ADPCM`, `PCM`, `Opus`, `PlatformSpecific`, `RADAudio` | ✅ available — see caveat |

**Caveat that will silently waste the next wave:** codec choice happens at **import/cook time**, not
at runtime, so there is no in-game quality toggle. `AudioCompressionQuality` **does not exist in this
engine install** (0 hits across `Engine/Source` and `BaseEngine.ini`), so that name is inert. The real
per-asset knob is `USoundWave::CompressionQuality` (`SoundWave.h:427-429`), and its own doc comment
reads:

> *"Platform agnostic compression quality. **1..100 with 1 being best compression and 100 being best
> quality. ADPCM and PCM sound asset compression types ignore this parameter.**"*

Two consequences, both easy to get backwards:

- **1 = best compression, 100 = best quality** — the *opposite* of the note left in
  `Config/DefaultEngine.ini:622-623` by the 2026-09-26 session, which says "1 = BEST QUALITY". The
  engine source is authoritative; that inline comment is wrong.
- **PCM and ADPCM both ignore `CompressionQuality` entirely.** So neither the current lossless tier
  nor the recommended ADPCM tier exposes a per-asset quality dial — the knob only becomes meaningful
  for Bink/Opus/RAD, and those are unavailable under the zero-purchase rule. **In practice the
  "selectable" part of the lossy tier is a single project-wide switch between two fixed-quality
  tiers, not a per-asset quality control.** The owner should be told this rather than discovering it.

A "settings menu → audio quality" option can therefore only control **loudness**
(`GNGameUserSettings::MasterLoudnessDb`), not codec. Do not promise a runtime codec switch.

**Recommended lossy tier, zero-purchase:** `DefaultAudioCompressionType=ADPCM` — *"time-domain codec
that has fixed-sized quality and about ~4x compression ratio, but is relatively cheap to decode"*
(`AudioSettings.h:62-63`). It is already in the engine's format list (`BaseEngine.ini:1777`).
`+AllWaveFormats=PCM, ADPCM, OPUS, OGG, BINKA, RADA` at `BaseEngine.ini:1775-1780`.

**Do not use Bink or RAD:** they are not installed, they are third-party/licensed, and the
zero-purchase rule forbids acquiring them. Note that
`FallbackFormat=BINKA` and `PlatformFormat=BINKA` (`BaseEngine.ini:1792-1793`) are the *engine's*
defaults and the project does **not** override them, so when switching to ADPCM it is worth
*considering* also setting `PlatformFormat=ADPCM` / `FallbackFormat=ADPCM` under
`[/Script/WindowsTargetPlatform.WindowsTargetSettings]` so no Bink dependency is ever taken.
**I have not tested this** — testing needs a cook, which touches the editor and the build and is out
of scope for this wave. **Marked UNVERIFIED.** I did not edit `Config\`; it is not mine.

---

## 8. The one thing most likely to block the next wave

**The two Halo Upmix presets do not exist.** `Pop & Rock 2` and `Film Score 2` are in no plugin on
this machine — "Rock" and "Score" are **zero occurrences** in the Halo binary and in all 19 installed
VST3s. Stage 3 of a four-stage chain cannot be configured as written, and stage 3 is the stage that
defines the 7.1.4 output format and therefore the shape of the whole delivery. Nothing else in this
wave is close to blocking:

- all four plugins installed and instantiating ✅
- the 12-channel / Pro-L 2-on-7.1.4 structural risk cleared by test ✅
- both Pro-L 2 presets exist (one under a different spelling) ✅
- Gullfoss Recover and Tame exist and are set ✅
- the engine ceiling is documented with source citations ✅

**The owner needs to supply two replacement Halo settings, or confirm which Halo preset set is
intended.** Three concrete ways forward, in the order I would try them:

1. **Look in the plugin.** Open Halo Upmix in REAPER, open its preset browser, and read the actual
   list. The factory presets live inside the binary (`PRESETDATA`/`PRESETNAME` keys) and its on-disk
   folder is empty, so the GUI is the only place to read them. If genre presets exist under different
   names, the owner's memory of the names is the thing to reconcile.
2. **Check the licence tier.** Halo Upmix's feature set varies by licence. If the owner recalls these
   names from a Halo Upmix 2 / different product, the installed **v1.7.1.5** may simply predate them.
3. **Fall back to Halo's own defaults** and treat the genre distinction as a mix decision instead of
   a preset: set the output format per render pass, start from the default, and let the two
   music-vs-SFX differences come from the separate render passes and the pre-limiter, not from a
   missing preset. This is the option that unblocks the wave today, and it costs nothing in
   structure — only in the specific tonal character the owner was reaching for.

**Second-order item, not a blocker but easy to trip on:** all 12 music cues are **24-bit** and
**5 of them are already clipped at 0 dBFS**, so they need requantisation to 16-bit and real gain
reduction. And the existing `Audio\Rendered\` masters are already at −4 dBTP, so the chain must be
fed from `Audio\Music\`, `Audio\Generated\` and `Audio\Voice\` — never from `Audio\Rendered\`.

---

## 9. Files

| path | what |
|---|---|
| `E:\GNight\Audio\REAPER\gn_master_chain_2026-09-28.rpp` | **The deliverable.** 12-channel single-track chain, stages 1–4 in author order, Gullfoss 0.20/0.20, `RENDER_FMT 0 12 0`. Opens clean; verified after save + reload. |
| `E:\GNight\_staging\audio\measure_audio.py` | Read-only measurement tool with a self-testing true-peak meter. |
| `E:\GNight\_staging\audio\measure_{music,rendered,sfx_tts}.txt` | Raw measurement output. |
| `E:\GNight\_staging\audio\measurements_{music,rendered,sfx_tts}.json` | Same, machine-readable. |
| `E:\GNight\_staging\audio\_scaffold_seed.rpp` | The verified-good 12-channel project the template was derived from. |
| `E:\GNight\_staging\audio\vstcache_BEFORE.ini` | Pre-rescan plugin cache, kept as the before/after proof for §2.1. |

Untouched, as required: every `.wav` in `Audio\`, `Config\`, the editor, and C++.
`Config/DefaultEngine.ini` shows as `M` in `git status` from a **prior** session (dated 2026-09-26,
the `DefaultAudioCompressionType=PCM` change) — this wave only read it.

## 10. Reproduction

```powershell
# plugin cache before/after
Copy-Item "$env:APPDATA\REAPER\reaper-vstplugins64.ini" E:\GNight\_staging\audio\vstcache_BEFORE.ini
Start-Process 'C:\Program Files\REAPER (x64)\reaper.exe' -ArgumentList '-new','-nosplash'
# then diff the cache; add each plugin by its REAPER name and read offline:false

# measurement (self-testing; aborts rather than publishing bad numbers)
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\audio\measure_audio.py E:\GNight\Audio\Music

# engine facts
rg -n "SPEAKER_Count" C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h
Get-Content C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Private\SoundWave.cpp | Select-Object -Skip 1811 -First 2
```

REAPER is left **open** with `gn_master_chain_2026-09-28.rpp` loaded and the MCP bridge live, so the
next wave can start immediately.
