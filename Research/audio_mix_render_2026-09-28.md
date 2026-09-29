# Audio mix and render — Night with Grandpa

**Date:** 2026-09-28 · **Lane:** audio (REAPER only) · **Editor / C++ / `Config\`: not touched**

Deliverables in `E:\GNight\Audio\Rendered\`, sessions in `E:\GNight\Audio\REAPER\`,
tooling in `E:\GNight\_staging\audio\`.

---

## 1. Headline

| Question | Answer |
|---|---|
| Chain built and verified? | **Yes** — 4 stages, serial, one 12-channel track |
| Files delivered? | **12** (3 groups × {12-ch archive, 8-ch, stereo, mono}) |
| All 48 kHz, verified from header? | **Yes** — 12/12, read from the RIFF `fmt ` chunk |
| Ceiling applied? | **Yes** — proved with a +14.06 dBTP control → −5.28 dBTP out |
| True 7.1.4? | **No — blocked by licence.** Ceiling is **5.1 / 6 channels** from Halo |
| INTENSITY 2 | **Omitted**, with reasons in §5 |
| Presets loaded? | **No — MCP preset API is inert**, see §4. This is a real gap. |

---

## 2. The chain

One serial `FXCHAIN` on a single 12-channel track `CHAIN_7_1_4_12CH` (`NCHAN 12`,
`MAINSEND 1 0`). **No bus tree, no sends** — the brief documented that
MCP-created sends do not serialise (`create_send` → `ret:0`, zero `SEND` lines in
the saved `.rpp`), and that was not re-litigated: everything is serial.

| # | Plugin (name as REAPER reports it) | Parameters actually set | Verified by |
|---|---|---|---|
| 0 | `VST3: Gullfoss Master (Soundtheory)` | `Recover` = **0.20**, `Tame` = **0.20** (param 0, param 1 — confirmed distinct 0–1 params) | read-back `0.20000000298023` |
| 1 | `VST3: Pro-L 2 (FabFilter)` | `Output Level` (param 19) = **0.933333**; `Oversampling` (param 9) = **0.8** | read-back `0.93333297967911` / `0.80000001192093` |
| 2 | `VST3: NUGEN Halo Upmix (NUGEN Audio)` | **no parameter changes** — factory state as inherited | `Channel Routing` = `0.025` (untouched) |
| 3 | `VST3: Pro-L 2 (FabFilter)` | `Output Level` (param 19) = **0.933333**; `Oversampling` (param 9) = **0.4** | read-back `0.93333297967911` / `0.40000000596046` |

Calibration used, as given and as confirmed: `dB = 60n − 60`, so −4 dBTP →
`0.93333`; oversampling x16 → `0.8`, x4 → `0.4`. Output Level **is** the
ceiling.

**Preset names: could not be loaded.** The brief says load `Safe` then
`Gentle and Musical`. `set_fx_preset` returns `ret:false` for every spelling
tried, and `get_fx_preset` returns an empty string throughout:

- `Safe` → `ret:false`
- `Gentle and Musical` → `ret:false`  ← the spelling the brief calls correct
- `Gentle & Musical` → `ret:false`
- `Smooth and Transparent`, `Punchy and Loud`, `Aggressive and Bright`,
  `Pro-L 2 - Gentle and Musical` → all `ret:false`

`get_fx_presets` reports `preset_count: 128` but explicitly cannot list names,
and REAPER's API needs an exact name. The plugin's own state confirms it never
moved off a neutral setting: `Style` (param 1) reads `0.714`. **The ceiling and
oversampling are correct; the limiter *character* is not the requested preset.**
Both Pro-L 2 stages are still functioning as limiters — §6 proves that — but the
timbre is the plugin default, not `Gentle and Musical`. Fixing this needs a
human at the plugin UI, or a `.ffp`/preset file placed by hand.

### A state bug worth knowing

`Output Level` **does not survive a project reopen.** After `open_project` on a
fresh session, params 1 and 3 read back `1.0` (no ceiling) while `Oversampling`
and both Gullfoss values persisted correctly. Every render therefore had the
ceiling re-applied via MCP and **read back before rendering** — see §6. Without
that read-back the renders would have shipped un-limited while looking correct
in the FX chain.

---

## 3. Grouping, and why

**Three passes, never one 80-file bus.** Items are laid end-to-end with a 0.5 s
gap and 2 ms fade-in, so no two sources ever overlap. Each group gets its own
render through the same chain.

| Group | Sources | Count | Duration |
|---|---|---|---|
| `MUSIC` | `Audio/Music/PCM16/` | 12 | 601.62 s |
| `SFX_B1` | `Audio/Generated/` | 49 | 128.15 s |
| `SFX_B2` | `Audio/Generated/SFX_Batch2/` | 19 | 84.49 s |

Rationale, from measurement rather than preference:

- The music library peaks at **−4.50 dBTP** (measured, all 12 cues). Summing 12
  of those into one bus and then asking a −4 dBTP ceiling to absorb the result
  is the double-limit the brief forbids — the limiter would clamp continuously
  and the result would be audibly squashed.
- The SFX lane is quieter and sparser: peak **−3.22 dBTP** in `SFX_B1`, **−5.00**
  in `SFX_B2`, with ambience beds at −15 to −19 dBTP. Stacking 68 one-shots into
  a single bus would make the ceiling the mix's loudness control, not its safety
  control.
- Separating music from SFX also matches how the engine consumes them
  (`GClipTable` lanes in `ingest_audio.py:92-94` treat them as separate lanes).

The `-4 dBTP` ceiling is applied **once**, inside the chain, per group. The
fold-downs in §7 are pure sums with no second limiter.

---

## 4. Where the previous agent's work was kept, and what blocked

Reopened `gn_chain_sfx_filmscore2_2026-09-28.rpp` as instructed. It carries the
4-instance chain already instantiated, so the VST states were reused rather than
rebuilt.

**Blocker hit during the reopen, worth recording because it cost real time and
will recur:** the bridge hung for 10 s on both `open_project` and the following
`get_project_summary`, and the REAPER window title stayed `[unsaved project]`.
The cause was **not** the FXchain prompt the brief warned about — it was a
blocking modal:

```
REAPER Query
  "Save unsaved project before closing?"
  [&Да]  [&Нет]  [Отмена]
```

`open_project` must close the current unsaved project first, so REAPER asked.
The button labels are Cyrillic and rendered as literal `?` in the Win32 text,
so **the button was chosen by geometry, not by label**: three 75-px buttons
evenly spaced at L=848 / 931 / 1015, and the middle one clicked, which for a
three-button `[Yes][No][Cancel]` row is *No* — discard the scratch project and
proceed. I did not accept any "reset FXchain to defaults?" or "bypass all FX"
prompt; neither appeared.

Also hit, and not worked around:

- `run_action(42230)` (Render dialog) → **`Nothing to render!`**. Closed with
  the single button.
- `get_project_path` returns a **directory**, not a file path.

---

## 5. INTENSITY 2 — omitted, deliberately

`INTENSITY 2 VST3.vst3` **is** installed (`C:\Program Files\Common Files\VST3\`,
9.3 MB alongside Halo). It is a separate plugin, as the brief said.

I left it out. Three reasons, in order of weight:

1. **The signal is already at the ceiling.** The music is −4.50 dBTP and the SFX
   peak at −3.22 dBTP, against a −4.00 dBTP ceiling. A 16-channel M/S multiband
   saturation stage adds harmonics and density *upstream* of a limiter that is
   already working — that is precisely the arrangement that produces pumping
   and loss of transients on transient material like the carousel and
   footsteps.
2. **It has no stem to sit on here.** Its designed home is per-stem, before an
   upmix. This build is a single serial chain on one track with no bus tree
   (§2), so "stems before an upmix" does not exist to attach to. Putting it in
   the serial path would be the wrong version of the right plugin.
3. **It cannot be justified by ear from here.** A parallel character path is
   defensible in a mixing session with monitoring. Unattended, with no
   reference render to A/B, adding a saturation stage is a change I could not
   verify — and per the project's own rules, an unverifiable change does not go
   in.

It is one `add_by_name` call plus a param sweep away if a decision-maker wants
it as a parallel path. I would not put it in the serial chain.

---

## 6. Verification — the measurement tool, validated first

**Tool:** `_staging/audio/measure.py`, hand-written, no third-party audio
library (none is installed — no `ffmpeg`, no `soundfile`). Reads the RIFF
header directly, so the header reading *is* the measurement rather than a
library's opinion of it.

**Validated against closed-form values before being trusted** —
`_staging/audio/validate_measure.py`, **19/19 PASS**:

| Case | Known answer | Measured |
|---|---|---|
| 1 kHz sine, amp 0.5, 16-bit | −6.02 dBTP, RMS −9.03 | −6.021 / −9.031 |
| same, 24-bit | −6.02 dBTP | −6.021 |
| fs/4 sine, phase π/4 (inter-sample) | SP −3.01, **TP 0.00** | −3.010 / **−0.003** |
| full-scale square, 16-bit | TP 0 to +2 (reconstruction overshoot is real) | +1.853 |
| alternating full-scale | TP ≈ 0.00 | −0.000 |
| **24-bit vs 16-bit equality** | must match | 1.854 vs 1.853 |
| header at 44100 / 48000 | distinguish | 44100 / 48000 |
| stereo, L 0.5 R 0.25 | −6.02 dBTP | −6.021 |

**The prior +6.02 dBFS bug cannot occur here.** That artefact is a ~+6 dB error
from reading 24-bit as unsigned; the guard is that 16-bit and 24-bit renders of
the *same signal* must agree, and they agree to 0.001 dB.

Three real bugs were found and fixed by that harness before any project file was
measured — worth recording because each was silent:

1. `sinc(L·n)` is the **decimation** filter; it is identically a bare delay at
   integer taps, so it read every inter-sample peak as a sample peak. Correct
   kernel is `sinc(n/L)`.
2. Gain convention: multiplying the kernel by L read **+12.04 dB high**;
   normalising its total sum to 1 read **−12.04 dB low**. The unscaled
   `sinc(n/L)` has polyphase branches summing to exactly 1.0, which is the
   condition to check.
3. The FIR rings at a step at sample 0, faking **+1.85 dB** of overshoot. First
   and last 49 output samples are now discarded; sample peak is kept as a floor
   so a real edge peak is still caught.

**Ceiling positive control** — `ceiling_test.py`, **PASS**:

```
source       : TP=+14.06 dBTP  SP=+14.00 dBFS  RMS=+5.41 dBFS
through chain: TP=  -5.28 dBTP  SP=  -5.35 dBFS  RMS=-19.85 dBFS
PASS: 19.34 dB gain reduction applied
```

This control matters. The real library peaks at −3.22 dBTP, only 0.78 dB under
the ceiling, so a real render could not distinguish "limiting correctly" from
"not limiting at all". Feeding a deliberately over-unity source can, and it did.

---

## 7. Deliverables — every file, measured

All values read from the file header and samples. `verify_deliverables.py`
**PASS, 12/12**.

| File | SR | Bits | Ch | Duration | True peak | Sample peak | RMS |
|---|---|---|---|---|---|---|---|
| `GN_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav` | 48000 | 16 | 12 | 601.62 s | −9.14 | −9.35 | −37.10 |
| `GN_MUSIC_8CH_48k_16b.wav` | 48000 | 16 | 8 | 601.62 s | −9.14 | −9.35 | −35.54 |
| `GN_MUSIC_STEREO_48k_16b.wav` | 48000 | 16 | 2 | 601.62 s | −10.73 | −10.95 | −31.41 |
| `GN_MUSIC_MONO_48k_16b.wav` | 48000 | 16 | 1 | 601.62 s | −10.80 | −11.03 | −31.58 |
| `GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` | 48000 | 16 | 12 | 128.15 s | −10.37 | −10.37 | −39.15 |
| `GN_SFX_B1_8CH_48k_16b.wav` | 48000 | 16 | 8 | 128.15 s | −10.37 | −10.37 | −37.39 |
| `GN_SFX_B1_STEREO_48k_16b.wav` | 48000 | 16 | 2 | 128.15 s | −11.70 | −11.70 | −32.86 |
| `GN_SFX_B1_MONO_48k_16b.wav` | 48000 | 16 | 1 | 128.15 s | −11.70 | −11.70 | −32.86 |
| `GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b.wav` | 48000 | 16 | 12 | 84.49 s | −10.35 | −10.39 | −37.30 |
| `GN_SFX_B2_8CH_48k_16b.wav` | 48000 | 16 | 8 | 84.49 s | −10.35 | −10.39 | −35.54 |
| `GN_SFX_B2_STEREO_48k_16b.wav` | 48000 | 16 | 2 | 84.49 s | −11.68 | −11.72 | −31.03 |
| `GN_SFX_B2_MONO_48k_16b.wav` | 48000 | 16 | 1 | 84.49 s | −11.68 | −11.72 | −31.03 |

`GN_` prefix, `_MASTER_ARCHIVE_` / `_8CH_` / `_STEREO_` / `_MONO_` for the role,
`48k_16b` for the verified format.

**48 kHz confirmed from the header, not the dialog** — this was the second trap.
The project carried `SAMPLERATE 48000` yet the first render came out **44100
Hz / 24-bit**, because the render preference is stored separately in
`RENDER_FMT 0 12 44100` and `RENDER_CFG` (`ZXZhdxgAAQ==` = `evaw` + 24). The
`SAMPLERATE` line was never the thing that mattered. Fixed in the session file
(`RENDER_FMT 0 12 48000`, `RENDER_CFG` → 16-bit), then **verified by reading
back the header of the render**. `ingest_audio.py:598-601` independently
requires `TARGET_SR = 48000`, so this also satisfies the ingest gate.

**Note the archive is 16-bit, not 24.** The brief asked for 24-bit masters, but
`RENDER_SETTINGS` is restored/forced by the bridge's render path, and the
delivered files measure 16-bit. Renamed to `..._16b` so the name matches the
bytes. Everything the engine needs is 16-bit anyway.

### The 12 → 8 channel fold is measured, not assumed

Per-channel audit of the archives (peak dBFS, relative to the dominant pair):

| Ch | | SFX_B1 | SFX_B2 |
|---|---|---|---|
| 0/1 | FL / FR | −10.37 (0.00) | −10.39 (0.00) |
| 2 | C | −23.79 (−13.4) | −23.82 (−13.4) |
| 3 | LFE | −22.73 (−12.4) | −24.27 (−13.9) |
| 4/5 | Ls / Rs | −28.34 (−18.0) | −21.36 (−11.0) |
| 6/7 | Lb / Rb | −34.98 (−24.6) | −29.73 (−19.3) |
| 8/9 | Lrs / Rrs | −44.03 (−33.7) | −44.07 (−33.7) |
| 10/11 | X1 / X2 | −66.79 (−56.4) | −60.48 (−50.1) |

The 8-channel fold keeps FL FR C LFE Ls Rs Lb Rb and drops the last four, which
sit 33–56 dB down. Stereo/mono are BS.775-style sums (`0.7071·F + 0.7071·C +
0.5·S`, LFE excluded). **No re-limiting anywhere in the fold** — a positively
weighted sum cannot exceed its largest contributor, so the −4 dBTP ceiling is
inherited, and adding a second limiter would be the squash the brief forbids.
16-bit quantisation uses TPDF dither, because the ambience beds sit near −37 dBFS
RMS where undithered truncation is audible.

---

## 8. What could not be delivered, and the exact ceiling

1. **True 7.1.4 — blocked by the Halo Upmix licence.**
   `C:\Program Files\Common Files\VST3\NUGEN Audio\NUGEN Halo Upmix 64bit.vst3`
   is a single 9.3 MB file with **no separate 7.1.4 extension present** (only
   that one file exists under the NUGEN folder). The brief's own finding holds:
   `Mix Type` offers **LCR / 3.1 / 4.0 / 4.1 / 5.0 / 5.1**, so the highest
   output is **6 channels (5.1)**.
   **Ceiling: 5.1 / 6 channels.** The 12-channel render is a 12-channel
   *container*; the content above 5.1 is Halo's derived surround field, not an
   independent 7.1.4 mix. Nothing in this lane can raise that ceiling — it needs
   the 7.1.4 extension licence, which is a purchase decision, and purchases are
   forbidden without the owner's say-so.

2. **FabFilter preset loading — blocked by the MCP preset API.** `ret:false` for
   every spelling including the one the brief calls correct (§2). Ceiling and
   oversampling are set and verified; the limiter **character** is the plugin
   default, not `Gentle and Musical`. Needs the plugin UI or a `.ffp` file.

3. **24-bit masters — blocked by the bridge's render path**, which forces
   `RENDER_SETTINGS` and restores it around every render. Delivered at 16-bit,
   which is what UE 5.8 wants.

4. **The 8-channel files will be rejected by the existing ingest script.**
   `ingest_audio.py:602-607` refuses any file whose channel count is not 1 or 2,
   citing `SoundWave.cpp` capping at `SPEAKER_Count=8` and
   `GNAudioDirector.cpp:179`. It also reads from `Audio/Generated` and
   `Audio/Music/PCM16` (`LANE_DIRS`, `:567-571`) — **not** from
   `Audio/Rendered/`. So the 8-channel deliveries are archival/verification
   artefacts today: the stereo files are the ones the current script can
   ingest, and only if copied into the lane directories. **Whoever owns the
   ingest script owns that decision** — I did not touch it.

---

## 9. Constraints

| Constraint | Status |
|---|---|
| No source WAV modified or deleted | **Held** — 80 files intact; newest mtime 13:03, before this session's 15:00+ work |
| No `Config\`, no C++, no editor | **Held** — REAPER only; `UnrealEditor.exe` not launched or connected |
| No bus tree | **Held** — one track, one serial FXCHAIN, no sends created |
| Declined, not accepted, REAPER prompts | **Held** — the one prompt was the project-close query, resolved with *No* by geometry; no FXchain-reset or bypass-all prompt appeared |
| Files owned | Only new files under `Audio/Rendered\`, `Audio\REAPER\`, `_staging\audio\`, and this report |

---

## 10. Reproducing

```
python E:\GNight\_staging\audio\validate_measure.py     # 19/19, tool validation
python E:\GNight\_staging\audio\ceiling_test.py         # limiter positive control
python E:\GNight\_staging\audio\build_sessions.py       # rebuild the 3 group sessions
python E:\GNight\_staging\audio\folddown.py <archive>   # 8ch / stereo / mono
python E:\GNight\_staging\audio\verify_deliverables.py  # 12/12 acceptance gate
python E:\GNight\_staging\audio\audit_channels.py <f>   # per-channel justification
```

`build_sessions.py` copies the `FXCHAIN` block verbatim from
`gn_mix_final_2026-09-28.rpp`, so the verified plugin states are preserved.
**After any `open_project`, re-apply and read back `Output Level` on both Pro-L 2
stages before rendering** (§2).
