# Audio Integration Gap List — "Night with Grandpa" (todo #11 / #12 audio)

**Date:** 2026-09-27
**Task:** READ-ONLY gap audit. New file only.
**What was NOT touched:** no existing file modified, no Unreal Editor, no MCP :8000, no REAPER
write of any kind (REAPER MCP used read-only: `get_project_summary`, `get_all_tracks`,
`get_track_items`, `get_master_track`, `get_regions`), no `.rpp` write.

**Engine:** UE 5.8.3 at `C:\Users\Ignat\UE5.8\UE_5.8`
**Plan audited against:** `E:\GNight\Research\audio_execution_plan.md` (319 lines, read in full)
**Provenance ledger:** `E:\GNight\AUDIO_SOURCES.md` (read; 51 rows)

---

## 0. The three findings that invalidate the plan

### 0.1 UE 5.8.3 cannot represent 7.1.4 as a `USoundWave` — proven from source

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h:5-16`

```cpp
enum EAudioSpeakers  : int
{							//	4.0	5.1	6.1	7.1
	SPEAKER_FrontLeft,
	SPEAKER_FrontRight,
	SPEAKER_FrontCenter,
	SPEAKER_LowFrequency,
	SPEAKER_LeftSurround,
	SPEAKER_RightSurround,
	SPEAKER_LeftBack,
	SPEAKER_RightBack,
	SPEAKER_Count
};
```

`SPEAKER_Count` is **8**. There is no `SPEAKER_TopFront`, no height speaker, no 4th
dimension anywhere in the enum. The comment header even enumerates only 4.0 / 5.1 / 6.1 / 7.1.

Corroborating hard limits in the same install:

| Constraint | File:line | Text |
|---|---|---|
| Multichannel must be **8 channels exactly** | `SoundWave.cpp:1822-1823` | `check(ChannelOffsets.Num() == SPEAKER_Count);` |
| Multichannel per-channel must be **16-bit** | `SoundWave.cpp:1812-1817` | `"Cannot handle audio format. Expected 16bit audio but found %d bit audio"` |
| Multichannel per-channel must be **mono** | `SoundWave.cpp:1804-1809` | `"Expected single channel audio but read %d channels"` |
| Default channel order for `NumChannels > 2` is 7.1 only | `SoundWave.cpp:1789-1799` | 8-entry `DefaultChannelOrder[SPEAKER_Count]` |
| Decoder refuses >2 channels | `SoundWaveDecoder.cpp:540` | `if (InitData.SoundWave->NumChannels <= 0 \|\| ... > 2)` → error |
| SoundField proxy output ceiling | `SoundWaveProxyPlayer.h:32` | `check(OutputNumChannels <= 8);` |

**Consequence.** Every 12-channel render the project has produced
(`REAPER\_renders\*.wav`, 20 files) is **not importable as a multichannel `USoundWave`**:
wrong channel count (12 > 8) *and* wrong bit depth (24 ≠ 16). This is not a
"7.1.4 might need a fallback" risk that Stage 4 could test — it is a closed door
at the asset layer.

**The only layouts UE 5.8.3 will accept for a bed: mono, stereo, or 8-channel 7.1 at
16-bit per channel.** The plan's §2.3 marked this `[UNCITED]`; it is now cited and
resolved, and the answer is no.

### 0.2 `AudioMaxChannels` is a VOICE cap — must stay a voice number, never 12

**YES, it must stay, and it must NOT be set to the channel count.** Three proofs from
this install:

**(a) The declaration's own doc comment** —
`Engine\Source\Developer\Windows\WindowsTargetPlatformSettings\Classes\WindowsTargetSettings.h:96-99`

```cpp
/** The max number of channels (voices) to limit for this platform. The max channels
    used will be the minimum of this value and the global audio quality settings.
    A value of 0 will not apply a platform channel count max. */
UPROPERTY(config, EditAnywhere, Category = "Audio", meta = (ClampMin = "0", UIMin = "0", DisplayName = "Max Channels"))
int32 AudioMaxChannels;
```

It literally says "channels (**voices**)".

**(b) The variable it feeds is named `MaxSources`, not channels** —
`Engine\Source\Runtime\Engine\Private\AudioDevice.cpp:473-482`

```cpp
// MaxSources is the max value supplied to Init call (quality settings), unless overwritten by the platform settings.
const int32 PlatformMaxSources = PlatformSettings.MaxChannels > 0 ? PlatformSettings.MaxChannels : InMaxSources;  // :476
MaxSources = FMath::Max(PlatformMaxSources, AudioChannelCountCVar);                                             // :477
MaxSources = FMath::Max(MaxSources, 1);
UE_LOGF(LogAudio, Display, "AudioDevice MaxSources: %d", MaxSources);                                          // :479
MaxChannels = MaxSources;                                                                                       // :481
MaxChannels_GameThread = MaxSources;                                                                            // :482
```

**(c) It culls *wave instances*, i.e. voices** — `AudioDevice.cpp:4286-4287`

```cpp
int32 CurrentMaxChannels = GetMaxChannels();
FirstActiveIndex = FMath::Max(WaveInstances.Num() - CurrentMaxChannels, 0);
```

`WaveInstances` is the voice pool. Additionally the mixer logs the same number under
the word "voices" — `Engine\Source\Runtime\AudioMixer\Private\AudioMixerDevice.cpp:2113`:

```cpp
UE_LOGF(LogAudioMixer, Display, "	Max Channels (voices):				  %d", (Settings.MaxChannels > 0) ? Settings.MaxChannels : DefaultMaxChannels);
```

and it is read from `GEngineIni` under the name `AudioMaxChannels` at
`Engine\Source\Runtime\AudioMixerCore\Private\AudioMixer.cpp:1262-1264`.

**(d) A third, independent voice-cap declaration** — the struct the mixer actually
consumes, `Engine\Source\Runtime\AudioMixerCore\Public\AudioMixerTypes.h:73` and `:85`:

```cpp
/** The max number of channels (simultaneous voices) to use as the limit for this
    platform. If given a value of 0, it will use the value from the active Global
    Audio Quality Settings */
int32 MaxChannels;                                                    // :73-74
, MaxChannels(0) // This needs to be 0 to indicate it's not overridden from the
                 // audio settings object, which is the default used on all platforms   // :85
```

**Three separate declarations say "voices".** There is no reading of this property
under which it is a channel-layout control.

> **Doc/code discrepancy worth recording, and it cuts against a claim already on disk.**
> `WindowsTargetSettings.h:96-99` says the effective value is *"the minimum of this
> value and the global audio quality settings"*. **`AudioDevice.cpp:476` does not take
> a minimum** — it is a ternary fallback: when `AudioMaxChannels > 0` it takes the
> platform value and *discards* `InMaxSources` entirely. `AudioMixerTypes.h:73`
> independently confirms the fallback reading ("If given a value of 0, it will use the
> value from the active Global Audio Quality Settings").
> Two of the three sources — the code and the struct the code fills — implement
> **fallback**, and only the `WindowsTargetSettings` doc comment says `min()`.
> `Research\AudioMaxChannels_SETTLED.md:65-67,78-81` adopts the `min()` reading and
> concludes from it that setting 96 would be "a no-op". Under the code's actual
> ternary, 32 and 96 are **not** equivalent: 32 sets the voice ceiling to 32, 96 sets
> it to 96, and `AudioSettings.MaxChannels=96` is dead in both cases. This does not
> change the conclusion that 32 should be kept (§4.3) — it changes the *reason*, and
> the reason matters because a `min()` belief would wrongly make any future raise look
> like a no-op. Verified by reading all three sites, not inferred.

### 0.3 The REAPER mix is built entirely from non-shippable sources

All three ambience beds that are actually in the session are `REPLACE`-status FLAC
per `AUDIO_SOURCES.md:101-103`, and the music tracks are `NO`
(`AUDIO_SOURCES.md:104-107`). The header of that ledger already says it
(`AUDIO_SOURCES.md:39`): **"0 — YES — nothing in this project is licence-clear for a
commercial release."** The 12-channel renders on disk are therefore renders of
material that cannot ship. They are useful as *pipeline* validation (which they
evidently were — that is how §0.1 was discoverable) and useless as *deliverables*.

---

## 1. Required-element → on-disk → in-UE table

Source of requirements: `audio_execution_plan.md` §2.2 (MetaSound contract), §3.1
(session layout), §3.4 (naming + export contract). "In UE?" was answered by a full
recursive enumeration of `E:\GNight\Content` (62 `.uasset`/`.umap`, listed in §1.3).

### 1.1 Beds (channel beds, non-spatialized)

| Required element (plan ref) | On disk? (path + bytes) | In UE Content? | Status |
|---|---|---|---|
| `amb_rain_loop_714.wav` (§3.4) | **NO** — source is `Audio\Raw\RainOnBlinds_16min.flac` 279 259 091, 96000/24/2. Render `REAPER\_renders\gn_bed_7_1_4_A5_12ch.wav` 69 120 690 is 12ch/48k/24 | No | **WRONG_FORMAT + WRONG_LICENCE** — 12ch unimportable (§0.1), 96 kHz source, provenance destroyed |
| `amb_rain_loop_71.wav` / `_st.wav` (§3.4) | **NO** | No | **MISSING** |
| `amb_wind_loop_714/71/st.wav` (§2.2 `MS_Ambience`, §3.1 track `02_BED_WIND`) | **NO — no wind source exists anywhere on disk, and no wind track in the REAPER session** | No | **MISSING** (source + render + track all absent) |
| `amb_puddle_loop_*` (§3.1 `rain_puddle` child) | Source `Audio\Raw\PuddleSplash_60s.flac` 11 341 284, 48000/24/2 | No | **WRONG_FORMAT + WRONG_LICENCE** — REPLACE status |
| `amb_storm_loop_*` (§2.2 "distant thunder") | Source `Audio\Raw\RainStorm_Night_Poland.flac` 30 530 216, 44100/16/2 | No | **WRONG_FORMAT + WRONG_LICENCE** — REPLACE status, 44.1 kHz/16-bit |
| Room / tension drone (§2.2 "room/tension drone") | **NO** | No | **MISSING** |
| Thunder one-shot (§3.2 "thunder_rumble") | **NO** (only 60 s puddle + 16 min rain + 4:40 storm beds exist) | No | **MISSING** |
| `tree_creaks_loop`, `wind_gusts`, `wind_sheen` (§3.1 `02_BED_WIND` children) | **NO** | No | **MISSING** |

### 1.2 Spot sources (spatialized, mono/stereo)

| Required element (plan ref) | On disk? | In UE Content? | Status |
|---|---|---|---|
| Footsteps, 5 surfaces × 5 states × ≥3 variants = **75 files** (§3.1 `03_FOOTSTEPS`, §3.4 `fs_<surface>_<state>_<NN>.wav`) | **NO — zero.** No file matching `fs_*` anywhere under `E:\GNight` | No | **MISSING** — this is the single largest capture job in the plan and 0 % done |
| Whispers `wh_<state>_<NN>.wav` (§3.1 `04_WHISPERS`, `wh_stalk_loop`/`wh_charge_bursts`/`wh_breath`) | **NO — zero** | No | **MISSING** |
| Stingers `stg_<event>_<NN>.wav` (§3.1 `05_STINGERS`: jumpscare, caught, window, carousel) | **NO — zero** | No | **MISSING** |
| Music cues (GDD, 4 tracks) | `Audio\QUARANTINE_NONSHIPPABLE\Sangam - *.flac` ×4, 8 928 044 / 24 472 109 / 20 143 169 / 12 513 296, all 44100/16/2 | No | **NO — DO NOT SHIP** (`AUDIO_SOURCES.md:104-107`) |
| **44 voice lines** (§6) | **YES — `Audio\Voice\<key>_{ru,en}.wav`, 44 files, 100 844 – 551 948 B** | **Not imported, by design** — `GNVoiceSubsystem` streams them from disk via `USoundWaveProcedural`; they are *supposed* to be absent from Content | **VERIFIED** — see §2.1 |

### 1.3 Full `Content\` enumeration (proof that no audio asset exists)

62 assets total. Grouped, with none matching an audio type:

- `Art\AC_Asphalt002\` (5), `Art\AC_Concrete002\` (5), `Art\AC_MetalPlates006\` (5) — materials + textures
- `Art\Park\` (4) — `SM_Carousel`, `SM_Gazebo`, `SM_Ground_Park_Geo`, `SM_ParkWall`
- `Art\PH_Industrial\` (8), `Art\PH_Props\` (9) — meshes
- `GN_Character\` (16) — `GN_Grandpa.uasset` (77 400 936), skeleton, physics asset, 4 anim sequences, 3 materials, 6 textures, `BP_Threat.uasset`
- `GrandpaNight\Maps\` (2) — `L_ParkNight.umap` (148 395), `L_FactoryNight.umap` (153 119)

A name-filtered sweep for `Sound|Audio|Meta|Reverb|Ambient|Footstep|Whisper|Stinger|Bed|Rain|Wind|Voice|SoundWave`
over the whole project returned **only false positives**: `M_MetalPlates006`,
`T_MetalPlates006_*`, `GN_Metal`, `T_GNMetal_*` and their autosave copies. **Zero**
`SoundWave`, `SoundWaveProcedural` asset, `MetaSoundSource`, `ReverbEffect`,
`SoundCue`, `SoundClass`, `SoundMix`, `Submix`, `AudioVolume` or `Attenuation` assets.

This is independently corroborated in the project's own source —
`Source\GrandpaNight\GNGameUserSettings.cpp:1697`:

> `this project ships no SoundClass or SoundMix asset (Content/ has zero matching .uasset). So the sound-class route needs content that does not exist, and was not invented to make this compile.`

**Everything in §3 of this report is a to-do. Nothing in the engine-side audio
graph exists yet.**

---

## 2. Format audit of every audio file actually present

120 audio files under `E:\GNight\Audio` (113 WAV + 7 FLAC), every one parsed from its
container header — no filename or `AUDIO_SOURCES.md` claim trusted.

### 2.1 The 44 voice lines — all pass the engine gate

All 44 (`Audio\Voice\*.wav`) parse as **RIFF/WAVE, `fmt ` tag 1 (PCM), 1 channel,
48000 Hz, 16-bit**, sizes 100 844 – 551 948 B, durations 1.05 – 5.93 s.

Verified against the hard gate in `GNVoiceSubsystem.cpp`:

| Engine requirement | Source:line | Result |
|---|---|---|
| Rejects anything but 16-bit | `ParseWav`, `GNVoiceSubsystem.cpp:84-88` — `const uint16 Bits = QReadU16(); if (Bits != 16) return false;` | 44/44 pass |
| Reads rate from `fmt ` | `GNVoiceSubsystem.cpp:81` — `OutRate = (int32)QReadU32();` | 44/44 = 48000 |
| Mono hardcoded on the procedural wave | `GNVoiceSubsystem.cpp:312` — `ActiveWave->NumChannels = 1;` | consistent |
| Duration formula `Pcm.Num() / (2 * SampleRate)` | `GNVoiceSubsystem.cpp:314` | consistent with 16-bit mono |
| Filenames `<key>_ru.wav` / `<key>_en.wav` | built at `GNVoiceSubsystem.cpp:231-235` from the manifest's `file` field | 44/44 match |
| Manifest at `Audio/Voice/subtitles.json` | `GNVoiceSubsystem.cpp:203-204` | present, 5 878 B |

**Two live fragilities in that gate, both worth knowing before anyone re-renders:**

1. `LoadPcmFromDisk` (`GNVoiceSubsystem.cpp:254-269`) takes `int32 SampleRate` **by
   value** and writes the parsed rate into a local `ParsedRate`, then
   `SampleRate = ParsedRate;` (`:267`) — which assigns to the *parameter copy*. The
   caller's `SampleRate` (initialised to 48000 at `PlayVoiceLine`, `:300`) never
   changes. Harmless today only because every file really is 48 kHz.
2. The channel count in the file is read into a discarded local at
   `GNVoiceSubsystem.cpp:80` (`QReadU16(); // channels (1)`). A stereo file would be
   accepted and then played as if mono.

Neither is in scope to fix here (read-only task) — both are noted so a future
re-render does not silently rely on them.

### 2.2 The 44 `silero_backup` files

`Audio\Voice\silero_backup\*.wav` — 44 files, 110 442 – 412 120 B. Format is
identical and valid: **1 ch / 48000 Hz / 16-bit PCM**. Licence is the blocker, not
the format: `AUDIO_SOURCES.md:56` and `:74` — the HF model card returned **HTTP 401**,
no licence text was ever read, so status is `UNVERIFIED` and must be treated as
unusable. `AUDIO_SOURCES.md:58` adds that if it *is* CC BY-NC-SA it collides with the
Fab EULA §6(a) ShareAlike conflict. These files are also **unreachable by the engine
as written** — `GNVoiceSubsystem.cpp:297` builds its path as
`BaseDir / "Audio/Voice" / Line.FileRu`, which never descends into `silero_backup\`.

### 2.3 The 3 ambience FLACs — all three fail the format gate *and* the licence gate

Parsed from STREAMINFO (packed field at byte offset 10) plus `VORBIS_COMMENT`:

| File | Bytes | Real format | Duration | Provenance | Verdict |
|---|---|---|---|---|---|
| `Audio\Raw\PuddleSplash_60s.flac` | 11 341 284 | 48000 Hz / 24-bit / 2 ch | 60.0 s (1:00) | `reference libFLAC 1.3.1 20141125` and **nothing else** | **REPLACE** — `AUDIO_SOURCES.md:101` |
| `Audio\Raw\RainOnBlinds_16min.flac` | 279 259 091 | **96000 Hz** / 24-bit / 2 ch | 983.1 s (16:23) | same bare string | **REPLACE** — `AUDIO_SOURCES.md:102` |
| `Audio\Raw\RainStorm_Night_Poland.flac` | 30 530 216 | **44100 Hz / 16-bit** / 2 ch | 280.1 s (4:40) | `reference libFLAC 1.3.3 20190804` only | **REPLACE** — `AUDIO_SOURCES.md:103` |

All three need **FLAC → 48 kHz 16-bit (or 24-bit mono/stereo) WAV** transcoding before
any import, and all three need **re-sourcing** because `AUDIO_SOURCES.md:84-95`
establishes the tags were destroyed by a batch re-encode and cannot be recovered.
Note `RainOnBlinds` is 96 kHz (contradicts `GDD.md:83`'s "all source tracks FLAC
48/24") and `RainStorm_Night_Poland` is 44.1 kHz/16-bit.

### 2.4 The 4 quarantine FLACs — do not ship

All **44100 Hz / 16-bit / 2 ch**. `AUDIO_SOURCES.md:104-107` gives each file's
`VORBIS_COMMENT` verbatim (`TITLE=`, `ARTIST=Sangam`, `ALBUM=Swallowed Into The
Abyss`, `COMMENT=Visit https://geometriclullaby.bandcamp.com`) plus a 700×700
`PICTURE` block type 3. Verdict **NO** — the directory name
`QUARANTINE_NONSHIPPABLE` is doing its job.

### 2.5 The 25 REAPER probe/render/verify WAVs — and a naming bug

Every one is **plain `fmt ` tag 1 (PCM) with no `WAVE_FORMAT_EXTENSIBLE` and therefore
no channel mask**. This matters: `Engine\Source\Runtime\Engine\Public\AudioWaveFormatParser.h:57`
declares `uint32 ChannelMask;` inside `FFormatChunk`, but
`Engine\Source\Runtime\Engine\Private\AudioWaveFormatParser.cpp:6` states
`// AT9 is an "extensible" type wave format` — the mask is only read for the
extensible/AT9 path. A plain-PCM 12-channel file gives UE `ChannelMask == 0`, so
even if the channel count were ≤8 there would be no layout information to map.

| Group | Files | Format |
|---|---|---|
| `REAPER\_probes\` | `gn_bed_7_1_4_0-40s.wav`, `_v2.wav`, `route_test.wav`, `route_test2.wav` | 12 ch / 48000 / **24-bit** |
| `REAPER\_probes\` | `probe12.wav`, `probe12_48k.wav`, `probe_rs_3480000.wav` | 12 ch / **44100** / 24-bit |
| `REAPER\_renders\` | `_a5_after_reload`, `_a5_bg_focus_test`, `_a5_halo_bypass`, `_a5_halo_reenabled`, `_a5_minimal`, `a5_reverify_12ch`, `a5_reverify_12ch_v2`, `gn_bed_7_1_4_0-40s_v3`, `gn_bed_7_1_4_A5_12ch`, `probe_sr1` | 12 ch / 48000 / 24-bit |
| `REAPER\_renders\` | `baseline_stereo.wav` 985 788 B | **2 ch / 44100** / 24-bit |
| `REAPER\_verify_tp\` | `limited_master`, `probe_010`, `probe_075`, `probe_saved`, `track5_double_limit`, `track5_limited` | 12 ch / 48000 / 24-bit |
| `REAPER\_stray_media\ignat_01_ru.wav` | 357 450 B | 1 ch / 48000 / 16-bit — duplicate of the voice file, stray copy |

> **Naming bug, worth fixing before anyone trusts these files.**
> `probe12_48k.wav` and `probe_rs_3480000.wav` are both **44100 Hz**, despite names
> that assert 48 kHz. Their byte sizes are identical to `probe12.wav` (5 911 278),
> which is consistent with all three being the same 44.1 kHz render. These were
> evidently the sample-rate probe files, and the probe did not produce 48 kHz output.

All 20 twelve-channel files fail `SoundWave.cpp:1812-1817` (must be 16-bit) and
`SoundWave.cpp:1822-1823` (`ChannelOffsets.Num() == SPEAKER_Count` = 8). Per §0.1,
**none of them can be imported as-is.**

### 2.6 Container summary

| Container | Count | Notes |
|---|---|---|
| WAV, `fmt ` tag 1 (PCM) | 113 | 88 voice-class (1ch/48k/16) + 25 REAPER (12ch or 2ch, 24-bit) |
| WAV, `WAVE_FORMAT_EXTENSIBLE` | 0 | plan §3.4's "channel mask embedded" was **not** achieved by any render |
| FLAC | 7 | 3 REPLACE ambience + 4 NO quarantine |
| MP3 / OGG / AIFF / W64 | 0 | — |
| **Total** | **120** | `AUDIO_SOURCES.md` inventories 51 *source* files; the other 69 are REAPER working renders + the 44 `silero_backup` alternates |

---

## 3. What must be created in the UE Content Browser

All of these are absent (§1.3). Names are proposed to match the plan's §2.2/§3.4
contract; folder root is the plan's own `/Game/GrandpaNight/Audio/`.

### 3.1 MetaSoundSource — 4 assets (the plan's parameter contract, unchanged)

| Asset | Folder | Parameters (from plan §2.2 — the contract is sound, keep it) |
|---|---|---|
| `MS_Footstep` | `/Game/GrandpaNight/Audio/MetaSounds/` | `InSurface` Int 0–4, `InThreatState` Int 0–4, `InIntensity` Float 0–1. Output **mono** |
| `MS_Whisper` | same | `InThreatState` Int, `InAggression` Float. Output **stereo** loop |
| `MS_Stinger` | same | `InVariant` Int. Output **stereo** one-shot, 50–100 ms silent pre-roll baked |
| `MS_Ambience` | same | `InStormIntensity` Float 0–1, `InThreatTension` Float 0–1. Output: **must be revised from 12ch to ≤8ch** — see §0.1 |

**Plugin readiness:** `Metasound` is `"EnabledByDefault": true` in
`Engine\Plugins\Runtime\Metasound\Metasound.uplugin` and is **not** in the
`.uproject` `Plugins` array (which lists only `ModelContextProtocol`, `AllToolsets`,
`NVDECElectra`, `NVCodecs` — `.uproject:16-35`). So MetaSound is available with **no
config change needed**. `MetasoundFrontend`, `MetasoundEditor` and
`MetasoundStandardNodes` modules are all present in the descriptor.

### 3.2 SoundWave — the imported bed/stem assets

**None can be created until the §0.1 format decision is made.** After that decision:

| Proposed asset | Source | Required format |
|---|---|---|
| `SW_Amb_Rain_Loop` | `amb_rain_loop_71.wav` | 8 ch / 48 kHz / **16-bit** PCM (7.1) — or stereo for the fallback |
| `SW_Amb_Wind_Loop` | `amb_wind_loop_71.wav` | same |
| `SW_Amb_Storm_Loop` | `amb_storm_loop_71.wav` | same |
| `SW_Amb_Puddle_Loop` | `amb_puddle_loop_st.wav` | stereo 48 kHz 16-bit |
| `SW_Amb_Drone_Loop` | `amb_drone_loop_st.wav` | stereo 48 kHz 16-bit |
| `SW_Fs_<surface>_<state>_<NN>` ×75 | `fs_*.wav` | **mono** 48 kHz 16-bit |
| `SW_Wh_<state>_<NN>` | `wh_*.wav` | **stereo** 48 kHz 16-bit |
| `SW_Stg_<event>_<NN>` | `stg_*.wav` | **stereo** 48 kHz 16-bit |

Folder: `/Game/GrandpaNight/Audio/{Beds,Footsteps,Whispers,Stingers}/` per plan §3.4.

**Compression note.** `DefaultEngine.ini:500` sets `DefaultAudioCompressionType=PCM`
(changed from RADAudio on 2026-09-26 per the comment at `:477-499`). That is the
lossless choice and is correct for these assets. The per-asset knob is
`USoundWave::CompressionQuality` (1..100, 1 = best), read at **import/cook time**,
not runtime — so it cannot be exposed in a settings menu.

### 3.3 ReverbEffect — 0 exist, plan §2.4 wants 4 presets

`ReverbPlugin=Resonance Audio` is already set (`DefaultEngine.ini:30`), so the
reverb asset type is the Resonance `UReverbEffect`. Proposed, with the plan's §2.4
starting RT60 values:

| Asset | Folder | RT60 target (plan §2.4) |
|---|---|---|
| `Reverb_Park_Open` | `/Game/GrandpaNight/Audio/Reverb/` | 0.8 s |
| `Reverb_Park_TreeLine` | same | 1.2 s |
| `Reverb_Kiosk_Interior` | same | 2.2 s |
| `Reverb_Utility_Structure` | same | 3.5 s |

The Resonance reverb plugin is present in the install:
`Engine\Plugins\Runtime\ResonanceAudio\ResonanceAudio.uplugin`. **UNVERIFIED:** that
the string `ReverbPlugin=Resonance Audio` resolves to it in 5.8.3 — the key is read
in `Engine\Source\Runtime\Engine\Private\Audio.cpp` and
`Engine\Source\Runtime\AudioMixer\Private\AudioMixerDevice.cpp`, and the exact
plugin-name match was not traced to a registration call this session.

### 3.4 AudioVolume — 0 exist, one per reverb zone

Plan §2.4 wants `ReverbVolume`s placed over the park. Propose 4-8
`AV_Reverb_*` actors, one per zone from §3.3, each carrying its `UReverbEffect`.
These are **level actors, not assets** — they must be placed in
`L_ParkNight.umap` and `L_FactoryNight.umap` (both exist;
`L_TowerNight` / `L_HomeDawn` do not exist as `.umap` at all).

### 3.5 SoundCue — 0 exist

Not needed for the plan's own design (it specifies MetaSounds, not SoundCues). Listed
for completeness because the task asked. Only justified use: a thin SoundCue wrapper
if a designer wants a legacy-random one-shot without building a MetaSound.

### 3.6 SoundClass / Submix / SoundMix — 0 exist, and this blocks plan §2.1 entirely

Plan §2.1's whole topology (`SC_Bed`→`Submix_Bed`, `SC_Footstep`→`Submix_SFX`,
`SC_Stinger`, `SC_Voice`, plus `SM_NightMix` for the −6 dB / −3 dB voice ducking)
requires assets that do not exist. This is not cosmetic: `GNGameUserSettings.cpp:1690-1699`
documents that `FAudioDevice` has **no** `GetMasterSoundClass()`, that `USoundClass`
is `MinimalAPI` (`SoundClass.h:207`), and that the sound-class route is therefore
unreachable until content exists. The project currently applies audio level with
`AudioDevice->SetTransientPrimaryVolume(Gain)` (`GNGameUserSettings.cpp:1712`) — a
single global gain, which is the *only* working audio control in the build.

Proposed: `SC_Master` (engine default), `SC_Bed`, `SC_Footstep`, `SC_Whisper`,
`SC_Stinger`, `SC_Voice`; `Submix_Master` (engine default), `Submix_Bed`,
`Submix_SFX`, `Submix_Stinger`, `Submix_Voice`; `SM_NightMix`.

### 3.7 Attenuation — 0 exist

`OcclusionPlugin=Built-in Occlusion` is set (`DefaultEngine.ini:31`) and
`bEnableAudioOcclusion=True` / `bEnableOcclusionTracing=True` (`:465`, `:470`), but
occlusion only acts through per-source attenuation settings. Plan §2.4 asks for
occlusion low-pass ~700–900 Hz, −12 dB, ~0.3 s interpolation. Proposed:
`Att_Grandpa`, `Att_Player`, `Att_Stinger2D` (spatialization off) in
`/Game/GrandpaNight/Audio/Attenuation/`.

### 3.8 Total to create

**4 MetaSoundSource · ~84 SoundWave · 4 ReverbEffect · 4-8 AudioVolume actors ·
6 SoundClass · 5 Submix · 1 SoundMix · 3 Attenuation.** None exist today.

---

## 4. Config lines that must change in `DefaultEngine.ini`

### 4.1 Current state, verbatim, with line numbers

`E:\GNight\Config\DefaultEngine.ini`, `[/Script/WindowsTargetPlatform.WindowsTargetSettings]`:

```
23: AudioSampleRate=48000
24: AudioCallbackBufferFrameSize=1024
25: AudioNumBuffersToEnqueue=1
26: AudioMaxChannels=32
27: AudioNumSourceWorkers=4
28: SpatializationPlugin=Resonance Audio
29: SourceDataOverridePlugin=
30: ReverbPlugin=Resonance Audio
31: OcclusionPlugin=Built-in Occlusion
32: CompressionOverrides=(bOverrideCompressionTimes=False,DurationThreshold=5.000000,MaxNumRandomBranches=0,SoundCueQualityIndex=0)
33: CacheSizeKB=65536
34: MaxChunkSizeOverrideKB=0
35: bResampleForDevice=False
36: MaxSampleRate=48000.000000
37: HighSampleRate=32000.000000
38: MedSampleRate=24000.000000
39: LowSampleRate=12000.000000
40: MinSampleRate=8000.000000
41: CompressionQualityModifier=1.000000
42: AutoStreamingThreshold=0.000000
43: SoundCueCookQualityIndex=0
```

`[/script/Engine.AudioSettings]` (section opens at `:463`):

```
464: bAllowVirtualizedSources=True
465: bEnableAudioOcclusion=True
466: bAllowPCMBufferGen=True
467: MaxChannels=96
468: bEnableSubmixEffects=True
469: bEnableAttenuation=True
470: bEnableOcclusionTracing=True
471: bSpatializeAllSources=True
472: bListenerFocusesSources=0
473: bEnableFocusInterpolation=True
474: bEnableFocusAzimuthInterpolation=True
475: bEnableFocusDistanceInterpolation=True
476: VoiPSampleRate=Normal24000Hz
500: DefaultAudioCompressionType=PCM
501: bAllowCenterChannel3DPanning=True
```

`[/script/AudioMixer.AudioMixerSettings]` (section opens at `:503`):

```
504: AudioMixerSampleRate=48000
505: AudioMixerCallbackBufferFrameSize=256
506: AudioMixerMaxChannels=96
507: bAllowAudioMixer=1
```

`[AudioPlatformSettings_Windows AudioPlatformSettings]` (section at `:540`):

```
541: DecodeCacheSettings=(EnableDecodeCache=True,MaxDecodeCacheSizeMB=10.000000,FramesPerChunk=4096,AutoDurationThreshold=2.000000)
```

`E:\GNight\Config\DefaultGame.ini` (11 lines, read in full): contains
`AssetManagerSettings` (`:1-5`) and `ProjectPackagingSettings` (`:8-10`) only.
**It contains no audio configuration whatsoever.**

**Absent from the entire config:** any `ReverbEffect` asset path, any
`MetaSoundSource`/`MetaSound` reference, any `Submix`/`SoundClass`/`SoundMix`
reference, any `SoundCue` reference. Consistent with §1.3.

### 4.2 The plan's R1 is stale — `AudioMaxChannels` is 32, not 8

`audio_execution_plan.md:21` and `:88` both assert `AudioMaxChannels=8` and Stage 1
(line `:238`) says to raise it to 96. **The file says 32** (`DefaultEngine.ini:26`).
The plan is describing a state that no longer exists. Whichever change moved it
8→32 is not recorded in the plan.

### 4.3 What must actually change, and what must NOT

**DO NOT change: `AudioMaxChannels` → 12 or any channel number.** §0.2 proves it is a
voice cap. Setting it to a channel count would throttle the game to that many
simultaneous voices and break the mix.

**`AudioMaxChannels=32` vs `AudioSettings.MaxChannels=96` — a real mismatch.** Per
`AudioDevice.cpp:476`, `AudioMaxChannels=32 > 0` takes the ternary's platform branch,
so `MaxSources` becomes 32 and the `AudioSettings.MaxChannels=96` at
`DefaultEngine.ini:467` never reaches the mixer. The effective voice ceiling is 32.
(This is the *fallback* semantics, not the `min()` the header comment describes — see
§0.2. Either way the 96 is dead.)

Is 32 enough? The plan's §2.1 topology implies roughly: rain + wind + storm + drone
beds (4) + 2-3 concurrent footstep layers + whisper + stinger + VO (1) ≈ **9-11
concurrent voices**, well under 32. `AudioMixerDevice.cpp:2107-2113` also computes
`DefaultMaxChannels` from `UAudioSettings::GetHighestMaxChannels()`
(`AudioSettings.h:318-319`) but only uses it when the platform value is 0.

**Recommendation: leave `AudioMaxChannels=32` alone, and delete the plan's Stage-1
"fix 8 → 96" step.** It is based on a value that is not in the file
(`audio_execution_plan.md:21`, `:88`, `:238` all say 8; the file says 32), and the
value that *is* in the file is a voice budget, not a channel budget. If a number must
move, raising it is harmless (voices are cheap) but it is not a channel-count fix and
must not be described as one.

> **Cross-reference.** `Research\AudioMaxChannels_SETTLED.md` (2026-09-26) reached the
> same verdict — voice cap, 32 stands, and the objective's "fix to 8" is stale — with
> the same three citations plus `AudioMixerTypes.h:73`. It also correctly establishes
> that `AudioMaxChannels` was **8 on 25.09 and raised to 32 the same day**, which is
> the change the plan never absorbed. **I did not read that file before drafting this
> one**; the disagreement above is a real divergence between two documents, not an
> oversight, and the divergence is on the `min()`-vs-fallback question, not on the
> verdict.

**⚠ `AudioMixerMaxChannels=96` (`DefaultEngine.ini:506`) is very likely INERT — and
this corrects a row in my own first pass.** A recursive search of
`Engine\Source` for the literal `AudioMixerMaxChannels` returns **zero hits** — no
`.h`, no `.cpp`. The key the mixer actually reads is `AudioMaxChannels`
(`AudioMixer.cpp:1262-1264`) or the `UAudioMixerSettings::MaxChannels` UPROPERTY, not
`AudioMixerMaxChannels`. This is the same failure class the project has already been
burned by twice — `r.NGX.DLSS.*` and `gc.AssetClustreringEnabled`: a
plausible-looking key that nothing reads. `UNVERIFIED` in the strict sense, since a
config key can also be consumed by generated code or reflection without a literal
string, but there is no evidence it does anything. **Do not "fix" it to 12 as if it
were a channel control — that would be a no-op at best.** Recorded by
`AudioMaxChannels_SETTLED.md:111-125` as well; I re-verified the zero-hit search
myself rather than citing it.

**Lines that genuinely must change for the plan's targets:**

| # | Line | Current | Required | Why, with citation |
|---|---|---|---|---|
| C1 | new line in `[/script/Engine.AudioSettings]` | *(absent)* | `DefaultAudioCompressionType=PCM` | **already correct** at `:500`. Listed so it is not "fixed" back to RADAudio. The comment at `:477-499` records the RADAudio→PCM change. |
| C2 | `DefaultEngine.ini:30` `ReverbPlugin` | `Resonance Audio` | **keep** | `ReverbEffect` assets need a reverb plugin; Resonance is installed (`Engine\Plugins\Runtime\ResonanceAudio`). Do not blank it when adding reverb zones. |
| C3 | `DefaultEngine.ini:28` `SpatializationPlugin` | `Resonance Audio` | **keep, and do not "fix" for 7.1** | Plan §2.3 floats switching to Built-in for speaker beds. But `bSpatializeAllSources=True` (`:471`) + Resonance is a **global, project-level** setting — there is no per-sound spatializer switch at runtime. **UNVERIFIED:** the exact per-platform switching mechanics; the plan also marked this `[UNCITED]`. |
| C4 | `DefaultEngine.ini:33` `CacheSizeKB` | 65536 (64 MB) | raise for bed streaming | 64 MB of platform decode cache against a 16-minute 96 kHz source and a 12ch bed. `DecodeCacheSettings.MaxDecodeCacheSizeMB=10` (`:541`) is a *separate* cap. **UNVERIFIED:** whether a 7.1 16-bit 48 kHz bed even needs decode cache (16-bit PCM may bypass it). |
| C5 | — | — | **NO CONFIG LINE CAN ENABLE 7.1.4** | §0.1. `SPEAKER_Count = 8` is compiled into `AudioSpeakers.h`. This is the finding that decides the project's audio topology. |

**What is *not* a config problem and must not be attempted as one:** 7.1.4 output
needs no cvar because it is not a cvar-addressable layout in this engine. Any
`AudioMaxChannels=12`, `AudioMixerMaxChannels=12` or `bAllowAudioMixer`-style attempt
is the same class of silent no-op that `r.NGX.DLSS.*` was — and the project's own
`DefaultEngine.ini:315-316` already records the rule: *"a live cvar logs `Set CVar`; a
dead one logs `deferred - dummy variable created`."*

---

## 5. Per-C++ integration point list

Read-only, from `E:\GNight\Source\GrandpaNight\` (17 files). Only the four classes
named in the task are covered.

### 5.1 `UGNVoiceSubsystem` — the only audio code that actually plays anything

`GNVoiceSubsystem.h` / `.cpp` (502 lines).

**Real public signatures, quoted:**

```cpp
// GNVoiceSubsystem.h:77-134
UGNVoiceSubsystem();
virtual void Initialize(FSubsystemCollectionBase& Collection) override;      // :80
virtual void Deinitialize() override;                                         // :81
virtual void Tick(float DeltaTime) override;                                  // :82
virtual TStatId GetStatId() const override;                                   // :83
UFUNCTION(BlueprintCallable) void SetLanguage(EGNAudioLanguage NewLang);      // :88
UFUNCTION(BlueprintPure) EGNAudioLanguage GetLanguage() const;                 // :91
UFUNCTION(BlueprintCallable) bool LoadVoiceManifest();                         // :98
UFUNCTION(BlueprintCallable) bool PlayVoiceLine(EGNVoiceLineId LineId);       // :102
UFUNCTION(BlueprintPure) bool IsPlaying() const;                              // :106
UFUNCTION(BlueprintPure) FText GetActiveSubtitle() const;                     // :110
UFUNCTION(BlueprintPure) float GetSubtitleFade() const;                       // :114
UPROPERTY(BlueprintAssignable) FGNLineFinished OnLineFinished;                // :118
bool LoadPcmFromDisk(const FString& WavPath, int32 SampleRate, TArray<uint8>& OutPcm);  // :121
// protected:
void TickVoice(float DeltaTime);                                              // :125
void StopActive();                                                            // :128
class AGNCharacter* GetPlayer() const;                                        // :131
void EnsureSubtitleWidget();                                                  // :134
```

| Integration point | File:line | Should trigger | Notes |
|---|---|---|---|
| `PlayVoiceLine` | `.cpp:271` | the 44 VO lines | Already the whole VO path. Creates `USoundWaveProcedural` at `:310`, forces `NumChannels = 1` at `:312`, `SOUNDGROUP_Voice` at `:315` |
| `bAllowSpatialization = false` | `.cpp:327` | VO stays 2D | Comment says "2D — voice-over-style". VO is **deliberately** outside reverb zones and the 7.1 bed. Do not "fix" this. |
| `bIsUISound = true` | `.cpp:328` | VO bypasses reverb/occlusion | Same rationale |
| `LineTimer` source | `.cpp:335` | **subtitle/end timing** | `LineTimer = Line.DurationEn/ Ru` from `subtitles.json` — *not* the WAV duration. A REAPER trim desyncs subtitles and fires `OnLineFinished` early. Plan §3.4 got this right. |
| `OnLineFinished.Broadcast` | `.cpp:425` | downstream gameplay awaits | Any new audio must not block on this delegate |
| `EnsureSubtitleWidget` | `.cpp:383` / `.h:134` | subtitle UMG | Not audio, but the widget is created here and `UGNSubtitleWidget` is a sibling file |
| `gn.voice.play <1-22>` | `.cpp:458-481` | console smoke test | The cheapest possible voice verification without the editor — **use this** for the §6 format gate |
| `gn.voice.lang ru\|en` | `.cpp:483-502` | language switch | Restart-in-place behaviour at `:184-189` |

> **Doc/code discrepancy.** `GNVoiceSubsystem.h:93-96` says `LoadVoiceManifest` is
> "Called once on world begin play (from the GameMode)". It is **not** — grep of
> `GrandpaNightGameMode.cpp` (200 lines, read in full) shows no call, and
> `BeginPlay` (`:19-25`) only resolves the player and calls `SpawnThreat()`. The
> manifest loads lazily instead, from `PlayVoiceLine` at `.cpp:273`
> (`if (!bManifestLoaded && !LoadVoiceManifest())`). Behaviour is correct; the
> comment is wrong. Not a bug, but a trap for anyone adding an early-playback
> sound that reads `Lines` before any `PlayVoiceLine` has run.

**Also worth noting: `GNVoiceSubsystem` is the project's *only* consumer of the
`Audio\Voice\*.wav` files, and it does not touch `DefaultAudioCompressionType`
at all** — it never becomes a `SoundWave`, so it is never re-encoded. The comment at
`DefaultEngine.ini:482-486` states this and it is consistent with the code path
(`NewObject<USoundWaveProcedural>` at `.cpp:310`).

### 5.2 `AGNCharacter` — footstep and body SFX, player-side

`Character\GNCharacter.h` (≈250 lines) / `.cpp` (606 lines).

| Integration point | File:line | Should trigger | Notes |
|---|---|---|---|
| `Tick` footstep gate | `.cpp:223-232` | **the single footstep trigger site** | Gated on `!bDead && GetVelocity().Size() > 40.0f`; distance-accumulator at `:225-228` using `FootstepIntervalDistance` |
| `OnFootstepTaken(IsCrouched())` | `.cpp:230` (decl `GNCharacter.h:130`) | `MS_Footstep` | Already a `BlueprintImplementableEvent` with a `bCrouched` pin — the natural place to drive `InIntensity`/`InSurface`. **No surface argument exists yet**; `InSurface` needs a new pin or a physical-material read. |
| `EmitFootstepNoise()` | `.cpp:520-557` | AI loudness only | Emits `0.55` walk / `0.2475` crouch / `1.65` sprint (`GNCharacter.h:199` ×3.0). This is the **hearing** model, NOT the audible footstep. The two must not be confused. |
| `UAISense_Hearing::ReportNoiseEvent` | `.cpp:556` and `:561` | perception stimulus | Grandpa hears these (`GNThreat.cpp:434`) |
| `Landed()` | `.cpp:327-347` | **landing thud** | Calls `MakeNoiseForAI(LandingNoiseLoudness, ...)` at `:345`. Currently **no sound plays here.** A hard landing is currently silent but audible to the AI — an asymmetry. |
| `TriggerDeath()` | `.cpp:564` | death stinger | Latches `bDead` at `:580`, `DisableInput` at `:584`, and fires `OnDeath()` |
| `OnDeath()` | `GNCharacter.h:133` | `stg_caught` variant | `BlueprintImplementableEvent` |
| `OnListeningChanged(bool)` | `GNCharacter.h:127` | listen-vignette bed | `BlueprintImplementableEvent` |
| `OnFlashlightToggled(bool)` | `GNCharacter.h:124` | torch click | `BlueprintImplementableEvent` |
| `OnStaminaChanged(float)` | `GNCharacter.h:138` | breathing layer | `BlueprintImplementableEvent` |
| `ForceFlashlightOff()` | `GNCharacter.h:221` | torch-off click on death | Called from `TriggerDeath`; comment at `:216-220` says it must be *audible* |
| `SetListening(bool)` | `GNCharacter.h:116` | — | No audio today; `Tick` at `:350-355` breaks the trance on any move |
| `bChaseActive` / `SetChaseActive` | `GNCharacter.h:102` | chase music/stinger gate | Sprint is chase-only (`GNCharacter.cpp:240-244`) |

### 5.3 `AGNThreat` — Grandpa's SFX, antagonist-side

`GNThreat.h` (303 lines) / `.cpp` (770 lines).

| Integration point | File:line | Should trigger | Notes |
|---|---|---|---|
| `SetState(EGNThreatState)` | `.cpp:222-303` | **the single funnel for every state cue** | Early-outs on no-op at `:226-229`, so a cue cannot double-fire. The comment at `:253-256` (`.h`) says exactly this. |
| `PlayStateVoiceCue()` | `.cpp:174-220`, called from `:237` | 4 of Grandpa's 8 VO lines | Stalk→`Grandpa02`, Charge→`Grandpa03`, Attack→`Grandpa08`, Retreat→`Grandpa06`; Wander returns early (`:210`, "patrol is ambience"). Calls `Voice->PlayVoiceLine(Line)` at `:217` |
| `OnAttackLunge()` | `.cpp:256` (decl `GNThreat.h:235`) | **jumpscare stinger — the highest-priority hook** | `BlueprintImplementableEvent`. Plan §2.5 wants −2 dBTP momentary max here |
| `OnScaredOff()` | `.cpp:284` (decl `GNThreat.h:238`) | retreat stinger | `BlueprintImplementableEvent` |
| `OnStateChanged(EGNThreatState)` | `.cpp:302` (decl `GNThreat.h:232`) | `SetIntParameter("InThreatState")` on `MS_Footstep` / `MS_Whisper` | Fires **after** `PlayAnimForState` at `:300`, so audio wiring added here is idempotent w.r.t. the anim. This is the right place for the plan's §2.2 `InThreatState` broadcast. |
| `bVoiceCues` | `GNThreat.h:261-262` | master mute for state VO | Already exists, default `true` |
| `UpdateMovement()` | `.cpp:519` | **Grandpa's footsteps — currently silent** | Called from `Tick` at `:504`. A walking stalker makes **no** footstep noise, which inverts the design premise ("he hunts by sound"). The loudest, most important missing sound in the project. |
| `Tick` | `.cpp:504` | per-state breath loop | No breathing audio today |
| `OnPerceptionUpdated` | `.cpp:434` | "he heard you" cue | Already reads `Stimulus.Strength` into `LastNoiseLoudness` |
| `PlayAnimForState` / `PlayAnim` | `.cpp:305` / `.cpp:348` | anim only | `ThreatMesh->PlayAnimation(...)` at `:379` |
| `GetCurrentAnimSequence()` | `.cpp:382` | anim verification probe | Exists so anims can be *verified* rather than inferred — the same trick an audio verification pass should copy |
| `HearingRange` | `GNThreat.h:97-98` | AI only, **not** audio | Comment at `:78-96` is careful: 4000 cm default gives 22 m, not the GDD's 40 m. Tuning decision, deliberately deferred |
| `AttackDistance`, `FlashlightLethalRange` | `GNThreat.h:102`, `:106` | stinger timing | Spatial distances an audio pass should read to place cues |

### 5.4 `AGrandpaNightGameMode` — mix-level and scene-level cues

`GrandpaNightGameMode.h` (136 lines) / `.cpp` (200 lines).

| Integration point | File:line | Should trigger | Notes |
|---|---|---|---|
| `BeginPlay()` | `.cpp:19-25` | **ambience bed start** | The only place a persistent loop should begin. Currently starts **nothing** — no rain, no wind, no drone. Also **does not call `LoadVoiceManifest()`** (see §5.1 discrepancy) |
| `NotifyThreatStateChanged` | `.cpp:142-149`, decl `.h:53` | `SM_NightMix` push + `InThreatTension` | Comment at `.cpp:146-148` is explicit: *"it is when the audio mix most wants to change."* Currently forwards to `OnThreatStateChanged` and re-reads the tier — **no audio work** |
| `OnThreatStateChanged(EGNThreatState)` | decl `.h:55-56` | `SetIntParameter` on threat MetaSounds | `BlueprintImplementableEvent` — the designed audio entry point |
| `RefreshProximityTier()` | `.cpp:173-181`, decl `.h:122` | `InAggression` on `MS_Whisper` | Fires only on an actual change (`:176-180`) |
| `OnProximityTierChanged(EGNProximity)` | decl `.h:111-112` | **the wet-breathing / panic mix tiers** | `BlueprintImplementableEvent`. `EGNProximity` = Far/Near/Close (`GNGameTypes.h:29-35`) is described verbatim as *"used for audio cue mixing"* — this enum exists **solely** for audio and has **zero consumers** |
| `GetProximityTier()` | `.cpp:151-171`, decl `.h:103` | computes `Far`/`Near`/`Close` from distance | `CloseProximityDistance = 1200` (`.h:89`), `NearProximityDistance = 3600` (`.h:92`). Comment at `.h:98-101` calls out that these were decorative before the wiring |
| `CheckHourBoundary()` | `.cpp:110-118` | **hourly clock stinger** | Fires `OnGameHourPassed(Hour)` on each integer hour, 0..6 (`.cpp:96`, `:104-107`). The natural home for an hourly cue or a rising tension layer |
| `OnGameHourPassed(int32)` | decl `.h:64-65` | hourly stinger | `BlueprintImplementableEvent` |
| `FinishNight(bool)` | `.cpp:183-200` | win/lose stingers | Calls `OnNightSurvived()` (`.h:59`) or `OnNightFailed()` (`.h:62`); also `Threat->SetThreatEnabled(false)` at `:188` |
| `NotifyPlayerDied()` | `.cpp:133-140` | death stinger trigger | Guarded by `bNotifiedDeath` |
| `NotifyFlashlightToggled(...)` | `.cpp:125-131` | forwards to `Threat->OnPlayerFlashlight` | Audio-adjacent: the flashlight is the player's only lever |
| `RealSecondsPerGameHour = 60.0f` | `.h:33` | ambience modulation rate | 6 real minutes = one night. `GetNightProgress()` (`.cpp:120-123`) is a normalized 0..1 — a ready-made `InStormIntensity`/`InThreatTension` driver |
| `ThreatSpawnLocation` | `.h:77` | first-sting proximity | Grandpa spawns here; a stinger can be cued from it |

### 5.5 Cross-cutting

| Item | File:line | Notes |
|---|---|---|
| `UGNGameUserSettings::ApplyMasterLoudness` | `GNGameUserSettings.cpp:1669-1715` | The **only** working runtime audio control. `SetTransientPrimaryVolume(Gain)` at `:1712`, gain = `10^(dB/20)` at `:1658`, clamped `[-60, +12]` at `:1665` |
| SoundMix ducking | — | **Cannot be implemented** until §3.6 assets exist. `GNGameUserSettings.cpp:1690-1699` documents the API dead-ends precisely |
| `EGNThreatState` | `GNGameTypes.h:9-16` | 5 states, exactly matching the plan §2.2's `InThreatState` 0–4 |
| `EGNProximity` | `GNGameTypes.h:29-35` | 3 tiers, exactly matching plan §2.2's whisper `InAggression` idea. **Zero consumers today** |
| `EGNVoiceLineId` | `GNVoiceSubsystem.h:48-56` | 22 keys, 44 files RU+EN |
| `EGNAudioLanguage` | `GNVoiceSubsystem.h:59-64` | RU/EN, persisted to `Saved/GNVoice.ini` (`.cpp:147-152`, `:178-180`) |

---

## 6. REAPER deliverable status

### 6.1 What the session actually is

Inspected **read-only** via REAPER MCP (project `gn_mix_7_1_4`, path
`E:\GNight\Audio\REAPER\gn_mix_7_1_4.rpp`, 178 734 B, last written
2026-09-26 06:02:29) and cross-checked by parsing the `.rpp` text directly.

- **10 tracks + 1 master.** Tempo 60.0, 4/4, project length **983.11 s** (16:23).
- `MASTER_NCH 12 12` (`.rpp:72`) — a genuine 12-channel master.
- `SAMPLERATE 48000 1 0` (`.rpp:44`) — 48 kHz. Matches the engine.

| # | Track | NCHAN | FX | Items | Volume |
|---|---|---|---|---|---|
| 0 | `BUS_7_1_4` (folder parent, `ISBUS 1 1`) | **12** | **NUGEN Halo Upmix** (VST3) | 0 | 0 dB |
| 1 | `BUS_AMB_RAIN` | 12 | Pro-Q 4 (FabFilter) | 0 | 0 dB |
| 2 | `BUS_AMB_PUDDLE` | 12 | **none** | 0 | 0 dB |
| 3 | `BUS_AMB_STORM` | 12 | **none** | 0 | 0 dB |
| 4 | `BUS_VO` (`ISBUS 2 -1`, folder end) | 12 | ReaEQ (Cockos) | 0 | 0 dB |
| 5 | `AMB_RAIN__SC_Bed` | 2 | **none** | 1 (983.11 s) | −10 dB |
| 6 | `AMB_PUDDLE__SC_Bed` | 2 | **none** | 1 (60.0 s) | −10 dB |
| 7 | `AMB_STORM__SC_Bed` | 2 | **none** | 1 (280.08 s) | −10 dB |
| 8 | `VO_RU__SC_Bed` | 2 | **none** | 22 | −6 dB |
| 9 | `VO_EN__SC_Bed` | 2 | **none** | 22 | −6 dB |
| — | `MASTER` | 12 | **ReaLimit (Cockos)** | 0 | 0 dB |

**47 items total.** Source media are the three REPLACE-status FLACs and the 44 XTTS
voice WAVs (`.rpp:1391`, `:1433`, `:1482`, `:1531`–`:2504`).

**Tracks that do not exist at all:** `03_FOOTSTEPS` (plan §3.1), `04_WHISPERS`,
`05_STINGERS`, `02_BED_WIND`, and any music. Plan §3.1 specifies seven track groups;
**three exist, two are empty shells, and two are absent.** `VO_Ignat`/`VO_Grandpa`/
`VO_Grandma` sub-folders (plan §3.1) are also absent — all 22 RU lines are laid out
serially on one track and all 22 EN on another.

### 6.2 The routing is mis-declared

`.rpp` `MAINSEND <mode> <dest>`, with each line attributed to its owning track:

| Track | Line | Dest resolves to | Correct? |
|---|---|---|---|
| 0 `BUS_7_1_4` | `MAINSEND 1 0` (`:138`) | master | yes |
| 1-4 (folder children) | `MAINSEND 1 1` (`:1194`, `:1268`, `:1295`, `:1322`) | track 0 = folder parent | yes |
| 5 `AMB_RAIN__SC_Bed` | `MAINSEND 1 2` (`:1366`) | track 2 = `BUS_AMB_PUDDLE` | **no** |
| 6 `AMB_PUDDLE__SC_Bed` | `MAINSEND 1 3` (`:1420`) | track 3 = `BUS_AMB_STORM` | **no** |
| 7 `AMB_STORM__SC_Bed` | `MAINSEND 1 4` (`:1469`) | track 4 = `BUS_VO` | **no** |
| 8 `VO_RU__SC_Bed` | `MAINSEND 1 5` (`:1518`) | track 5 = `AMB_RAIN__SC_Bed` | **no** |
| 9 `VO_EN__SC_Bed` | `MAINSEND 1 5` (`:2029`) | track 5 = `AMB_RAIN__SC_Bed` | **no** |

Tracks 5-9 are top-level (the folder ends at track 4's `ISBUS 2 -1`), so their parent
should be track 0 or master — not tracks 2, 3, 4 and 5. **To be precise: this is not
a feedback loop.** The graph is acyclic and signal does still reach the master
(5→2→0, and 8/9→5→2→0). But rain is declared a child of the *puddle* bus, the puddle
bus is declared a child of the *storm* bus, the storm bus of the *VO* bus, and both VO
tracks a child of the *rain* track. Consequences:

- The Halo Upmix on `BUS_7_1_4` **does** process all three beds (they reach it via
  2/3/4 → 1 → 0), so the upmix is not bypassed by this.
- But **the 44 voice lines are routed into the same 7.1.4 bed bus as the ambience**,
  so VO is being upmixed and spatialised with the rain. Plan §2.3/§2.4 explicitly
  wanted VO dry and 2D. That is violated in the session.
- The intent of the `__SC_` suffixes (`SC_Bed`, i.e. a UE SoundClass marker) is
  documentary only — REAPER does not know what a SoundClass is.

**Fix:** set tracks 5-9 `MAINSEND 1 0` (or 1 with no parent), and give VO its own
non-folder route that does not enter the 12-channel ambience bus.

### 6.3 Plugin state — one correction to flag

- `BUS_7_1_4` FX chain: `BYPASS 0 0 0` (`.rpp:143`) → **Halo Upmix is enabled**.
  `VST3: NUGEN Halo Upmix (NUGEN Audio)` / `NUGEN Halo Upmix 64bit.vst3` (`.rpp:144`).
  **This closes plan risk R3** (`audio_execution_plan.md:299`), which reported the
  Halo and FabFilter bundles "not found at probed VST3 paths" — the probe paths were
  wrong, not the plugins missing. Halo Upmix and Pro-Q 4 are both installed and in use.
- The Halo VST3 payload is **1017 lines of base64** (`.rpp:145-1161`) decoding to
  95 204 bytes of opaque binary. It contains **no readable ASCII parameter block**
  (checked programmatically: 0 matches for `<PRESET`, `PRESETNAME`, `Ambience`,
  `Bypass`). Therefore **Halo's actual upmix settings are `UNVERIFIED`** — front/surround
  balance, height energy, LFE send, divergence and preset name cannot be read from
  the `.rpp` and must be inspected in the REAPER UI. Plan §3.2's per-bed table
  (rain 30/70 + 25 % height, wind 20/80 + 40 % height, LFE 0 % / thunder LFE 20 %)
  **cannot be confirmed or denied** from disk.
- Plan §3.2 also asked for **one Halo instance per bed folder**. There is **one**
  instance, on the shared `BUS_7_1_4`, processing all three beds plus VO. Per-bed
  parameterisation does not exist.
- No FabFilter **Pro-MB, Pro-L 2, Pro-DS or Pro-R** anywhere in the session — only
  Pro-Q 4. Plan §3.3's entire chain (per-class loudness, limiting, de-essing) is
  unimplemented. **UNVERIFIED:** whether those four are installed; REAPER MCP
  reported only the FX actually present in this project.

### 6.4 Render settings do not match the renders on disk

```
30: RENDER_FILE "E:\GNight\Audio\REAPER\_renders\gn_bed_7_1_4.wav"
31: RENDER_FMT 0 12 0
33: RENDER_RANGE 0 0 0 0 0
36: RENDER_STEMS 0
```

- `RENDER_FMT 0 12 0` → 12-channel WAV. Correct target width for the intent.
- **`RENDER_FILE` points at `gn_bed_7_1_4.wav`, which does not exist.** Verified with
  `Test-Path` → `False`. The directory contains `gn_bed_7_1_4_0-40s_v3.wav` and
  `gn_bed_7_1_4_A5_12ch.wav` instead, so the project was saved with a render path that
  was never produced under that name.
- `RENDER_RANGE 0 0 0 0 0` → bounds = **entire project = 983.11 s**. But every 12ch
  render on disk is **40 s** (or 20 s / 60 s in the `_verify_tp` probes). **Hitting
  Render now would not reproduce any existing file.** The 40 s renders came from
  manual time selection or from the separate `_route_test.rpp` / `_a5_minimal_12ch.rpp`
  scratch sessions, not from these settings.
- No regions and no markers in the project (`get_regions` → `[]`,
  `get_project_summary` → `markers: []`), so there is no reusable render range. Plan
  §3.1 did not ask for regions; §5 Stage 7 does imply a capture session.

### 6.5 What still must be mixed / mastered / rendered

1. **Zero footstep, whisper or stinger audio exists**, in the session or on disk
   (§1.2). Plan §3.1's `03`/`04`/`05` groups must be created and the whole §3.1/§3.3
   capture-and-mix pass run. This is the bulk of the remaining work.
2. **No wind source and no wind track** (§1.1). Plan §3.1 `02_BED_WIND` with
   `wind_gusts`/`wind_sheen`/`tree_creaks_loop` is entirely absent.
3. **Every ambience source must be re-sourced** (§0.3) before any bed render is
   shippable. `AUDIO_SOURCES.md:61-65` points at `SFX_SHOOT_LIST.md` and
   self-recording with the installed HyperX QuadCast S as the zero-purchase answer.
   **UNVERIFIED:** whether `E:\GNight\.tools\audio\SFX_SHOOT_LIST.md` and
   `SFX_SOURCING_PLAN.md` exist — they are referenced by `AUDIO_SOURCES.md:61,102,108`
   but were not enumerated this session.
4. **Per-bed Halo parameterisation** (§6.3) — one instance on the shared bus, params
   unreadable from disk.
5. **Mastering chain incomplete, and one loudness number is already measured — against
   a *different* target than the plan's.** ReaLimit is the only FX on master, and
   plan §3.3's Pro-L 2 / loudness-normalisation step was never installed, so plan
   §2.5's LUFS ladder (−28 LUFS-I rain, −32 wind, −20±1 LUFS-S voice, −2 dBTP
   stinger) is **unmeasured**. *However* — I initially wrote this row as "no
   measurement exists at all", which was **wrong**, and the correction matters:

   `Research\AUDIO_MASTERING.md` (2026-09-26) records an **experimentally measured**
   peak for this exact mix: **−2.38 dBFS worst sample peak**, against a requirement
   of **−4 dBFS** — i.e. **1.62 dB over target**, with a documented fallback of a
   **−1.7 dB master trim**. The `_verify_tp\` folder on disk is that investigation
   (`probe_010`, `probe_075`, `probe_saved`, `track5_limited`,
   `track5_double_limit`, `limited_master`).

   Two things follow that this gap list must not paper over:
   - **`AUDIO_MASTERING.md:236` concludes the ceiling is *unverifiable* with current
     tooling**, because the MCP `render_project` bridge **provably ignores VSTs** —
     evidence: two limiters at ceiling 0.05 changed nothing. ReaLimit is present,
     enabled and not bypassed, but its effect cannot be measured through that path.
     This is a tooling blocker, not a mix decision, and it will block any
     loudness-conformance claim on the beds too.
   - **The targets conflict.** `AUDIO_MASTERING.md` works to **−4 dBFS**;
     `audio_execution_plan.md:108` wants **−2 dBTP** on stingers and `:109`
     **−1 dBTP** on the in-engine master. −2 dBTP and −1 dBTP are *true*-peak
     ceilings; −4 dBFS is a *sample*-peak ceiling. They are not the same measurement
     and a −4 dBFS true-peak limiter satisfies the stinger requirement, while a
     −4 dBFS **sample** limiter does not. **This must be resolved before the
     mastering pass**, and it is `UNVERIFIED` which one is authoritative.
6. **Voice bus is not actually processed as a voice chain** — `BUS_VO` has bare ReaEQ
   where plan §3.3 asked for Pro-Q 3 → Pro-DS → Pro-MB → Pro-R → Pro-L 2.
7. **VO and ambience share the 12ch bus** (§6.2) — must be separated.
8. **Render path/range fixed** (§6.4) so a render is reproducible.
9. **Final export format must be renegotiated** per §6.6.

### 6.6 The export format the engine actually wants

The brief's premise was "48 kHz 24-bit multichannel WAV". **Partly wrong, from source:**

| Requirement | Correct value | Citation |
|---|---|---|
| Sample rate | **48000** | `DefaultEngine.ini:23`, `:36`, `:504`. Files must match or be resampled; `bResampleForDevice=False` (`:35`) means the engine will **not** fix it for you |
| **Multichannel bit depth** | **16-bit, per channel, mono sub-files** | `SoundWave.cpp:1812-1817` — `"Expected 16bit audio but found %d bit audio"` → `return false` for `NumChannels > 2`. **24-bit multichannel is rejected.** |
| **Multichannel channel count** | **≤ 8** | `SoundWave.cpp:1822-1823` — `check(ChannelOffsets.Num() == SPEAKER_Count)`; `AudioSpeakers.h:15` — `SPEAKER_Count = 8` |
| **7.1.4 / 12 channels** | **impossible** | `AudioSpeakers.h:5-16` has no height speakers. §0.1 |
| Channel order for >2ch | fixed 7.1 `DefaultChannelOrder` | `SoundWave.cpp:1789-1799` |
| Channel mask | needed, but only read for WAVE_FORMAT_EXTENSIBLE / AT9 | `AudioWaveFormatParser.h:57`; `AudioWaveFormatParser.cpp:6`. **REAPER's plain-PCM output carries none** (§2.5) |
| Mono/stereo spot sources | 16-bit 48 kHz fine | matches the 44 voice lines, which work |
| Container | WAV (RIFF) | `GNVoiceSubsystem.cpp:52-58` walks `RIFF`/`WAVE` |
| Sample-accurate looping | required for beds | plan §2.2; standard MetaSound Wave Player behaviour — **UNVERIFIED against 5.8 docs this session** |

**Therefore the deliverable spec is:**

- **Beds:** 48 kHz, **16-bit**, **8-channel (7.1)** WAV — *or* stereo 48 kHz 16-bit
  for the per-layer fallback. **Not** 24-bit. **Not** 12-channel.
  The REAPER session must therefore be re-rendered at `RENDER_FMT 0 8 0` (or 2), and
  Halo Upmix's output width reduced from 7.1.4 to 7.1.
- **Footsteps:** mono 48 kHz 16-bit.
- **Whispers / stingers:** stereo 48 kHz 16-bit.
- **Voice (44 lines):** **mono 48 kHz 16-bit**, filenames byte-identical
  (`<key>_ru.wav` / `<key>_en.wav`), **no trimming** unless
  `Audio\Voice\subtitles.json` `dur_ru`/`dur_en` are regenerated to
  `data_chunk_bytes / 96000` to match `GNVoiceSubsystem.cpp:314` and the
  `LineTimer` source at `:335`. This constraint is unchanged and is the one
  hard-verified audio contract in the project.

> **Why the 16-bit requirement is not a quality compromise but a structural one.**
> UE stores a multichannel `USoundWave` as N separate per-channel blobs addressed by
> `ChannelOffsets` / `ChannelSizes` (`SoundWave.cpp:1822-1826`, comment: *"Multichannel
> audio with more than 2 channels must be accessed by inspecting the channel offsets
> and channel sizes of the USoundWave"*). Each blob is validated as **16-bit mono** by
> `ValidateWaveModInfo` (`:1801-1820`). So 24-bit 7.1.4 is not merely refused by the
> importer — it has no representation in the asset format at all.
>
> The mitigation if bit depth matters: author and mix at 24-bit in REAPER, export the
> **final** multichannel deliverable at 16-bit, and keep the 24-bit master in the DAW
> for archival. Nothing is lost that the engine could have used.

---

## 7. Verdict per plan stage (`audio_execution_plan.md` §5)

| Stage | Plan said | Reality | Verdict |
|---|---|---|---|
| 0 REAPER + plugin bring-up | not started | **DONE** — MCP live, Halo Upmix + Pro-Q 4 present, 12ch session exists | ✅ complete (closes R3) |
| 1 Engine scaffolding, fix `AudioMaxChannels` | 4 assets + 1 ini line | **0 assets exist**; the ini line is stale (32, not 8) and is a voice cap | ❌ not started, premise wrong |
| 2 Process 44 voice lines | not started | In session at −6 dB through bare ReaEQ; loudness unmeasured; format gate passes 44/44 | 🟡 partial |
| 3 Ambience → upmix → 12ch beds | not started | 3 beds exist as **REPLACE** FLAC → 12ch/24 renders; wind absent; per-bed Halo absent | 🟡 pipeline proven, **deliverable unusable** (§0.1, §0.3) |
| 4 In-engine 12ch acceptance test | the open risk | **Answered from source: 7.1.4 is not representable.** Max 8ch/16-bit | ❌ closed negative (§0.1) |
| 5 Footsteps / whispers / stingers | not started | **0 files** | ❌ not started — largest gap |
| 6 Fill MetaSounds, wire threat state | not started | 0 MetaSounds; `OnStateChanged` / `OnProximityTierChanged` hooks exist and are unused | ❌ not started |
| 7 Mix pass / ducking / live capture | not started | Blocked on §3.6 assets; `GNGameUserSettings.cpp:1690-1699` documents the API dead-ends | ❌ blocked |
| 8 QA endpoint matrix | not started | — | ❌ not started |

**Net:** the project has a working 48 kHz/16-bit/PCM voice path, a 48 kHz 12-channel
REAPER session with a real upmix, and **zero UE-side audio content**. The plan's
Stage-4 acceptance test — the single risk it was most careful about — is now answered
from source rather than left open, and the answer invalidates the 7.1.4 target that
`DefaultEngine.ini:461` still advertises as the project's intent
(`; --- AUDIO: Spatial Surround 7.1.4, RT audio mixer, lossless-friendly ---`).

---

## 8. Method and honesty notes

**Everything marked with a file path and line number was read or executed this
session.** The probes run: full recursive `Get-ChildItem` of `E:\GNight\Audio` and
`E:\GNight\Content`; a Python header parser over all 120 audio files (RIFF `fmt `/`data`
walk + FLAC STREAMINFO at byte offset 10 + `VORBIS_COMMENT`/`PICTURE`); targeted
`Select-String` over `Engine\Source` for the cvar/property citations; read-only REAPER
MCP calls; direct `.rpp` text parsing for `RENDER_*`, `SAMPLERATE`, `MASTER_NCH`,
`NCHAN`, `ISBUS`, `MAINSEND`, `BYPASS`.

**One self-caught error worth recording.** I initially reported decoded Halo Upmix
parameter values (preset name "Ambience 3D Fill", `UpmixPsdWidth`, `LfeGain`, etc.)
read off the `.rpp` base64. That was **wrong** — I was pattern-matching base64
against parameter names, not decoding a parameter block. A programmatic check found
the 95 204-byte payload contains **zero** readable ASCII, so the parameters are
recorded here as `UNVERIFIED` (§6.3) and **must be read in the REAPER UI**. The
`BYPASS 0 0 0` finding at `.rpp:143` *is* solid — that is a plain-text RPP token, not
plugin state.

**A second self-caught error, found during a post-draft cross-check.** I had written
`AudioMixerMaxChannels=96` as "keep — same semantics, same source line". That was
wrong: a recursive `Engine\Source` search for the literal returns **zero hits** (§4.3),
so the key is very likely inert. Corrected in place, re-verified independently rather
than taken from the pre-existing doc that had already flagged it.

### 8.1 Coverage gap in *this* document — disclosed, not hidden

I drafted this gap list from the task brief's file list **before** checking what
`Research\` already contained. Three existing documents bear directly on it and I did
**not** read them before drafting:

| Document | Size / date | Overlaps | Status |
|---|---|---|---|
| `Research\AudioMaxChannels_SETTLED.md` | 6 797 B, 2026-09-26 | §0.2, §4.3 | **Read after drafting.** Same verdict (voice cap, 32 stands). Real divergence: it asserts `min()` semantics, the code at `AudioDevice.cpp:476` is a ternary fallback — see §0.2. It also supplied the missing fact that 8→32 happened on 25.09 |
| `Research\AUDIO_MASTERING.md` | 12 894 B, 2026-09-26 | §6.5 | **Read after drafting.** It records a **measured −2.38 dBFS** against a **−4 dBFS** requirement and the `render_project`-ignores-VSTs tooling blocker. My first §6.5 draft said loudness was unmeasured; **corrected** in place and the −4 dBFS vs −2/−1 dBTP target conflict added |
| `Research\SFX_IMPLEMENTATION_SPEC.md` | 73 588 B, 2026-09-25 | §1.2 footstep/whisper/stinger assets | **NOT READ.** May already specify the `fs_*` / `wh_*` / `stg_*` capture list, so §1.2's "MISSING" rows may be specified-but-not-captured rather than unspecified. **My claims there are about files on disk, which I verified exhaustively — but whether the *spec* already exists is unaddressed by this document** |
| `Research\AUDIO_PLAN_CORRECTIONS.md` | cited at `AudioMaxChannels_SETTLED.md:83` | §4 | **NOT LOCATED** by name. May not exist; the citation could be stale |
| `Research\SFX_SHOOT_LIST.md`, `SFX_SOURCING_PLAN.md` | cited at `AUDIO_SOURCES.md:61,102,108` | §6.5 item 3 | Existence **not enumerated** (they live under `.tools\audio\`, not `Research\`) — see `UNVERIFIED` below |

**No claim in this document depends on those files being wrong.** Every status in §1
is derived from a direct on-disk enumeration and a header parse, and every config or
C++ claim is derived from a file I read or a line I executed. The risk this gap
introduces is one of **duplication and missed cross-references**, not of false facts.
The obvious next step for whoever picks this up is to reconcile against
`SFX_IMPLEMENTATION_SPEC.md` before commissioning any new audio capture.

**Explicitly `UNVERIFIED`:**

- Halo Upmix's actual parameter values (§6.3).
- Whether `ReverbPlugin=Resonance Audio` resolves to the installed
  `ResonanceAudio.uplugin` in 5.8.3.
- Whether FabFilter Pro-MB / Pro-L 2 / Pro-DS / Pro-R are installed (absent from this
  project; the FX browser was not opened).
- Whether the **−4 dBFS** target (`AUDIO_MASTERING.md:236`) or the **−2 / −1 dBTP**
  targets (`audio_execution_plan.md:108-109`) are authoritative. They measure
  different things (sample peak vs true peak) and are not reconciled anywhere I read.
- Existence of `.tools\audio\SFX_SHOOT_LIST.md` and `SFX_SOURCING_PLAN.md`, referenced
  by `AUDIO_SOURCES.md:61,102,108`.
- Existence of `Research\AUDIO_PLAN_CORRECTIONS.md`, cited by
  `AudioMaxChannels_SETTLED.md:83`.
- Whether `SFX_IMPLEMENTATION_SPEC.md` already specifies the footstep/whisper/stinger
  capture list (§8.1).
- MetaSound `Wave Player` sample-accurate-loop behaviour on 5.8 — no web fetch was
  performed this session, and engine source was not traced for the looping node.
- Per-platform spatializer switching mechanics (plan §2.3 also marked this `[UNCITED]`).
- Band identity of the Sangam album — deliberately not asserted, per
  `AUDIO_SOURCES.md:104` (`[BAND IDENTITY UNVERIFIED - not asserted]`).

**Not attempted, per task scope:** no `Submix`/`SoundClass` asset was created, no
MetaSound graph was built, no render was run, no config line was written, no
existing file was modified.

*End of gap list. One new file created: `E:\GNight\Research\audio_integration_gap_2026-09-27.md`.*
