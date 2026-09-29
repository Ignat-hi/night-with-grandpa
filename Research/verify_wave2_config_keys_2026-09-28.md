# W2 - Verification of audio config keys (wave 2, 2026-09-28)

**Lane W2**, read-only; web + local engine source. `Config/DefaultEngine.ini` NOT touched.
Engine root: `C:\Users\Ignat\UE5.8\UE_5.8` (UE 5.8.3); paths below are relative to it.
**Method:** every "0 hits" was control-tested on the same tool/path
(`DefaultOcclusionCheckInterval` -> 1 hit, `Sound/AudioSettings.h:187`), so negatives are real.

## C5 - `bSpatializeAllSources` / `OcclusionPlugin` / sections -> **PARTIAL**

- `bSpatializeAllSources` 0 hits engine-wide - **CONFIRMED**.
- Key name `OcclusionPlugin` real - **CONFIRMED**: `Private/AudioPluginUtilities.cpp:30-31`; display-name match at `:124-143` (`FString::Equals` `:136`, `nullptr` at `:142`).
- `OcclusionPlugin=Built-in Occlusion` dead - **CONFIRMED (value only; the key is live)**. Resonance ships only `FSpatializationPluginFactory` / `FReverbPluginFactory` (`Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Private/ResonanceAudioModule.h:19,:51`); no `IAudioOcclusionFactory` matches that string.
- Correct section - **CONFIRMED**: `AudioPluginUtilities.cpp:170` -> `Core/Public/Windows/WindowsPlatformProperties.h:26-29` = `/Script/WindowsTargetPlatform.WindowsTargetSettings`; real shipped section at `BaseEngine.ini:3410`; properties at `Source/Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h:106-107,114-115,118-119`. Value `Resonance Audio` matches `ResonanceAudioModule.h:25,:57`.
- "Real knob is `DefaultOcclusionCheckInterval`" - **REFUTED as stated**: `AudioSettings.h:186-187` is an *interval* (0.1 s), not an on/off.

**ADVERSARIAL FINDING (claim missed).** `FSpatializationPluginFactory::GetMaxSupportedChannels()` = **2** (`ResonanceAudioModule.h:39-42`), `IsExternalSend()` true (`:37`), `ReturnsToSubmixGraph()` true (`:44`). So `SpatializationPlugin=Resonance Audio` is valid and live but caps spatialised output at **binaural**. The "Spatial Surround 7.1.4" comment at `DefaultEngine.ini:593` is unachievable via that line.

**Global occlusion on/off key: none exists.** `bEnableAudioOcclusion` (`:597`) and `bEnableOcclusionTracing` (`:602`) are both 0-hit phantoms. Real gate is per-source `FSoundAttenuationSettings::bEnableOcclusion` (`Sound/SoundAttenuation.h:174`) + `OcclusionLowPassFilterFrequency` `:345`, `OcclusionVolumeAttenuation` `:349`, `OcclusionInterpolationTime` `:353`, `OcclusionTraceChannel` `:234`. Only project-wide default is the check rate (`AudioSettings.h:187`).

**Global spatialize-all key: none exists.** Real mechanisms are per-source `bSpatialize` (`SoundAttenuation.h:158`) + `SpatializationMethod` (`:210`). Sound-class flags that do exist: `USoundClass::bApplyEffects` (`SoundClass.h:95`), `bIsUISound` `:103`, `bCenterChannelOnly` `:111`, `bReverb` `:119` - none is a global spatializer.

## C6 - `[/script/AudioMixer.AudioMixerSettings]` dead -> **CONFIRMED**

`UAudioMixerSettings` has **0 hits in all of `Engine/Source`**; all four keys at `:652-656` are dead.
**Claim missed one more:** `MaxChannels=96` (`:599`) is *also* dead - `MaxChannels` is a member of `FAudioQualitySettings` (`AudioSettings.h:89-90`), which is **not** `config`-qualified, and `UAudioSettings` has no such key.

Real cap = **min(platform, global)**, stated verbatim at `WindowsTargetSettings.h:97-98` and read at `Runtime/AudioMixer/Private/AudioMixerDevice.cpp:2107-2113`:

| Knob | Section | Property | file:line | Default |
|---|---|---|---|---|
| global quality cap | `[/Script/Engine.AudioSettings]` | `QualityLevels` | `AudioSettings.h:209-210` | 32 (`AudioSettings.h:92-95`) |
| platform cap | `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` | `AudioMaxChannels` | `WindowsTargetSettings.h:98-99` | `0` = no cap (`:97`) |

**No cvar caps output channels.** Nearest is `au.Debug.Generator.Channel` (`AudioMixerDevice.cpp:103`), debug-only. Output is further bounded by `GetNumDeviceChannels()` (`SoundFieldRendering.cpp:730`). `QualityLevels` must stay non-empty - `check(QualityLevels.Num() > 0)` at `Private/AudioSettings.cpp:316` and `:187`.

## C7 - reverb zone classes -> **PARTIAL**

- `UAudioReverbEffect` absent - **CONFIRMED**, but the real class **`UReverbEffect` EXISTS** (`Sound/ReverbEffect.h:12`) and is live via `FReverbSettings::ReverbEffect` (`ReverbSettings.h:64`, consumed `Private/AudioEffect.cpp:421`). "Reverb effect types do not exist" is overstated.
- `AReverbVolume` absent - **CONFIRMED**. `ApplySettingsToSoundClass` absent - **CONFIRMED**.
- Zone is `AAudioVolume` - **CONFIRMED**: `Sound/AudioVolume.h:151-152` exactly.
- `FReverbSettings.ReverbPluginEffect` at `ReverbSettings.h:68` - **PARTIAL**: exists, but its type is `TObjectPtr<USoundEffectSubmixPreset>` (base class), not `UResonanceAudioReverbPluginPreset` (a subclass). Sibling `ReverbEffect` at `:64`.
- Zone resolution `LevelActor.cpp:1813-1849` - **CONFIRMED**: `UWorld::GetAudioSettings` walks `AudioVolumes`, first enabled volume passing `EncompassesPoint` wins, fallback `AWorldSettings::DefaultReverbSettings` `:1840`.
- **"sound-class gate is `SoundClass.h:115`" - REFUTED.** `:115` is `bApplyAmbientVolumes` (Interior/Exterior volume + LPF). The reverb gate is `USoundClass::bReverb`, "Send to Master Reverb Submix", `SoundClass.h:118-119`.
- `ResonanceAudioPluginListener.cpp:132-152` - **UNVERIFIABLE**, not present at that path. Equivalent confirmed at `Private/AudioVolume.cpp:225-226` (`World->AudioVolumes.Add` + priority sort).

**`AudioGameplayVolume` IS real in 5.8.** `AAudioGameplayVolume : public AVolume` at `Plugins/AudioGameplayVolume/Source/AudioGameplayVolume/Public/AudioGameplayVolume.h:28`; `UReverbVolumeComponent` `:35`, `USubmixSendVolumeComponent` `:34`, `UAttenuationVolumeComponent` `:39`, `UAudioGameplayVolumeSubsystem` `:117` (an `UAudioEngineSubsystem`). Official topic: https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-gameplay-volumes-in-unreal-engine
**Purpose:** placeable volume whose reverb/EQ/send/attenuation is mutated **at runtime** via Blueprint (an "audio toggle"), unlike static `AAudioVolume` authoring.

**What a designer drops for a reverb zone in 5.8:** an **Audio Volume** (`AudioVolume.h:151-152`), then set `ReverbSettings.ReverbPluginEffect` (`ReverbSettings.h:68`) to a `USoundEffectSubmixPreset` (with `ReverbPlugin=Resonance Audio`, a Resonance preset), or legacy `ReverbEffect` (`:64`) for a built-in `UReverbEffect`. Overlaps resolve by `Priority` (`AudioVolume.h:162`). Add an **Audio Gameplay Volume** only if the zone must change during play. Doc: https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-volume-actors-in-unreal-engine

## C8 - MetaSound limits / HRTF -> **REFUTED** (load-bearing half)

- No ambisonics - **CONFIRMED**: `Plugins/Runtime/Metasound/Source/MetasoundEngine/Public/MetasoundSource.h:170` verbatim *"Restricted to discrete (mixer-compatible) formats only - soundfield/ambisonics are not supported by AudioMixer."* Also `MetasoundSource.cpp:72-74`.
- `ITD Panner` at `MetasoundITDPannerNode.cpp:266` - **CONFIRMED** verbatim; registered `FITDPannerNode` `:301`; category `NodeCategories::Spatialization` `:274`.
- Manual, no listener tracking - **CONFIRMED**: sole spatial input is a scalar `PanningAngle` (`:116,:292`) clamped 0..360 (`:101,:184,:197`). No listener/position input.
- No HRTF node - **CONFIRMED**: recursive scan of `Metasound/Source` for `*Panner*.cpp`/`*Pan*.cpp`/`*Spatial*.cpp` returns exactly **two** files, `MetasoundITDPannerNode.cpp` and `MetasoundStereoPannerNode.cpp`. Only spatial category at `MetasoundStandardNodesCategories.h:21`.
- **"ONLY route to 7.1.4 is a MetaSound graph" - REFUTED.** `MetasoundSource.cpp:75-82` `ClampToMixerChannelCount` hard-clamps to `{1,2,4,6,8}` ("*nearest mixer-compatible value*"), applied at `:548,:670,:1205,:1211,:1218`, noted at `:659`. **Real max is 8 and it cannot be exceeded.** 7.1.4 = 12 channels. The two spatialisation nodes that exist are: **ITD Panner** (`MetasoundITDPannerNode.cpp:266`) and **Stereo Panner** (`MetasoundStereoPannerNode.cpp`) - neither is HRTF and neither tracks the listener.
- "`USoundWave` cannot exceed 8 channels" - **UNVERIFIABLE**: no hard 8-channel assert found in `Private/SoundWave.cpp` or the import path. The hard 8 is MetaSound's. Moot.

The claim is backwards: MetaSound is not the route to 7.1.4, it is a second dead end.

## C9 - soundfield submix -> **PARTIAL**

- `USoundfieldSubmix` - **CONFIRMED** (1 line off): comment from `SoundSubmix.h:522`, `UCLASS` `:525`, class `:526`, display "Sound Submix Soundfield".
- `USoundfieldEndpointSubmix` - **CONFIRMED**: comment `:600-602`, `UCLASS` `:603`, class `:604`.
- Usable without a purchase - **PARTIAL: yes, but not as implied.** Not from the marketplace: the in-engine Resonance plugin implements it, `FAmbisonicsFactory : public ISoundfieldFactory` (`ResonanceAudioAmbisonics.h:47`), self-registering at `ResonanceAudioAmbisonics.cpp:266-269`.
  **Name mismatch kills the built-in path:** it registers as `TEXT("Resonance Binaural Spatialization")` (`ResonanceAudioAmbisonics.cpp:278`) while `GetUnrealAmbisonicsFormatName()` returns `TEXT("Unreal Ambisonics")` (`Runtime/SoundFieldRendering/Private/SoundFieldRendering.cpp:716`). So `CreateDefaultSourceAmbisonicsDecoder` looks up `"Unreal Ambisonics"` at `:724`, gets null, returns null `:735-737`. Reachable **only** via an explicit `USoundfieldSubmix` with `SoundfieldEncodingFormat="Resonance Binaural Spatialization"`.
  **Still not 7.1.4:** the endpoint is documented as sending soundfield audio "to an external endpoint, such as a hardware binaural renderer" (`SoundSubmix.h:601`), and the only in-engine factory is Resonance's, capped at 2 channels (`ResonanceAudioModule.h:39-42`).

## C10 - Steam Audio deprecated stub -> **CONFIRMED**

- `Plugins/Runtime/Steam/SteamAudio/SteamAudio.uplugin:5` `"FriendlyName" : "Steam Audio (Deprecated)"`; `:6` description "deprecated and will be removed in a future engine release. Please use the plugin from Valve's website."; `:13` `"EnabledByDefault" : false`; `:4` `"VersionName" : "2.0-beta.17"`.
- `Binaries/Win64/UnrealEditor-SteamAudio.dll` measured at **60,856 bytes** - shim, no Phonon payloads.
- Primary source, Valve's own install step: https://valvesoftware.github.io/steam-audio/doc/unreal/getting-started.html - "Delete the Steam Audio plugin bundled with Unreal Engine. It is located at `Engine/Plugins/Runtime/Steam/SteamAudio`". Same page confirms the C5 section: "Under **Platforms** > **Windows**, set **Spatialization Plugin** / **Occlusion Plugin** / **Reverb Plugin**". Version stuck at 2.0-beta.17 corroborated by https://github.com/ValveSoftware/steam-audio/issues/173

---

## DEAD KEYS in the current `Config/DefaultEngine.ini`

### `[/script/Engine.AudioSettings]` (595-650) - 0-hit phantoms or wrong class

| Ln | Key | Why dead |
|---|---|---|
|596|`bAllowVirtualizedSources`|0 hits|
|597|`bEnableAudioOcclusion`|0 hits; per-source `bEnableOcclusion` `SoundAttenuation.h:174`|
|598|`bAllowPCMBufferGen`|0 hits|
|599|`MaxChannels=96`|belongs to `FAudioQualitySettings` `AudioSettings.h:90`, not `config`; use `QualityLevels`|
|600|`bEnableSubmixEffects`|0 hits|
|601|`bEnableAttenuation`|0 hits|
|602|`bEnableOcclusionTracing`|0 hits (same as 597)|
|603|`bSpatializeAllSources`|0 hits; per-source `bSpatialize` `SoundAttenuation.h:158`|
|604|`bListenerFocusesSources`|0 hits|
|605|`bEnableFocusInterpolation`|wrong class - `FSoundAttenuationSettings` `SoundAttenuation.h:170`|
|606|`bEnableFocusAzimuthInterpolation`|0 hits|
|607|`bEnableFocusDistanceInterpolation`|0 hits|

Keep (verified live): `VoiPSampleRate` 608 -> `AudioSettings.h:176`; `DefaultAudioCompressionType` 649 -> `:180`; `bAllowCenterChannel3DPanning` 650 -> `:222`.

### `[/script/AudioMixer.AudioMixerSettings]` (652-656) - delete the whole block
`UAudioMixerSettings` 0 hits. `AudioMixerSampleRate` 653 (real key `AudioSampleRate`, `WindowsTargetSettings.h:86-87`, already at 23); `AudioMixerCallbackBufferFrameSize` 654 (real `AudioCallbackBufferFrameSize`, `:90-91`, already at 24); `AudioMixerMaxChannels` 655 (real `AudioMaxChannels` `:98-99` + `QualityLevels` `AudioSettings.h:209-210`); `bAllowAudioMixer` 656 (AudioMixer is the only engine in 5.8; no toggle).

### `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` (12-43)
- **31 `OcclusionPlugin=Built-in Occlusion` - DEAD VALUE, delete the line.** Blank = no occlusion plugin, the honest state.
- 29 `SourceDataOverridePlugin=` - live key, empty = no plugin, harmless.
- 23-28, 30 **LIVE**: `WindowsTargetSettings.h:86-87, 90-91, 94-95, 98-99, 102-103, 106-107, 114-115`.
- 26 `AudioMaxChannels=32` - live, but a **ceiling**; effective = `min(32, QualityLevels)`. Raising it alone does not raise the cap.
- 32-43 **LIVE**: `:124-125, 129, 133, 136, 161, 165`; sample-rate tiers engine-shipped at `BaseEngine.ini:3417-3421`.

---

## CORRECTED AUDIO BLOCK SPEC (for the main thread; I did not apply it)

Delete lines 596-607, 652-656 and line 31. Add the `QualityLevels` line. Change nothing else.

```ini
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
AudioSampleRate=48000                          ; WindowsTargetSettings.h:86-87
AudioCallbackBufferFrameSize=1024              ; :90-91
AudioNumBuffersToEnqueue=1                     ; :94-95
AudioMaxChannels=64                            ; :98-99   RAISED from 32
SpatializationPlugin=Resonance Audio           ; :106-107
ReverbPlugin=Resonance Audio                   ; :114-115
; OcclusionPlugin -> DELETED (no such factory; blank = no occlusion plugin)

[/Script/Engine.AudioSettings]
; WindowsTargetSettings.h:97-98 -> effective voices = MIN(AudioMaxChannels, QualityLevels)
QualityLevels=(DisplayName="High",MaxChannels=64)  ; AudioSettings.h:209-210
VoiPSampleRate=Normal24000Hz                       ; :176
DefaultAudioCompressionType=PCM                    ; :180
bAllowCenterChannel3DPanning=True                  ; :222
DefaultOcclusionCheckInterval=0.1                  ; :187  interval only, NOT on/off
; [/script/AudioMixer.AudioMixerSettings] -> BLOCK DELETED (class does not exist)
```

**Now must be authored in assets, not config:** spatialise `bSpatialize` (`SoundAttenuation.h:158`) + `SpatializationMethod` (`:210`); occlusion `bEnableOcclusion` (`:174`) + `OcclusionTraceChannel` (`:234`); reverb zone = place `AAudioVolume` (`AudioVolume.h:151-152`) + `ReverbPluginEffect` (`ReverbSettings.h:68`); runtime-mutable zone = `AAudioGameplayVolume` + `UReverbVolumeComponent`.

**Bottom line on 7.1.4:** raising `AudioMaxChannels` buys **voices, not speaker channels**; device output is bounded by `GetNumDeviceChannels()` (`SoundFieldRendering.cpp:730`). Resonance caps spatialised output at 2 (`ResonanceAudioModule.h:39-42`), MetaSound at 8 (`MetasoundSource.cpp:75-82`), and the soundfield endpoint targets external hardware only (`SoundSubmix.h:601`) with the sole in-engine factory being Resonance's. **7.1.4 is not reachable in UE 5.8.3 on this project without a third-party plugin.**
