# Voice pack provenance — what actually ships

**Written 2026-09-28 by the TTS/Audio lane.** One page, because this folder
now holds three different 44-file packs within a few hundred kilobytes of each
other and they are not interchangeable.

## The pack the engine plays

`Audio/Voice/*.wav` (44 files, 22 lines × RU/EN) is the **live** pack:

| | |
|---|---|
| Engine | **VoxCPM2**, 43 files |
| Licence | **Apache-2.0** |
| Format | 48 kHz · mono · PCM_16 · peak −1.41 dBFS · 0 clipped samples |
| Exception | `grandpa_01_ru.wav` — **procedural**, not VoxCPM2 |
| Source | `Audio/Voice_Upgrade/voxcpm2/` + `Audio/Voice_Upgrade/procedural/` |

`GNVoiceSubsystem::ResolveVoiceFile` resolves every id to
`<project>/Audio/Voice/<file>`. Nothing else is on the playback path.

### Why `grandpa_01_ru` is not a TTS render

Grandpa's signature is `"Тс-с-с..."` — a hush, not a word. Every TTS pronounces
it as a word: VoxCPM2's render measures **fricative ratio 0.042**, the lowest of
the three packs, i.e. almost no sibilant energy. Its apparently *better* ASR
score on this cue is an artefact — the ASR wrote `ТССС!` and scored it 1.0 WER
against a 1-token reference, which says nothing about whether it sounds like a
hush. The clip in `procedural/` is synthesised directly (tongue-teeth click,
two band-limited sibilant releases, a wet room floor, F0 78 Hz from the Silero
reference) and is **0.870 s**.

Note the EN half of the same line (`grandpa_01_en`, `"Shhh..."`) **is** a
VoxCPM2 render at 1.466 s and stays one — no procedural EN exists, and the cue
is an interjection either way.

## The other two packs — neither ships

| Folder | What it is | Licence | Why it is not live |
|---|---|---|---|
| `Audio/Voice_Upgrade/voxcpm2/` | Render source for the live pack | Apache-2.0 | The master copy. Kept, so a re-cut never has to re-render. |
| `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` | **The superseded baseline** — the 44 files that used to be in `Audio/Voice/` | CPML, non-commercial | Replaced 2026-09-28. Mean WER 8.89 %, 3.86× worse worst-case DC offset (`grandpa_01_en` sits at 1.17 % FS = −38.6 dBFS). Archived **outside** `Audio/Voice/` on purpose: packaging stages that whole folder, and 13 MB of dead audio would ship. |
| `Audio/Voice/silero_backup/` | **A third pack, and the oldest.** The 6 render references every TTS was cut against. | CC BY-NC-SA 4.0 | **Not** a backup of the shipped pack. Verified: 0 of 44 files byte-identical to either the XTTS baseline or VoxCPM2. Untouched by the swap. |

## Chatterbox — rendered, measured, rejected

`Audio/Voice_Upgrade/chatterbox/` (MIT) is complete and stays on disk as a
measured alternative. It was rejected on **voice identity, not licence**: it
drifts Grandpa **+47 % in F0**, versus VoxCPM2 holding 1.003 of the reference
(MFCC cosine 0.9578). It is 7× faster and uses half the VRAM; that did not
outweigh a different-sounding antagonist. The numbers are in
`_ab_data/meas_chatterbox.json` and `_ab_data/voice_identity.json`.

## Durations

`subtitles.json` `dur_ru`/`dur_en` are the **measured** PCM lengths of the
files in this folder, to three decimals. They are not estimates and not typed
by hand — worst deviation from the true sample count is **0.50 ms**, which is
the rounding of the last printed digit. `GNVoiceSubsystem` times subtitles off
the *measured* length anyway, so these fields are a cross-check, not the clock.

`grandpa_01_ru` is **0.870 s**, not 1.154 s: 1.154 was the VoxCPM2 render's
length, retained by mistake until the procedural clip replaced it.

## Verifying without the editor

```
python Audio\Voice_Upgrade\_ab_data\finalise_voice.py
```

Re-measures all 44 files through a hand-rolled copy of the engine's own RIFF
walk (`GNVoiceSubsystem::ParseWav`), so the durations it prints are the ones
the engine will compute. In-editor, `gn.voice.list` resolves every id in both
languages and prints the same table.
