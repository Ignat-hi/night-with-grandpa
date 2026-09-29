# Wave 2 — Verification: Submix Architecture (Lane W1, web research)

**2026-09-28 · UE 5.8.3 at `C:\Users\Ignat\UE5.8\UE_5.8` · project `E:\GNight`.** Method: recursive primary-source scan of the local engine tree + `websearch` then `scrapling_stealthy_fetch` of Epic's public 5.8 docs. No editor, no UBT, no MCP. Paths below are relative to `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`.

---

## C1 — Legacy submix-effect classes replaced by `USoundEffectSubmixPreset`

### Verdict: **PARTIAL** — substance fully confirmed; two citation details wrong

`SubmixEffect.h` does not exist (recursive `Get-ChildItem -Filter SubmixEffect.h` over all of `Engine/Source` returns nothing), and a regex scan of every `*.h/*.cpp/*.cs/*.inl` under `Engine/` for `\bUSubmixEffect\b|\bUSubmixEffectBase\b|\bFSubmixEffectKernel\b` returns **zero hits engine-wide**; `AddSubmixEffect` has zero hits in `AudioMixer/Private/AudioMixerSubmix.cpp`. The replacements are as claimed: `USoundEffectSubmixPreset : public USoundEffectPreset` (`MinimalAPI`, `abstract`) at `Runtime/Engine/Classes/Sound/SoundEffectSubmix.h:24-25`, and `FSoundEffectSubmix : public FSoundEffectBase` at `:85`. Epic's 5.8 API page confirms the header/include and lists 12 derived classes (`FSubmixEffectConvolutionReverb` … `FSubmixEffectSubmixEQ`), no legacy type among them. <https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FSoundEffectSubmix>

**Two errors.** (1) **Line 248 is not an attach call**: in `Runtime/AudioMixer/Public/AudioMixerBlueprintLibrary.h`, `:228 AddMasterSubmixEffect`, `:240 AddSubmixEffect`, **`:248 RemoveSubmixEffect`** — only 228/240 attach. (2) The C4 constant's header is `Runtime/AudioMixerCore/Public/AudioMixer.h`, not `Runtime/AudioMixer/Public/AudioMixer.h` (which does not exist). Neither changes the conclusion; Epic's `UAudioMixerBlueprintLibrary` 5.8 page confirms those two as the only public attach entry points.
<https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/AudioMixer/UAudioMixerBlueprintLibrary>

---

## C2 — A submix effect cannot change channel count or buffer width

### Verdict: **CONFIRMED** (one wording caveat, one error in the brief)

Every cited mechanism is real and present at the cited line, in `Runtime/AudioMixer/Private/AudioMixerSubmix.cpp` unless noted:

- `:1338-1341` (verbatim) — `if (NumChannels != MixerDevice->GetNumDeviceChannels()) { NumChannels = MixerDevice->GetNumDeviceChannels(); }`
- `:466` and `:1402` — `NumSamples = NumChannels * NumOutputFrames;`
- `:1904` — `checkf(InAudioBuffer.Num() == OutBuffer.Num(), …)`
- `:1954` — `FMemory::Memcpy(ScratchBuffer.GetData(), OutputData.AudioBuffer->GetData(), sizeof(float) * NumSamples);`
- `:1911` — `OutputData.NumChannels = NumChannels;`, set once pre-loop, never re-read inside it
- `:1925-1934` — the override downmixes into `DownmixedBuffer` and sets `InputData.NumChannels`; `OutputData` untouched
- `Runtime/AudioMixer/Public/AudioMixerDevice.h:260` — `GetNumDeviceChannels() const { return PlatformInfo.NumChannels; }`

Because `NumSamples` is `NumChannels * NumOutputFrames` and `NumChannels` was just force-set to the device count, the memcpy width **is** the device width, unconditionally, in every build config.

**Caveat (adversarial):** the report calls `:1904` an "assert". It is a `checkf`, compiled out in Shipping/Test. The *unconditional* enforcement is the fixed-width memcpy at `:1954` plus the one-shot `:1911`, not the check. Conclusion unchanged; wording overstated.

**Error in the brief:** it says to cite `Audio::DownmixBuffer` in `SignalProcessing/Private/ChannelMap.cpp`. It is not there — it is `Runtime/SignalProcessing/Private/BufferVectorOperations.cpp:1083-1112`, declared `Runtime/SignalProcessing/Public/DSP/BufferVectorOperations.h:125-128`. `AudioMixerChannelMaps.cpp:34` is only a delegating overload of `FMixerDevice::Get2DChannelMap` passing `PlatformInfo.NumChannels`; it builds a *gain map*, it does not fold the master submix.

### The 2-channel question, answered definitively

**Audio reaching a master submix effect on a 2-channel device is already stereo. It can never be 7.1.** The buffer is allocated to device width at the top of the platform layer and never widened — this chain is unbreakable:

`AudioMixerCore/Private/AudioMixer.cpp:673-674` sets `NumOutputChannels = AudioStreamInfo.DeviceInfo.NumChannels` and `NumOutputSamples = NumOutputFrames * NumOutputChannels` (`:678` logs both) → `:246 RenderBuffer.AddUninitialized(InNumSamples)` → `:681 OutputBuffer.Init(…)` → `:280 AudioMixer->OnProcessAudioStream(RenderBuffer)` → `AudioMixer/Private/AudioMixerDevice.cpp:1666 FMixerDevice::OnProcessAudioStream(FAlignedFloatBuffer& Output)` → `:1697 SourceManager->ComputeNextBlockOfSamples()` (sources mixed) → `:1708 MainSubmixPtr->ProcessAudio(Output)` ← the same device-width buffer → `AudioMixerSubmix.cpp:1338-1341` forces the submix's own `NumChannels` to that same device count.

So: 2ch device ⇒ `RenderBuffer` is 2-channel interleaved ⇒ master submix `NumChannels == 2` ⇒ `OnProcessAudio` receives 2 channels. The spatial information was destroyed earlier still, at the per-source channel map (`AudioMixerSourceOutputBuffer.cpp:259-280, :368`, where `Mix2ChannelsTo8ChannelsFast` / `DownmixBuffer` fold each source to `NumOutputChannels`).

Epic's 5.8 docs endorse this. Under *Soundfield Spatialization*: "at the last step in the rendering pipeline, decoded to match a precise output channel format … **Without this ability, multi-channel sound sources need to be downmixed (e.g. 7.1 content downmixed to stereo)** to fit a local hardware configuration. This downmixing process inevitably loses important spatial information." Under *Third-Party Plugins*: "**Unreal Engine only supports spatialization for mono and stereo sources.**"
<https://dev.epicgames.com/documentation/unreal-engine/spatialization-overview-in-unreal-engine>

### The correct seam — C++-ready spec

**A spatialization `IAudioExtensionPlugin`** — the only seam that is a real engine extension point, hands you a caller-sized output buffer you fully control, and that Epic documents as the place channel management belongs. The decisive structural difference is the two output structs: `FSoundEffectSubmixOutputData` (`SoundEffectSubmix.h:76-83`) **has** `int32 NumChannels` — width declared by the engine and frozen — whereas `FAudioPluginSourceOutputData` (`Runtime/AudioExtensions/Public/IAudioExtensionPlugin.h:176-180`) holds **only** `Audio::FAlignedFloatBuffer AudioBuffer;`, **no channel count at all**, so width is entirely the plugin's, negotiated solely through buffer size.

```
Header    : Engine/Source/Runtime/AudioExtensions/Public/IAudioExtensionPlugin.h
Build.cs  : "AudioExtensions" (private) + "AudioMixer" (FMixerDevice, FAlignedFloatBuffer)

Factory   : class IAudioSpatializationFactory : public IAudioPluginFactory, public IModularFeature -> :245
  FString GetDisplayName()                                              -> :259
  bool    SupportsPlatform(const FString& PlatformName)                 -> :217  (pure virtual)
  int32   GetMaxSupportedChannels()                                     -> :270  (override; return 2)
  TAudioSpatializationPtr CreateNewSpatializationPlugin(FAudioDevice*)  -> :278  (pure virtual)

Plugin    : class IAudioSpatialization                                   -> :298
  void OnInitSource(uint32 SourceId, const FName&, uint32 NumChannels,
                    USpatializationPluginSourceSettingsBase*)           -> :346
  void OnReleaseSource(uint32 SourceId)                                 -> :352
  void ProcessAudio(const FAudioPluginSourceInputData& In,               -> :357  <-- THE SEAM
                    FAudioPluginSourceOutputData& Out)

Data      : FAudioPluginSourceInputData  :155-174 { SourceId, AudioComponentId, AudioBuffer*,
                        NumChannels, ListenerOrientation, SpatializationParams* }
             FAudioPluginSourceOutputData :176-180 { Audio::FAlignedFloatBuffer AudioBuffer; }
Contract  : Out.AudioBuffer.SetNumUninitialized(NumFrames * YourOutChannels), write interleaved.
            Engine pre-allocates 2*NumOutputFrames (AudioMixerSourceManager.cpp:3299), never
            inspects the width.
Register  : RegisterModularFeature(IAudioSpatializationFactory::GetModularFeatureName(), ...) (:252-256),
            then Project Settings > Platforms > [Platform] > Audio > Spatialization Plugin.
```

**Rejected alternatives.** **Source effect `FSoundEffectSource`** is a real per-source seam and the only submix-adjacent type with explicit channel-count negotiation (`USoundEffectSourcePreset::GetMaxSupportedChannels()` at `SoundEffectSource.h:26`, `DefaultSupportedChannels = 2` at `:24`, `USoundEffectSourcePresetChain::SupportsChannelCount` at `:67`, `ProcessAudio` pure-virtual at `:146`) — but it is per-voice, so a 7.1.4 *master bus* cannot be a chain of per-source effects and its width stays bounded by what each source carries. **The source/channel-map level** (`FMixerDevice::Get2DChannelMap`, `AudioMixerDevice.h:274-275`, impl. `AudioMixerChannelMaps.cpp:32-37`) is the *gain-matrix* builder; with `Audio::DownmixBuffer` it is the correct **idiom** but a data path, not a plugin point — you would be re-implementing the mixer, which is exactly the recipe Epic documents in `IAudioEndpoint.h:91-94`. **`IAudioEndpoint`** is the right shape for custom hardware but the wrong target: `GetNumChannels()` is `protected` (`IAudioEndpoint.h:124`), you must downmix *before* `PatchNewInput` because the patch mixer is fixed-width, and it does not reach the default device without `GetTypeNameForDefaultEndpoint()` (`:210-211`) — overkill for headphones. **MetaSound** is a legitimate N→M seam and the natural home for a 7.1.4→stereo matrix (it runs upstream of the submix graph), but it is an asset graph, not a class, so it cannot answer "exact class / virtual / include" and gives no HRTF convolution without a custom node. A **platform/endpoint mixer** is out of scope — it replaces the Windows backend whole.

**Bottom line:** with a 2-channel device a 7.1.4 fold matrix has nothing to fold at the submix level. Either accept stereo and do per-source binaural via a spatialization plugin, or carry the 7.1.4 signal in MetaSound/soundfield upstream and let a spatialization plugin decode it — Epic's hybrid: "Decodes the sound field into an arbitrary virtual speaker / channel configuration. Instead of outputting the decoded audio out to actual surround sound hardware, it outputs the virtual speaker audio into a binaural rendering process."

---

## C3 — Per-block virtuals on `FSoundEffectSubmix`

### Verdict: **CONFIRMED** — every element, with an Epic primary source

`SoundEffectSubmix.h` is 159 lines; read in full. Its virtuals are `SetParameters` (`:91`), `SupportsDefaultReverb` (`:98`), `SupportsDefaultEQ` (`:103`), `Tick` (`:109`), `GetDesiredInputChannelCountOverride` (`:114`), `OnProcessAudio` (`:120`), `GetDryLevel` (`:125`) and private `Init` (`:154`) — only `:120` runs per audio block on the audio thread. `ProcessAudio` at `:130` is `ENGINE_API bool ProcessAudio(...)` with no `virtual`. `IsBypass`, `ProcessStereoAudio`, `Reset`, `SetDeviceProperties`: **zero occurrences** in the file. Bypass-by-copy is real — at `AudioMixerSubmix.cpp:1942-1957`, when `ProcessAudio` returns true the engine does `FMemory::Memcpy(ScratchBuffer.GetData(), OutputData.AudioBuffer->GetData(), sizeof(float)*NumSamples)` and sets `bProcessedAnEffect`. `Init` sits under `private:` at `:152`; the engine idiom is confirmed in `Runtime/AudioMixer/Classes/SubmixEffects/AudioMixerSubmixEffectReverb.h:92` (`class FSubmixEffectReverb : public FSoundEffectSubmix`), `:94 public:`, `:98 virtual void Init(...) override;`.

**Independent Epic confirmation.** The 5.8 API reference lists *Public Virtual* as exactly seven entries — `GetDesiredInputChannelCountOverride`, `GetDryLevel`, `OnProcessAudio`, `SetParameters`, `SupportsDefaultEQ`, `SupportsDefaultReverb`, `Tick` — and `ProcessAudio` under plain *Public*. None of the four "absent" members appear on the page.
<https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FSoundEffectSubmix>

**Framing correction:** `GetDesiredInputChannelCountOverride` is consulted per block *per effect* at `AudioMixerSubmix.cpp:1925`, inside the loop, not once. The claim's "only per-block virtual … is `OnProcessAudio`" still stands (it is the only per-block *audio* callback), but the override is not as static as the report implies.

---

## C4 — `AUDIO_MIXER_MAX_OUTPUT_CHANNELS = 8`; >8 channels silences the device

### Verdict: **CONFIRMED**

`Runtime/AudioMixerCore/Public/AudioMixer.h:70` — `#define AUDIO_MIXER_MAX_OUTPUT_CHANNELS 8` (path corrected per C1). `Runtime/AudioMixer/Private/AudioMixerSubmix.cpp:1351-1354`:

```cpp
if (!ensure(NumChannels != 0 && NumChannels <= AUDIO_MIXER_MAX_OUTPUT_CHANNELS))
{
    return;
}
```

An early `return` from `FMixerSubmix::ProcessAudio(FAlignedFloatBuffer& OutAudioBuffer)` (`:1333`), **before** any effect chain or mix-down. The buffer is still zeroed by `FPlatformMemory::Memzero(RenderBuffer…)` at `AudioMixer.cpp:277` → **silence**, so the report's "device goes silent" is exactly right. The same constant bounds the channel-map path: `AudioMixerChannelMaps.cpp:39-62` zero-fills the map and logs `"Unsupported source channel (%d) count or output channels (%d)"` above 8.

---

## Summary

| Claim | Verdict | Core evidence |
|---|---|---|
| C1 legacy submix classes replaced | **PARTIAL** | Substance correct; `:248` is `RemoveSubmixEffect`; constant is in `AudioMixerCore` |
| C2 submix effect cannot change width | **CONFIRMED** | `AudioMixerSubmix.cpp:1338-1341, :1911, :1954`; width set at `AudioMixer.cpp:673-674` |
| C3 per-block virtuals | **CONFIRMED** | `SoundEffectSubmix.h:120, :130, :154` + Epic 5.8 API page |
| C4 8-channel cap → silence | **CONFIRMED** | `AudioMixerCore/Public/AudioMixer.h:70`; `AudioMixerSubmix.cpp:1351-1354` |

**The decisive fact:** on this project's 2-channel device the master submix effect chain receives **already-stereo, already-downmixed audio**. Binaural rendering inside a submix effect cannot work — there is no spatial information left in the buffer by the time it arrives.

**Correct seam:** a spatialization `IAudioExtensionPlugin` — `IAudioSpatializationFactory` (`IAudioExtensionPlugin.h:245`) + `IAudioSpatialization::ProcessAudio` (`:357`) — because `FAudioPluginSourceOutputData` (`:176-180`) carries **no `NumChannels`**, letting you set the output width freely, unlike `FSoundEffectSubmixOutputData` (`SoundEffectSubmix.h:76-83`).

**What would settle it at runtime:** log `AudioStreamInfo.DeviceInfo.NumChannels` in `IAudioMixerPlatformInterface::BeginGeneratingAudio` (`AudioMixer.cpp:678` already logs it) plus `FMixerSubmix::NumChannels` at `AudioMixerSubmix.cpp:1348`. If both read 2, the 2-channel fact is confirmed on this machine rather than derived from source.
