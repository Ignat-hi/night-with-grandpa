# Audio code audit — 2026-09-28 (lane A5, read-only)

Every claim is `file:line` or a command. `UNVERIFIED` = not provable from disk. Nothing
written outside this file.

**Headline:** the audio system that exists is a **disk-streaming, 1–2 ch, 16-bit, two-lane
mixer with no reverb and no `Content/` dependency** — and **19 orphaned SFX on disk fill
exactly the gaps the code logs as missing.** The target (24-bit / 7.1.4 / binaural /
reverb zones / MetaSounds) is **0 % implemented in the engine path**; two of its items
(7.1.4 masters, binaural folds) are **already rendered to disk and unreachable**.

---

## 1. What the code actually does

**Classes.** `UGNAudioDirector` = `UGameInstanceSubsystem` + `FTickableGameObject` (`GNAudioDirector.h:396`); `UGNAudioPlayMap` = stateless `UBlueprintFunctionLibrary` (`GNAudioPlayMap.h:140`); `UGNVoiceSubsystem` = `UTickableWorldSubsystem` (`GNAudioPlayMap.cpp:492-493`); `EGNBeatCue` = 42 beats + `None` + `Count` (`GNAudioPlayMap.h:63-134`); `EGNClipLane` = `Generated`, `Music` — **no `Voice`** (`GNAudioDirector.h:176-182`). `FireBeat` (`GNAudioPlayMap.cpp:327`) finds a `GBeatTable` row then fires four independent layers — music bed or stop `:367-378`, music stinger `:381-387`, generated SFX one-shot `:390-395`, voice line `:436-440` — with a summary line `:446-449`; a missing asset names itself in the log rather than being silent (`:402-432`). `GrandpaNightGameMode` only forwards beats and makes no audio decisions (`GrandpaNightGameMode.cpp:1307-1406`).

**The one play path** — `UGNAudioDirector::StartClipOnVoice` (`GNAudioDirector.cpp:1508-1644`): `NewObject<USoundWaveProcedural>` `:1530` · `bCanProcessAsync` `:1531` · `SoundGroup=Music/Effects` `:1532-1534`,`:1548-1550` · **`SetSampleRate(Clip->SampleRate)` `:1553`** · **`NumChannels=Clip->Channels` `:1554`** · real `Duration` `:1557` · `QueueAudio` `:1558` · `NewObject<UAudioComponent>`+`RegisterComponentWithWorld` `:1562`,`:1572` · `SetSound` `:1576` · `FadeIn` **or** `SetVolumeMultiplier`+`Play(0.0f)` `:1625`,`:1632-1633`. Feed is `FFileHelper::LoadFileToArray` → `ParsePcmWav` `:1811-1818`. **No `PlaySound2D`, no `PlaySoundAtLocation`, no `ConstructorHelpers` anywhere** — the C++ never references a `USoundWave` asset except the lossy tier swap (`GNGameUserSettings.cpp:2388-2389`).

**Format requests.** Sample rate is per-clip from the file's `fmt ` chunk, not config (`:1553`, read at `:164`, default 48000 `:111`). Channels hard-capped 1–8 (`:179-181`). **24-bit is read then destroyed:** `ParsePcmWav` accepts 16 or 24 (`:172`) and narrows 24→16 via `Narrow24To16` (`:87`, `:207-226`), logged not hidden (`:1834`); **32-bit float (tag 3), 8-bit and ADPCM are refused** (`:171-175`). Voice is **mono-only** by explicit gate (`GNVoiceSubsystem.cpp:144`; `NumChannels = 1` at `:571`).

**Spatialization — exists, attenuation-only.** `bAllowSpatialization = !bDry2D` (`:1577`) + `ApplySpatialAttenuation` (`:1646-1690`): `bSpatialize=true`, `Logarithmic`, `Sphere`, `bEnableOcclusion=false` (`:1672-1674`), `AdjustAttenuation` `:1689`. No `USoundAttenuation` asset — deliberately, because none exists (`:1648-1652`). `bSpatializeAllSources=True` (`DefaultEngine.ini:603`); Resonance Audio named at `ini:28`,`:30` and **is** `EnabledByDefault:true` (`Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio.uplugin`), so the config resolves. **No `SourceBus`/`Submix` send is ever created** (grep: 0 hits).

**Reverb / atmosphere — does not exist.** **No reverb call anywhere in C++.** The only DSP is the ear-mode per-component low-pass `SetLowPassFilterFrequency/Enabled` (`GNAudioDirector.cpp:1381-1382`, off `:1389-1390`) plus a gain duck (`EarModeGainAdjustmentDb` `:1332`). Header: *"No ReverbVolume, no submix graph, no Content/ asset is required"* (`GNAudioDirector.h:577-578`); occlusion *"not occlusion-aware"* (`.cpp:1158-1162`). On disk: **no `AReverbVolume` in any of the 4 `.umap`** (ASCII scan of all four for `ReverbVolume`, `RoomAcoustic`, `AudioReverb`, `ReflectionVolume` → 0 hits each).

**Rain / wind loops — exist and are real.** 6 beds `looped=true` (`GNAudioDirector.cpp:253-258`): `Park_Ambience`, `Rain_Bed_Medium`, `Rain_Bed_Heavy`, `Wind_Bed_Low`, `Wind_Bed_Gusty`, `Factory_RoomTone`. Looping is a **game-thread re-queue pump**, not `bLooping`: `PumpBedLoops`/`PumpVoiceLoop` `:760-810`, re-`QueueAudio` `:804`, refilling below 1 s of PCM `:793`. `BuildStateMix` `:502-597` puts rain ch0 / wind ch1 / room ch2, ~10 dB arc Wander→Attack.

**`no-UGNAudioDirector` skip sites** — `GNAudioPlayMap.cpp:353` (`BEAT %s gdd=%s skipped reason=no-UGNAudioDirector`), `GNAudioPlayMap.cpp:462` (`music stop skipped … cause=no-UGNAudioDirector`), `GNAudioPlayMap.cpp:519` (`listen mode skipped reason=no-UGNAudioDirector`), plus a differently-worded one at `GrandpaNightGameMode.cpp:1293`.

---

## 2. Asset reality

**Command used** (real RIFF `fmt ` parse, 388/388 decoded; not a doc):
```powershell
function Get-WavFmt([string]$p) { $b=[IO.File]::ReadAllBytes($p)
  function U32($a,$i){ [int]$a[$i] -bor ([int]$a[$i+1] -shl 8) -bor ([int]$a[$i+2] -shl 16) -bor ([int]$a[$i+3] -shl 24) }
  function U16($a,$i){ [int]$a[$i] -bor ([int]$a[$i+1] -shl 8) }
  if ((U32 $b 0) -ne 0x46464952) { return $null }                       # RIFF
  $i=12; while ($i+8 -le $b.Length) { $id=U32 $b $i; $sz=U32 $b ($i+4); $d=$i+8
    if ($id -eq 0x20746D66) { return @{Ch=(U16 $b ($d+2));SR=(U32 $b ($d+4));Bits=(U16 $b ($d+14));Tag=(U16 $b $d)} }
    $i = $d + $sz + ($sz % 2) } }
Get-ChildItem -Path "E:\GNight\Audio" -Recurse -File -Filter *.wav | ForEach-Object { Get-WavFmt $_.FullName }
```

**`E:\GNight\Audio\` — 601 files, 388 `.wav`, 12 `.ogg`, 7 `.flac`, 22 `.rpp`.** Parsed
**388/388**. Format → count → location:

| bits/ch/rate | n | Where |
|---|---|---|
| 16/1/48000 | 301 | Voice 88, Voice_Upgrade 141, Generated 68, Rendered 3 |
| **24/12/48000** | **20** | Rendered (7.1.4 masters) |
| 24/1/48000 | 19 | `Generated/SFX_Batch2/_master24` |
| 16/2/48000 | 18 | `Music/PCM16` 12, Rendered 5, REAPER 1 |
| 24/2/48000 | 14 | Music 12, Rendered 1, REAPER 1 |
| 16/8/48000 | 4 | Rendered |
| **16/12/48000** | **3** | `GN_*_MASTER_ARCHIVE_12CH_48k_16b.wav` |
| 24/12/**44100** | 3 | Rendered — **wrong rate** |
| **32/2/48000 tag=3** | **2** | REAPER — float, **parser refuses** |
| 6 ch (16b one, 24b one) | 2 | Rendered |
| 24/2/**44100**, 24/8/48000 | 1 each | Rendered |

Lanes: `Generated/` 87 wavs (68×16b + 19×24b) · `Music/` 24 (12×24b masters + 12×16b
`PCM16/`) · `Voice/` 88 (all 16/1/48k) · `Rendered/` 20 (2456 MB) · `REAPER/` 28 (1077 MB).
**7.1.4 exists and is unreachable:** 3× `12ch/16-bit` archives (`GN_MUSIC_…`,
`GN_SFX_B1_…`, `GN_SFX_B2_…`, 92–661 MB each) + 20× `24-bit/12ch`. The parser rejects every
one on `OutChannels > 8` (`.cpp:179-181`) and `Audio/Rendered/` is not an `EGNClipLane`.

### 🔴 19 orphaned SFX — highest-value find
`Audio/Generated/SFX_Batch2/` holds **19 PCM16 wavs** (+19 24-bit in `_master24/`).
**Zero** of the 19 ids appear in the 61-row `GClipTable`, and **zero** in `GBeatTable`
(regex-verified against both source files). They are exactly the assets the code logs as
missing (`GNAudioPlayMap.cpp:408-425`): `Carousel_HorseCreak` `Carousel_OrganStrain`
`Carousel_Running` `Carousel_SpinUp` `Carousel_Stop` `Clock_Tick` `Door_Hold_Loop`
`Flashlight_Click` `Flat_Bed` `Player_Breath_Fast` `Player_Breath_Idle` `Rain_Heavy_Loop`
`Tower_Bed` `Footstep_StandingWater_01..06`. Mapping to the logged `none-no-*-asset`
reasons — clock-tick, carousel-sfx (GDD.md:25 CRITICAL), player-breath, torch-click,
tower-bed, domestic-bed — **all six have a file on disk and no table row.**
`GNAudioDirector.h:283-289` ("*⚠ NO StandingWater FILE SET EXISTS*") is **now false**.

### `Content/` — 225 `.uasset`, 4 `.umap`
`Content/Audio/SFX` 49 · `Content/Audio/Music` 12 · `Content/Audio_Lossy/SFX` 49 ·
`Content/Audio_Lossy/Music` 12 = **122 audio uasset — 0 voice, 0 Reverb, 0 Attenuation,
0 MetaSound.** Other 103 are `GN_Character` + `Art/*`. Music family: `CS_INTRO_Arrival`,
`CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`, `MUS_Ambient_Park`, `MUS_Ambient_Factory`,
`MUS_Chase_1/2`, `MUS_Menu_Title`, `STG_Death/Jumpscare/Lose/Win_Dawn`.
Levels `L_ParkNight`/`L_FactoryNight`/`L_TowerNight`/`L_HomeDawn` — **all 4 exist**
(AGENTS.md §4 "2 of 4" is stale), none holds an audio actor.
**The 122 uassets are dead weight: no C++ loads them** — the only reader is the
lossless↔lossy tier swap (`GNGameUserSettings.cpp:2388`).

### Manifests
`Audio/Music/MUSIC_MANIFEST.md` (13 740 B): import **only** `Audio/Music/PCM16/*.wav`
(16-bit/48 kHz stereo), never the 24-bit parents (§1). Contract §2: 48 000 Hz · **bit depth
16** (`SoundFactory.cpp:392` requires it) · **2 channels** · PCM tag(1) · true-peak
**−4.5 dBTP** (0.5 dB under the −4.0 ceiling) · **TPDF dither ±1 LSB before quantisation**;
12/12 pass `engine_import_gate_ok`. `Audio/Voice/subtitles.json` (5 390 B): **22 rows**
(RU+EN = 44 files), 7 keys — `file`, `file_en`, `speaker`, `text_ru`, `text_en`, `dur_ru`,
`dur_en`; parsed `GNVoiceSubsystem.cpp:328-422` (requires `speaker` `:376`, EN defaults from
RU `:366`).

---

## 3. Config — `Config/DefaultEngine.ini`, audio blocks verbatim

```ini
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
35: bResampleForDevice=False
36: MaxSampleRate=48000.000000
37: HighSampleRate=32000.000000
38: MedSampleRate=24000.000000
39: LowSampleRate=12000.000000
40: MinSampleRate=8000.000000
41: CompressionQualityModifier=1.000000
42: AutoStreamingThreshold=0.000000
595: [/script/Engine.AudioSettings]
596: bAllowVirtualizedSources=True
597: bEnableAudioOcclusion=True
598: bAllowPCMBufferGen=True
599: MaxChannels=96
600: bEnableSubmixEffects=True
601: bEnableAttenuation=True
602: bEnableOcclusionTracing=True
603: bSpatializeAllSources=True
608: VoiPSampleRate=Normal24000Hz
649: DefaultAudioCompressionType=PCM
650: bAllowCenterChannel3DPanning=True
652: [/script/AudioMixer.AudioMixerSettings]
653: AudioMixerSampleRate=48000
654: AudioMixerCallbackBufferFrameSize=256
655: AudioMixerMaxChannels=96
656: bAllowAudioMixer=1
689: [AudioPlatformSettings_Windows AudioPlatformSettings]
690: DecodeCacheSettings=(EnableDecodeCache=True,MaxDecodeCacheSizeMB=10.000000,FramesPerChunk=4096,AutoDurationThreshold=2.000000)
```
(`ini:609-648` is a 40-line comment block, not settings; it documents that
`AudioCompressionQuality` does not exist in this install and that
`USoundWave::CompressionQuality` is an int 1..100 with **1 = best compression** —
`SoundWave.h:427-429`, read at import/cook only.)

**Effective values.** **Sample rate 48 000 Hz** — stated twice, agreeing (`:23`, `:653`),
with `bResampleForDevice=False` (`:35`) and `MaxSampleRate=48000` (`:36`), so no resample
is scheduled; proven by config, not `UNVERIFIED`. **Voice cap 32** — `AudioMaxChannels=32`
(`:26`) is a *voice* cap, and the director sizes its pool against it (20 concurrent,
`.h:33-40`). **Speaker cap 96** — `MaxChannels=96` (`:599`), `AudioMixerMaxChannels=96`
(`:655`): **this is the contradiction.** 96 is the *output device* count and does **not**
make a 12-channel asset representable — `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16`
fixes `SPEAKER_Count = 8` and `SoundWave.cpp:1822-1823` checks
`ChannelOffsets.Num() == SPEAKER_Count`. Mixer is configured for 12 output legs; **no asset
in the project exceeds 2.** Import path ceiling **8 ch**; runtime streaming path **2 ch**
(`ParsePcmWav`, `.cpp:179-181`). **No `DefaultSoundClassName`, no Reverb section, no
`Audio2D` key exists** in this file (grep 0 hits) — nothing to quote; the project defines
its own mix instead.

---

## 4. `_staging/build/ingest_audio.py` (1 519 lines)

Imports the **61 non-voice clips** (49 `Audio/Generated/*.wav` + 12
`Audio/Music/PCM16/*.wav`) into **two mirrored roots**, from `GClipTable` rows it
regex-parses out of the C++ (`:521`). Roots `ROOT_LOSSLESS=/Game/Audio`,
`ROOT_LOSSY=/Game/Audio_Lossy` (`:250-251`); `SUBDIR={"Generated":"SFX","Music":"Music"}`
(`:252`); Music prefers `PCM16` and falls back to the 24-bit masters (`:257`, `:564-567`);
`SoundGroup` Music→MUSIC else EFFECTS (`:263`); lossless codec PCM (`:1203`); lossy codec
`OPUS` / quality `100`, choices `OPUS, ADPCM, PCM, PLATFORM_SPECIFIC, BINK_AUDIO`
(`:264-266`).

**Options affecting format.** `SoundFactory` `:1169-1177`: `b_auto_create_cue=False`,
`b_include_attenuation_node=False`, `b_include_looping_node=False`,
`b_include_modulator_node=False`, `cue_volume=1.0` — **no attenuation node and no looping
node are ever created**, which is why the 6 beds are re-queued in C++ instead.
`AssetImportTask` `:1221-1245`: `automated=True`, **`save=False`** (`:1231` — set because
`AssetTools.cpp:2990` saves inside the task loop *before* the script can set the codec),
`replace_existing=True`, `replace_existing_settings=False` (`:1236` — proven zero readers
in `AssetTools.cpp`), `factory` and `options` both = the SoundFactory. Post-import properties
`:1291-1295` — `sound_asset_compression_type`, `compression_quality`, `looping`,
`sound_group` — then `save_loaded_asset` `:1313` and a **read-back verification** that raises
if codec or looping did not stick `:1322-1327`.

**It does NOT set sample rate, bit depth or channel count** — no such property appears in any
option list; the importer takes whatever the source file is. With `:644`
(`want_ch = 1 if Generated else 2`) and its own note *"channels not 1 or 2 (7.1.4 is
impossible here)"* (`:136-137`), the ingest path **cannot produce a 7.1.4 or 24-bit asset even
in principle.** The lossless tier is fed 16-bit PCM16, so `/Game/Audio` is 16-bit and the
24-bit masters never enter the engine.

---

## 5. Gap list

| Target feature | Exists? | Where | Exact work needed | Owning file |
|---|---|---|---|---|
| **24-bit ingestion** | ❌ | Narrowed in C++ `.cpp:207-226`; ini locked to 16 (`SoundFactory.cpp:392` per MANIFEST §2); delivery masters are 16-bit | Import as 32-bit float (no 24-bit codec exists; the gate is 16-or-float), or keep 24-bit on disk and move the lane off `USoundWaveProcedural` | `ingest_audio.py:1198-1231`; `DefaultEngine.ini:649`; `GNAudioDirector.cpp:207-226` |
| **48 kHz enforcement** | ⚠ | Config right (`:23`,`:653`,`:35`,`:36`) and 385/388 wavs are 48 k; 3 at 44.1 k are `Audio/Rendered/` only | Re-render or quarantine the 44.1 k archives. Runtime is already correct | data only, no code |
| **7.1.4 asset cap** | ❌ | `MaxChannels=96` (`ini:599`,`:655`) is the *device*, not the asset. `SPEAKER_Count=8`; parser rejects >8 (`.cpp:179-181`); `ingest_audio.py:136-137`,`:644` refuse >2 ch. **3× 12-ch masters already rendered (661 MB)** | 12 ch is **not representable** in a UE sound — needs a MetaSound graph of per-leg sources, or a `SoundCue`. Then wire the 3 archives | `GNAudioDirector.cpp:179-181`; `ingest_audio.py:644`; new MetaSound assets |
| **Spatialization** | ✅ partial | `.cpp:1577`,`:1646-1690`; `ini:603` + Resonance Audio (EnabledByDefault) | Occlusion is `false` (`:1674`) and no `USoundAttenuation` asset exists — author `Att_Grandpa`/`Att_Player` so falloff is data, not code | `GNAudioDirector.cpp:1646-1690`; new `Content/Audio/` assets |
| **Binaural headphone downmix** | ❌ | `Audio/Rendered/gn_fold_BINAURAL_16bit.wav` (33 MB) and `gn_fold_2_0_SPEAKER_16bit.wav` exist; `FOLD_DOWN_MIX_REPORT.md` §1 verdict 6 | Import the binaural fold and disable the panner, **or** keep per-source panning and delete the fold. Both exist, neither is used | decision + `GNAudioDirector.cpp:1577` |
| **Speaker downmix w/ crossover** | ⚠ | 5.1/7.1/2.0/binaural folds on disk, matrices verified to 0.000e+00 error (`FOLD_DOWN_MIX_REPORT.md` §1.4); the REAPER fold buses do **not** apply their own matrices (§1.5) | Importable at 8/6/2 ch; the crossover is REAPER-side with no engine equivalent — needs a keep/drop decision | `Audio/Rendered/*.wav`; docs |
| **Reverb zones** | ❌ | Zero calls. No `AReverbVolume` in any of 4 `.umap`. *"No ReverbVolume, no submix graph"* (`h:577-578`) | Author ReverbVolumes + Resonance Reverb Zones in `L_FactoryNight` (drying hall) and `L_TowerNight`; flip `bIsUISound` off for spatial sources only | 4 `.umap`; `GNAudioDirector.cpp:1583` |
| **Rain / wind loops** | ✅ | 6 beds `looped=true` (`.cpp:253-258`), re-queue pump `:760-810`, `BuildStateMix` `:502-597`; `Audio/Generated/MANIFEST.md` §1 proves the circular seams | Nothing — except `Rain_Heavy_Loop.wav` sits orphaned and unused, and no state runs 3 beds *and* the music bus at full | `.cpp:502-597` (opt-in) |
| **MetaSounds** | ❌ | Plugin IS available: `Engine/Plugins/Runtime/Metasound/Metasound.uplugin` `EnabledByDefault:true`, `UnrealEditor-MetasoundEngine.dll` present, 5 runtime modules. **Zero assets, zero C++ references** | Author graphs: the 7.1.4 leg matrix, a rain/wind convolution zone, a binaural fold. This is the only route to 12 ch | new `Content/Audio/MetaSounds/`; `GNAudioDirector.cpp` |
| **In-engine voice playback** | ✅ | `GNVoiceSubsystem.cpp:569-586` streams 44 files dry/2D (`:583-584`), subtitle sync + drift log `:617`; `subtitles.json` 22 rows | **No gap.** Mono-only gate (`:144`) is correct for speech. 0 voice uassets in `Content/` is by design | — |
| **Director not in level** | ✅ by design | `UGameInstanceSubsystem` (`.h:396`) auto-instantiates; 0 audio actors in all 4 `.umap` | If beats must fire on level events, add BP calls to `GNAudioPlayMap::FireBeat` (7 exposed entry points, `GNAudioPlayMap.h:162-207`) | level Blueprints |
| **19 orphaned SFX** 🔴 | ❌ | 19 files in `Audio/Generated/SFX_Batch2/` (+19 masters `_master24/`), 0 of 19 in `GClipTable`, 0 in `GBeatTable` | Add 19 rows to `GClipTable` and fill the 6 `none-no-*-asset` rows in `GBeatTable`. **One edit closes every logged SFX gap** | `GNAudioDirector.cpp:253-330`; `GNAudioPlayMap.cpp` |
| **122 dead audio uassets** | ⚠ | `/Game/Audio/*` + `/Game/Audio_Lossy/*`, imported but never loaded; sole reader is the tier swap (`GNGameUserSettings.cpp:2388`) | Point the director at the assets (drop `USoundWaveProcedural`) or delete the imports — 122 unplayed assets is packaging cost with no benefit | `GNAudioDirector.cpp:1508-1644` |
| **Music cache 48 MB cap** | ✅ documented | `.h:793` `MaxMusicCacheMb=48`; `TrimMusicCache` `.cpp:1857-1993`, largest-first, live-set protected | None. LRU would beat largest-first; behaviour is correct | `.cpp:1857` |

### `UNVERIFIED` / corrections to existing project docs
- Whether `SpatializationPlugin=Resonance Audio` actually *binds* at runtime. `BaseEngine.ini`
  has no competing default (grep 0 hits) so the project value wins, but only a PIE log proves it.
- Per-asset ceiling of 8 ch is stated from `AudioSpeakers.h:5-16` + `SoundWave.cpp:1822-1823`;
  not measured in a running editor.
- `MUSIC_MANIFEST.md` cites `DefaultEngine.ini:632` and `:636`; the real lines are **649** and
  **653**. Values right, line numbers stale.
- 0 PIE markers exist across all logs (AGENTS.md §4), so **no audio behaviour in this report
  has been observed running.** Every "works" verdict is a code + disk verdict only.
- **AGENTS.md §4 "Audio in `Content/`: Zero"** — false; 122 audio `.uasset` exist, just never
  loaded. **AGENTS.md §4 "Levels: 2 of 4"** — stale, all 4 `.umap` exist.
  **`GNAudioDirector.h:283-289` "NO StandingWater FILE SET EXISTS"** — false, 6 files exist.
