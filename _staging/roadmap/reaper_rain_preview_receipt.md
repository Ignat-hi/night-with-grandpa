# REAPER preview — three candidate rain replacements, mixed and measured

**Date:** 2026-12-07 · **Lane:** audio-replacements / REAPER preview
**Status:** DONE (mix built, rendered, measured) — with one incident and one mix finding, both below.
**Scope honoured:** no edits to `Audio/`, `Source/`, `Config/`, `Content/` or git. Writes only under
`E:\GNight\_staging\audio_replacements\reaper_preview\` plus this receipt.

---

## 0. Headline numbers

| Item | Value |
|---|---|
| Preview render | `E:\GNight\_staging\audio_replacements\reaper_preview\gn_rain_preview_mix.wav` |
| Container | **48 000 Hz / 24-bit / 2 ch / 60.000 s** (2 880 000 frames, RIFF consistent) |
| Size / SHA-256 | **17 280 690 B** / `44f04737aa3989afaee4e51bf8be9804ec8029a7561cffb3f57946c5343df0e2` |
| Integrated loudness | **−26.99 LUFS** (file instrument) · **−27.01 LUFS** (REAPER) |
| True peak | **−8.75 dBFS** (4× file) · **−8.74 dBTP** (REAPER) |
| Loudness range | 9.15 LU (file) · 8.3 LU (REAPER) |
| Samples over 0 dBFS | **0** |
| −4.00 dBTP ceiling | **PASS** — −8.75 dBTP, 4.75 dB margin |
| Beta 1 bed-role loudness rule | **PASS numerically** — effective −26.99 + (−8.0) = **−34.99 LUFS** ≤ −26.0 target |
| Mix balance vs the old bed | **CHANGED**: +26.30 / +13.93 / −10.07 dB per layer at the same trims (§5) |

---

## 1. What was done

1. Read `_staging/roadmap/audio_replacements_receipt.md` §4 and confirmed the three finalists exist
   under `_staging/audio_replacements/` (sizes and SHA-256 prefixes match that receipt).
2. Brought REAPER up and connected the MCP bridge (it was **down**; see §7).
3. Created a **new** project `gn_rain_preview.rpp` in `_staging/audio_replacements/reaper_preview/`
   (nothing existing was overwritten), 48 kHz project rate, stereo 24-bit WAV render settings.
4. Inserted the three candidates on three tracks **named exactly as the destination beds**, with the
   destination project's own trim (`VOLPAN 0.31622776601684` = **−10.0 dB**, copied from
   `Audio/REAPER/gn_mix_7_1_4.rpp:1347`, `:1401`, `:1450`).
5. Puddle item trimmed to **60.0 s**, matching the destination's `AMB_PUDDLE__SC_Bed` item
   (`gn_mix_7_1_4.rpp:1424` `LENGTH 60`). Rain and storm items keep their full source lengths.
6. Applied the **master limiter the destination project actually carries** — ReaLimit (Cockos) —
   with its settings read parameter-by-parameter from the open destination project (§4).
7. Rendered 60 s, measured the render with two independent instruments, measured each layer
   in place, and measured the three **old** sources at the same −10 dB trim as a control (§5).

### Files

| Path | Bytes | SHA-256 |
|---|---|---|
| `reaper_preview\gn_rain_preview.rpp` | 5 807 | `f67212331b49c13dba7779ce724927815d1d2bac3f7bd8a81006be43568ba0f8` |
| `reaper_preview\gn_rain_preview_mix.wav` | 17 280 690 | `44f04737aa3989afaee4e51bf8be9804ec8029a7561cffb3f57946c5343df0e2` |

Self-contained media beside the project (REAPER's own "copy media to project directory" behaviour;
each verified byte-identical to its source before being relied on):

| Copy in `reaper_preview\` | Bytes | SHA-256 |
|---|---|---|
| `Storm_in_Quebec_2023-08-10.flac` | 155 729 858 | `56999c9903161ba44429d4b6cb4f5ef54b6e94197e2513b37e83daf4ca01742a` |
| `Rain_droplets_on_surface.flac` | 38 000 620 | `ad446b9c20708b6265958ec214a33e1262dcbfa560b72d120f1440756104f6ab` |
| `Tempete_Quebec_ville_2023-08-12.flac` | 520 295 050 | `599a0e18028a50b6d222de36faeeeb9ba23023e40bf87aa600cf7a8ceac2cd8d` |

The `.rpp` references these as project-relative basenames (REAPER's saved form). An earlier saving
had bare names with no copies present; the copies now make that form valid, so the project reopens
self-contained. Old-source copies that a temporary measurement pass dragged into the folder were
deleted after the pass (they were not part of the project).

### Project contents

| Track | Source item | Item length | Track trim |
|---|---|---|---|
| `AMB_RAIN__SC_Bed` | `Storm_in_Quebec_2023-08-10.flac` | 1563.842 s | −10.0 dB |
| `AMB_PUDDLE__SC_Bed` | `Rain_droplets_on_surface.flac` | **60.0 s** (trimmed from 91.3) | −10.0 dB |
| `AMB_STORM__SC_Bed` | `Tempete_Quebec_ville_2023-08-12.flac` | 4190.417 s | −10.0 dB |

Master FX: **ReaLimit (Cockos)** only — Threshold 0.8, Ceiling 0.8, Release 0.35481339693069,
Bypass 0, Wet 1.0 (normalized, as read from the destination and written back identically).
No bus tracks: the destination's `BUS_AMB_*` tracks are all unity (`VOLPAN 1`), so the stereo
preview routes the three sources straight to the master with the same gain. Pro-Q 4 on
`BUS_AMB_RAIN` was not replicated: it carries its "Default, Clean, Start" preset, which is a flat
starting point, and the docs do not specify an EQ curve for the beds.

---

## 2. Measurements — the rendered preview

Two instruments, independent code paths:

**`REAPER measure_loudness` (master, 0–60 s, post-FX):**

```
integrated_lufs -27.01   short_term_max_lufs -22.19   momentary_max_lufs -18.99
loudness_range_lu 8.3    true_peak_dbtp -8.74        sample_peak_dbfs -8.75
samples_over_0dbfs 0.0   duration 60.0
```

**`.tools/audio/measure_wav.py` on the file (stdlib RIFF + BS.1770-4, 4× true peak):**

```
48 000 Hz / 24-bit / 2 ch / 60.000 s / frames 2 880 000 / riff_size_consistent true
sample_peak_dbfs -8.75   true_peak_4x_dbfs -8.75
RMS L -28.185 dBFS       RMS R -28.063 dBFS
integrated_lufs -26.99   loudness_range_lu 9.15   block_max -19.28
```

Agreement between instruments: **0.02 LU** on integrated loudness, **0.01 dB** on true peak.

### PASS / FAIL, numerically

| Gate | Rule | Measured | Verdict |
|---|---|---|---|
| True-peak ceiling | ≤ −4.00 dBTP | **−8.75 dBTP** | **PASS**, 4.75 dB margin |
| Clipping | 0 samples ≥ 0 dBFS | **0** | **PASS** |
| Format | 48 kHz / 24-bit / stereo | **48 000 / 24 / 2** | **PASS** |
| Duration | 60 s preview | **60.000 s** | **PASS** |
| Bed-role loudness (beta1 receipt §2.1 rule, advisory here) | effective ≤ −26.0 + 0.1 LUFS (bed path −8.0 dB) | **−34.99 LUFS effective** | **PASS numerically** |

**Caveat on the loudness row:** the Beta 1 rule is written for the 12 shipped music cues
(`file LUFS + path gain`). This render is a **source-bed premix**, not a delivered cue; the
comparison is included because the brief asked for it, and it demonstrates the bed sits well
under the target rather than over it.

---

## 3. Per-layer measurements (each item through its own −10 dB track, pre-master)

| Layer | Integrated | True peak | LRA | Duration | Over 0 dBFS |
|---|---|---|---|---|---|
| RAIN — Quebec storm | **−31.61 LUFS** | −10.00 dBTP | 9.2 LU | 1563.842 s | 0 |
| PUDDLE — droplets | **−26.73 LUFS** | −8.64 dBTP | 10.0 LU | 60.0 s | 0 |
| STORM — Tempete | **−39.03 LUFS** | −9.99 dBTP | 25.1 LU | 4190.416 s | 0 |

The storm layer is **7.4 dB below the rain bed and 12.3 dB below the puddle** by integrated
loudness, yet its true peak (−9.99) is close to theirs because of thunder transients
(momentary max −20.75 LUFS, LRA 25.1 LU). That is a wide-dynamics under-layer, not a steady bed.

---

## 4. The chain, and what could not be applied

**Destination master chain, measured from the open project:** `gn_mix_7_1_4.rpp` master carries
exactly one FX — `VST: ReaLimit (Cockos)` — with Threshold 0.8, Ceiling 0.8, Release
0.35481339693069, Bypass 0, Wet 1.0 (normalized 0–1, read via `track_fx_get_param`). The preview
uses the same plugin with the same values.

**Pro-L 2 — documented preset could NOT be applied, and this is recorded, not hidden.**
`track_fx_add_by_name(-1, "VST3: Pro-L 2 (FabFilter)")` succeeded (fx index 0).
`get_fx_presets` reported **128 presets but no names** ("REAPER's API cannot list preset names").
`set_fx_preset("Gentle and Musical")` — the exact spelling documented at
`Audio/REAPER/gn_master_chain_2026-09-28.rpp:1225` — returned **`ret: false`**;
`set_fx_preset("Default")` returned **`ret: false`** as well. There is no
`reaper-fxpresets.ini` on this machine (no REAPER-side presets exist), and REAPER's
`TrackFX_SetPreset` cannot address the VST3 factory programs by name here. Pro-L 2 was therefore
removed and the destination's real ReaLimit chain used instead.

Supporting context from the docs: `Research/beta1_receipt_2026-10-26.md:72-76` already **retracts**
the old "master chain ending in Pro-L 2" claim — *"described a project that has no artifact"*.
The only master-chain artifact the project actually has is the ReaLimit in `gn_mix_7_1_4.rpp`,
which is what this preview reproduces.

**Gullfoss Master and NUGEN Halo Upmix** are installed but were **not** applied: Gullfoss is not in
the destination master chain, and Halo Upmix is the 7.1.4 upmix stage (stage 3 of the template),
which a stereo preview deliberately omits. Their documented settings are template prose with
unresolved items (`gn_master_chain_2026-09-28.rpp:1218-1225`), not a shipped chain.

**Limiter ceiling verified by measurement.** With the three source trims raised to **+2 dB**
(pre-FX; peak ≈ +5.7 dB into the limiter), a 3 s render clamps at
**sample peak −4.809 dBFS / true peak −4.809 dBTP**. On ReaLimit's −24…0 dB parameter range,
normalized 0.8 = −4.8 dB, which matches. The destination's ceiling is therefore **−4.8 dBTP** —
**stricter** than the −4.00 dBTP contract, so a limited mix cannot breach the gate by construction.

**Method note, kept because it cost a render:** the first clamp test raised the **master fader**
(+12 dB). The master fader is post-FX, so that test clipped at 0 dBFS and proved nothing about the
limiter. The valid test raises the level **before** the limiter (source trims). The earlier
Pro-L 2 calibration render suffered from the same mistake and is discarded.

---

## 5. The mix finding: a straight swap does NOT preserve the bed's balance

The control: the three **old** sources were inserted on temporary tracks at the **same −10 dB
trim**, measured item-by-item, then the tracks were deleted (project verified back to 3 tracks).

| Layer | OLD source | OLD integrated | OLD true peak | NEW integrated | Δ (new − old) |
|---|---|---|---|---|---|
| RAIN | `RainOnBlinds_16min.flac` | **−57.91 LUFS** | −24.05 dBTP | −31.61 LUFS | **+26.30 dB** |
| PUDDLE | `PuddleSplash_60s.flac` | **−40.66 LUFS** | −10.48 dBTP | −26.73 LUFS | **+13.93 dB** |
| STORM | `RainStorm_Night_Poland.flac` | **−28.96 LUFS** | −10.04 dBTP | −39.03 LUFS | **−10.07 dB** |

So at the destination's existing trims the replacement set lands with a completely different
balance: the rain becomes ~26 dB louder, the puddle ~14 dB louder, and the storm ~10 dB quieter
than the layers they replace. The old bed was storm-dominant with a near-inaudible rain; the new
set is puddle/rain-forward with a quiet storm under-layer.

**Trim deltas that would preserve the old measured layer levels** (T′ = −10 + (old − new)):

| Layer | Trim to preserve old level |
|---|---|
| RAIN | **−36.30 dB** |
| PUDDLE | **−23.93 dB** |
| STORM | **+0.07 dB** (≈ 0 dB) |

⚠ Preservation is offered as the objective reference, not as a recommendation: −36.3 dB renders a
rain bed effectively inaudible, which is what the old file already was. **Re-authoring the three
gains to taste is an owner decision**; the numbers above are what a swap must reckon with either way.

---

## 6. What remains before an owner-approved swap

1. **Human listening.** Nobody has heard the candidates or this premix. Character is inferred from
   the source receipt's acoustic profiles and these measurements (`UNVERIFIED`).
2. **Choose the balance.** Either apply the preservation deltas in §5 or re-author the three track
   gains deliberately. The preview project as shipped uses the destination's existing −10 dB trims.
3. **Quarantine the originals** — move (never delete) `Audio\Raw\RainOnBlinds_16min.flac`,
   `PuddleSplash_60s.flac`, `RainStorm_Night_Poland.flac` to
   `Audio\QUARANTINE_NONSHIPPABLE\`.
4. **Convert to the mix contract offline:** Tempete 44.1 → 48 kHz, droplets 96 → 48 kHz, Quebec
   already 48 kHz; deliver 48 kHz / 24-bit stereo. (This preview relied on REAPER's render-time
   resampling at the 48 kHz project rate; the swap should not.)
5. **Repoint `Audio\REAPER\gn_mix_7_1_4.rpp`** item `FILE` lines — `:1391` (rain), `:1440` (puddle),
   `:1489` (storm) per `audio_replacements_receipt.md` §5.2; **re-verify the line numbers at swap
   time**, they move.
6. **Re-render the 12-channel bed** (`RENDER_FMT 0 12 0`, 48 kHz) and the stereo fold, then re-import
   into `Content/` through the owning step.
7. **Update provenance:** `AUDIO_SOURCES.md:205-207` (three `NO — replaced` historical rows + three
   `YES` rows with URL/licence/hash), summary counts `:113-118`, the ambience/puddle rows `:291-292`;
   regenerate `Audio/audio_audit.json` with `audit_audio.py` (measure-only).

---

## 7. Incidents and method record

### 7.1 The bridge was down at session start

`mcp__reaper__get_project_summary` was called first, as instructed. REAPER was not running
(only two `twelvetake-reaper-mcp.exe` server processes were). The call **timed out after 1810 s**
with the server's exact abort text: *"MCP server 'reaper' tool 'get_project_summary' sent no
response or progress for 1810s; aborting."* Per the brief, the bridge was revived and retried once:
REAPER was launched from `C:\Program Files\REAPER (x64)\reaper.exe` with `-new`; REAPER's
`Scripts\__startup.lua` auto-loads `Scripts\reaper_mcp_bridge.lua`; the retry returned a valid
empty project (`track_count 0`). No python/ffmpeg substitute was used anywhere in the REAPER work.

### 7.2 The active project changed under the build — edits were reversed, nothing was saved

While the preview was being built, `get_all_tracks` returned **13** tracks: the three just created
plus the destination project's ten (GUIDs match `gn_mix_7_1_4.rpp`). REAPER's window title read
`gn_mix_7_1_4 [modified] [proj 2/2]` — the bridge had been answering on the destination tab, not
the preview tab. The cause is **not established**: a second reaper-MCP server process exists on the
machine and REAPER held two project tabs; either could explain it.

Recovery, measured rather than assumed:

- Undid one step at a time with `get_undo_state` between calls: `MCP: insert audio file` ×3,
  `MCP: set track volume`, `MCP: insert track` ×3 → undo history **empty** (`can_undo` absent).
- Re-read the project: **10 tracks**, same names and GUIDs as `gn_mix_7_1_4.rpp`, bed volumes
  −10 dB, voice −6 dB, buses 0 dB, master ReaLimit, `RainOnBlinds_16min.flac` back on
  `AMB_RAIN__SC_Bed`, **no** preview items anywhere.
- **No save was issued to that tab.** `Audio/REAPER/gn_mix_7_1_4.rpp` was never written; its bytes
  on disk are unchanged. The tab still reads `[modified]` because undo marks a project dirty —
  its **content** matches the file. If any lane saves that tab, verify before doing so.

The preview was then rebuilt on the correct tab, and the project name was checked immediately
before every mutating call after that point.

### 7.3 Tool calls that mattered

| Call | Result |
|---|---|
| `get_project_summary` | timed out 1810 s (bridge down) |
| `Start-Process reaper.exe -new` + poll | REAPER up; bridge auto-loaded; retry `get_project_summary` OK |
| `open_project(seed)` | `gn_rain_preview`, 0 tracks |
| `insert_track` ×3 / `set_track_volume` ×3 / `insert_audio_file` ×3 | first pass: landed on the wrong tab (§7.2), undone |
| `undo` ×8 + `get_undo_state` | destination restored; history empty |
| `run_action 40862` | switched back to `gn_rain_preview` |
| rebuild: `insert_track` ×3, `set_track_volume` ×3, `insert_audio_file` ×3, `set_item_length(1,0,60)` | 3 tracks, correct items |
| `track_fx_add_by_name(-1,"VST3: Pro-L 2 (FabFilter)")` | OK, index 0 |
| `get_fx_presets` / `set_fx_preset("Gentle and Musical")` / `("Default")` | 128 presets, no names; `ret: false` twice |
| `track_fx_get_param_name` 0–23 | Gain, Style, Lookahead, …, **Oversampling (9)**, True Peak Limiting (10), **Output Level (18)** |
| `run_action 40861` → destination; `track_fx_get_list(-1)`, `get_num_params`, names + values; `run_action 40862` back | ReaLimit: Threshold/Ceiling 0.8, Release 0.354813…, Wet 1.0, Bypass 0 |
| `track_fx_delete(-1,0)`, `track_fx_add_by_name(-1,"ReaLimit")`, `set_param` ×5, read-back | chain replicated exactly |
| `save_project` | `gn_rain_preview.rpp` written (5 807 B) |
| `render_project(0,60)` | `gn_rain_preview_mix.wav`, peak −8.75 dBFS, processing `{}` |
| `measure_loudness(master,0,60)` | −27.01 LUFS / −8.74 dBTP / LRA 8.3 / 0 over |
| `measure_loudness(item)` ×3 | per-layer table §3 |
| temp tracks + `measure_loudness(item)` ×3 + `delete_track` ×3 | old-source control table §5; project back to 3 tracks |
| clamp test: track trims +2 dB, `render_project(0,3)` | −4.809 dBTP — limiter ceiling confirmed |

---

## 8. UNVERIFIED / residuals

1. **No human listening** of the candidates or the premix. Every character claim is acoustic
   metadata or measurement, not an audition.
2. **The old-source comparison** used REAPER item renders (dry-run) in this session;
   `measure_wav.py` reads only RIFF/WAV, so the FLACs could not be cross-checked with the file
   instrument. The *new* layers were cross-checked only indirectly (the mix render agrees between
   both instruments to 0.02 LU).
3. **ReaLimit's normalized→dB mapping** is inferred from one clamp test (0.8 → −4.809 dBTP) and
   the −24…0 dB range; it was not read from the plugin's UI.
4. **The preview project was not reopened from disk** after saving. Its media paths are exactly the
   form REAPER wrote (project-relative basenames), and the copies beside it are byte-identical to
   the sources, so a reopen should resolve; that reopen was not exercised.
5. **Pro-L 2's "Gentle and Musical" was never applied.** The claim that the destination's ReaLimit
   is the project's only real master chain rests on `gn_mix_7_1_4.rpp` (inspected directly) and the
   Beta 1 receipt's own retraction (`beta1_receipt_2026-10-26.md:72-76`).
6. The `−34.99 LUFS effective` PASS uses the bed-role path gain (−8.0 dB) from
   `_staging/roadmap/audio_loudness_gate.py`; it is a numeric check on a premix, not a ship gate.
