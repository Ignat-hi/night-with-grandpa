# Spatial Audio Inventory — UE 5.8.3 (`C:\Users\Ignat\UE5.8\UE_5.8`)

**Lane A2 · read-only · 2026-09-28.** No editor, no UBT, no MCP, no commit. Method: filesystem greps + header reads. Every claim cites `file:line`; anything not provable on disk is `UNVERIFIED`.

> **`EnabledByDefault` semantics, read not assumed.** `PluginDescriptor.cpp:83` — absent key ⇒ `EPluginEnabledByDefault::Unspecified`. `PluginManager.cpp:421-435` — `Unspecified` ⇒ enabled **only if loaded from the Project**; every plugin here is loaded from `Engine/`, so **no `EnabledByDefault` key = NOT enabled**. `PluginManager.cpp:1728` — `bAllowEnginePluginsEnabledByDefault = !bDisableEnginePluginsByDefault`, and `NightWithGrandpa.uproject` does not set it, so engine `EnabledByDefault:true` plugins **are** honoured.

## 1. Plugin inventory

`Engine\Plugins\Marketplace\` **does not exist** (`Test-Path` → False). Project `E:\GNight\Plugins\` = 9 entries (DLSS, DLSSMoviePipelineSupport, NIS, Streamline, StreamlineCore, StreamlineDeepDVC, StreamlineDLSSG, StreamlineNGXCommon, StreamlineReflex) — **zero audio plugins**.

| Plugin (manifest) | `EnabledByDefault` | `SupportedTargetPlatforms` | `MarketplaceURL` | Cost |
|---|---|---|---|---|
| **ResonanceAudio** — `Runtime\ResonanceAudio\ResonanceAudio.uplugin` | `true` (:13) | none top-level; module `PlatformAllowList` Win64/Android/iOS/Linux/Mac (:22-28) | `""` (:11) | free, bundled |
| **Metasound** — `Runtime\Metasound\Metasound.uplugin` | `true` | none | n/a | free, bundled |
| **SoundFields** — `Runtime\SoundFields\SoundFields.uplugin` | `true` (:13) | none | `""` (:11) | free, bundled |
| **Spatialization** — `Runtime\Spatialization\Spatialization.uplugin` | **absent ⇒ OFF** | none | `""` (:11) | free, bundled |
| **MicroSoftSpatialSound** — `Runtime\MicrosoftSpatialAudio\MicroSoftSpatialSound.uplugin` | **absent ⇒ OFF** | `["Win64"]` (:16-18) | `""` (:11) | free, bundled |
| **AudioGameplayVolume** — `AudioGameplayVolume\AudioGameplayVolume.uplugin` | **absent ⇒ OFF** | none | `""` | free, `IsBetaVersion:true` |
| **AudioGameplay** — `AudioGameplay\AudioGameplay.uplugin` | **absent ⇒ OFF** | none | `""` | free, `IsBetaVersion:true` |
| **SteamAudio** — `Runtime\Steam\SteamAudio\SteamAudio.uplugin` | `false` (:13) | module allow `Win64, Android` (:25); deny `Win64:arm64` (:29) | `""` (:11) | free, **self-deprecated** |
| **Soundscape** / **MusicEnvironment** / **AudioModulation** (same dirs) | `false` each | — | — | free, OFF |

A grep of every `.uplugin` in the engine for `spatializ|binaural|HRTF|ambisonic|panner|acoustic|resonance|SpatialSound|SteamAudio|SoundField|Reverb` returned exactly the files above plus 2 false positives (`Runtime\ADM`, `Runtime\HPMotionController`). `Engine\Plugins\FX\` and `Engine\Plugins\Marketplace\` contain **no** audio plugin.

### Resonance Audio — does it still exist in 5.8? Is it deprecated?

**It exists. It is NOT deprecated by Epic in 5.8.** `ResonanceAudio.uplugin:5-6`: `"FriendlyName": "Resonance Audio"` / `"Description": "3D audio spatialization and room acoustics simulation plugin by Google."` Flags: `"IsBetaVersion": true` (:15), `"CanContainContent": true` (:14), `"CreatedBy": "Google"` (:8). **No deprecation notice exists in the plugin** — grep for `DEPRECATED|Deprecat|deprecated` across the whole plugin (excluding binaries) returns **zero** hits in Epic or Google-authored source, and no `UE_DEPRECATED` macro is applied to any Resonance type.

**Contrast — Steam Audio IS explicitly deprecated**, in-engine, by Epic's own manifest. `SteamAudio.uplugin:5-6`: `"FriendlyName" : "Steam Audio (Deprecated)"` and `"Description" : "This plugin is deprecated and will be removed in a future engine release. Please use the plugin from Valve's website."`

Google's upstream project status outside the engine is `UNVERIFIED` (not checked; out of lane scope). **Do not** cite external Resonance deprecation as engine fact — the `.uplugin` is the authority and it is silent.

## 2. Currently enabled in this project

**`NightWithGrandpa.uproject`** — 10 plugin entries, lines 16-77: `ModelContextProtocol` :18 · `AllToolsets` :22 · `NVDECElectra` :26 · `NVCodecs` :30 · `RivermaxMedia` :38 · `OptiXDenoise` :46 · `RivermaxSync` :50 · `DLSS` :58 · `Streamline` :62 · `DLSSMoviePipelineSupport` :66 · `ExternalGPUStatistics` :70. **Not one audio/spatialization plugin is referenced.** Effective state: **ENABLED** = ResonanceAudio, Metasound, SoundFields (`EnabledByDefault:true` + `PluginManager.cpp:1728`); **OFF** = Spatialization, MicroSoftSpatialSound, AudioGameplayVolume, AudioGameplay (`Unspecified` + engine-loaded ⇒ `PluginManager.cpp:433`), SteamAudio (explicit `false`).

### `DefaultEngine.ini` — the platform-settings keys, which ARE live

`[/Script/WindowsTargetPlatform.WindowsTargetSettings]` header at **:12**. The resolver is `AudioPluginUtilities.cpp:170`: `GConfig->GetString(FPlatformProperties::GetRuntimeSettingsClassName(), GetPluginConfigName(PluginType), PluginName, GEngineIni);` — and `WindowsPlatformProperties.h:26-29` returns `"/Script/WindowsTargetPlatform.WindowsTargetSettings"`, **exactly** the section at `:12`. Key names at `AudioPluginUtilities.cpp:25,28,31,37`; values matched against `IAudioSpatializationFactory::GetDisplayName()` (`AudioPluginUtilities.cpp:71`).

| Line | Key | Verdict |
|---|---|---|
| **:28** | `SpatializationPlugin=Resonance Audio` | ✅ **LIVE.** Matches `ResonanceAudioModule.h:23-27` `DisplayName = TEXT("Resonance Audio")` exactly |
| **:30** | `ReverbPlugin=Resonance Audio` | ✅ **LIVE.** Matches `ResonanceAudioModule.h:55-59` |
| :29 | `SourceDataOverridePlugin=` *(empty)* | inert, intentional |
| **:31** | `OcclusionPlugin=Built-in Occlusion` | ❌ **SILENT NO-OP.** Grep for `Built-in Occlusion` across `Engine\Plugins` = **0 hits**; no `IAudioOcclusionFactory` claims that name, so `GetDesiredOcclusionPlugin()` (`AudioPluginUtilities.cpp:124-143`) returns `nullptr` and `AudioDevice.cpp:596-602` skips the block. Real knob: `AudioSettings.h:187 FPerPlatformFloat DefaultOcclusionCheckInterval` |
| :23-27 | `AudioSampleRate` / `AudioCallbackBufferFrameSize` / `AudioNumBuffersToEnqueue` / `AudioNumChannels` | LIVE (`UAudioPlatformSettings`) |

### `[/script/Engine.AudioSettings]` (header :595) — 12 of 16 keys are DEAD

Search proven live: `bAllowCenterChannel3DPanning` resolves to `AudioSettings.h:222` and `AudioDevice.h:2223`.

**DEAD — 0 hits in `Engine/Source`, these symbols do not exist in 5.8:** `:596 bAllowVirtualizedSources` · `:597 bEnableAudioOcclusion` · `:598 bAllowPCMBufferGen` · `:600 bEnableSubmixEffects` · `:601 bEnableAttenuation` · `:602 bEnableOcclusionTracing` · **`:603 bSpatializeAllSources=True`** · `:604 bListenerFocusesSources` · `:606 bEnableFocusAzimuthInterpolation` · `:607 bEnableFocusDistanceInterpolation`.

**DEAD — wrong section / wrong nesting:** `:599 MaxChannels=96` — not a `UAudioSettings` property, it lives inside `FAudioQualitySettings::QualityLevels` (`AudioSettings.h:209-210`) and needs `+QualityLevels=(MaxChannels=96)`. `:605 bEnableFocusInterpolation` — declared on the attenuation asset, `SoundAttenuation.h:170`.

**LIVE:** `:608 VoiPSampleRate=Normal24000Hz` (`AudioSettings.h:175`) · `:649 DefaultAudioCompressionType=PCM` (`AudioSettings.h:57`) · `:650 bAllowCenterChannel3DPanning=True` (`AudioSettings.h:222`).

**Real replacements for the dead ones:** `EPanningMethod PanningMethod` (`AudioSettings.h:234-235`, category `Panning`; enum `EPanningMethod{ Linear, EqualPower }` at `AudioSettings.h:31-39`) · `EMonoChannelUpmixMethod MonoChannelUpmixMethod` (`AudioSettings.h:240-241`, `ConfigRestartRequired=true`) · `DefaultOcclusionCheckInterval` (`:187`).

**`[/script/AudioMixer.AudioMixerSettings]` (header :652) — the whole section is DEAD.** `Get-ChildItem Engine -Recurse -Include *.h | Select-String 'class .*UAudioMixerSettings'` → **0 hits**, and no `AudioMixerSettings.h` exists anywhere in the engine. `BaseEngine.ini` has exactly one audio settings section, `[/Script/Engine.AudioSettings]` (:1819) — never `AudioMixer.AudioMixerSettings`. Therefore :653-656 (`AudioMixerSampleRate`, `AudioMixerCallbackBufferFrameSize`, `AudioMixerMaxChannels`, `bAllowAudioMixer`) are all discarded. The real mixer channel cap is `AudioSettings.h:209-210 QualityLevels` → `FAudioQualitySettings::MaxChannels` (:89-90, default 32).

**This is the exact navmesh defect class in `AGENTS.md` §2.4 — keys that read like fixes and do nothing.** `:603 bSpatializeAllSources` is the most consequential: it looks like the project-wide spatialization switch and is not.

## 3. MetaSound spatial / reverb nodes

Plugin ENABLED. Categories at `MetasoundStandardNodes\Public\MetasoundStandardNodesCategories.h:21` (`Spatialization`) and `:24` (`Reverbs`).

| Node | Class-name `file:line` | Category | Registered |
|---|---|---|---|
| **ITD Panner** — *"Pans an input audio signal using an inter-aural time delay method."* | `MetasoundStandardNodes\Private\MetasoundITDPannerNode.cpp:266` | `Spatialization` (:274) | `FITDPannerNode` :301 |
| **Stereo Panner** — *"Pans an input audio signal to left and right outputs."* | `MetasoundStereoPannerNode.cpp:212` | `Spatialization` (:220) | :244 |
| **Mid-Side Decode** | `MetasoundMidSideNodes.cpp:68` | `Spatialization` (:76) | :247 |
| **Mid-Side Encode** | `MetasoundMidSideNodes.cpp:305` | `Spatialization` (:313) | :486 |
| **Plate Reverb (Stereo)** — configurable early + late reflections | `MetasoundPlateReverbNode.cpp:74` | `Reverbs` (:82) | `FPlateReverbNode` :298 |
| Stereo Delay (adjacent, for depth cues) | `MetasoundStereoDelayNode.cpp:368` | `Delays` (:376) | :406 |

**Absent from `MetasoundStandardNodes\Private` (full 82-file listing verified): no HRTF node, no Roomverb node, no convolver/IR node.** The only binaural path in MetaSound is `ITD Panner`, a *manual* panner (PanningAngle / DistanceFactor / HeadWidth inputs, `MetasoundITDPannerNode.cpp:296`) that does **not** track a listener. See also `MetasoundChannelAgnosticDataSchemas.h:76` — *"If this is off, azimuth+degrees do nothing. (for excluding from panner)."*

## 4. Reverb zones

**GONE — not deprecated, absent.** `UAudioReverbEffect` → 0 hits across `Engine\Source\Runtime\Engine`; only `FAudioReverbEffect` survives, a plain non-UObject C++ struct at `AudioEffect.h:25` (no `GENERATED_BODY`). `AReverbVolume` → 0 hits across the **entire** `Engine\` tree. `ApplySettingsToSoundClass` → 0 hits across `Engine\Source\Runtime\Engine`. **There is no deprecation macro to quote, because the classes are gone** — any doc claiming "deprecate `UAudioReverbEffect`" in 5.8 is describing 4.x. The `UE_DEPRECATED` trail that *does* exist in 5.8 is on the per-source plugin settings: `SoundAttenuation.h:270 SpatializationPluginSettings_DEPRECATED`, `:357 OcclusionPluginSettings_DEPRECATED`, `:360 ReverbPluginSettings_DEPRECATED` — replaced by arrays `SpatializationPluginSettingsArray` (:85) and `ReverbPluginSettingsArray` (:93).

### The actor a designer drops: `AAudioVolume`

`Engine\Source\Runtime\Engine\Classes\Sound\AudioVolume.h:151-152` — `UCLASS(hidecategories=(Advanced, Attachment, Collision, Volume), MinimalAPI)` / `class AAudioVolume : public AVolume`.
- Settings struct **`FReverbSettings`** (`ReverbSettings.h:47-48`), held on the actor at `AudioVolume.h:168-170`; accessors `GetReverbSettings()` :196, `SetReverbSettings()` :199.
- `FReverbSettings` fields: `bApplyReverb` (`ReverbSettings.h:54`) · `ReverbEffect` (`UReverbEffect`, legacy) :64 · **`ReverbPluginEffect` (`USoundEffectSubmixPreset`) :68** ← *the plugin path* · `Volume` :72 · `FadeTime` :76 · `ReverbType_DEPRECATED` :59 · ctor defaults :78-88.
- The actor also carries `FInteriorSettings AmbientZoneSettings` (:174), `FAudioVolumeSubmixSendSettings SubmixSendSettings` (:178), `FAudioVolumeSubmixOverrideSettings SubmixOverrideSettings` (:182), `Priority` (:162), `bEnabled` (:166).

### Where sound classes/objects pick up the zone

1. `UWorld::GetAudioSettings(ViewLocation, OutReverbSettings, OutInteriorSettings)` — declared `Engine\Classes\Engine\World.h:4138`, implemented `Private\LevelActor.cpp:1813-1849`. **Highest-`Priority` volume containing the listener wins** (:1816-1831); with no volume it falls back to `AWorldSettings::DefaultReverbSettings` (:1840). The volume list is `UWorld::AudioVolumes` (`World.h:2004`).
2. Sound-class gate: `USoundClass::Properties.bApplyAmbientVolumes` — `SoundClass.h:113-115` (*"Whether the Interior/Exterior volume and LPF modifiers should be applied"*, category `Routing`). Read by `USoundBase::ShouldApplyInteriorVolumes()` — `Private\SoundBase.cpp:107-111`; also `ActiveSound.cpp:386`/`:405`, `SoundWave.cpp:3809`, `SoundCue.cpp:640`.
3. Per-source plugin settings come from the **attenuation asset**: `FSoundAttenuationSettings::PluginSettings.ReverbPluginSettingsArray` (`SoundAttenuation.h:93`), consumed `ActiveSound.cpp:2215-2224`; spatialization equivalent `SpatializationPluginSettingsArray` (:85) consumed `ActiveSound.cpp:2196-2205`.

### Resonance's own zone path — proves `AAudioVolume` is the actor

`ResonanceAudio\Private\ResonanceAudioPluginListener.cpp:128-161`: `:132` `InWorld->AudioVolumes.Num() > 0` · `:134` `InWorld->GetAudioSettings(ListenerTransform.GetLocation(), nullptr, nullptr)` · `:137` `Cast<UResonanceAudioReverbPluginPreset>(CurrentVolume->GetReverbSettings().ReverbPluginEffect)` · `:138` `Preset->UseAudioVolumeTransform()` → `:141-149` feeds room position / rotation / **dimensions** (`2.0f * Brush->Bounds.BoxExtent` × actor scale, so the brush size *is* the room box) · `:152` `ReverbPtr->SetPreset(Preset)` · `:156` `SetPreset(nullptr)` outside all volumes. Preset class `UResonanceAudioReverbPluginPreset : public USoundEffectSubmixPreset` — `ResonanceAudioReverb.h:179-180`, settings `FResonanceAudioReverbPluginSettings` (`ReverbGain`, `ReverbTimeModifier`, `ReverbBrightness`); ships `ResonanceReverbDefault.uasset` + `ResonanceSubmixDefault.uasset`. Resonance's spatialization settings class is `UResonanceAudioSpatializationSourceSettings` (`ResonanceAudioModule.h:35`).

### Newer, currently-OFF alternative: `AAudioGameplayVolume`

`Engine\Plugins\AudioGameplayVolume\Source\AudioGameplayVolume\Public\AudioGameplayVolume.h:27-28` — `class AAudioGameplayVolume : public AVolume`, with `OnListenerEnter/Exit` BP events (:52-63); doc comment :25 *"NOTE: Will only impact audio sources that have 'apply ambient volumes' set on their sound class."* Component `UReverbVolumeComponent` — `ReverbVolumeComponent.h:34-35`, `DisplayName = "Reverb"`, `BlueprintSpawnableComponent`, same `FReverbSettings` at :59. Siblings: `AttenuationVolumeComponent`, `FilterVolumeComponent`, `SubmixSendVolumeComponent`, `SubmixOverrideVolumeComponent`. **Both `AudioGameplayVolume` and `AudioGameplay` are OFF**; enabling costs one `.uproject` entry, no purchase.

## 5. Sound fields / atmometry

**`USoundField` is GONE from UE 5.8** — no `SoundField*.h` in `Engine\Source\Runtime\Engine\Classes\Sound\` (full 62-header listing verified), no `class USoundField` in any engine header. It was replaced by the **submix-based** soundfield architecture, all in-tree:

| Replacement | `file:line` |
|---|---|
| `USoundfieldSubmix` — *"Sound Submix class meant for use with soundfield formats, such as Ambisonics"*, `DisplayName = "Sound Submix Soundfield"` | `SoundSubmix.h:523-526` |
| `USoundfieldEndpointSubmix` | `SoundSubmix.h:604` |
| `USoundfieldEncodingSettingsBase` | `AudioExtensions\Public\ISoundfieldFormat.h:123` |
| `USoundfieldEffectBase` | `ISoundfieldFormat.h:381` |
| `USoundfieldEndpointSettingsBase` | `AudioExtensions\Public\ISoundfieldEndpoint.h:51` |
| `UAmbisonicsEncodingSettings` (orders 1-5, clamp :18-19) | `SoundFields\Public\SoundFields.h:11` |
| `FAmbisonicsSoundfieldFormat` (encoder/decoder/transcoder/mixer streams) | `SoundFields.h:27-48` |
| Order-N channel count = `(N+1)^2` | `SoundFields\Private\SoundFields.cpp:118`, `:151` |
| Default asset | `BaseEngine.ini:1826 AmbisonicSubmix=/Engine/EngineSounds/Submixes/MasterAmbisonicSubmixDefault` |

**Hard limit** — `Metasound\Source\MetasoundEngine\Public\MetasoundSource.h:170`: `// Restricted to discrete (mixer-compatible) formats only - soundfield/ambisonics are not supported by AudioMixer.` So **MetaSound cannot produce ambisonics in 5.8**; ambisonics must be a `Sound Submix Soundfield` fed by a `.wav` in ambisonic channel order and decoded by a hardware endpoint. For a headphone horror game this is dead weight.

## 6. VERDICT

**Use Resonance Audio.** Engine-bundled, Google-authored, `MarketplaceURL: ""`, no Epic EULA purchase, no login, no download. Both config keys are **already correct and live**: `DefaultEngine.ini:28 SpatializationPlugin=Resonance Audio` and `:30 ReverbPlugin=Resonance Audio`, in the correct section (`AudioPluginUtilities.cpp:170` + `WindowsPlatformProperties.h:26-29`), matching the factory display names (`ResonanceAudioModule.h:23-27`, `:55-59`). HRTF/binaural gating is `FAudioDevice::IsHRTFEnabledForAll()` — `AudioDevice.cpp:2202-2211` — requiring a spatialization plugin enabled **and** either per-sound HRTF or cvar `au.EnableBinauralAudioForAllSpatialSounds`. Max supported input channels = 2 (`ResonanceAudioModule.h:41-44`).

**Must be authored — exact names.**
1. **`.uproject`: nothing is required for the base setup.** Add `{"Name": "AudioGameplayVolume", "Enabled": true}` only for the newer volume system. `Spatialization` and `MicroSoftSpatialSound` are addable by name but not recommended (the latter is `Win64`-only and wraps the OS SASAPI service — availability on this machine `UNVERIFIED`).
2. **`DefaultEngine.ini` — delete three lies, keep the truth.** DELETE **`:603 bSpatializeAllSources=True`** (0 hits in `Engine/Source`). DELETE **`:31 OcclusionPlugin=Built-in Occlusion`** (matches no factory) and replace with `[/script/Engine.AudioSettings] DefaultOcclusionCheckInterval=0.100000` (`AudioSettings.h:187`). DELETE the **`[/script/AudioMixer.AudioMixerSettings]` block :652-656** (class absent in 5.8) and replace with `[/script/Engine.AudioSettings] +QualityLevels=(MaxChannels=96)`. **KEEP** `:28`, `:30`, `:608`, `:649`, `:650`; optionally add `PanningMethod=Linear` (default, `AudioSettings.h:235`).
3. **Per-sound, not global:** the spatialize switch is `FSoundAttenuationSettings::bSpatialize` on the **attenuation asset** (`ActiveSound.cpp:2283` — `ParseParams.bUseSpatialization |= Settings->bSpatialize`), plus `bEnableAttenuation` on the sound class. No global equivalent remains.
4. **Reverb-zone recipe (no config, no code):** drop `AAudioVolume` (`AudioVolume.h:151-152`); set `Settings.bApplyReverb=True` and `Settings.ReverbPluginEffect = <UResonanceAudioReverbPluginPreset>` (`ReverbSettings.h:54`, `:68`); tick `UseAudioVolumeTransform()` so the brush becomes the room box (`ResonanceAudioPluginListener.cpp:138-149`); set `bApplyAmbientVolumes=True` on the sound class (`SoundClass.h:115`). Legacy `UReverbEffect` (`ReverbEffect.h:11-12`) still works via `FReverbSettings::ReverbEffect` (`ReverbSettings.h:64`) but is the pre-plugin path.

**Impossible / excluded.** *Steam Audio — must be excluded*: self-deprecated by Epic in this very install (`SteamAudio.uplugin:5-6`), `EnabledByDefault:false`, and Valve's replacement is a **third-party download, not vendored** — outside "inside UE 5.8.3" and outside this lane's zero-download scope. *`UAudioReverbEffect` / `AReverbVolume` / `ApplySettingsToSoundClass`* — impossible, the classes do not exist; no config key, plugin, or Marketplace listing revives them. *`USoundField`* — impossible; submix-based soundfields only, and MetaSound cannot emit ambisonics (`MetasoundSource.h:170`). *HRTF inside MetaSound* — impossible; no HRTF node exists and `ITD Panner` has no listener tracking.

**Marketplace-purchase requirement: NONE.** No spatialization or reverb plugin in this install requires a purchase — `Engine\Plugins\Marketplace\` does not exist, every `.uplugin` inspected has `"MarketplaceURL": ""` or no such key, and the project's `Plugins\` holds only NVIDIA binaries. Resonance Audio satisfies the zero-cost constraint outright. If a future lane reaches for a convolution-IR or acoustic-simulation **asset** pack (Fab/Quixel, or a MetaSounds IR library), that is where a licence question would first appear — none is required for the plan above.
