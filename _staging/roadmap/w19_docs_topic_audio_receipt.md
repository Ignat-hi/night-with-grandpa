# W19 — docs-topic-audio truth pass — receipt

**Lane:** docs-topic-audio (DOCS; one owned topic file + this receipt).
**Date:** 2026-12-09. **HEAD:** `820b5bf`. **Target:** `docs/topic/audio-and-music.md` (513 lines
before, 5.8.3-era header) → rewritten against the measured 2026-12-09 tree.
**Wrote only:** `docs/topic/audio-and-music.md`, this file. No source, config, content, build,
editor, MCP, commit or push.
**Tree caveat:** other lanes were editing the audio sources while this pass read them (mtimes
2026-12-09 23:13–23:28 local; `git diff --numstat` observed at **2026-12-09T18:38:47Z**:
`GNAudioDirector.cpp` 203+/4−, `GNAudioDirector.h` 223+/16−, `GNSpatialDownmix.cpp` 255+/27−,
`GNSpatialDownmix.h` 182+/4−, plus untracked `Tests/GNSpatialDownmixTests.cpp`). Runtime-chain
claims therefore separate **HEAD** from **working tree, uncommitted**; nothing in flight was
reported as fixed.

## Corrections — claim → old wording → new wording → evidence

| # | Claim | Old wording (2026-10-01 file) | New wording (2026-12-09) | Evidence |
|---:|---|---|---|---|
| 1 | Engine | "What UE 5.8.3 can and cannot do"; all pointers 5.8 | **UE 5.9** (`ce1fa9e`, CL 60738873); every engine pointer re-derived in `E:\fortnite\UE_5.9`; 5.8 pointers kept only as labelled history | `NightWithGrandpa.uproject:3`; re-read engine files listed below |
| 2 | 7.1.4 ceiling | 8-member enum, "UE 5.8 supports 7.1 output" | Same conclusion, **re-verified on 5.9**: `EAudioSpeakers.h:5-16` (8 members, no height) + `WavFormatUtils.cpp:519` `static_assert(SPEAKER_Count == 8)`; unreachable because the endpoint is 2 ch | `Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16`; `Runtime/SignalProcessing/Private/WavFormatUtils.cpp:519` |
| 3 | Endpoint / 7.1.4 cause | Old log pointer `_staging/build/art_pass_park_capture.log:2446` | Re-pointed to the packaged run: requested 2, hardware 2, `NumChannels=2 NumDirectOutChannels=0` | `_staging/w93_lure_run1.log:1578`, `:1580` |
| 4 | Multichannel import | `SoundWave.cpp:1812-1817` `if (Bits != 16) return false;` (5.8) | 5.9: `NumChannels > 2` path validates each per-speaker payload **mono 16-bit** (`:2044-2063`) and asserts `ChannelOffsets.Num() == SPEAKER_Count` (`:2065-2066`) | `Runtime/Engine/Private/SoundWave.cpp:2044-2066` |
| 5 | Output-layout choice | XAudio2 clamp at `:621` | 5.9 clamp at `AudioMixerPlatformXAudio2.cpp:617`; same clamp in `WindowsMMDeviceInfoCache.cpp:317` / `WindowsMMNotificationClient.cpp:224`; quality level applied at `GameUserSettings.cpp:559` | those four engine files, re-read |
| 6 | Steam Audio binaural rule | Asserted from web research | **Locally proven**: binaural effect output "must be stereo (2 channels)"; multichannel >2 is never spatialized | `Engine/Source/ThirdParty/libPhonon/phonon_api/include/phonon.h:1250-1261`; `SoundWave.cpp:4335-4340` |
| 7 | Steam Audio presence | "core already on this machine" | Still true (**2.0.17**, `phonon_version.h:9-11`) but **not wired**: 0 project hits; the live spatializer is Resonance Audio | audit §3.3; `_staging/w93_lure_run1.log:1564` |
| 8 | Runtime clip count | "61 clips (49 SFX + 12 music)"; `registry=61 clips` | **64** — `registry=64 clips (generated=52 music=12)`; the 52 = 49 + 3 carousel cues | `_staging/testrun_w18merged_nullrhi.log.copy:3210`, `:3213` |
| 9 | `Audio/Generated` | 49 WAVs | **52** WAVs, all 48 kHz/16-bit/mono | full-file scan 2026-12-09 |
| 10 | `Content/Audio` | 61 (49 SFX + 12 music) | **85 uassets** = 52 SFX + 12 Music + 8 MetaSound + 9 Reverb + 4 Attenuation; `Content/Audio_Lossy` = **64** | `ls Content/Audio/*/*.uasset \| wc -l` = 85; `Content/Audio_Lossy` = 64 |
| 11 | Voice total | 138.4 s | **103.740 s** (RU 49.193 + EN 54.547); 44 files, 9,960,976 B; 138.4 was the XTTS figure | `Audio/Voice/TTS_REPORT.md:17-18`, `:149`; RIFF scan 2026-12-09 |
| 12 | Voice backup path | `Audio\Voice\silero_backup\` | `Audio\Archive\silero_backup\` (44 files); the old path is **absent** | directory scan; `Config/DefaultGame.ini:95-100` |
| 13 | `Audio/Voice_Upgrade` | ⛔ "does not exist" | ⛔ **RETRACTED — it exists**, 8 entries (`voxcpm2/`, `voxcpm2_pilot/`, `_archive_xttsv2_cpml_20260928/`, `chatterbox/`, `chatterbox_pilot/`, `procedural/`, `_ab_data/`, `_comparison.json`) | `ls Audio/Voice_Upgrade` 2026-12-09; `Audio/Voice/PACK_PROVENANCE.md` |
| 14 | Voice licence | "top open item, release blocker"; derived from `coqui/XTTS-v2` | **CLOSED: Apache-2.0, model and outputs**, card `openbmb/VoxCPM2` + revision `32279eff…`; 43 VoxCPM2 + 1 procedural. Residual = **owner decision** on the Silero CC BY-NC-SA reference (YES-QUALIFIED, no real person cloned) | `.tools/audio/build_audio_sources.py:158-168`, `:176-184`, `:185-195`; `AUDIO_SOURCES.md:14-63` |
| 15 | Voice model | "XTTS-v2" (retracted 09-30) | VoxCPM2 by SHA256; the retraction is preserved, and the licence consequence is now closed | `AUDIO_SOURCES.md`; `PACK_PROVENANCE.md`; `known-false-claims.md` §32 |
| 16 | 12-channel WAVs | "the 44 real 12-channel WAVs" (implied voice class in one place) | **Exactly 44** twelve-channel WAVs under `Audio/` (probes 7, `_renders` 12, `_verify_tp` 6, `Rendered` trees 19); **none in `Content`**; the 44 voice files are **mono**. Archive-only stands | full scan of `Audio/**` 2026-12-09 |
| 17 | SFX 12-ch emptiness | "both SFX 12-channel masters have 10 of 12 channels digitally empty" | **FIXED, measured before and after**: pre-fix `A8_resplit/A8_24bit` B1 has exactly ch3–12 empty; `A8fix_2026-09-30` 16-bit and 24-bit have **0 of 12 empty** and no channel bit-identical to ch1; top-level 16-bit masters likewise | full-file per-channel scans 2026-12-09; history `Research/reaper_render_status_2026-09-30.md:233-279` |
| 18 | Mastered trees | dcfix shipped / 714 rejected | Unchanged, plus re-measured inventory: dcfix 124 WAVs (112 mono16, 8 stereo24, 4 stereo16); **714 155/155 mono 24-bit**; dcfix max −4.04 dBTP, mean −11.12 vs −19.38 | `Audio/Mastered_*` scan; `_staging/W6_RECEIPT.md:17-35`, `:74-80` |
| 19 | Loudness acceptance | "LUFS is unmeasured" | **Measured 12/12 effective-loudness PASS**; dialogue median −20.425 LUFS; path gains bed −8 / music one-shot −3 / jumpscare 0; targets −26/−26/−22/−22 | `_staging/w50_music_loudness_after.json` |
| 20 | −4 dBTP semantics | Mixed with "5 clip" | **Ceiling, not normalise-to**: 9/12 music + 44/44 voice were over, attenuated; 12/12 and 44/44 now PASS, worst −4.000/−4.002 dBTP, 0 clipped | `AGENTS.md` §6 items 2, 9; `_staging/W6_RECEIPT.md:78-80` |
| 21 | Music total size | 171,683,088 B | **171,690,840 B** on disk after the seam repair (six masters snapped to seam 0; loudness gates unchanged 12/12) | `Audio/Music` scan; `_staging/roadmap/audio_seams_receipt.md` |
| 22 | Sample-conform rule | Not in the file | **Added**: offline renders moved 21/22 files by −38…+43 samples (±48 = ±1 ms) against `subtitles.json`; conform to `round(dur×48000)`; 1.000 ms → 0.000 ms; loudest discarded sample −73.4 dBFS | `_staging/w49_voice_conform.py` (exists, 4 476 B); `_staging/w49_voice_duration_audit.py` (4 396 B); `AGENTS.md` §6 item 7; test in merged log `:2968`/`:5102` |
| 23 | MetaSound goal | "4 orphans", nothing plays them, header sentence cut | **Owner ruling #8 = WIRE, not delete**; 8 assets (4 original passthroughs + 4 stinger graphs, E5); contract is **8 slots / 7 names**; footstep input contract **NOT delivered**; cook exclusion stays | `_staging/roadmap/owner_rulings_2026-12-08.md` #8; `_staging/roadmap/design_metasound.md`; `_staging/roadmap/w18/w18_wave_receipt.md:508-550`; `Research/audio_execution_plan.md:63-68` |
| 24 | MetaSound cook exclusion pointer | `DefaultGame.ini:144-146` | **`DefaultGame.ini:173-178`** (line 175 names the four orphans); cook list `:179-182` | `Config/DefaultGame.ini` re-read |
| 25 | MetaSound C++ wiring | "ZERO C++ references" | Working tree **declares** the seam (`PlayMetaSoundFamily`, enum, contract, graph gate) but at 18:38Z the `.cpp` had **no definition**, only a comment → **in flight, uncompiled** | `git diff` + grep of working tree 2026-12-09T18:38Z |
| 26 | Audio chain D1 | Not in the file | **FIXED, committed** (w15): `ShouldRelevelLiveVoice`; both tests **Success** in the merged run | `_staging/roadmap/w15_audio_chain_d1_receipt.md`; `_staging/testrun_w18merged_nullrhi.log.copy:3517`, `:3543`; HEAD `GNAudioDirector.cpp` `ShouldRelevelLiveVoice` |
| 27 | Audio chain D2 | Not in the file | **D2 documented + tested, not fixed**: engine slaves submix width to endpoint; custom stage always bypasses; the binaural layer is Resonance Audio. Working tree adds `GetStageStatus` + `GNSpatialDownmixTests.cpp` (uncommitted) | audit §3.2 `:202-234`, D2 `:400-404`; `AudioMixerSubmix.cpp:473/:487/:1347-1350/:1589-1590/:1938` re-read |
| 28 | Audio chain D3 | Not in the file | **Repair in flight** (uncommitted): real mixer-device gate + recorded attach outcome replaces unconditional `true` | audit §3.4 `:265-292`, D3 `:406-411`; `git diff GNSpatialDownmix.cpp` |
| 29 | Audio chain D4 | Not in the file | **OPEN**: Endo bus has zero shipping callers; nothing spatialized ships except player footsteps | audit §4.3 `:336-350`, D4 `:413-415` |
| 30 | Audio chain D5 | Not in the file | **Repair in flight**: worktree walks the one-shot ring (Music role only); HEAD walks only the two bed slots | audit D5 `:417-424`; HEAD vs worktree `RefreshPlayerMusicTrim` read 2026-12-09 |
| 31 | Audio chain D6 | Not in the file | **Repair in flight**: odd-chunk pad, `ChunkSize >= 16`, `BlockAlign` guards in the worktree parser; none in HEAD | audit D6 `:426-433`; `GNAudioDirector.cpp` worktree `:205-208`, `:216-219`, `:249-252`; HEAD grep 0 hits |
| 32 | Audio chain D7 | Not in the file | **Repair in flight**: worktree `PlayEndoOneShot`/`PlayMusicOneShot` call `SyncMixWorld()`; HEAD still uses `ResolveWorld()` | audit D7 `:435-446`; HEAD blob read 2026-12-09 |
| 33 | Test suite / root filter | "16 of 85 tests silently skipped; never run" | **Fixed 2026-09-30**; both roots run; counts of record **356/355/1** (`-nullrhi`) and **363/362/1** (RHI), MISSING 0, one by-design red | `docs/ROADMAP.md:6`, `:165`, `:167`; merged log banner `:2842`, red `:5792` |
| 34 | Step matrix arithmetic | "18 of 75, forty percent" | **18 of 75 = 24 %** — arithmetic corrected; the measurement itself not re-derived this pass | arithmetic; the 2026-10-01 audit is the source of 18/75 |
| 35 | Night length | "8 min vs 60 s/hour ⇒ 6 min, needs an LO ruling" | **RESOLVED by owner ruling #3**: EIGHT = **80 s/hour, 480 s**; code matches `RealSecondsPerGameHour = 80.0f` | `_staging/roadmap/owner_rulings_2026-12-08.md` #3; `GrandpaNightGameMode.h:517` (worktree) |
| 36 | Rain beds / FLAC locations | 7 FLACs in `Audio/Raw`; rain beds "stopgap"; LUFS unmeasured | `Audio/Raw` holds **3** FLACs; the **4 Sangam are quarantined NO**; 3 rain replacements **selected, awaiting owner approval**; music loudness now measured, rain-bed loudness not | `ls Audio/Raw`, `ls Audio/QUARANTINE_NONSHIPPABLE`; `AUDIO_SOURCES.md:117-125`; `docs/ROADMAP.md:653` |
| 37 | `AudioMaxChannels` pointers | `:22`, quality `:649`, cull `AudioDevice.cpp:4286-4287` | `:27` and `:680`; cull `AudioDevice.cpp:4322-4323`; `GameUserSettings.cpp:559`; `WindowsTargetSettings.h:96-99` re-read | `Config/DefaultEngine.ini:24-41`, `:624-680`, `:738`, `:741-747`; engine files |
| 38 | Resonance/occlusion pointers | Spatialization `:24`, Reverb `:26`, `bSpatializeAllSources` comment `:598`, occlusion `:2424/:2434` | `:29`, `:31`, comment `:629`; occlusion stated by branch + audit (line numbers in a moving file are not quoted as stable) | `Config/DefaultEngine.ini` re-read; `GNAudioDirector.cpp` worktree; audit §4.2 |
| 39 | ITD head width | "consumed as radius" correction | Kept, re-verified: `HeadWidthCVar = 34.0f`, `HeadRadius = (HeadWidthCVar/100)*0.5`; `au.itd.*` still inert because the plugin is not selected | `ITDSpatializer.cpp:20`, `:154`, `:182` |
| 40 | Fold-down | 4 folds, 0.000e+00 error, two defects | Kept; added the A8/A8fix trees (30 `.rpp`, 15+15 renders, 20 A8fix files) and the fixed empty-channel result | `Audio/Rendered` scan; `FOLD_DOWN_MIX_REPORT.md`; `Research/reaper_render_status_2026-09-30.md` |

## Left UNVERIFIED, deliberately

- **Resonance Audio effective quality mode** (audit V2) — no log line prints it; not measured.
- **Musical quality / any human listen** — unchanged; §3.2 stays open.
- **Step-matrix surface count (18/75)** — arithmetic corrected, measurement not re-derived.
- **Music rows in `AUDIO_SOURCES.md`** — whether the 12 per-file rows were added is not
  established; the sections re-read are SFX/ambience only.
- **D3/D5/D6/D7 runtime effect** — repairs are uncommitted and unbuilt; the suite of record
  predates them.
- **Line numbers in `GNAudioDirector.cpp`/`.h` and `GNSpatialDownmix.cpp`/`.h`** — those files
  were being written during this pass; the doc cites functions and reads, not stable lines.

## Verification commands run (all bounded, read-only)

`git rev-parse/status/diff --numstat`; `git show HEAD:…` (D1/D5/D6/D7 comparison); full-file
`wave` scans of `Audio/Generated`, `Audio/Music`, `Audio/Voice`, `Mastered_dcfix`,
`Mastered_714`, the A8/A8fix 12-channel masters (empty-channel + bit-identical-channel tests);
directory listings of `Audio/Raw`, `Audio/QUARANTINE_NONSHIPPABLE`, `Audio/Archive/silero_backup`,
`Audio/Voice_Upgrade`, `Audio/Rendered`, `Audio/REAPER/_a8`; `Content/Audio` and
`Content/Audio_Lossy` counts; greps of `_staging/testrun_w18merged_nullrhi.log.copy`,
`_staging/w93_lure_run1.log`, `Config/DefaultEngine.ini`, `Config/DefaultGame.ini`; reads of the
UE 5.9 engine files cited in the table.
