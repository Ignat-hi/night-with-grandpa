# Voice / subtitle data audit — 2026-12-07

Read-only audit lane. HEAD `b0cb55e`, working tree as found. The only write is this file.
No build, no editor, no project edit, no commit.

**Instruments.** Python 3.13 (`-I`) hand-rolled RIFF walk over all 44 WAV headers (headers only,
no audio decoded); an independent JSON read of `Audio/Voice/subtitles.json`; an independent
re-read of both SRT sidecars against the manifest; the project's own suite receipt
`_staging/testrun_w99e1_nullrhi.log.copy`; packaged/PIE logs. Source citations are `file:line`
re-read in this session.

---

## Verdict

**The shipped voice/subtitle data is consistent.** 22 manifest entries × RU/EN = 44 WAVs, all
present, all canonical 48 kHz mono 16-bit PCM, and every file's real frame count is **exactly**
`round(dur × 48000)` — worst deviation **0.000000 s** across all 44. No duplicate ids, no empty
or placeholder text, RU text Cyrillic in 22/22 rows, EN text Cyrillic-free. The runtime does not
trust the manifest for subtitle timing anyway: it times off the decoded PCM
(`GNVoiceSubsystem.cpp:619`, `:650-651`), so a re-render cannot desync a subtitle.

**No defect was found in the shipped manifest or the 44 WAVs.** The defects found are
data-hygiene and documentation defects around them — stale pre-VoxCPM2 artifacts living inside
the staged folder, two stale claims in shipped docs, and one stale acceptance grep in a test
header. None of them changes runtime behaviour today. One coverage gap: the subtitle widget has
no test at all.

---

## 1. `Audio/Voice/subtitles.json` — shape and text

Path `Audio/Voice/subtitles.json` (5 877 B, UTF-8, no BOM, 200 lines). 22 entries.

| # | `file` | `speaker` | `dur_ru` (s) | `dur_en` (s) |
|---|---|---|---|---|
| 1 | ignat_01_ru.wav | Ignat | 1.838 | 1.779 |
| 2 | ignat_02_ru.wav | Ignat | 2.239 | 2.973 |
| 3 | ignat_03_ru.wav | Ignat | 2.796 | 3.065 |
| 4 | ignat_04_ru.wav | Ignat | 2.680 | 2.929 |
| 5 | ignat_05_ru.wav | Ignat | 3.882 | 2.828 |
| 6 | ignat_06_ru.wav | Ignat | 2.251 | 3.190 |
| 7 | ignat_07_ru.wav | Ignat | 1.688 | 1.788 |
| 8 | ignat_08_ru.wav | Ignat | 2.289 | 2.205 |
| 9 | ignat_09_ru.wav | Ignat | 3.518 | 2.355 |
| 10 | ignat_10_ru.wav | Ignat | 2.920 | 3.211 |
| 11 | grandpa_01_ru.wav | Grandpa | 0.870 | 1.466 |
| 12 | grandpa_02_ru.wav | Grandpa | 1.050 | 1.258 |
| 13 | grandpa_03_ru.wav | Grandpa | 1.526 | 1.698 |
| 14 | grandpa_04_ru.wav | Grandpa | 2.360 | 2.771 |
| 15 | grandpa_05_ru.wav | Grandpa | 1.578 | 2.121 |
| 16 | grandpa_06_ru.wav | Grandpa | 2.112 | 2.745 |
| 17 | grandpa_07_ru.wav | Grandpa | 2.023 | 2.945 |
| 18 | grandpa_08_ru.wav | Grandpa | 2.465 | 2.701 |
| 19 | grandma_01_ru.wav | Grandma | 3.351 | 3.119 |
| 20 | grandma_02_ru.wav | Grandma | 1.961 | 1.883 |
| 21 | grandma_03_ru.wav | Grandma | 2.039 | 3.706 |
| 22 | grandma_04_ru.wav | Grandma | 1.757 | 1.811 |

Speakers: Ignat 10, Grandpa 8, Grandma 4. Only keys are `file`, `file_en`, `speaker`, `text_ru`,
`text_en`, `dur_ru`, `dur_en` — exactly the seven the production loader requires
(`GNVoiceSubsystem.cpp:408-415`).

| Check | Result |
|---|---|
| Entries | 22 |
| Filenames (RU+EN) | 44 total, **44 unique** — 0 duplicates |
| Line keys (filename minus `_ru`/`_en`) | **22 unique** |
| Files present on disk | **44/44**, 0 missing, 0 extra (`Audio/Voice/*.wav` = 44) |
| Empty fields | **0** (all 7 fields non-empty in all 22 rows) |
| Placeholder text (`TODO/TBD/XXX/LOREM/PLACEHOLDER/FIXME`) | **0** |
| RU text contains Cyrillic | **22/22 (100 %)** |
| RU text contains Latin letters or digits | **0** |
| EN text contains Cyrillic | **0** |
| EN text contains non-ASCII | **0** |
| Leading/trailing whitespace / double spaces | **0** |
| Filename matches `<speaker>_NN_(ru|en).wav` | **44/44** |
| `speaker` matches filename prefix | **22/22** |
| RU/EN text identical (would be a localisation bug) | **0** |
| Durations positive | **22/22** |
| RU duration range | min 0.870 s, max 3.882 s, mean 2.236 s |
| EN duration range | min 1.258 s, max 3.706 s, mean 2.479 s |
| EN longer than RU | 16 of 22 (RU longer on 6, equal on 0) |
| Widest RU/EN gap | **grandma_03: 2.039 vs 3.706 = 1.667 s** |

Note: the widest gap matters because the widget must survive the per-row maximum and the two
languages run on separate timelines (`GNSubtitleWidget.h:77-93`). That header's figures
(RU mean 2236 ms, EN mean 2479 ms, max gap 1667 ms) are **confirmed exactly** by this
re-measurement.

### SRT sidecars

Both exist at top level and were re-checked block by block:

- `Audio/Voice/subtitles.srt` — 22 blocks, RU. Every block's `(end − start)` equals `dur_ru`
  exactly and every start equals the previous end; cumulative timeline total **49.193 s**;
  block text equals `text_ru` exactly. **22/22 exact.**
- `Audio/Voice/subtitles_en.srt` — 22 blocks, EN. Same check against `dur_en`, total
  **54.547 s**, text equals `text_en` exactly. **22/22 exact.**

---

## 2. WAV header audit — all 44 files

Header-only RIFF walk; no audio decoded, per the brief.

For every one of the 44 files: RIFF/WAVE container, RIFF chunk size == file size − 8,
chunk list exactly `[fmt , data]`, `fmt` size 16, **format tag 1 (PCM)**, **channels 1**,
**sample rate 48 000**, byte rate 96 000, **block align 2**, **bits 16**, `data` size equal to
`frames × 2`.

| Check | Result |
|---|---|
| Canonical RIFF layout (`fmt(16)` then `data` only) | **44/44** |
| Format tag = 1 (PCM) | **44/44** |
| Channels = 1 (mono) | **44/44** |
| Sample rate = 48 000 Hz | **44/44** |
| Bit depth = 16 | **44/44** |
| Block align = 2, byte rate = 96 000 | **44/44** |
| Frames == `round(dur × 48000)` **exactly** | **44/44** |
| Worst \|declared − measured\| | **0.000000 s** (every file exact) |
| Total audio | RU 49.193 s + EN 54.547 s = **103.740 s** |

This independently reproduces the suite's own measurement: `worst_over=+0.000000 s
worst_under=0.000000 s tolerance=0.001000 s` at
`_staging/testrun_w99e1_nullrhi.log.copy:4346`.

Note on exactness: every declared duration has 3 decimals, and `x.xxx × 48000` is always an
integer (`x.xxx × 48 × 1000`), so an exact frame match is the only correct state. The Beta 1
conform (`_staging/w49_voice_conform.py`, AGENTS §6 item 7) is what produced it; the older
0.19 ms-class drifts visible in `Research/evidence/pi_parknight_cutscene_2026-10-01.md:56,59`
are pre-conform history.

---

## 3. C++ consumption map (quoted `file:line`)

### Manifest load

- `Source/GrandpaNight/GNVoiceSubsystem.cpp:363` — `ManifestPath = BaseDir / "Audio/Voice/subtitles.json"` (hard-coded single root).
- `:366-383` — file read + `FJsonSerializer::Deserialize` into an array; failure logs and returns false.
- `:387-476` — per-row parse. **`TryGet*` for all seven fields** (`:408-415`), with the comment at `:398-404` explaining that `GetStringField` silently yields `""` for a missing key.
- `:428-449` — the RU/EN pair contract: both names must reduce to the same key (`KeyFromWavName`, `:42-61`), and `file == file_en` is rejected.
- `:450-455` — non-positive durations rejected.
- `:456-464` — duplicate key rejected.
- `:489-490` — the acceptance line: `voice manifest ok pairs=%d files=%d rejected=%d`.
- `:243-264` — `GNNumVoiceLineIds()` counts playable ids by walking `VoiceIdToKey` (`:212-240`), never a literal.

### Resolution and playback

- `:512-539` — `ResolveVoiceFile`: `KeyToIndex.Find` (`:518`), **returns empty on miss** (`:519-522`); the path is `<project>/Audio/Voice/<FileRu|FileEn>` (`:537-538`).
- `:541-677` — `PlayVoiceLine`: unknown id refused (`:554-559`), not-in-manifest refused (`:561-566`), no world refused (`:573-577`), unreadable WAV refused with a reason (`:600-611`, **no cross-language fallback** at `:602-605`).
- `:79-209` — `ParseWav`: mono enforced (`:165-168`), 16-bit enforced (`:169-172`), block align == frame bytes enforced (`:182-188`).
- `:619` — `ActiveWave->Duration = Pcm.Num() / (2.0f * SampleRate)`; `:650-651` — `ActiveDuration = ActiveWave->Duration; LineTimer = ActiveDuration;` — **the subtitle window is the measured PCM, not the manifest**.
- `:656-675` — the play log, including `manifest_s=`, `drift_ms=` and `subtitle_s=`.
- `:762-804` — `TickVoice`, wall-clock based (`:777-783`), end + `OnLineFinished` broadcast (`:784-797`).
- `:699-709` — `GetActiveSubtitle`: `ActiveLang == English ? TextEn : TextRu`.
- `:711-725` — `GetSubtitleFade`: both ramp terms from the same measured duration.

### Missing-key behaviour (the brief's question)

Every id→data path is a checked lookup, not an array index:

| Path | On a missing key |
|---|---|
| `ResolveVoiceFile` (`:518-522`) | returns empty; caller refuses |
| `PlayVoiceLine` (`:561-566`) | logs `reason=not-in-manifest`, plays nothing |
| `LoadPcmFromDisk` on an empty path | fails with `file not found or unreadable` (`:500-507`) |
| `GNShotDirector.cpp:23-39` (`GNNumberedLine`) | arithmetic over the enum's contiguous runs, with `Number.Len()==2` and `Offset < Count` bounds checks; out of range → `None` |
| `GNCutsceneReceiver.cpp:114-128` / `:131-240` (`VoiceKeyToId`) | builds the map from the reflected enum, skips `None` by value and the UHT `_MAX` sentinel by name; `Find` miss → `reason=not-a-voice-line-id` (`:495-506`) |
| `GNCutsceneReceiver.cpp:508-514` | key not in the manifest → `reason=not-in-Audio/Voice/subtitles.json` |

The only residual fragility is structural, not a defect today: `GNShotDirector`'s mapping
assumes each speaker's ids are contiguous in the enum and derives ids by ordinal arithmetic
(`GNShotDirector.cpp:34-38`). It is bounds-checked, and the enum is contiguous at HEAD; inserting
an id between runs would silently redefine the mapping. `GNCutsceneReceiver` derives its names
from reflection instead (`:114-128`).

---

## 4. Subtitle widget and drift

### Widget path

- `Source/GrandpaNight/GNSubtitleWidget.cpp:117-175` — `NativeTick` polls the subsystem.
- `:130` — `const FText Line = Voice->GetActiveSubtitle();` — **RU/EN selection happens in the subsystem**, by `ActiveLang` (`GNVoiceSubsystem.cpp:699-709`), not in the widget.
- `:146-150` — empty text is the only "nothing playing" test; deliberately **not** `IsPlaying()` (`:132-141`).
- `:156-169` — `SetText` only on change; logs `[GNSubtitle] line bound: bound=… chars=… text='…'` (category `LogTemp`, not `LogGNLog`).
- `:173-174` — `DisplayOpacity = Voice->GetSubtitleFade(); SetRenderOpacity(DisplayOpacity);`
- `:183-210` — `ClearSubtitle` drives opacity only, never `Collapsed` (`:185-195`).

### Drift measurement

There is **no drift measurement in the widget.** The only drift instruments are:

1. the subsystem's play log: `drift_ms = (ManifestSeconds − ActiveDuration) × 1000`
   (`GNVoiceSubsystem.cpp:660`, printed at `:670`);
2. the data test `GrandpaNight.Voice.SubtitleWindowWithinAudio`
   (`Source/GrandpaNight/Tests/GNSubtitleTests.cpp:707-828`), which decodes each file and asserts
   `|declared − measured| <= 0.001 s` (`:752-753`, `:805-806`).

### What the current tests assert

All eight voice tests are **Success** in the 2026-12-07 receipt:

| Test | Verdict line in `_staging/testrun_w99e1_nullrhi.log.copy` |
|---|---|
| `GrandpaNight.Voice.AllFilesArePcm16Mono48k` | `:4271` Success |
| `GrandpaNight.Voice.AllFortyFourIdsResolve` | `:4279` Success |
| `GrandpaNight.Voice.BadIdAndMissingFileAreRefused` | `:4292` Success |
| `GrandpaNight.Voice.ManifestIsWellFormed` | `:4303` Success |
| `GrandpaNight.Voice.MidPlaybackLanguageSwitchKeepsLineId` | `:4320` Success |
| `GrandpaNight.Voice.RuEnMappingIsBijectiveAndTotal` | `:4328` Success |
| `GrandpaNight.Voice.SetLanguageFlipsResolutionAndIsIdempotent` | `:4338` Success |
| `GrandpaNight.Voice.SubtitleWindowWithinAudio` | `:4347` Success |

- `ManifestIsWellFormed` (`:465-515`): 22 pairs; per row RU/EN share a key, key/RU text/EN text
  non-empty, durations positive, **RU text != EN text**; 22 distinct RU names, EN names, keys.
- `AllFortyFourIdsResolve` (`:517-566`): enum exposes 22 ids; every id+language resolves to an
  existing file; total 44.
- `RuEnMappingIsBijectiveAndTotal` (`:569-648`): the set of 44 declared filenames equals the set
  of 44 resolved filenames — so a renamed or extra manifest row fails.
- `AllFilesArePcm16Mono48k` (`:654-701`): every file decodes through the **production**
  `ParseWav`; rate is 48 000; PCM non-empty; even byte count; 44 checked.
- `SubtitleWindowWithinAudio` (`:707-828`): the ±1 ms data gate described above, plus a logged
  `worst_over/worst_under` evidence line.
- `SetLanguageFlipsResolutionAndIsIdempotent` (`:834-921`): language flip changes the resolved
  `_ru`/`_en` file; repeated call is a no-op; every id maps to a `_ru`/`_en` pair.
- `BadIdAndMissingFileAreRefused` (`:923-980`): `None`, id 999 and id 23 refused; no-world play
  refused; a missing WAV and a non-RIFF file (the JSON itself) refused **with a reason**; clean
  state afterwards.
- `MidPlaybackLanguageSwitchKeepsLineId` (`:982-1089`): with a real world but no pawn, play
  succeeds, active id and subtitle text match the manifest, fade starts at 0, `SetLanguage`
  keeps the line id and swaps RU↔EN text in both directions, and a second line replaces the
  first.

### What the tests do not assert

- **No test constructs or ticks `UGNSubtitleWidget`.** Grep over `Source/GrandpaNight/Tests/`
  finds the class only in comments (`GNSubtitleTests.cpp:1043`,
  `GNHudWidgetTests.cpp:26,404`). The display path — TextBlock binding, opacity application,
  clear-on-empty, widget-level RU/EN swap, null-subsystem tolerance — is untested.
- **No test drives `TickVoice` to completion** or asserts `OnLineFinished`
  (`GNSubtitleTests.cpp:36` mentions it only in a comment).
- **No test asserts the SRT sidecars** (this audit checked them manually and they are exact).
- **No test asserts WAV contents** — silence, clipping, loudness, or that the spoken words match
  the text. The test header states this openly (`GNSubtitleTests.cpp:38-51`).
- The fade is asserted only at t=0 (`:1050`, `:974`), never mid-ramp.

### What the suite does prove end-to-end, elsewhere

`AllFortyFourIdsResolve` and the cutscene endpoint tests
(`GNCutsceneEndpointTests.cpp:1102-1269`) validate that every key named by the three cutscene
assets resolves to **exactly one** id in both languages — a 0 or ≥2 result is a named failure
(`:1223-1243`). That is the strongest cross-check between the `.uasset` payloads and the manifest,
and it is green in the suite.

---

## 5. Defects

All five are **non-runtime** today: none changes what the game plays or displays at HEAD. They
are stale artifacts and stale claims that sit on the playback path's folder or describe it.

| ID | Severity | Defect | Concrete failure scenario |
|---|---|---|---|
| SUB-1 | **Medium** | **`Audio/Voice/_regen/` is a complete pre-VoxCPM2 manifest snapshot with wrong durations.** `_regen/subtitles.json` has 3.723 / 3.456 for ignat_01, matching the archived XTTS files exactly (measured 3.723 / 3.456 in `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/`), while the live pack is 1.838 / 1.779. All 44 duration fields differ from the live manifest (0/44 identical). `_durations.json` is the same era: it equals the archived XTTS pack rounded to 2 dp on **44/44** files (worst difference 0.0049 s) and 0/44 values are identical to live. `_asr_audit.json` is a pre-fix XTTS-era ASR snapshot (its `grandpa_02_en` sim 0.522 is the old file; the shipped VoxCPM2 file measures 0.88 in `_ab_data/meas_voxcpm2.json`). | `Config/DefaultGame.ini:70` stages `../Audio/Voice`, and the project's own `PACK_PROVENANCE.md:42` records that this stages the **whole folder** ("packaging stages that whole folder, and 13 MB of dead audio would ship"), so the shipped build carries a second `subtitles.json` whose durations are up to 2.03× the truth (ignat_01_ru: 3.723 vs 1.838). Runtime never reads it — the path is hard-coded at `GNVoiceSubsystem.cpp:363` — but any tool or operator that globs `**/subtitles.json`, or a future code path that searches the folder, picks the wrong table; and `TTS_REPORT.md:145` labels `_durations.json` "final measured durations", which invites exactly that. |
| SUB-2 | Low | **`PACK_PROVENANCE.md:43` and `TTS_REPORT.md:32,147` state `Audio/Voice/silero_backup/` exists with 44 WAVs. The directory is absent** from disk and from git (0 tracked paths under it). | The documented fallback "copy `silero_backup\*` over the folder" (`TTS_REPORT.md:151-153`) cannot be executed; a licence audit is told a CC BY-NC-SA pack sits inside the staged folder when it does not. |
| SUB-3 | Low | **The test header documents a grep that no longer matches the log.** `GNSubtitleTests.cpp:45-51` says the PIE acceptance target is `[GNLog] voice play … audible=1`. At HEAD the emitted line is `… component=%d playing=%d buffered_bytes=%d chars=%d` (`GNVoiceSubsystem.cpp:670`); `audible=` exists nowhere in `Source/` except those comments and `GNVoiceSubsystem.cpp:666` (which records the rename). The rename landed in `ce1fa9e`. | An operator following the documented acceptance procedure greps `audible=1` on a healthy build, gets **zero** hits, and concludes playback is broken — the precise misreading the paragraph warns about. Current test-run lines show the real form: `_staging/testrun_w99e1_nullrhi.log:4312` `voice play id=grandpa_04 … drift_ms=+0.00 … component=0 playing=0 buffered_bytes=226560`. |
| SUB-4 | Low | **Stale measurement in a test comment.** `GNSubtitleTests.cpp:1035` justifies choosing `grandpa_04` as "the widest RU/EN split in the set: 5.93 s against 3.07 s". Those are the XTTS-era `_durations.json` values. In the live manifest grandpa_04 is **2.360 vs 2.771**, and the widest gap is **grandma_03 2.039 vs 3.706 = 1.667 s** (as `GNSubtitleWidget.h:83-86` correctly says). | No functional failure — the assertions are manifest-driven. A maintainer reusing this line as a regression fixture picks a row whose split is 0.411 s, not 2.86 s; a reviewer citing it repeats a false number. |
| SUB-5 | Low | **`PACK_PROVENANCE.md:56-60` says the worst declared-vs-sample deviation is 0.50 ms.** Measured now: **0.000 ms on all 44 files** (exact frame counts). The same correction is already recorded in `GNSubtitleTests.cpp:741-751`, but not in the shipped doc. | Someone re-derives the test tolerance as "2 × the observed 0.5 ms" instead of "2 × the data file's 3-decimal quantum"; or treats a 0.5 ms drift as the normal baseline when the conform removed it. |
| SUB-6 | Low | **`TTS_REPORT.md:139-140` describes both SRTs as "22 sequential entries, 3 s each (00:00:00 -> 00:01:06)".** Both live SRTs are per-line and millisecond-exact: RU 49.193 s, EN 54.547 s. Caveat: this file is explicitly marked **SUPERSEDED 2026-09-28** (`:4-14`), so the sentence is historical — but it is present-tense about files that are live. | A tool or editor importing "the 3-second SRTs" expects a 66 s RU timeline and gets 49.193 s; a reader comparing the doc to `Audio/Voice/subtitles.srt` sees a contradiction with no banner redirect on that line. |

**Not defects, checked and cleared:** duplicate ids (0), missing files (0), empty text (0),
placeholder text (0), non-Cyrillic RU rows (0), Cyrillic in EN (0), off-spec WAV format (0),
frame/duration mismatch (0), SRT/manifest mismatch (0), missing-key crash paths (all refused with
a log).

---

## 6. UNVERIFIED

| # | Item | Named check |
|---|---|---|
| U1 | **The spoken words match the subtitles for the shipped VoxCPM2 pack.** Machine ASR exists (`Audio/Voice_Upgrade/_ab_data/meas_voxcpm2.json`: `sim_mean 0.9808`; below 0.9: `ignat_03_ru` 0.741, `grandpa_01_ru` 0.80, `grandpa_02_en` 0.88; next lowest `ignat_06_ru` 0.915). Note the 0.80 belongs to the VoxCPM2 render of `grandpa_01_ru` that the shipped pack **replaced** with the procedural hush (covered by `meas_procedural.json`), so the shipped-pack list is `ignat_03_ru` 0.741, `grandpa_02_en` 0.88, `ignat_06_ru` 0.915. No human has listened and no test gates it. | Listen to `ignat_03_ru`, `grandpa_02_en` and `ignat_06_ru` against their `text_ru`/`text_en`, and the procedural `grandpa_01_ru` against its envelope claim; or add an ASR-similarity test at a stated threshold. The `_asr_audit.json` in the staged folder is **not** valid for this — it is the pre-fix XTTS-era audit (see SUB-1). |
| U2 | **Current-source audio reaches a speaker.** No `component=1` line exists in any `_staging/*.log`. The only `audible=1` receipts are the 5.8-era PIE logs (`_staging/H_runH_allgn.log`, `H_runI`, `H_runJ`, `H_runL`, `camcut_L_FactoryNight_024843.log`) and the 2026-11-05 packaged run — all from binaries built **before** the `ce1fa9e` field rename. The 2026-12-07 suite logs `component=0 playing=0` because automation has no pawn (`_staging/testrun_w99e1_nullrhi.log:4312`). | Packaged or PIE run with a real pawn on the current HEAD, then read `voice play … component=1 playing=1 buffered_bytes=…` (and, for a human gate, listen). |
| U3 | **The subtitle widget renders on screen at HEAD (UE 5.9).** It demonstrably ran in the 5.8-era packaged build — `_staging/w93_lure_run.log:1901,1916,1926` `[GNSubtitle] line bound: bound=1 chars=… text='…'` — but there is no current-build screenshot/PIE receipt, and no test constructs the class. | PIE screenshot with a subtitle visible plus the `[GNSubtitle] line bound` line in the same session; or a widget test that constructs `UGNSubtitleWidget` against a real subsystem and ticks it. |
| U4 | **All 44 files are non-silent and unclipped.** This audit read headers only. `PACK_PROVENANCE.md:15` claims peak −1.41 dBFS / 0 clipped; `_ab_data/meas_voxcpm2.json` reports `clip_pct 0.0` and per-file `lead_sil_s/trail_sil_s`. Neither was re-measured here. | Decode all 44 and measure true peak/RMS/leading silence with the existing `_ab_data/measure.py`; compare to those stored values. |
| U5 | **5.9 runtime.** All end-to-end voice/subtitle receipts are 5.8-era; the HEAD suite receipt is `-nullrhi`. The manifest and data layer are engine-version-independent, but playback/mixer behaviour is not proven on 5.9. | A 5.9 PIE/packaged run with a pawn and the `voice play` log line (this also closes U2/U3). |

---

## 7. Receipts

Commands run in this session (all read-only):

```
python -I  # RIFF walk over all 44 WAV headers: tag/ch/rate/bits/block-align/frames vs round(dur*48000)
python -I  # independent JSON checks: uniqueness, emptiness, Cyrillic/Latin, placeholders, speakers
python -I  # SRT block-by-block timeline and text comparison against dur_ru / dur_en
python -I  # comparison of live subtitles.json vs _durations.json vs _regen/subtitles.json
git status --porcelain -- Audio/Voice/          # clean: the 44 WAVs + manifest match HEAD
grep -n "Test Completed.*GrandpaNight.Voice" _staging/testrun_w99e1_nullrhi.log.copy
```

Key receipt lines:

- `_staging/testrun_w99e1_nullrhi.log.copy:4271,4279,4292,4303,4320,4328,4338,4347` — all eight
  voice tests **Success**.
- `:4346` — `[GNLog] voice test window-delta worst_over= +0.000000 s  worst_under= 0.000000 s
  tolerance=0.001000 s`.
- `_staging/w93_lure_run.log:1897` — packaged run: `voice manifest ok pairs=22 files=44
  rejected=0 path=…/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Voice/subtitles.json`
  (2026-11-05, 5.8-era binary).
- `_staging/w93_lure_run.log:1901,1916,1926` — `[GNSubtitle] line bound: bound=1 …`.
- `Research/evidence/pi_parknight_cutscene_2026-10-01.md:18,49,56,59` — PIE: four `voice play`
  lines, `drift_ms +0.00 to +0.19`, pre-conform.

Git state: `git status --porcelain -- Audio/Voice/` is **empty** — the live manifest and all 44
WAVs are the committed state, not uncommitted work.

---

## 8. Follow-up — 2026-12-09 (subtitle-hygiene lane, w19)

**Statuses after the fixes; every number below was measured this session.**
The audit above was written at `b0cb55e`; the corrections it asked for in shipped docs landed
in `58cd0f6`, so several defects below are already closed at HEAD `820b5bf`.

- **SUB-1 — FIXED.** `Audio/Voice/_regen/` (4 tracked files, 17 745 B total) was **deleted**
  from the staged folder. Re-measured before deleting: **0 of 44** duration fields match the
  live manifest; worst ratio **2.803×** (`grandpa_03_ru` 4.278 s vs 1.526 s); `_regen` SRT
  totals **76.253 s RU / 62.203 s EN** vs live **49.193 / 54.547**; `_regen_report.json`
  matches the archived XTTS WAVs frame-for-frame (`ignat_01_ru` 178 703 frames = 3.722979 s).
  Deleted rather than regenerated because the staging directive is recursive with no
  per-subfolder exclusion (`ProjectPackagingSettings.h:591-615`,
  `CopyBuildToStagingDirectory.Automation.cs:854/:860`), so a regenerated copy would drift
  again at the next re-render. The files remain recoverable from git history. Receipt:
  `_staging/roadmap/w19_subtitle_hygiene_receipt.md`.
- **SUB-2 — already fixed at HEAD `58cd0f6` (verified).** `Audio/Voice/silero_backup/` is
  absent from disk and git (0 tracked); `Audio/Archive/silero_backup/` holds 44 tracked WAVs.
  `PACK_PROVENANCE.md:43` and `TTS_REPORT.md:13-14,33-40,161-163` carry the corrections.
  Remaining stale path claims are outside this lane's ownership and are listed in the receipt
  (`AUDIO_SOURCES.md:242-285,523`, `README.md:1856`, `GDD.md:173`,
  `Source/GrandpaNight/GNVoiceSubsystem.h:10`, and the `Audio/Voice_Upgrade/_ab_data/*.py`
  hard-coded roots).
- **SUB-3 — already fixed at HEAD `58cd0f6` (verified).** The header now documents
  `component=1 playing=1 buffered_bytes=` and explains the `ce1fa9e` rename; the rename itself
  was re-verified from source (parent of `ce1fa9e`: `audible=%d` on the `voice play` line at
  `GNVoiceSubsystem.cpp:617`; `ce1fa9e`: `component=%d playing=%d buffered_bytes=%d` at
  `:666`). This lane re-pointed the one remaining stale pointer in that paragraph
  (`:662-669, emitted at :670` → `:666-673, emitted at :674`).
- **SUB-4 — already fixed at HEAD `58cd0f6` (verified).** `GNSubtitleTests.cpp:1041-1047`
  and `:1085-1089` now state grandpa_04 = 2.360/2.771 and grandma_03 2.039/3.706 = 1.667 s;
  both re-measured from `Audio/Voice/subtitles.json` this session, and
  `GNSubtitleWidget.h:83-86` matches.
- **SUB-5 — the shipped doc is fixed at HEAD `58cd0f6` (verified).** `PACK_PROVENANCE.md:56-67`
  records 0.000000 s, not 0.50 ms. Independent re-measurement this session: 44/44 WAV headers
  give `|declared − measured| = 0.000000000 s`. ⛔ Residual: `GNVoiceSubsystem.cpp:640-653`
  still says "agree to within 0.5 ms … worst |drift_ms| = 0.50" (outside this lane's
  ownership; handed off).
- **SUB-6 — already fixed at HEAD `58cd0f6` (verified).** `TTS_REPORT.md:146-154` carries the
  correction. Independent re-measurement: both live SRTs are 22 blocks, no BOM, totals
  **RU 49.193 s / EN 54.547 s**.

Note: §5's introduction says "All five are non-runtime" but the table has six rows (SUB-1…SUB-6).
