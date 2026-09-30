# Voice playback audit — objective #6

**Lane:** voice audit (read-and-verify). **Date:** 2026-09-30.
**Objective:** "All 44 XTTS-v2 lines playable in-engine RU/EN (GNVoiceSubsystem, 16-bit/mono/48 kHz WAV only)
with synced subtitles; language switch."

**Constraints honoured:** read-only apart from this file. No audio was played, no WAV modified, no editor
launched, no build run. Every count below came from a command in this session — measured, not inherited.

---

## 0. Verdict in one paragraph

The **format requirement is met, 44/44, verified independently of the importer.** The **API can reach all
22 line ids, in both languages, with no hard-coding and no special-casing.** What is **not** met is the
word *"playable"* as the objective means it: **exactly 1 of the 44 files has ever been played at runtime
(`grandpa_01_ru.wav`), and that single play logged `audible=0` in one of its five occurrences.** The
**language switch has never been executed once** — zero `voice lang` lines in all 14 logs. The objective's
own phrase *"XTTS-v2"* is **stale**: 0 of the 44 shipped files are XTTS-v2, and they should not be — the
XTTS pack was rejected and archived. Two of the brief's premises turned out to be wrong and are corrected
in §7 and §8.

---

## 1. The 44 files on disk

**Directory: `E:\GNight\Audio\Voice\`** (top level, non-recursive).

- **Count: 44** `.wav` files.
- **Zero-byte files: 0.** Smallest is `grandpa_01_ru.wav` at 83 564 B; largest `ignat_05_ru.wav` at 372 722 B.
- **Distinct line ids: 22** — `grandma_01..04`, `grandpa_01..08`, `ignat_01..10`. Each has exactly one
  `_ru` and one `_en` half. 22 × 2 = 44. No orphan, no duplicate, no unpaired half.

| File | Bytes | Modified |
|---|---:|---|
| `grandma_01_en.wav` | 299420 | 2026-09-28 08:25:14 |
| `grandma_01_ru.wav` | 321742 | 2026-09-28 08:24:56 |
| `grandma_02_en.wav` | 180798 | 2026-09-28 08:25:36 |
| `grandma_02_ru.wav` | 188286 | 2026-09-28 08:25:25 |
| `grandma_03_en.wav` | 355812 | 2026-09-28 08:26:09 |
| `grandma_03_ru.wav` | 195762 | 2026-09-28 08:25:48 |
| `grandma_04_en.wav` | 173864 | 2026-09-28 08:26:29 |
| `grandma_04_ru.wav` | 168690 | 2026-09-28 08:26:18 |
| `grandpa_01_en.wav` | 140778 | 2026-09-28 08:21:55 |
| `grandpa_01_ru.wav` | 83564 | 2026-09-28 09:01:05 |
| `grandpa_02_en.wav` | 120844 | 2026-09-28 08:22:08 |
| `grandpa_02_ru.wav` | 100844 | 2026-09-28 08:22:01 |
| `grandpa_03_en.wav` | 163040 | 2026-09-28 08:22:25 |
| `grandpa_03_ru.wav` | 146540 | 2026-09-28 08:22:16 |
| `grandpa_04_en.wav` | 266026 | 2026-09-28 08:22:55 |
| `grandpa_04_ru.wav` | 226606 | 2026-09-28 08:22:38 |
| `grandpa_05_en.wav` | 203660 | 2026-09-28 08:23:15 |
| `grandpa_05_ru.wav` | 151532 | 2026-09-28 08:23:03 |
| `grandpa_06_en.wav` | 263554 | 2026-09-28 08:23:42 |
| `grandpa_06_ru.wav` | 202834 | 2026-09-28 08:23:27 |
| `grandpa_07_en.wav` | 282804 | 2026-09-28 08:24:09 |
| `grandpa_07_ru.wav` | 194292 | 2026-09-28 08:23:52 |
| `grandpa_08_en.wav` | 259350 | 2026-09-28 08:24:38 |
| `grandpa_08_ru.wav` | 236684 | 2026-09-28 08:24:23 |
| `ignat_01_en.wav` | 170812 | 2026-09-28 08:26:49 |
| `ignat_01_ru.wav` | 176512 | 2026-09-28 08:26:39 |
| `ignat_02_en.wav` | 285420 | 2026-09-28 09:02:46 |
| `ignat_02_ru.wav` | 214970 | 2026-09-28 09:02:30 |
| `ignat_03_en.wav` | 294250 | 2026-09-28 09:03:19 |
| `ignat_03_ru.wav` | 268446 | 2026-09-28 09:03:01 |
| `ignat_04_en.wav` | 281188 | 2026-09-28 09:03:50 |
| `ignat_04_ru.wav` | 257324 | 2026-09-28 09:03:34 |
| `ignat_05_en.wav` | 271548 | 2026-09-28 08:27:25 |
| `ignat_05_ru.wav` | 372722 | 2026-09-28 08:27:10 |
| `ignat_06_en.wav` | 306260 | 2026-09-28 09:04:20 |
| `ignat_06_ru.wav` | 216116 | 2026-09-28 09:04:03 |
| `ignat_07_en.wav` | 171678 | 2026-09-28 09:04:40 |
| `ignat_07_ru.wav` | 162044 | 2026-09-28 09:04:30 |
| `ignat_08_en.wav` | 211768 | 2026-09-28 09:05:04 |
| `ignat_08_ru.wav` | 219744 | 2026-09-28 09:04:53 |
| `ignat_09_en.wav` | 226138 | 2026-09-28 09:05:42 |
| `ignat_09_ru.wav` | 337740 | 2026-09-28 09:05:24 |
| `ignat_10_en.wav` | 308280 | 2026-09-28 09:06:16 |
| `ignat_10_ru.wav` | 280330 | 2026-09-28 09:05:58 |

**The two `grandpa_01_*` files are the outliers in time** (08:21/09:01 vs the 08:25–09:06 sweep). That is
the procedural substitution — see §2.

### 1a. Three other 44-file packs exist. Only one ships.

| Path | `.wav` | Role |
|---|---:|---|
| `Audio\Voice\` | **44** | **The shipped pack. The only root on the playback path.** |
| `Audio\Voice\silero_backup\` | 44 | Older render reference. Never played (`GNVoiceSubsystem.h:10-11`). |
| `Audio\Voice_Upgrade\voxcpm2\` | 44 | Render source for the shipped pack. |
| `Audio\Voice_Upgrade\procedural\` | 1 | `grandpa_01_ru` only. |
| `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\` | 44 | **The superseded XTTS-v2 baseline. Never played.** |
| `Audio\Voice_Upgrade\chatterbox\` | 44 | Rendered, measured, rejected on voice identity. |

`ResolveVoiceFile` hard-roots to `FPaths::ProjectDir() / "Audio/Voice"` (`GNVoiceSubsystem.cpp:491-492`),
so none of the others is reachable. A `Get-ChildItem -Recurse -Filter *.wav` over the repo returns ~330
files; **44 is the correct number for the objective and the other ~286 are not in scope.**

---

## 2. FORMAT — verified independently, not from the importer

I wrote my own RIFF walker in PowerShell over `[System.IO.File]::ReadAllBytes`, decoding the `fmt ` chunk
field-by-field with `[BitConverter]`, honouring word-alignment padding. No text search was used on binary.

**Result — a single distribution, 44 of 44:**

| Property | Objective | Measured on all 44 |
|---|---|---|
| Container | WAV | `RIFF` / `WAVE` — 44/44 |
| **Format tag** | PCM | **`1` (WAVE_FORMAT_PCM) — 44/44** |
| **Channels** | 1 | **`1` — 44/44** |
| **Sample rate** | 48000 | **`48000` — 44/44** |
| **Bits per sample** | 16 | **`16` — 44/44** |
| Block align | 2 | `2` — 44/44 |
| Byte rate | 96000 | `96000` — 44/44 |
| `data` chunk present, non-empty | yes | 44/44, 83 520 – 372 678 B |

**Deviations: 0.** Every file is exactly 16-bit / mono / 48 kHz plain PCM. The claim holds.

**Reference decode** — `grandpa_01_ru.wav`, first 44 bytes:

```
52 49 46 46 64 46 01 00 57 41 56 45 66 6d 74 20 10 00 00 00   RIFFdF..WAVEfmt ....
00 01 00 01 00 80 bb 00 00 00 77 01 00 02 00 10 00 64 61 74 61   ......w......data
40 46 01 00
```

Decoded: `fmt ` size `0x10`=16 · audioFormat `01 00`=**1** · channels `01 00`=**1** · rate
`80 bb 00 00`=`0xBB80`=**48000** · byteRate `00 77 01 00`=**96000** · blockAlign `02 00`=**2** · bits
`10 00`=**16**. `data` chunk declares `0x14640` = 83 520 B = 41 760 frames = **0.8700 s**.

### 2a. One stale comment found, no defect

`GNVoiceSubsystem.cpp:61` asserts the shipped pack is **`fmt=65537`** (WAVE_FORMAT_EXTENSIBLE):

```cpp
//  VoxCPM2 pack: all 44 files, fmt=65537 ch=1 rate=48000 bits=16).
```

**Measured: `fmt=1`.** The comment is wrong. It is **harmless** — `ParseWav` reads and discards the
audio-format field (`GNVoiceSubsystem.cpp:135`, `QReadU16();` with no assignment) and validates only
channels, bits and rate (`:142-153`). So the engine never sees the field. It is a documentation error
that will mislead the next reader, and the importer already prints the measured value as a `NOTE` to
surface exactly this. Not a defect in the runtime contract; worth correcting the comment.

### 2b. PROVENANCE — measured by SHA256, correcting the objective's "XTTS-v2"

The objective names **XTTS-v2**. I hashed all 44 shipped files and matched them against every other pack
on disk:

| Byte-identical to | Count |
|---|---:|
| `Audio\Voice_Upgrade\voxcpm2\` | **43** |
| `Audio\Voice_Upgrade\procedural\` | **1** (`grandpa_01_ru.wav`) |
| `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\` | **0** |
| `Audio\Voice\silero_backup\` | **0** |
| unmatched by any pack | **0** |
| **Total** | **44** |

**So 0 of the 44 shipped files are XTTS-v2.** The shipped pack is **VoxCPM2 (Apache-2.0), 43 files, plus
one procedurally synthesised clip.** The XTTS-v2 pack was deliberately superseded and moved *outside*
`Audio\Voice\` (licence CPML, non-commercial; mean WER 8.89 %). The objective's wording is stale and
**should not be "fixed" by re-importing XTTS** — that would be a regression to a rejected, differently
licensed pack.

The one non-TTS file is intentional and documented: `grandpa_01_ru` is Grandpa's hush
(`тс-с-с`, 9 characters), synthesised directly because every TTS pronounces a hush as a word. Its
VoxCPM2 counterpart still exists at `voxcpm2\grandpa_01_ru.wav` (110 838 B) and is **not** what ships
(83 564 B). **"44 XTTS-v2 lines" is better stated as "44 voice lines (43 VoxCPM2 + 1 procedural)."**

---

## 3. `import_voice_lines.py` — what it checks and what it cannot

`_staging\build\import_voice_lines.py` (1050+ lines). It deliberately **imports nothing and writes
nothing** — the voice system streams loose PCM off disk and never creates a `USoundWave`, so there is no
asset to reimport. Its job is to *prove the contract*, and that framing is correct.

### What it DOES validate

| Stage | Check |
|---|---|
| 0 | `subtitles.json` parses; all 7 required fields present on every row (`file`, `file_en`, `speaker`, `text_ru`, `text_en`, `dur_ru`, `dur_en`) — mirrors the C++ `TryGet*` block at `cpp:373-380` |
| 1 | Both halves of a pair reduce to the same key, re-deriving the key the way `KeyFromWavName` does (`cpp:38-57`) |
| 2 | Both halves exist on disk; shipped pack and archived pack counted separately; orphans reported |
| 3 | **Real `fmt ` and `data` chunks of every WAV in every root** — format tag, channels, rate, bits. Converts nothing. (`:590-641`) |
| 4 | Manifest `dur_ru`/`dur_en` against the real `data` chunk, 1.0 ms tolerance, worst named |
| 5 | **Enum ↔ `VoiceIdToKey` ↔ manifest must all agree** — the load-bearing check. An enum member with no `case` is UNREACHABLE with no error anywhere. (`:465-523`) |
| 6 | `REAL` mode only: drives `gn.voice.*` in a live PIE world and counts new log lines |

It has a `--inject-fault` path and prints the number of records each stage examined, so a check that
examines nothing cannot report a confident zero. That is good engineering and I found no false all-clear
in it.

### What it does NOT validate — the parts of the objective left unchecked by any script

1. **Audibility. It cannot prove sound reaches a speaker, and stage 6 does not even try.** Stage 6 counts
   occurrences of the string `[GNLog] voice play` (`:958`). That line carries an `audible=0/1` field
   (`:619`) which the script **never reads**. A PIE run in which every line logged `audible=0` would
   score a full pass. **This is not theoretical — see §7, it already happened once.**
2. **Signal content.** Nothing measures amplitude. `PACK_PROVENANCE.md` claims "peak −1.41 dBFS, 0 clipped
   samples"; no script checks it. A file of pure zeros, pure DC, or a hard-clipped render is
   format-conformant and passes.
3. **Subtitles. There is no subtitle stage at all.** The script checks that `text_ru`/`text_en` *keys
   exist*; it never checks they are non-empty, never checks the subtitle widget, never checks the
   subtitle window against the audio, and never looks for a screenshot. (The automation test
   `FGNVoiceManifestShapeTest` does check non-emptiness — the *script* does not.)
4. **The engine's own parser.** Stage 3 uses the script's own `read_wav`, a hand-written mirror of
   `ParseWav`. In `DRY` mode it never calls `LoadPcmFromDisk`. A disagreement between the two parsers is
   invisible.
5. **The `.srt` sidecars** are not validated at all — and are not on the runtime path either (§5).
6. **Packaged builds.** `DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` is flagged
   `UNVERIFIED` in the source itself (`cpp:321-326` and `:488-490`). Nothing checks it, and the C++
   comment states plainly that in a packaged build **the whole voice system is silent** because nothing
   stages the folder. This is an open, unowned defect.
7. **`speaker` values** are read but never validated against a known set.
8. **Engine provenance.** Nothing checks the files against any pack, so the "XTTS-v2" claim in the
   objective is not testable by this script at all. (§2b — I measured it by hash instead.)
9. **It has never been run.** `MODE = "DRY"` is a hard-coded constant (`:153`); `-ExecutePythonScript=`
   forwards neither argv nor environment variables, so `--real` is silently dropped. I searched 207
   files (14 `Saved\Logs\*.log` + all `_staging\*.txt` + all `_staging\*.log`) for
   `VOICE_LINES VERDICT`, `STAGE 3 -- FORMAT` and `import_voice_lines`: **zero receipts on disk.** The
   script's own well-reasoned verification has never produced a single line of output.

**The 44/44 format result in §2 is therefore mine, not the script's.** That is the right way round.

---

## 4. The public API, and reachability of all 22 ids

`Source\GrandpaNight\GNVoiceSubsystem.h` (263 lines) and `.cpp` (887 lines).
`UGNVoiceSubsystem` is a `UTickableWorldSubsystem`.

### The exact public API for playing a line by id

```cpp
// GNVoiceSubsystem.h:133-134
UFUNCTION(BlueprintCallable, Category = "Voice")
bool PlayVoiceLine(EGNVoiceLineId LineId);
```

That is *the* play call. Supporting API:

```cpp
// :115-116   lazy manifest load; GameMode does NOT call it
UFUNCTION(BlueprintCallable) bool LoadVoiceManifest();
// :100-101   language, persisted to Saved/GNVoice.ini
UFUNCTION(BlueprintCallable) void SetLanguage(EGNAudioLanguage NewLang);
// :103-104
UFUNCTION(BlueprintPure) EGNAudioLanguage GetLanguage() const;
// :167-168   "which file does this line play" — single source of truth
UFUNCTION(BlueprintPure) FString ResolveVoiceFile(EGNVoiceLineId LineId, EGNAudioLanguage InLang) const;
// :141-142   TRUE only while an audio component exists (i.e. actually audible)
UFUNCTION(BlueprintPure) bool IsPlaying() const;
// :145-146
UFUNCTION(BlueprintPure) FText GetActiveSubtitle() const;
// :157-158
UFUNCTION(BlueprintPure) EGNVoiceLineId GetActiveLineId() const;
// :175-176
UPROPERTY(BlueprintAssignable) FGNLineFinished OnLineFinished;
// GRANDPANIGHT_API int32 GNNumVoiceLineIds();   :77
```

Console surface (registered `FAutoConsoleCommand`, `cpp:782-887`) — deliberately not `UFUNCTION(Exec)`,
because `UWorld::Exec` has no routing to subsystems:

| Command | Behaviour |
|---|---|
| `gn.voice.play <1-N>` | plays by **enum ordinal**; upper bound from `GNNumVoiceLineIds()`, not a literal (`:802`) |
| `gn.voice.lang <ru\|en>` | `SetLanguage`; **restarts a live line** in the new language (`:301-306`) |
| `gn.voice.list` | resolves every id × both languages, measures each with `LoadPcmFromDisk`, prints the full 44-row table (`:838-887`) |

### Reachability: all 22 ids, no hard-coding, nothing special-cased

I counted each link in the chain myself:

| Link | Count | Where |
|---|---:|---|
| `EGNVoiceLineId` members excl. `None` | **22** | `h:59-62` — Ignat01-10, Grandpa01-08, Grandma01-04 |
| `VoiceIdToKey` `case` arms | **22** | `cpp:181-202` — one per id, all distinct keys |
| `VoiceIdToKey` `default:` returns `""` | — | `cpp:203` — `None` and any out-of-range value |
| `GNNumVoiceLineIds()` | **22** | `cpp:208-229` — walks the reflected enum, counts non-empty returns |
| `subtitles.json` rows | **22** | measured: 5 877 B, 22 rows, all 7 fields on every row |
| Manifest keys ∩ `VoiceIdToKey` values | **22** | every key matched one-to-one |

**All 22 ids are reachable. None is hard-coded, special-cased, or unreachable.** The three classic traps
are all closed: the hardcoded `22` is gone (`cpp:799-801` says so, and the bound is derived); the
`ActiveIndex + 1` arithmetic that would report a different line than the one playing is replaced by a
stored `ActiveLineId` (`h:210-217`, `cpp:545-546`); and the manifest is not read for order.

**Where reachability is proven to be total:** the automation test
`GrandpaNight.Voice.AllFortyFourIdsResolve` resolves all 22 ids × 2 languages through
`ResolveVoiceFile`, and `GrandpaNight.Audio.VoiceIsolation` independently asserts `Audio/Voice` holds
**44** files via a non-recursive `FindFiles` (`GNAudioDirectorTests.cpp:177-192`, `:1273-1274`).
All **Result={Success}** in `_staging\testrun_after_guard.log:3185` and `:3164`.

**One ergonomic gap, not a defect:** `gn.voice.play` takes an ordinal only — it cannot name a line and
cannot take a language. Exercising one line in both languages costs two commands and a restart between
them, and because `SetLanguage` restarts a live line, the second play is the one that actually proves EN.
The importer documents the exact 3-insertion fix at `import_voice_lines.py:746-772` and correctly does
**not** apply it (`GNVoiceSubsystem.cpp` is another lane's file).

---

## 5. Subtitles

**How they are triggered.** `PlayVoiceLine` sets `ActiveDuration = ActiveWave->Duration` — the length of
the samples *actually queued*, not the manifest's `dur_ru`/`dur_en` (`cpp:604-605`) — and `LineTimer` to
the same value. `TickVoice` counts `LineTimer` down each frame and clears the line at zero
(`cpp:701-722`). The widget is created once by `EnsureSubtitleWidget` (`cpp:671-699`, called from `Tick`
at `:267`) and keys off **`GetActiveSubtitle()` being non-empty, never off `IsPlaying()`** — which is
deliberate, so a cutscene with no player pawn still gets timed, subtitled text. `GetActiveSubtitle()`
(`cpp:643-653`) returns `TextEn` or `TextRu` by `ActiveLang`, with an `IsValidIndex` guard.

`GetSubtitleFade()` (`:655-669`) ramps 0→1 over 0.25 s and 1→0 over the last 0.5 s, both terms taken from
the same measured duration so the ramp cannot disagree with itself.

**Coverage: a subtitle exists for every one of the 44 files — but as 22 ids × 2 languages, not 44
independent entries.** Measured on `subtitles.json`:

- 22 rows, 7 fields each, **0 rows with empty `text_ru`, 0 with empty `text_en`.**
- 44 subtitle strings total (22 RU + 22 EN). Speakers: Ignat 10, Grandpa 8, Grandma 4.
- Both halves of every row are declared independently (`file`, `file_en`) and cross-checked to reduce to
  the same key at load time (`cpp:394-402`), so a subtitle cannot drift away from its own audio file.

So a subtitle is guaranteed for all 22 ids in both languages **provided the manifest loads**. If the
manifest fails, `PlayVoiceLine` refuses every id (`cpp:334`, `:499`) and there is no subtitle either.

**The `.srt` sidecars are NOT on the runtime path.** `subtitles.srt` (1 885 B) and `subtitles_en.srt`
(1 548 B) exist with 22 cues each, mtime 2026-09-28 15:28 — but a grep for `.srt` across
`Source\GrandpaNight\*.cpp` and `*.h` returns **zero references**. They are authoring/export artefacts.
The engine reads `subtitles.json` only. Worth knowing, because a lane could "verify subtitles" by
checking the SRTs and prove nothing about the game.

---

## 6. Runtime evidence — what has actually executed

All 14 logs in `Saved\Logs\` were swept this session with `[System.IO.File]::ReadAllLines` and line-content
matching (not `Select-String -AllMatches`, which returns an empty `.Matches` on genuinely present
strings).

| Log line | Occurrences, all 14 logs |
|---|---:|
| `voice manifest ok` | **7** |
| `voice subtitle widget added to viewport` | **8** |
| `voice play` | **6** |
| `voice end` | **6** |
| **`voice lang`** | **0** |
| **`voice list`** | **0** |
| **`voice refuse`** | **0** |
| **`voice console:`** | **0** |

**Every one of the 6 `voice play` lines is the same line in the same language:**

```
NightWithGrandpa-backup-2026.09.29-16.24.46.log:3494
[GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru
  file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
```

**Distinct `(id, language, file)` triples ever played at runtime: 1.**
**Files proven played: 1 of 44. Files never played: 43 of 44.**
**Line ids proven played: 1 of 22. The other 21, in either language, are UNVERIFIED.**
**Language `en`: 0 plays. The language switch: 0 executions.**

The path was entered by the beat director, not by a test:
`[GNLog] BEAT name=ChaseOneStart ... voice=EGNVoiceLineId::Grandpa01 played=1`
(`...16.24.46.log:3496`, beat `ChaseTwoStart` at `:3844`).

The live `NightWithGrandpa.log` (3 259 lines) and `NightWithGrandpa_2.log` (3 211 lines) contain **no
voice lines at all**.

### Automation tests — green, and explicitly not audibility

`_staging\testrun_after_guard.log` (2026-09-29 22:19) is the **only** test run containing voice receipts.
**8 tests, 8 × `Result={Success}`, 0 fail:**

`GrandpaNight.Audio.VoiceIsolation` (`:3164`) ·
`GrandpaNight.Voice.AllFilesArePcm16Mono48k` (`:3185`) ·
`AllFortyFourIdsResolve` (`:3193`) ·
`BadIdAndMissingFileAreRefused` (`:3206`) ·
`ManifestIsWellFormed` (`:3217`) ·
`MidPlaybackLanguageSwitchKeepsLineId` (`:3221`, started) ·
`RuEnMappingIsBijectiveAndTotal` · `SetLanguageFlipsResolutionAndIsIdempotent` ·
`SubtitleWindowWithinAudio` · `Audio.VoiceIsolation`

These are strong. They independently re-parse `subtitles.json` with a reader separate from the production
parser, resolve all 44 paths, re-verify PCM16/mono/48 k, and drive `PlayVoiceLine`/`SetLanguage` in a real
`UWorld`. `GNSubtitleTests.cpp:39-47` states the limit honestly and I confirm it: **not one of these tests
needs the audio device.** They prove *which file* was resolved, *how long* its samples are and *which line
id* came back — all decidable from bytes on disk. The file names its own grep target for the real receipt.

⚠️ **Caveat on test freshness.** The five **newest** runs — `testrun_full_65.log` (00:27),
`testrun_nullrhi_final.log` (00:34), `testrun_playloop.log` (01:25), `testrun_pc.log` (02:05),
`testrun_settings_render.log` (02:19) — contain **zero `GrandpaNight.Voice` lines**. They ran 65/65/67/68/1
tests successfully but each was a filtered subset that excluded the voice suite. So the voice tests' last
execution is **2026-09-29 17:19**, roughly 9 hours before the newest run, and `GNVoiceSubsystem.cpp` was
last modified 2026-09-29 05:29 — i.e. the suite *post-dates* the last source edit, which is the right
order, but a voice-suite run in a current binary would remove all doubt. Not a defect; a note for whoever
counts "52/52 green".

---

## 7. Correction to the established premise: `played=1` is a return code, not audibility

The brief established that one line is *"proven audible at runtime (`Grandpa01 played=1`)"*. The string
`played=1` is real and I quote it — but **it does not mean audible**, and the logs contain the counter-example.

`NightWithGrandpa-backup-2026.09.29-15.07.51.log`:

```
:3554  [GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru
       file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=0 chars=9
:3555  [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1
:3556  [GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none sfx=none
       voice=EGNVoiceLineId::Grandpa01 played=1
```

**`audible=0` and `played=1` on the same frame.** `audible` is computed as `ActiveAudio ? 1 : 0`
(`cpp:619`) — it is `0` when there is no player pawn, in which case **no `UAudioComponent` is ever created
(`cpp:579-588`), no sound is emitted, and the line is only timed and subtitled.** That is the documented
cutscene path, and it is correct behaviour — but it is *silent*.

`played=1` is the boolean **return value** of `PlayVoiceLine`, which returns `true` on that no-pawn path
by design (`cpp:533-539`, and `GNSubtitleTests.cpp:905-913` asserts exactly that). The beat director logs
the return value, not audibility.

**Consequences:**
- The strongest audibility evidence in the project is the `audible=1` field on 5 of the 6 play lines —
  not `played=1`, which appears on all 6 including the silent one.
- **Even `audible=1` is not proof a human heard it.** It means an audio component was created and
  `Play(0.0f)` was called on it. A human has still not listened. The project's own rule applies
  (`AGENTS.md` §4 audio row): *"`played=1` is the log's own claim — a human has still not listened."*
- `import_voice_lines.py` stage 6 counts `voice play` occurrences and ignores `audible=`, so **it would
  score that silent 15:07 run as a pass** (§3 item 1).

---

## 8. Correction to the brief: subtitle screenshots DO exist

The brief stated *"no such screenshot exists."* **Seven exist**, and I looked at them.

`_staging\shots\`, all PIE in-editor in `L_ParkNight`:

| File | mtime | Shows |
|---|---|---|
| `pie_subtitle_1.png` | 2026-09-26 13:32:49 | — |
| `pie_subtitle_2.png` | 2026-09-26 13:33 | — |
| `pie_editor_subtitle.png` | 2026-09-26 13:35:16 | — |
| `pie_subtitle_final.png` | 2026-09-26 13:39:07 | **RU:** "Шесть утра? Не дождёшься." |
| `pie_subtitle_layout.png` | 2026-09-26 13:42 | — |
| `pie_subtitle_layout2.png` | 2026-09-26 13:43 | — |
| `pie_subtitle_en.png` | 2026-09-26 13:47:36 | **EN:** "Six a.m.? You won't live to see it." |

I opened two with vision. Both render legible subtitle text centred low in the PIE viewport, correctly
laid out, in the right language for the session. The text is `grandpa_08`
(`text_ru` = "Шесть утра? Не дождёшься.", `text_en` = "Six a.m.? You won't live to see it.").

**So the subtitle requirement has real visual evidence — with three caveats that matter:**

1. **They predate the shipped pack.** Captured 2026-09-26; the pack swap to VoxCPM2 was 2026-09-28
   (`subtitles.json` mtime 15:27, `PACK_PROVENANCE.md` 15:29). They show the **XTTS-era** audio, and
   `grandpa_08` is one of the 21 ids that has never produced a `voice play` line in any log.
2. **No surviving log pairs with them.** The only log from that period is
   `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log`, and it holds no voice play lines. There is no
   `voice play` line timestamped 2026-09-26 anywhere on disk. So nothing corroborates that **audio** was
   sounding at the moment the frame was grabbed — a screenshot cannot carry that.
3. **A screenshot cannot prove the two were synchronous.** It captures one frame. Sync is a time-domain
   property, and the only instrument for it is the `audio_s=` / `subtitle_s=` / `drift_ms=` triple, which
   exists in the log format but has only ever been emitted for `grandpa_01`.

**Net:** "the subtitle widget renders text in PIE" is **PROVEN** (§8, 26.09). "A subtitle renders
*while its own voice line plays* in the current pack" is **UNVERIFIED**.

---

## 9. Proven / present / never executed

### ✅ PROVEN — executed, with a receipt from this session

| Claim | Evidence |
|---|---|
| 44 files exist at `Audio\Voice\`, none zero-byte, 22 ids × 2 langs | §1, measured |
| **All 44 are 16-bit / mono / 48 000 Hz plain PCM (`fmt=1`), 0 deviations** | §2, my own RIFF walk over raw bytes |
| All 22 ids resolve to existing files in both languages, bijectively | `testrun_after_guard.log:3185`, `:3193`, `:3201` — `Result={Success}` |
| Manifest loads: **22 pairs / 44 files / 0 rejected** | `voice manifest ok pairs=22 files=44 rejected=0` × 7 sessions, e.g. `...16.24.46.log:3493` |
| The subtitle widget is created and added to the viewport | `voice subtitle widget added to viewport` × 8, e.g. `...16.24.46.log:3304` |
| All 8 voice automation tests pass | `testrun_after_guard.log:3164-3221` — 8 × `Result={Success}` |
| A line resolves, decodes, times and logs end-to-end | `voice play ... audible=1` + matching `voice end`, 5 sessions |
| The subtitle widget renders legible text in PIE, RU and EN | §8 — two screenshots inspected with vision |
| 43 files are VoxCPM2, 1 is procedural, **0 are XTTS-v2** | §2b, SHA256 byte-identity against all 4 other packs |
| `GNVoiceSubsystem.cpp:61`'s `fmt=65537` comment is wrong (actual `1`); harmless | §2a — `ParseWav` discards the field at `cpp:135` |

### 📁 PRESENT ON DISK — real, correct, and never executed

| Item | Why it is not proof |
|---|---|
| **43 of the 44 WAV files** | A file on disk is not a line played. Only `grandpa_01_ru.wav` has ever been decoded by the engine's `ParseWav` at runtime. |
| **The other 21 line ids** | Reachable by the API, covered by green tests, and **0 runtime plays**. |
| **`grandpa_01_en.wav` and all 21 other EN files** | **0 EN plays ever.** The language switch has never been executed. |
| **`SetLanguage` / `gn.voice.lang`** | 0 `voice lang` lines in 14 logs. Exists, compiles, is unit-tested — has never run in a game. |
| **`gn.voice.list`** | 0 `voice list` lines. The cheapest full-44 acceptance check available has never been run. |
| **`import_voice_lines.py`'s 6 stages** | Zero receipts on disk across 207 searched files. |
| **`subtitles_en.srt` / `subtitles.srt`** | 22 cues each, but zero references in the C++ — not on the runtime path. |
| **`Saved\GNVoice.ini` language persistence** | Written by `SetLanguage:284-286`, read at `Initialize:249-254`; `SetLanguage` has never run in a game. |
| **The screenshots of §8** | Prove text renders; cannot prove audio was sounding, nor that they match the current pack. |

### ❌ NEVER EXECUTED — the honest gap against "playable in-engine"

1. **Any EN line, ever.** 0 plays in `lang=en`. The objective's "RU/EN" is half-unevidenced.
2. **The language switch, ever** — `SetLanguage`, `gn.voice.lang`, mid-playback restart, `.ini`
   persistence. Zero runtime executions.
3. **43 of 44 files decoded by the engine's own `ParseWav`.** The unit tests call
   `LoadPcmFromDisk`, which does run `ParseWav` on all 44 — but headless, with no world and no audio
   device. Engine-side *decoding* is proven; *emission* is not.
4. **Any line other than `grandpa_01` reaching an `UAudioComponent`.**
5. **A human hearing anything.** `audible=1` means a component was created and `Play()` was called. No
   person has listened. The project rule is explicit on this point.
6. **The subtitles-while-voice screenshot the objective's evidence list requires.** Text-render
   screenshots exist (§8) but predate the current pack, and none is paired with a `voice play` line.
   **The combined artifact does not exist.**
7. **Voice in a packaged build.** `cpp:321-326` and `:488-490` state that nothing stages `Audio/Voice`,
   so a packaged build is **silent**, and the fix is a `Config` change owned by another lane, marked
   `UNVERIFIED`. Nobody has run a packaged build.
8. **Peak/clipping/headroom.** `PACK_PROVENANCE.md` asserts −1.41 dBFS and 0 clipped samples. No script
   in the repo measures it. `UNVERIFIED` — and it is a documentation claim, not a check.

---

## 10. What would close the objective — cheapest first

No source change is required for any of items 1–4. They are all console commands in one PIE session.

1. **`gn.voice.list`** — one command, resolves all 44 files in both languages and prints the whole table
   with measured durations (`cpp:838-887`). This is the single highest-value unrun command in the lane.
2. **`gn.voice.lang ru` → `gn.voice.play 1..22` → `gn.voice.lang en` → `gn.voice.play 1..22`** — 46
   commands, 44 plays, both languages, with `[GNLog] voice play` + `audible=` as the receipt. Count
   `audible=1`, **not** `played=1` (§7). Language must be set *before* the play, because `SetLanguage`
   restarts a live line.
3. **The screenshots** — capture one frame during a play line in each language, in the same session as
   items 1–2, so the frame and the `voice play` line share a session. Two of the seven existing shots are
   a good layout reference; neither is admissible as this evidence.
4. **A human listening** — the only thing that closes item 5 above. Everything else in this document is
   bytes and log lines.
5. **Then** the packaged-build staging gap (`Config`, another lane) and the `cpp:61` comment fix.

A note on the importer: it would issue items 1–2 automatically in `MODE = "REAL"`, but **only after
someone edits the `MODE` constant** (`:153`) — `-ExecutePythonScript=` silently drops `--real`. It also
needs a PIE world already running, or every command logs `voice console: no world/subsystem`
(`:803-806`) — and today that string appears **0 times in 14 logs**, so nobody has ever got that far.

---

## 11. Method notes, so this report can be re-derived

- **No log citation in this document is inherited.** Every `file:line` above was produced by a
  `[System.IO.File]::ReadAllLines` sweep run in this session against the current file on disk. Per
  `AGENTS.md` §2.4, the live `NightWithGrandpa.log` rotates on every editor launch and the editor deletes
  backups mid-session — **re-verify line numbers before citing them.** As of this writing the logs are
  from 2026-09-28/29 and are the most stable they are likely to be.
- **Line counting used `[System.IO.File]::ReadAllLines`** (which does not skip blank lines), never
  `Measure-Object -Line`.
- **String matching counted lines containing a substring**, never `Select-String -AllMatches`, whose
  `.Matches` collection is empty on genuinely present strings and would report false zeroes.
- **Binary decoding used `[System.IO.File]::ReadAllBytes` + `[BitConverter]`**, never a text search.
- **Provenance used `Get-FileHash -Algorithm SHA256`**, not documentation. `PACK_PROVENANCE.md` turned out
  to be accurate on every claim I could check, but it was verified rather than trusted — and the one
  thing it does not mention, that the objective's "XTTS-v2" is stale, is exactly the thing that would
  have been missed by reading it.

---

### One-line summary

**44 files, 44/44 verified PCM16/mono/48 kHz by independent byte-level decode, 0 deviations, 0 zero-byte;
all 22 ids reachable through `PlayVoiceLine` with no hard-coding; subtitles present for all 22 ids in both
languages. But only `grandpa_01_ru.wav` has ever played — once audibly, once silently, and `played=1` is
a return code that does not distinguish the two. The EN half of all 22 lines, the language switch, and
`gn.voice.list` have zero runtime executions; the importer has never been run; the pack is VoxCPM2, not
XTTS-v2; and no human has listened.**
