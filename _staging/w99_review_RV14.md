# w99 review — RV14 (voice subsystem · 24-bit reader · play map)

**Lane:** RV14 — READ-ONLY. No source file was edited, no build or editor was run, nothing was committed. This report is the only file created.
**Date:** 2026-12-06.
**Engine authority:** `E:\fortnite\UE_5.9` (UE 5.9.0). Every engine `file:line` below was re-read this session in that tree.
**Project authority:** `AGENTS.md`, `docs/topic/*.md`, `GDD.md`, `Config/*.ini`.

**Files read in full (line counts measured this session):**

| File | Lines |
|---|---|
| `Source/GrandpaNight/GNVoiceSubsystem.cpp` | 887 |
| `Source/GrandpaNight/GNVoiceSubsystem.h` | 263 |
| `Source/GrandpaNight/GNAudio24.cpp` | 559 |
| `Source/GrandpaNight/GNAudio24.h` | 163 |
| `Source/GrandpaNight/GNAudioPlayMap.cpp` | 651 |
| `Source/GrandpaNight/GNAudioPlayMap.h` | 208 |

**Summary:** 12 findings — 0 HIGH, 3 MEDIUM, 9 LOW. No shipped-data break: the 44 voice WAVs, the manifest and the 41-row play map were all re-measured and are internally consistent. The MEDIUMs are a pause-path desync, a completely rotted GDD citation set, and a dead subsystem that duplicates the live 24-bit path.

---

## RV14-01 [MEDIUM] A voice line keeps playing through a pause while its subtitle and timer freeze — they desync by the pause duration

**Where (re-read this session):**
- `Source/GrandpaNight/GNVoiceSubsystem.cpp:584` — `Comp->bIsUISound = true;`
- `Source/GrandpaNight/GNVoiceSubsystem.h:85` — `class UGNVoiceSubsystem : public UTickableWorldSubsystem`
- `GNVoiceSubsystem.cpp:701-722` — `TickVoice` decrements `LineTimer`, which is the only clock for the subtitle fade (`:665-668`) and for `OnLineFinished` (`:709-721`)

**Engine evidence:**
- `AudioComponent.h:224` — `uint8 bIsUISound : 1;` — the documented "plays when the game is paused in the UI" flag.
- `AudioDevice.cpp:4606`, `:4706`, `:4714`, `:7852` — the device explicitly exempts UI sounds from the `bGameTicking` gate; the log string at `:4714` reads *"UI sounds (bIsUISound) aren't affected."*
- `Tickable.h:171-174` — `IsTickableWhenPaused()` defaults to `false` ("Defaults to false, as that mimics old behavior").
- `Tickable.cpp:202` — paused worlds tick a tickable only when `TickableObject->IsTickableWhenPaused()`.
- `LevelTick.cpp:1823` — `FTickableGameObject::TickObjects(this, TickType, bIsPaused, DeltaSeconds)`.

**Failure scenario:** press Esc during a cutscene voice line (the pause menu pauses the world — packaged runs log `menu world paused=1`). The component keeps playing because it is a UI sound; `TickVoice` never runs because the subsystem does not tick while paused. After 4 s of pause the audio is 4 s ahead of `LineTimer`: the subtitle stays up for the remaining `LineTimer` after unpause while the audio has already ended, and `OnLineFinished` — a gameplay contract per the comment at `:711-715` — fires late by the same amount. If the line ends entirely during the pause, the post-unpause tail is a silent subtitle.

**Fix direction:** override `IsTickableWhenPaused()` to `true` and verify the paused tick actually carries a non-zero `DeltaSeconds` on this build — the pause gate and the delta are independent, so verify rather than assume. Alternatively reconcile `LineTimer` against the component's real playback position on unpause. A pause-mid-line test is the missing coverage; `Tests/GNSubtitleTests.cpp` has none.

**Confidence:** high on the mechanism (all engine lines re-read this session); high that the pause menu pauses the world (packaged receipts in AGENTS.md §4). Not reproduced in PIE — read-only lane.

---

## RV14-02 [MEDIUM] Every GDD line citation in the play map is stale, and the header's own "CURRENT line number" claim is false

**Where (re-read this session):**
- `GNAudioPlayMap.h:38-43` — *"Every row cites GDD.md by CURRENT line number. The coverage matrix cites a 170-line revision of the GDD; the file is now 175 lines and the numbers have all moved…"*
- Measured: `GDD.md` is **233 lines** this session, not 175.
- The 41 rows carry numbers that now land on unrelated text — mostly inside the truth-pass audit banner at the top of the GDD, or inside audio-format tables:

| Row | Cites | What that line is today |
|---|---|---|
| `GNAudioPlayMap.cpp:91` ParkAmbience | `GDD.md:33` | audit-banner text about the noise gates |
| `:107` CarouselTurnsByItself | `:25` | banner paragraph on the win condition |
| `:113` GrandpaChecksCarousel | `:37` | banner paragraph on `GNShotDirector` |
| `:164` GrandpaHush | `:66` | a blank line |
| `:218` TowerAmbience | `:159` | header row of a WAV-format table |
| `:229` FlatAmbience | `:163` | the `PuddleSplash_60s.flac` table row |
| `:291` CutsceneIntro | `:167` | the `Sangam …` table row |
| `:246` ChaseOneStart | `:173` | a release-blocker banner about CPML |
| `GNAudioPlayMap.h:130` menu row | `:144` | a render-stack table row |

- Actual anchors measured this session: park phase `GDD.md:77`, carousel `:69`, "проверил карусели" `:81`, listen mode `:89`, "тс-с-с" `:110-111`, tower `:204`, home `:208`, CS_INTRO `:225`, roadmap item 6 `:189`.
- `Tests/GameplayHomeTests.cpp:1348-1350` pins `GDD.md:163` for FlatAmbience/HoldTheDoor/PeepholeWatch and asserts it at `:1358`, so the test must move with the data.

**Failure scenario:** the table's stated purpose is *"'is this beat in the design?' is a lookup rather than an archaeology exercise"* (`GNAudioPlayMap.h:20-21`). Today the lookup returns a line about noise gates or a FLAC bit depth — worse than no citation, because it looks like evidence. This is the exact failure mode AGENTS.md's fourth truth pass names: a wrong pointer is worse than a wrong number. The GDD grew a long audit banner at the top (roughly lines 10-60), which shifted everything below it; the play map was never re-anchored.

**Fix direction:** re-derive all 41 refs against the 233-line GDD, rewrite the header's line-count/claim text, and update `GameplayHomeTests.cpp:1348-1350`. Storing line numbers in data is the root cause; if kept, add a test that fails when a cited line goes missing or stops matching an anchor.

**Confidence:** high — line count and every example re-read this session.

---

## RV14-03 [MEDIUM] `UGNAudio24Subsystem` is dead code duplicating the live 24-bit path, and its docs misstate who owns that path

**Where (re-read this session):**
- `GNAudio24.h:99` — *"Builds and owns the project's 24-bit voices."* — false; `UGNAudioDirector` does.
- `GNAudio24.h:105` — `class GRANDPANIGHT_API UGNAudio24Subsystem : public UGameInstanceSubsystem`
- Implementation `GNAudio24.cpp:451-559`: `GetGNEngineMaxChannels` `:462`, `IsHighPrecisionPathAvailable` `:473`, `GetWaveInfo` `:482`, `CreateFloatVoiceFrom24BitWave` `:487`.
- Caller search this session over `Source/GrandpaNight` (C++), plus Blueprint/asset and `Config/` scans: the only hits are the declarations and definitions. **Zero callers.**
- The live path: `GNAudioDirector.cpp:1878`/`:1895` (`UGNFloatProceduralWave`) and `:2463-2464` (`FGNWaveReader::ReadHeader` / `ReadInterleavedFloats`).

**Additional defects inside the dead class:**
- The wave it returns has already had its PCM queued once; `USoundWaveProcedural` drains the queue on render (`SoundWaveProcedural.cpp:107-130`), so replaying the same wave object later yields silence. A trap for any future revival.
- `GNAudio24.h:7` points the reader at `CreateFloatVoiceFrom24BitWave()` as the rationale for the float path — i.e. the documented reason the **live** `UGNFloatProceduralWave` exists is a function the director never calls.

**Failure scenario:** none at runtime today. The cost is maintenance and truth: the next reader sees a subsystem claiming to own the 24-bit voice path, backed by a header comment that names a dead function as the reason the live wave exists.

**Fix direction:** delete the subsystem and its header block, moving any genuinely useful documentation onto `UGNFloatProceduralWave`; or, if it is intended as a Blueprint seam, wire a real caller and justify it.

**Confidence:** high — the caller scan is exhaustive over the module, and the Content/Config string scan found nothing.

---

## RV14-04 [LOW] `ParseWav` has no odd-chunk pad and reads the fmt body without checking its declared size

**Where (re-read this session):**
- `GNVoiceSubsystem.cpp:117-126` — the chunk walk does `P += ChunkSize` unconditionally. RIFF requires a pad byte after an odd-sized chunk; this never skips it, so a legal file with an odd chunk before `data` desynchronises and every later chunk id is read from the wrong offset.
- `GNVoiceSubsystem.cpp:131-140` — the `fmt ` branch reads 16 bytes through `QReadU16`/`QReadU32` without checking `ChunkSize >= 16`. The only guard is `Bytes.Num() >= 44` at `:87`; the walk's bounds check at `:123` validates `P`, not `Q`.

**Failure scenario:** a re-rendered or hand-edited WAV with an odd-sized `LIST`/`cue ` chunk silently fails to find `fmt `/`data`, and the line is refused as "no fmt chunk" — a failure that names the wrong cause. A file whose `fmt ` chunk is the last chunk and declares `ChunkSize < 16` causes up to a 14-byte read past the buffer (latent OOB read; the values are then validated, so it is not a write).

**Evidence:** the shipped 44 files all have `fmt ` size 16 and no odd chunks (measured this session), so nothing fails today. The code explicitly aims at robustness ("a row that cannot supply all of them is dropped and counted", `:363-369`), so the gap is worth closing.

**Fix direction:** `P += ChunkSize + (ChunkSize & 1);` and reject `ChunkSize < 16` before the fmt reads.

**Confidence:** high on the code; the pad rule is standard RIFF word alignment.

---

## RV14-05 [LOW] `BlockAlign > FrameBytes` is accepted, then ignored — padded-frame WAVs decode as garbage

**Where (re-read this session):**
- `GNAudio24.cpp:133` reads BlockAlign; `:291-296` rejects only `BlockAlign < FrameBytes`; `:299` computes `NumFrames = DataSize / FrameBytes`, and the decode strides by `FrameBytes`, never by BlockAlign.

**Failure scenario:** a 24-bit-in-32-bit-container WAV (`BitsPerSample=24`, `BlockAlign=4·ch`, a legal layout some encoders emit) passes validation and then decodes with a 3-byte stride over 4-byte frames: every sample after the first is wrong, with no error and no warning. The shipped masters are packed 24-bit (`BlockAlign == FrameBytes`), so nothing in `Audio/Music` is affected today.

**Fix direction:** require `BlockAlign == FrameBytes`, or implement the stride. Rejecting is one line and matches the class's "refuse rather than guess" posture.

**Confidence:** high on the logic; medium on real-world exposure (depends on future renders).

---

## RV14-06 [LOW] Stale comments and pointers — nine items, each re-measured

| # | Location | Claim | Measured |
|---|---|---|---|
| 1 | `GNVoiceSubsystem.cpp:61` | "fmt=65537" for the pack | all 44 shipped WAVs are fmt **tag=1**; `Config/DefaultEngine.ini:678` says so |
| 2 | `GNVoiceSubsystem.cpp:70`, `:144` | "USoundWaveProcedural::NumChannels is hardcoded 1" | engine default is **0** (`SoundWave.cpp:1888`); this file sets it to 1 at `:571`. The mono contract is real; the attribution is wrong |
| 3 | `GNVoiceSubsystem.cpp:316-327`, `:484-490` | staging `Audio/Voice` is an open Config decision; quote `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` | that form is a silent no-op (UAT resolves relative to `Content/`); the real setting exists at `Config/DefaultGame.ini:63` as `(Path="../Audio/Voice")` |
| 4 | `GNAudio24.cpp:498` | "GetSampleRate() at SoundWave.h:1629" | actual `SoundWave.h:1670` — `float GetSampleRate() const { return SampleRate; }` |
| 5 | `GNAudioPlayMap.cpp:56` | "GNGameUserSettings.cpp:2464-2470" | the "Audio loudness" section is at **3097-3106** |
| 6 | `GNAudioPlayMap.cpp:358` | "Engine.h:3608" for `GetWorldContexts()` | actual `Engine.h:3597` |
| 7 | `GNAudioPlayMap.cpp:365-368` | `GNAudioDirector.h:433` was "re-verified… the number is still current" | the class declaration is at **`:507`**. The comment documents a re-verification that did not happen — the inherited-pointer disease with the anti-pattern written into the comment |
| 8 | `GNAudioPlayMap.h:31` | "the 44 XTTS lines" | provenance is **VoxCPM2** (AGENTS.md §4 and §6; `AUDIO_SOURCES.md`) |
| 9 | `GNAudioPlayMap.h:25` | "from the world it is handed" | `ResolveWorld()` takes no parameters at all (`GNAudioPlayMap.cpp:379`) |

**Impact:** each entry reads as verified and is not. The project treats stale pointers as first-class defects (AGENTS.md fourth truth pass; `docs/topic/known-false-claims.md`), which is why they are enumerated rather than lumped.

**Confidence:** high for every row.

---

## RV14-07 [LOW] `FireBeat` logs the attempt for music/stinger/sfx, not the outcome — the comment says otherwise

**Where (re-read this session):**
- `GNAudioPlayMap.cpp:434-436` — *"each layer's own outcome is in the log, so a beat that half-lands is legible rather than silently partial."*
- `:453-454` — `MusicResult` is set to `clip@gain` whether `SetMusicBed` returned true or false; the bool only feeds `bAnyPlayed`.
- `:460-463` — same for `PlayMusicOneShot`.
- `:469-471` — same for `PlayOneShot`.
- `:523-526` — the BEAT line prints those strings.

**Failure scenario:** a beat with a music bed and a stinger where the stinger fails (one-shot ring full) logs `stinger=MUS_X@-3.0dB` and `played=1` because the bed succeeded — the log reads as a fully successful beat. `SfxResult`'s `none-BY-DESIGN(...)` reasons (`:479-509`) prove the intended pattern: a layer's outcome should name itself.

**Fix direction:** append the result to each string (`%s@%.1fdB%s`, `bOk ? "" : ":FAIL"`) or emit a `none-FAILED(...)` reason on false.

**Confidence:** high — the code is unambiguous.

---

## RV14-08 [LOW, latent] The `CutsceneIntro` beat and the cutscene receiver both play `CS_INTRO_Arrival`

**Where (re-read this session):**
- `GNAudioPlayMap.cpp:291-292` — the `CutsceneIntro` row routes `CS_INTRO_Arrival` through the stinger lane with `GMusicStingerTrimDb`.
- `GNCutsceneReceiver.cpp:582` — the `PlaySting` handler plays the same id through `PlayMusicOneShot(FName(*Id), UGNAudioDirector::MusicStingerTrimDb)`.
- The beat has zero callers today (grep: only the enum declaration `GNAudioPlayMap.h:126` and the row itself).

**Failure scenario:** if anyone fires `EGNBeatCue::CutsceneIntro` at the cutscene start — the obvious thing the table invites — the cue plays twice, phase-shifted by however far apart the two calls land, at double amplitude until the one-shots end. Latent only today.

**Fix direction:** give the cutscene cue one owner; either drop the clip from the row or comment the row as "fired only when the receiver is not".

**Confidence:** high on the two call sites; latent (no current caller).

---

## RV14-09 [LOW] Unused data and helpers

- `GNVoiceSubsystem.cpp:94` — `ReadU16` lambda is declared and never used (the fmt parse uses its own `QReadU16` at `:132`).
- `GNVoiceSubsystem.h:50` — `FName Speaker;` is parsed and required (`GNVoiceSubsystem.cpp:376`, `:422`) but never read anywhere in `Source/` (grep for `.Speaker` finds only the write; `GNSubtitleTests.cpp:210` reads the JSON field, not this struct member). If it is validation-only, say so; otherwise it is dead weight on every loaded line.
- `GNAudioPlayMap.h:53` — `class UGNAudioDirector;` is the only mention of that type in the header (grep this session); the type is used only in the `.cpp`, which includes the header.
- `GNVoiceSubsystem.h:31` — `Key` is written at `:419`/`:428` and not read afterwards; redundant with `KeyToIndex`'s key.

**Confidence:** high.

---

## RV14-10 [LOW] The manifest "pair" check cannot detect the same file in both slots

**Where (re-read this session):**
- `GNVoiceSubsystem.cpp:393-402` — the pair check compares `KeyFromWavName(FileRu)` with `KeyFromWavName(FileEn)`; the comment at `:382-385` says this is what makes the pairing "verifiable rather than assumed".
- If a row declares the same file for both languages (or two names that reduce to the same key), the check passes trivially. Nothing compares `FileRu != FileEn`, and file existence is only checked at play time.

**Failure scenario:** a manifest typo that copies the RU filename into `file_en` produces a row that loads cleanly; English playback then plays the Russian audio while the subtitle shows English text — the exact desync the "verifiable pairing" comment claims to prevent.

**Fix direction:** reject `FileRu == FileEn` (case-insensitive), and optionally existence-check both paths at load, counting failures.

**Confidence:** high on the logic; today's data is correct (44 distinct files, measured).

---

## RV14-11 [LOW/NIT] `EnsureSubtitleWidget` can log a warning every tick

**Where (re-read this session):** `GNVoiceSubsystem.cpp:262-268` calls `EnsureSubtitleWidget()` every tick; `:688-692` logs `voice subtitle widget creation FAILED` whenever `CreateWidget` returns null with a valid `PC`. If that condition persists (e.g. a broken widget class), it warns at frame rate for the whole session. The no-controller path at `:682-686` returns silently, so the common case is fine.

**Fix direction:** log once behind a `bWarnedWidgetCreateFailed` latch, then retry silently.

**Confidence:** high on the code; no observed occurrence.

---

## RV14-12 [LOW/NIT] `audible=1` and `IsPlaying()` mean "a component exists", not "sound is audible/playing"

- `GNVoiceSubsystem.cpp:617-620` — the `audible=` field is `ActiveAudio ? 1 : 0`; `GNVoiceSubsystem.h:142` defines `IsPlaying()` as `ActiveAudio != nullptr`.
- A live component whose procedural wave has underrun still reports `audible=1`. The comment at `:612-616` sells the field as "whether anything was actually audible", which it is not — it only distinguishes "component was created" from "no pawn / early return".

**Fix direction:** rename the log field to `component=`, or report `ActiveAudio->IsPlaying()` plus the wave's `GetAvailableAudioByteCount()` as a real signal.

**Confidence:** high — the definitions are one line each.

---

## Verified clean (coverage statement)

- **Manifest and data:** 22 rows, 44 distinct files, all present; every header is `RIFF/WAVE`, `fmt ` tag=1, mono, 48000 Hz, 16-bit; `max |wav_duration − manifest duration| = 0.000 ms` (measured this session with an independent parser).
- **Mono contract:** enforced twice — the parser rejects `Channels != 1` (`GNVoiceSubsystem.cpp:142-145`) and the wave is built as 1 channel at the file's own rate (`:570-571`), with duration derived from the samples actually queued (`:573`). `QueueAudio` writes Int16 exactly as `USoundWaveProcedural` expects (2-byte default; `SoundWaveProcedural.cpp:26`, `:33`). No sample-rate or channel mismatch exists in the shipped data.
- **24-bit decode math:** `SignExtend24` and the float conversion use exact power-of-two reciprocals; `ReadInterleavedFloats` re-parses and cross-checks the header against `FGNWaveInfo` before decoding (`GNAudio24.cpp:352-357`); the int32 conversion is guarded. No defect found.
- **Play-map table:** all 41 rows parse to 10 fields each, cover all 41 `EGNBeatCue` values, no duplicates (validated by script this session). Gains match the documented contract (bed −8 dB, stinger −3 dB, jumpscare 0). Every referenced clip id resolves in the director registry and on disk (verified earlier in this lane); loop flags agree.
- **Error handling:** file-open failure, short read, bad RIFF, wrong channel count and wrong bit depth all produce named reasons; manifest rows are all-or-nothing (`:363-391`) and duplicates are rejected (`:409-417`).
- **Tests:** 8 subtitle tests cover manifest shape, id resolution, pairing, format, the 1 ms subtitle window, language switching and refusals. **No test pauses mid-line** — the gap behind RV14-01.

---

Found 12 issue(s). Report: `E:\GNight\_staging\w99_review_RV14.md`
