# Audio downmix seam in UE 5.8.3 — the exact API surface

Lane A4 · 2026-09-28 · read-only research · engine `C:\Users\Ignat\UE5.8\UE_5.8` · all paths relative to `Engine/Source/Runtime/`.

## 0. Headline: every class named in the brief is 4.x-era and is GONE in 5.8

`USubmixEffect`, `USubmixEffectBase`, `FSubmixEffectKernel`, `ISubmixEffectInterface`, `USubmix`, `UAudioSubmix`, `SubmixSFX` — **zero hits** engine-wide. There is no `SubmixEffect.h`; `AudioMixer/Public` has no such file. The brief's names survive only as *derived* classes, e.g. `USubmixEffectReverbPreset` (`AudioMixer/Classes/SubmixEffects/AudioMixerSubmixEffectReverb.h:149`), which derives from `USoundEffectSubmixPreset` — not from a `USubmixEffect`.

The real 5.8 seam is **`USoundEffectSubmixPreset` (UObject) + `FSoundEffectSubmix` (audio-thread object)**.

## 1. Submix effect API — actual virtuals

**Module: `Engine`** (not AudioMixer). Headers under `Engine/Classes/Sound/`.

| Item | file:line |
|---|---|
| `USoundEffectSubmixPreset : USoundEffectPreset` | `Engine/Classes/Sound/SoundEffectSubmix.h:25` |
| `FSoundEffectSubmixInputData` | `SoundEffectSubmix.h:43-74` |
| `int32 NumChannels; // submix` | `SoundEffectSubmix.h:52` |
| `int32 NumDeviceChannels; // device` | `SoundEffectSubmix.h:55` |
| `Audio::FAlignedFloatBuffer* AudioBuffer` | `SoundEffectSubmix.h:61` |
| `double AudioClock` | `SoundEffectSubmix.h:64` |
| `FSoundEffectSubmixOutputData { AudioBuffer, NumChannels }` | `SoundEffectSubmix.h:76-83` |
| `class FSoundEffectSubmix : FSoundEffectBase` | `SoundEffectSubmix.h:85` |
| `FSoundEffectSubmixInitData { DeviceID, PresetSettings, SampleRate, ParentPresetUniqueId }` | `SoundEffectSubmix.h:34-40` |

Virtuals a kernel overrides (`SoundEffectSubmix.h`):

- `virtual void OnProcessAudio(const FSoundEffectSubmixInputData& InData, FSoundEffectSubmixOutputData& OutData)` — **:120**. This is the whole audio entry point.
- `virtual uint32 GetDesiredInputChannelCountOverride() const` — **:114**, default `return INDEX_NONE;`. Comment at :113: *"Override to down mix input audio to a desired channel count."*
- `virtual void Init(const FSoundEffectSubmixInitData&)` — **:154**, and it is **`private`**. Reached via `Setup()` at **:135** (non-virtual, public).
- `virtual void OnPresetChanged()` — `SoundEffectBase.h:77`.
- `virtual bool SetParameters(const FAudioEffectParameters&)` — **:91**.
- `virtual float GetDryLevel() const` — **:125** (engine then does `ArrayMixIn` of dry, `AudioMixerSubmix.cpp:1948-1951`).
- `virtual void Tick()` (game thread) — **:109**; `SupportsDefaultReverb/EQ` — **:97/:103**.

**Do not exist in 5.8** (all 4.x): `IsBypass`, `ProcessStereoAudio`, `Reset`, `SetDeviceProperties`, `GetDeviceProperties`.
Bypass is a `bool bBypass` **inside the settings struct** (e.g. `AudioMixerSubmixEffectReverb.h:88-89`) plus the non-virtual `FSoundEffectBase::SetEnabled(bool)` (`SoundEffectBase.h:83`).
**There is no stereo-only fast path.** `OnProcessAudio` is the only path.

Non-virtual plumbing: `bool ProcessAudio(FSoundEffectSubmixInputData&, FSoundEffectSubmixOutputData&)` — `SoundEffectSubmix.h:130` (`ENGINE_API`, do not override). Preset side: `CreateNewEffect()`, `Init()`, `Update()`, `GetSettings()/UpdateSettings()` via the `EFFECT_PRESET_METHODS` macro at `SoundEffectBase.h:34-69`. Shared-ptr aliases `FSoundEffectSubmixPtr` / `TSoundEffectPtr` at `AudioExtensions/Public/IAudioExtensionPlugin.h:52,:54`.


## 2. Attaching without an asset

Property: `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = SoundSubmix)` `TArray<TObjectPtr<USoundEffectSubmixPreset>> SubmixEffectChain;` — **`SoundSubmix.h:349-350`**, on `USoundSubmix` (`SoundSubmix.h:338-339`).

**Config-only attach is impossible.** The class is `UCLASS(config = Engine, ...)` (`SoundSubmix.h:338`) but `SubmixEffectChain` carries **no `config` specifier** — contrast `bAutoDisable` which does (`:184`). No `[Submix]`/`[/Script/Engine.SoundSubmix]` key for it exists in engine `Config/*.ini` or in `E:\GNight\Config` (grep: 0 hits). Asset-level (`.uasset`) or runtime only. **`USubmix::AddSubmixEffect` is also gone** — the runtime surface is on the mixer device, module `AudioMixer`, all in `AudioMixer/Public/AudioMixerDevice.h` unless noted:

```cpp
AUDIOMIXER_API int32  AddSubmixEffect(USoundSubmix*, FSoundEffectSubmixPtr);        // :308  <-- attach
AUDIOMIXER_API void   RemoveSubmixEffect(USoundSubmix*, uint32 SubmixEffectId);   // :311
AUDIOMIXER_API void   RemoveSubmixEffectAtIndex(USoundSubmix*, int32);            // :314
AUDIOMIXER_API void   ReplaceSoundEffectSubmix(USoundSubmix*, int32, FSoundEffectSubmixPtr); // :317
AUDIOMIXER_API void   ClearSubmixEffects(USoundSubmix*);                          // :320
AUDIOMIXER_API void   AddMainSubmixEffect(FSoundEffectSubmixPtr);                  // :299
AUDIOMIXER_API void   RemoveMainSubmixEffect(uint32 SubmixEffectId);              // :302
AUDIOMIXER_API void   ClearMainSubmixEffects();                                   // :305
AUDIOMIXER_API void   SetSubmixEffectChainOverride(const TArray<FSoundEffectSubmixPtr>&, float InFadeTimeSec); // AudioMixerSubmix.h:216
AUDIOMIXER_API void   ClearSubmixEffectChainOverride(float InFadeTimeSec);         // AudioMixerSubmix.h:219
```

Instance creation: `USoundEffectPreset::CreateInstance(const TInitData&, USoundEffectPreset&)` — `SoundEffectPreset.h:110-124` (calls `Setup()` then registers). Guard chain state with `EffectChainMutationCriticalSection` (`AudioMixerSubmix.h:710`).


## 3. Device channel count

Inside the kernel, **both** counts arrive per block, per audio thread, filled at `AudioMixer/Private/AudioMixerSubmix.cpp:1562-1564`:

```cpp
InputData.NumFrames        = NumSamples / NumChannels;
InputData.NumChannels      = NumChannels;                                 // submix  (SoundEffectSubmix.h:52)
InputData.NumDeviceChannels= MixerDevice->GetNumDeviceChannels();         // device (SoundEffectSubmix.h:55)
```

Accessors: `FMixerDevice::GetNumDeviceChannels() { return PlatformInfo.NumChannels; }` — `AudioMixerDevice.h:260`; `GetDeviceSampleRate()` `:277`. Sample rate is also delivered once in `FSoundEffectSubmixInitData::SampleRate` (`SoundEffectSubmix.h:38`), read via `GetInitData()` (`:142`).

**Values:** 2ch headphone → `NumChannels = NumDeviceChannels = 2`. 5.1 → both `6`. 8ch → both `8`.
The two are **always equal on the master submix** — `AudioMixerSubmix.cpp:1338-1341` force-clamps `NumChannels` to `GetNumDeviceChannels()` on every block, and re-reads it on hot-swap.

Game thread (before creating the effect): `FAudioDevice::GetMaxChannels() const` — **`Engine/Public/AudioDevice.h:652`** (`SetMaxChannels` :644, `GetSampleRate()` :1304).

**Ceiling is 8, not "≥8 passthrough":** `AUDIO_MIXER_MAX_OUTPUT_CHANNELS 8` — `AudioMixerCore/Public/AudioMixer.h:70`. A >8 device trips `if (!ensure(NumChannels != 0 && NumChannels <= AUDIO_MIXER_MAX_OUTPUT_CHANNELS)) return;` — `AudioMixerSubmix.cpp:1351-1354` — the submix bails out and the device goes silent. At source level, >8 yields a **zero'd** channel map plus `"Unsupported source channel (%d) count or output channels (%d)"` — `AudioMixerChannelMaps.cpp:41-63`.


## 4. Existing built-in downmix — none you can enable

`UChannelDownmixBase`, `ChannelDownmixBase`, `StereoDownmix`, `AudioMixerBlueprint` → **0 hits** across `Source` and `Plugins` (grep of `*.h`/`*.cpp`/`*.uplugin`). **UE 5.8 ships no attachable channel-downmix submix effect.** Hand-rolling is required — but see §6: not as a submix effect.

What *does* exist is the engine-internal matrix, already wired (module `SignalProcessing` for the last one):

- `static void FMixerDevice::Get2DChannelMap(bool bIsVorbis, int32 NumSourceChannels, int32 NumOutputChannels, bool bIsCenterChannelOnly, Audio::FAlignedFloatBuffer& OutChannelMap)` — `AudioMixerDevice.h:275` (const overload :274; impl `AudioMixerChannelMaps.cpp:37`; cache :77-107)
- `static void FMixerSubmix::DownmixBuffer(int32 InChannels, const FAlignedFloatBuffer& InBuffer, int32 OutChannels, FAlignedFloatBuffer& OutNewBuffer)` — `AudioMixerSubmix.h:367`; impl `AudioMixerSubmix.cpp:543-548` → calls `Get2DChannelMap` then `Audio::DownmixBuffer`
- `void Audio::DownmixBuffer(int32 NumSourceChannels, int32 NumDestinationChannels, const FAlignedFloatBuffer&, FAlignedFloatBuffer&, const float* RESTRICT Gains)` — **`SignalProcessing/Public/DSP/BufferVectorOperations.h:125`** (overloads :126-128)

**Why the engine "already solves it":** every *source* is folded to the device channel count before the master submix ever runs — `Get2DChannelMap(bIsVorbis, NumSourceChannels, PlatformInfo.NumChannels, …)` at `AudioMixerChannelMaps.cpp:34`, called from `AudioMixerSource.cpp:2164 / :2313 / :2332`; the master submix runs only afterwards (`AudioMixerDevice.cpp:1697` then **:1708**).


## 5. Ordering and legality — the binding rule

`FMixerDevice::OnProcessAudioStream` — `AudioMixerDevice.cpp:1666-1785`:
`:1697` sources → `:1708` **master submix + effect chain** → `:1730-1741` default endpoint submixes → `:1743-1751` external endpoint submixes → platform consumes `Output`, already at device channel count.

**Exact rule: a submix effect may NOT change channel count.** Two engine enforcements:

1. `AudioMixerSubmix.cpp:1904` — `checkf(InAudioBuffer.Num() == OutBuffer.Num(), "Processing effect chain audio must not alter the number of samples in a buffer…")`
2. `AudioMixerSubmix.cpp:1954` — `FMemory::Memcpy(ScratchBuffer.GetData(), OutputData.AudioBuffer->GetData(), sizeof(float) * NumSamples);` — hard-coded to `NumSamples = NumChannels * NumOutputFrames` (`AudioMixerSubmix.cpp:1402`).

Also `OutputData.NumChannels = NumChannels;` is set **once, before the loop** — `AudioMixerSubmix.cpp:1911`. Output channel count is not per-effect-settable.

The **only** channel-count lever is engine-side, fold-to-N on the *input* only (`AudioMixerSubmix.cpp:1925-1934`):

```cpp
const uint32 ChannelCountOverride = SubmixEffect->GetDesiredInputChannelCountOverride();
if (ChannelCountOverride != INDEX_NONE && ChannelCountOverride != NumChannels) {
    DownmixedBuffer.SetNumUninitialized(NumOutputFrames * ChannelCountOverride);
    DownmixBuffer(NumChannels, ScratchBuffer, ChannelCountOverride, DownmixedBuffer);
    InputData.NumChannels = ChannelCountOverride;   // input shrinks
    InputData.AudioBuffer  = &DownmixedBuffer;
}
```

The effect must then **upmix back** to `OutData.NumChannels`. `FSubmixEffectReverb` is the reference implementation: `check(InData.NumChannels == 2); if (OutData.NumChannels < 2) return;` — `AudioMixerSubmixEffectReverb.cpp:141-146` — then `PlateReverb->ProcessAudio(WetInputBuffer, InData.NumChannels, *OutData.AudioBuffer, OutData.NumChannels);` at **:179**, i.e. 2ch in → `OutData.NumChannels` out, full `NumSamples` written. Other users of the same override: `SubmixEffectFlexiverb.h:52`, `ResonanceAudioReverb.h:169`.

**Latency:** the effect chain is a single `memcpy`-serial chain inside one block; the reverb override is what buys 512-sample lookahead (`AudioMixerSubmixEffectReverb.cpp:152`). Block size = `PlatformSettings.CallbackBufferFrameSize` (`AudioMixerDevice.h:263`).


## 6. VERDICT

**A submix effect is the wrong seam for a channel-count-aware downmix, and the spec as briefed is not implementable there.** Two independent reasons, both cited above:

1. `InData.NumChannels == InData.NumDeviceChannels` on the master submix, always (`:1338-1341`). A master submix effect can never see more channels than the device has.
2. Buffer size is invariant (`:1904`, `:1954`) and `OutputData.NumChannels` is fixed pre-loop (`:1911`). **Changing output channel count is illegal.**

Correct seam per requirement:

| Requirement | Seam | Why |
|---|---|---|
| Binaural fold, headphones (device = 2ch) | **Master submix effect is correct** | Sources are already stereo (`:34` of AudioMixerChannelMaps.cpp). Do HRTF on the stereo pair; change no channel counts. Fully legal. |
| Matrix fold 5.1/7.1 → stereo | **NOT a submix effect** | Already destroyed upstream. Use an audio-extension / spatialization plugin (`AudioExtensions/Public/IAudioExtensionPlugin.h`, `AudioPluginInputData` — see `AudioMixerSourceManager.cpp:3260,:3304`) which receives audio **pre** device-downmix. |
| Passthrough at ≥8 ch | **Not expressible** | `AUDIO_MIXER_MAX_OUTPUT_CHANNELS = 8` (`AudioMixer.h:70`); >8 `ensure`-fails and returns early (`AudioMixerSubmix.cpp:1351-1354`). Change the requirement to "≥8" == "8". |

## 7. Copy-pasteable spec — binaural-on-headphones path only

**Build.cs deps:** `PublicDependencyModuleNames += "AudioMixer", "AudioExtensions", "SignalProcessing";` (`AudioMixer/AudioMixer.Build.cs:14-20` shows the module is public and self-sufficient.)

**Headers:**
```cpp
#include "Sound/SoundEffectSubmix.h"    // FSoundEffectSubmix, FSoundEffectSubmixInputData/OutputData, InitData
#include "Sound/SoundEffectPreset.h"   // USoundEffectPreset
#include "Sound/SoundEffectBase.h"     // FSoundEffectBase, EFFECT_PRESET_METHODS
#include "Sound/SoundSubmix.h"         // USoundSubmix
#include "AudioMixerDevice.h"          // FMixerDevice::AddSubmixEffect etc.  (module AudioMixer)
#include "AudioMixerSubmix.h"          // SetSubmixEffectChainOverride, DownmixBuffer
```

**Subclass the audio-thread kernel** (`AudioMixer` module, e.g. `Private/Effects/GNBinauralSubmixEffect.h`):
```cpp
class FGNBinauralSubmixEffect : public FSoundEffectSubmix
{
public:
    // Base declares Init as *private* virtual (SoundEffectSubmix.h:154); Setup() at :135 is
    // NON-virtual and must not be overridden. FSubmixEffectReverb re-declares Init public
    // (AudioMixerSubmixEffectReverb.h:98) — that re-declaration is the legal 5.8 idiom.
    virtual void Init(const FSoundEffectSubmixInitData& InInitData) override;

    // INDEX_NONE = no engine-side fold. Correct on a 2ch headphone device: sources are
    // already stereo before the master submix runs.
    virtual uint32 GetDesiredInputChannelCountOverride() const override { return INDEX_NONE; }

    virtual void OnProcessAudio(const FSoundEffectSubmixInputData& InData,
                                FSoundEffectSubmixOutputData& OutData) override;
};
```
> Whether `virtual void Init(...)` in a derived class compiles against the base's *private* virtual is `UNVERIFIED` — the engine's own `FSubmixEffectReverb` does exactly this, so the pattern is expected to work, but confirm at compile time.

**Attach at runtime** (engine's own pattern, `AudioMixerSubmix.cpp:447-458`):
```cpp
FSoundEffectSubmixInitData InitData;
InitData.DeviceID           = MixerDevice->DeviceID;      // AudioMixerSubmix.cpp:448
InitData.SampleRate         = MixerDevice->GetSampleRate(); // :449
InitData.PresetSettings     = nullptr;                     // :450
InitData.ParentPresetUniqueId = EffectPreset->GetUniqueID(); // :451
TSoundEffectSubmixPtr Fx = USoundEffectPreset::CreateInstance<FSoundEffectSubmixInitData, FSoundEffectSubmix>(InitData, *EffectPreset);
Fx->SetEnabled(true);                                       // :455
MixerDevice->AddSubmixEffect(Submix, Fx);                   // AudioMixerDevice.h:308
```

**Read device channel count:** audio thread → `InData.NumDeviceChannels` (`SoundEffectSubmix.h:55`), the authoritative per-block, hot-swap-correct value. Game thread → `Device->GetMaxChannels()` (`AudioDevice.h:652`).

**Hard rules inside `OnProcessAudio`:**
1. Read `InData.NumChannels` (input, may be folded) and `OutData.NumChannels` (== device, fixed).
2. Write **exactly** `InData.NumFrames * OutData.NumChannels` floats into `*OutData.AudioBuffer`.
3. Never resize, never reallocate `OutData.AudioBuffer`.
4. Bail with `return;` (not `false`) — `ProcessAudio` is non-virtual and decides pass-through itself (`SoundEffectSubmix.h:130`); the reverb's `if (OutData.NumChannels < 2) return;` (`AudioMixerSubmixEffectReverb.cpp:142-146`) is the pattern.
5. `InData.AudioBuffer` is interleaved float (`SoundEffectSubmix.h:60`).

**`UNVERIFIED` without a build:** whether `virtual void Init(...)` in a derived class compiles against the base's `private` virtual `Init`; and link-time availability of `FMixerDevice::AddSubmixEffect` from a game module (it is `AUDIOMIXER_API`, `AudioMixerDevice.h:308`, so it should export).
