# TTS Report - "Night with Grandpa" voice pack
`E:\GNight\Audio\Voice` | generated 2026-09-13 10:40 | 44 WAV (22 lines x RU/EN), 48 kHz PCM_16 mono, total 138.4 s

> **⚠ SUPERSEDED 2026-09-28 — this report describes a pack that no longer ships.**
> The XTTS-v2 pack documented below was replaced in `Audio\Voice\` by **VoxCPM2**
> (Apache-2.0), with a procedural clip for `grandpa_01_ru`. The files this report
> describes are archived, unmodified, at
> `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\`.
>
> The document is kept as the record of **how the baseline was produced** — the
> Silero reference selection, the F0 sweep, the pitch-shifting — which is still
> the provenance for the *references* every later model was cut against, and for
> the `silero_backup\` fallback set it names (now archived at
> `Audio\Archive\silero_backup\`; see the correction at Layer 1). It is no longer a description of
> what the engine plays. For that, read `PACK_PROVENANCE.md` in this folder.
>
> Its figures (138.4 s total, and the 8.89 % mean WER) are XTTS's. VoxCPM2's
> measured total is shorter and its mean WER is 7.03 %; both are in
> `Audio\Voice_Upgrade\_ab_data\`.

## Pipeline actually used (two layers)
1. **Layer 1 - Silero TTS (base timbres + guaranteed fallback).**
   Local, CPU, fast. Hub repo: `snakers4/silero-models` (the old
   `snakers4/silero-tts` repo is gone/private; silero-models ships the same
   `silero_tts` entrypoint).
   - RU: package `v4_ru` - Grandpa=`eugene` (F0 88 Hz), Ignat=`aidar` (136 Hz),
     Grandma=`kseniya` (267 Hz); pitch/speed via tape-resample +
     `torchaudio.functional.pitch_shift`.
   - EN: package `v3_en` (119 speakers `en_0..en_117`; **`v4_en` no longer
     exists** in the official models.yml). Voices picked by objective F0 sweep
     over 48 candidates (`_sweep.json`, now archived at
     `Audio\Archive\legacy_voice_audits\`): Grandpa=`en_46` (101 Hz),
     Ignat=`en_21` (265 Hz), Grandma=`en_11` (259 Hz).
   All 44 Silero renders are preserved in `silero_backup\` as the full
   fallback set. ⛔ **CORRECTED 2026-12-07:** the set now lives at
   `Audio\Archive\silero_backup\` — 44/44 WAVs, all 44 tracked in git — because
   packaging stages the whole `Audio\Voice\` folder. The `Audio\Voice\silero_backup\`
   path this report names is absent from disk and from git (0 tracked paths).
   Receipt: `_staging\roadmap\subtitle_audit.md` SUB-2. ⚠ Re-running the
   historical `.tts/gen_xtts.py` would re-create `Audio\Voice\silero_backup\` as
   an **empty** folder (`:15-17`), so copy the archive back there first.
2. **Layer 2 - Coqui XTTS-v2 (final voice set).**
   `coqui-tts` 0.27.5 (idiap fork, pip, works on Python 3.13) + CUDA on the
   RTX 3070 (~7-8 GB VRAM in use alongside desktop; fp16 weights). Each
   character\language voice is **cloned from a fixed Silero reference clip**
   (the character's longest clean line) for consistent identity across all
   lines. XTTS output (24 kHz) is resampled to 48 kHz, edge-trimmed,
   fade-in/out 15 ms, peak-normalized to 0.85.
   - Speeds: Grandpa 0.85, Ignat 1.0, Grandma 1.0.
   - **QA:** every file checked for duration vs syllable count, RMS, clipping;
     then an **ASR audit** (whisper-small on CUDA) transcribed all 44 files -
     text similarity >= 0.85 for 41/42 checkable files (2 interjection lines -
     "Tsss..." / "Shhh..." - can't be ASR-scored; the RU hush was verified as a
     single sustained fricative by envelope shape instead). 3 initially bad
     files (hallucinated repeats / wrong words) were regenerated via
     temperature/speed/reference sweeps until they passed.
   - Result: **44/44 final files are XTTS-v2**; 0 files needed the Silero
     fallback in the end.

## Why this setup
- Fully local, no cloud TTS, no per-line costs; RU+EN from the same two models.
- Distinct characters: three different cloned timbres (low old man / boy /
  warm elderly woman) x two languages, further separated by speed.
- XTTS-v2 quality (prosody, whisper-ish delivery) > Silero for acted horror
  lines; Silero remains an instant, dependency-free fallback.

## Exact regen commands
```bat
:: env (already installed in E:\GNight\.tts)
"C:\Program Files\Python313\python.exe" -m venv E:\GNight\.tts
E:\GNight\.tts\Scripts\python.exe -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
E:\GNight\.tts\Scripts\python.exe -m pip install numpy soundfile omegaconf coqui-tts transformers==4.57.3

:: layer 1: Silero baseline (also refreshes silero_backup\)
E:\GNight\.tts\Scripts\python.exe E:\GNight\.tts\gen_voice.py
:: layer 2: XTTS-v2 cloned set (requires silero_backup\ as refs)
E:\GNight\.tts\Scripts\python.exe E:\GNight\.tts\gen_xtts.py
:: fixes for known-hard lines (Tsss, Little Ignat, Grandpa?..Is that you?)
E:\GNight\.tts\Scripts\python.exe E:\GNight\.tts\gen_xtts_fix.py
E:\GNight\.tts\Scripts\python.exe E:\GNight\.tts\gen_fix2.py
:: audit (optional): whisper-small transcription check of all files
E:\GNight\.tts\Scripts\python.exe E:\GNight\.tts\asr_audit.py
```
Voice/timbre config lives in `gen_voice.py` (Silero `CFG` dict - the cloned
timbres inherit from it) and `gen_xtts.py` (`REF` + `SPEED` dicts).
Full wipe + regen: delete `ignat_*_??.wav grandpa_*_??.wav grandma_*_??.wav`
in `E:\GNight\Audio\Voice` and run both scripts in order.

## Voice configuration summary
| Character | Silero RU voice | Silero EN voice | XTTS clone ref (RU/EN) | XTTS speed |
|---|---|---|---|---|
| Grandpa (hoarse, wet, slow, tender) | `eugene` -3 st, 0.90x | `en_46` -3 st, 0.90x | grandpa_04 (both) | 0.85 |
| Ignat (scared 11-y.o., breathy, tense) | `aidar` +2 st, 1.06x | `en_21` +2 st, 1.06x | ignat_05 (both) | 1.00 |
| Grandma (warm, sleepy, via phone) | `kseniya` as-is | `en_11` as-is | grandma_01 (both) | 1.00 |

## File list with durations (44 files)
| File | Duration | Source |
|---|---|---|
| `ignat_01_ru.wav` | 3.72 s | xtts |
| `ignat_01_en.wav` | 3.46 s | xtts |
| `ignat_02_ru.wav` | 2.80 s | xtts |
| `ignat_02_en.wav` | 2.86 s | xtts |
| `ignat_03_ru.wav` | 3.52 s | xtts |
| `ignat_03_en.wav` | 3.10 s | xtts |
| `ignat_04_ru.wav` | 3.03 s | xtts |
| `ignat_04_en.wav` | 2.91 s | xtts |
| `ignat_05_ru.wav` | 4.37 s | xtts |
| `ignat_05_en.wav` | 4.13 s | xtts |
| `ignat_06_ru.wav` | 4.06 s | xtts |
| `ignat_06_en.wav` | 2.70 s | xtts |
| `ignat_07_ru.wav` | 1.76 s | xtts |
| `ignat_07_en.wav` | 1.65 s | xtts |
| `ignat_08_ru.wav` | 4.70 s | xtts |
| `ignat_08_en.wav` | 2.07 s | xtts |
| `ignat_09_ru.wav` | 2.40 s | xtts |
| `ignat_09_en.wav` | 2.60 s | xtts |
| `ignat_10_ru.wav` | 5.75 s | xtts |
| `ignat_10_en.wav` | 3.81 s | xtts |
| `grandpa_01_ru.wav` | 1.56 s | xtts |
| `grandpa_01_en.wav` | 1.05 s | xtts |
| `grandpa_02_ru.wav` | 1.83 s | xtts |
| `grandpa_02_en.wav` | 1.16 s | xtts |
| `grandpa_03_ru.wav` | 4.28 s | xtts |
| `grandpa_03_en.wav` | 3.00 s | xtts |
| `grandpa_04_ru.wav` | 5.93 s | xtts |
| `grandpa_04_en.wav` | 3.07 s | xtts |
| `grandpa_05_ru.wav` | 2.18 s | xtts |
| `grandpa_05_en.wav` | 1.84 s | xtts |
| `grandpa_06_ru.wav` | 3.33 s | xtts |
| `grandpa_06_en.wav` | 3.59 s | xtts |
| `grandpa_07_ru.wav` | 4.73 s | xtts |
| `grandpa_07_en.wav` | 2.91 s | xtts |
| `grandpa_08_ru.wav` | 3.75 s | xtts |
| `grandpa_08_en.wav` | 2.83 s | xtts |
| `grandma_01_ru.wav` | 4.32 s | xtts |
| `grandma_01_en.wav` | 3.97 s | xtts |
| `grandma_02_ru.wav` | 2.11 s | xtts |
| `grandma_02_en.wav` | 2.72 s | xtts |
| `grandma_03_ru.wav` | 3.59 s | xtts |
| `grandma_03_en.wav` | 4.13 s | xtts |
| `grandma_04_ru.wav` | 2.54 s | xtts |
| `grandma_04_en.wav` | 2.63 s | xtts |

## Subtitles
- `subtitles.json` - per line: `file`, `file_en`, `speaker`, `text_ru`,
  `text_en`, `dur_ru`, `dur_en` (actual audio durations).
- `subtitles.srt` (RU) / `subtitles_en.srt` (EN) - 22 sequential entries, one
  per line and millisecond-exact. ⛔ **CORRECTED 2026-12-07:** the old text here
  read "3 s each (00:00:00 -> 00:01:06)"; the live files are per-line — block
  lengths RU 0.870-3.882 s and EN 1.258-3.706 s, totals **RU 49.193 s** and
  **EN 54.547 s**, with 22/22 blocks matching `dur_ru`/`dur_en` exactly and
  every start equal to the previous end. Also measured: neither file carries a
  UTF-8 BOM (both begin `31 0a`, the ASCII block number), so the "with BOM"
  note is stale too. Receipt: `_staging\roadmap\subtitle_audit.md` §1,
  re-measured 2026-12-07.

## QA artifacts (XTTS era — ARCHIVED 2026-12-10)
⛔ **CORRECTED 2026-12-10:** these files used to sit in `Audio\Voice\` and were
staged into every packaged build, because the packaging directive
`+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")`
(`Config\DefaultGame.ini:116` at this HEAD) copies that folder recursively.
They were moved (git renames, history kept) to
`Audio\Archive\legacy_voice_audits\` — **8 files, 25 994 B** — so the staged
folder now holds only the 44 WAVs, the live manifest and its two SRTs.
- `_asr_audit.json` - XTTS-era whisper-small transcripts + similarity per file.
- `_xtts_log.json` - XTTS-era per-file attempt/provenance.
- `_durations.json` - ⛔ **NOT "final measured durations"** (the pre-2026-12-10
  label). They are XTTS-era durations, superseded 2026-09-28: **0 of 44 values
  match the live VoxCPM2 manifest within 5 ms** (e.g. `ignat_01_ru` 3.72 s here
  vs 1.838 s live); they equal the archived XTTS WAVs rounded to 2 dp. Use
  `subtitles.json` (`dur_ru`/`dur_en`) for live durations.
  `_sweep.json` - Silero EN voice F0 sweep used for voice selection.
- Four pre-retime snapshots are archived with them:
  `subtitles.json.bak-20260925-213738`,
  `subtitles.json.bak-pre-retime-20260928`,
  `subtitles.srt.bak-20260925-213738`,
  `subtitles_en.srt.bak-20260925-213738`.
- `silero_backup\` - complete 44-file Silero fallback set. ⛔ **CORRECTED
  2026-12-07:** now archived at `Audio\Archive\silero_backup\` (44/44 tracked);
  `Audio\Voice\silero_backup\` does not exist on disk or in git.

## Notes / licensing
- XTTS-v2 is Coqui Public Model License (CPML) - **non-commercial**. Fine for
  this non-commercial indie prototype; swap to the Silero set (copy
  `Audio\Archive\silero_backup\*` over the `Audio\Voice\` folder) if the game
  ever goes commercial without a Coqui license.
- Windows/Python 3.13 specifics solved along the way: cu121 wheels don't exist
  for cp313 (used cu124 + torch 2.6.0); `snakers4/silero-tts` repo 404s (used
  `silero-models`); `v4_en` model was discontinued (used `v3_en`);
  transformers 5.x broke coqui-tts imports (pinned 4.57.3); idiap fork model
  key renamed to `tts_models/multilingual/multi-dataset/xtts_v2`.
