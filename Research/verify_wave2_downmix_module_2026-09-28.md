# W7 — Code review: `GNSpatialDownmix.h/.cpp` (downmix / binaural module)

**Lane:** W7 of 10, parallel verification wave 2 · **Date:** 2026-09-28
**Subject:** `Source/GrandpaNight/GNSpatialDownmix.h` (529 L) + `GNSpatialDownmix.cpp` (880 L)
**Engine under test:** UE 5.8.3, `C:\Users\Ignat\UE5.8\UE_5.8`
**Git state of the subject:** `?? Source/GrandpaNight/GNSpatialDownmix.cpp` / `?? …/GNSpatialDownmix.h` — **both untracked, never committed, never built.**

**VERDICT: `WRONG-SEAM-REJECT`** — but not for the reason two of the three disagreeing agents
gave. The seam is *also* wrong, and the module's own prose correctly identifies *why*; the
module then proceeds to implement the fold anyway in a place where the code it wrote can
provably never execute. It is also 100 % dead code, and it contains two independent hard DSP
bugs that would be audible if it were ever reachable.

---

## 0. The re-derived constraint (read from source, not from any agent's report)

I read the engine myself. Three claims were on the table; the truth is:

### 0.1 `USubmixEffect` / `USubmixEffectBase` / `FSubmixEffectKernel` do NOT exist in 5.8.3 — CONFIRMED

```
Get-ChildItem C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source -Recurse -Include *.h,*.cpp
  | Select-String '\bUSubmixEffect\b|\bFSubmixEffectKernel\b'
→ NO MATCHES
```

The only substring hits are the *real* 5.8 names, which merely start with `USubmixEffect`:

| Class | File:line |
|---|---|
| `USubmixEffectDynamicsProcessorPreset` | `AudioMixer/Classes/SubmixEffects/AudioMixerSubmixEffectDynamicsProcessor.h:316` |
| `USubmixEffectSubmixEQPreset` | `AudioMixer/Classes/SubmixEffects/AudioMixerSubmixEffectEQ.h:110` |
| `USubmixEffectReverbPreset` | `AudioMixer/Classes/SubmixEffects/AudioMixerSubmixEffectReverb.h:149` |

All three derive `USoundEffectSubmixPreset`, whose kernel base is `FSoundEffectSubmix`.
There is no `SubmixEffect.h` and no `SubmixEffectStereoToQuad.cpp` anywhere in the tree
(see §1.4 — the module cites the latter twice and it does not exist).

### 0.2 A submix effect cannot change buffer width — CONFIRMED, and stronger than reported

`Engine/Source/Runtime/AudioMixer/Private/AudioMixerSubmix.cpp`, `FMixerSubmix::GenerateEffectChainAudio`:

**Line 1904 — the size check:**
```cpp
checkf(InAudioBuffer.Num() == OutBuffer.Num(), TEXT("Processing effect chain audio must not alter the number of samples in a buffer. Buffer size mismatch InAudioBuffer[%d] != OutBuffer[%d]"), InAudioBuffer.Num(), OutBuffer.Num());
```

**Lines 1909–1911 — the output width is fixed once, by the submix, before any effect runs:**
```cpp
	FSoundEffectSubmixOutputData OutputData;
	OutputData.AudioBuffer = &OutBuffer;
	OutputData.NumChannels = NumChannels;
```

**Line 1954 — the result is copied back at a length that has nothing to do with what the effect wrote:**
```cpp
				// Copy the output to the input
				FMemory::Memcpy((void*)ScratchBuffer.GetData(), (void*)OutputData.AudioBuffer->GetData(), sizeof(float) * NumSamples);
```

**Lines 1338–1341 (and `:466`) — `NumChannels` is slaved to the device:**
```cpp
		// Handle channel count change.
		if (NumChannels != MixerDevice->GetNumDeviceChannels())
		{
			// Device format may change channels if device is hot swapped
			NumChannels = MixerDevice->GetNumDeviceChannels();
```
```cpp
			NumChannels = MixerDevice->GetNumDeviceChannels();
			const int32 NumOutputFrames = MixerDevice->GetNumOutputFrames();
			NumSamples = NumChannels * NumOutputFrames;
```

**Therefore `InputData.NumChannels == InputData.NumDeviceChannels`, always**, for every
attach point a `USoundSubmix` offers:

| | Line | Value |
|---|---|---|
| `InputData.NumChannels = NumChannels;` | `AudioMixerSubmix.cpp:1938` (and `:1932` only in the override branch) | submix width = **device** width (`:1341`) |
| `InputData.NumDeviceChannels = MixerDevice->GetNumDeviceChannels();` | `AudioMixerSubmix.cpp:1564` | device width |

`GetNumDeviceChannels()` is literally `PlatformInfo.NumChannels` (`AudioMixerDevice.h:260`).

**The source-effect chain has the same lock** — so this is not a submix quirk, it is the
architecture. `AudioMixer/Private/AudioMixerSourceManager.cpp:3532-3535`:
```cpp
						SoundEffectSource->ProcessAudio(SourceInfo.SourceEffectInputData, OutputSourceEffectBufferPtr);

						// Copy output to input
						FMemory::Memcpy(SourceInfo.SourceEffectInputData.InputSourceEffectBufferPtr, OutputSourceEffectBufferPtr, sizeof(float) * NumSamples);
```
with `OutAudioBufferData` being a bare pre-sized `float*`
(`Engine/Classes/Sound/SoundEffectSource.h:146`:
`virtual void ProcessAudio(const FSoundEffectSourceInputData& InData, float* OutAudioBufferData) = 0;`).

> **No DSP class in UE 5.8.3 — submix or source — can change buffer width. Every one of them
> writes into a pre-sized buffer and copies a pre-computed `NumSamples` back.**

### 0.3 The fold really does happen upstream, per-source, at device width

Sources are folded to the device channel count **before** they reach any submix, via the
per-source channel map:

| Evidence | File:line |
|---|---|
| Source output buffers are created at device width | `AudioMixerSourceManager.cpp:813` — `SourceSubmixOutputBuffers.Emplace(MixerDevice, 2, MixerDevice->GetNumDeviceChannels(), NumOutputFrames);` |
| `NumOutputSamples` is device width | `AudioMixerSourceManager.cpp:803`, `:3843` |
| 2D source → device fold, at the source | `AudioMixerSourceManager.cpp:3876` — `MixerDevice->Get2DChannelMap(SourceInfo.bIsVorbis, NumSourceChannels, InNumOutputChannels, …)` |
| 3D source → device map, at the source | `AudioMixerSource.cpp:2059`, `:2214` — `int32 NumOutputChannels = MixerDevice->GetNumDeviceChannels();` |
| Master submix is processed as the *device output* | `AudioMixerDevice.cpp:1708` — `MainSubmixPtr->ProcessAudio(Output);`, and `AudioMixerSubmix.cpp:1401` — `const int32 NumOutputFrames = OutAudioBuffer.Num() / NumChannels;` |

The engine's only three genuine width-change sites, all verified:

| # | Site | File:line |
|---|---|---|
| 1 | Per-source channel map (2D and 3D) | `AudioMixerSourceManager.cpp:3876`, `AudioMixerSource.cpp:2064`/`:2219` |
| 2 | AudioBus sends | `AudioMixerSubmix.cpp:1874` — `DownmixBuffer(NumChannels, OutAudioBuffer, BusChannelCount, AudioBusSendBuffer);` |
| 3 | Endpoints | `AudioMixerSubmix.cpp:2138` — `DownmixBuffer(NumChannels, EndpointData.ResampledAudioBuffer, EndpointData.NumChannels, …);` |

**So the third agent's claim is TRUE:** sources are already folded to device channel count
before the master submix, and a submix effect cannot change buffer width.

### 0.4 Where the module's own prose agrees, and where it stops

`GNSpatialDownmix.h:55-72` states the constraint **correctly and with correct line numbers** —
`:1902`, `:1904`, `:1954`, `:1911`, `:1338-1341`, `:466`, and the "`:1925-1932`" override
path. Every one of those citations checks out (see §1.2). The module then says:

> "Therefore: the fold here is expressed as a square gain matrix applied in place, targeting
> min(mode width, device width), with the folded-away tail zeroed."
> — `GNSpatialDownmix.h:65-67`

That is the design error. Applying an `In→Out` matrix in place on an `In`-wide buffer is only
meaningful when `In != Out`. §2 proves `In == Out` at every reachable attach point, so the
"fold" is `identity`. The module documents the trap and then walks into it.

---

## 1. Compile-plausibility

**Result: ZERO compile-blocking defects.** The code will compile and link as written. I
checked every include, every declaration/definition pair, the API macro, the reflection
macros, and all seven preset virtuals.

### 1.1 Includes — all resolve

| Include | Resolves to | Owner module | In `GrandpaNight.Build.cs`? |
|---|---|---|---|
| `CoreMinimal.h` | Core/Public | Core | ✅ Public `:14` |
| `DSP/AlignedBuffer.h` | `SignalProcessing/Public/DSP/AlignedBuffer.h` | SignalProcessing | ⚠️ **not listed** — transitive |
| `Kismet/BlueprintFunctionLibrary.h` | Engine/Classes/Kismet | Engine | ✅ Public `:16` |
| `Sound/SoundEffectSubmix.h` | Engine/Classes/Sound | Engine | ✅ Public `:16` |
| `Templates/Atomic.h` | Core/Public | Core | ✅ |
| `AudioDevice.h`, `AudioDeviceManager.h`, `Engine/Engine.h`, `Engine/World.h`, `Sound/SoundSubmix.h` | Engine | Engine | ✅ |
| `AudioMixerBlueprintLibrary.h`, `AudioMixerDevice.h` | AudioMixer/Public | AudioMixer | ✅ Private `:36` |
| `DSP/Dsp.h` | SignalProcessing/Public | SignalProcessing | ⚠️ **not listed** — and **unused** |
| `HAL/Platform.h`, `Math/UnrealMathUtility.h` | Core/Public | Core | ✅ |
| `UObject/UObjectIterator.h` | CoreUObject/Public | CoreUObject | ✅ Public `:15` |

Two soft findings, not blockers:
- **F-1.1a** `SignalProcessing` is never named in `GrandpaNight.Build.cs`, yet
  `GNSpatialDownmix.h:85` includes `DSP/AlignedBuffer.h` and `GNSpatialDownmix.cpp:12`
  includes `DSP/Dsp.h`. It resolves *today* only through
  `AudioMixerCore/AudioMixerCore.Build.cs:9,15` (`PublicIncludePathModuleNames` +
  `PublicDependencyModuleNames`) and `AudioMixer/AudioMixer.Build.cs:28-29`. Build.cs §39-51
  of this repo already states the rule it is breaking: *"another module's dependency list is
  not a contract we should be reading our own includes off."* **Fix: add `"SignalProcessing"`.**
- **F-1.1b** `DSP/Dsp.h` (`GNSpatialDownmix.cpp:12`) is **dead**. Nothing in the file uses an
  `Audio::` DSP symbol — `Pow`/`Exp`/`InvSqrt`/`Min`/`Max`/`Clamp`/`FloorToInt` are all
  `FMath` (Core), and `UE_PI` comes from `Math/UnrealMathUtility.h:129` (verified). **Delete.**

### 1.2 Line-number citations — audited, essentially all correct

I verified every engine line the module cites. **I found the citations to be unusually
accurate.** One is not.

| Module claim | Verdict |
|---|---|
| `SoundEffectSubmix.h:25` `USoundEffectSubmixPreset` | ✅ exact |
| `SoundEffectSubmix.h:85` `FSoundEffectSubmix` | ✅ exact |
| `SoundEffectSubmix.h:120` `OnProcessAudio` (only per-block virtual) | ✅ exact |
| `SoundEffectSubmix.h:130` `ProcessAudio` **non**-virtual | ✅ exact — plain `ENGINE_API bool ProcessAudio(...)` |
| `SoundEffectSubmix.h:38` `SampleRate` in `FSoundEffectSubmixInitData` | ✅ exact |
| `SoundEffectSubmix.h:43-74` / `:52` / `:55` input-data width fields | ✅ exact |
| `SoundEffectSubmix.h:125` `GetDryLevel()` default `0.0f` | ✅ exact |
| `SoundEffectSubmix.h:153` "on main thread before audio processing begins" | ✅ exact |
| `SoundEffectBase.h:86` → `SoundEffectBase.cpp:44`/`:50` `Update`/`OnPresetChanged` | ✅ exact |
| `SoundEffectBase.h:110` `Preset` is `TWeakObjectPtr<USoundEffectPreset>` | ✅ exact (and `protected`, `:100` — legal for a derived override) |
| `SoundEffectBase.h:26-28` `EFFECT_PRESET_NAME` macro | ✅ exact |
| `SoundEffectBase.h:34-70` `EFFECT_PRESET_METHODS` | ✅ exact |
| `SoundEffectPreset.h:112-116` `Preset` assigned before `Setup()` | ✅ exact |
| `SoundEffectPreset.h:42` `Update()` | ✅ exact |
| `SoundEffectSubmix.cpp:17` `Update()` pumped per block | ✅ exact |
| `AudioMixerSubmix.cpp:1902/1904/1911/1954/1338-1341/466/1925-1932/1563-1564/1874/2138` | ✅ **all exact** |
| `AudioMixerChannelMaps.cpp:12/37/46/73/94/116` | ✅ all exact |
| `ChannelMap.h:11` `ChannelMapMaxNumChannels = 8` | ✅ exact |
| `ChannelMap.cpp:10-11` "Tables based on Ac-3 down-mixing" | ✅ exact |
| `ChannelMap.cpp:17` LFE dropped in `ToMonoMatrix` | ✅ exact |
| `ChannelMap.cpp:26-31`/`:29-30` LFE `0.0f`, Centre `0.707f` | ✅ exact |
| `ChannelMap.cpp:400` `Create2DChannelMap` | ✅ exact |
| `ChannelMap.cpp:412-423` 1- and 4-channel special cases | ✅ exact |
| `ChannelMap.cpp:319-357` quad path, input-major | ✅ **exact** (see §6.2) |
| `AudioMixerDevice.h:275` `Get2DChannelMap` static, `AUDIOMIXER_API` | ✅ exact |
| `AudioMixerBlueprintLibrary.h:228/240/248` | ✅ exact, signatures match the call sites |
| `AudioMixer.h:70` `AUDIO_MIXER_MAX_OUTPUT_CHANNELS 8` | ✅ exact |
| `AudioMixer.h:93` `FAudioPlatformDeviceInfo` (no headphones field) | ✅ exact |
| `AudioMixerChannel.h:14-21` channel order | ✅ exact |
| `AudioMixerSubmix.h:367` `DownmixBuffer` | ✅ exact |
| `AudioDevice.h:652` `GetMaxChannels` | ✅ exact |
| `AudioDeviceManager.h:110` `GetAudioDeviceFromWorldContext` | ✅ exact |
| `Engine.h:3608` `GetWorldContexts()` / `:478` `World()` / `:357` `WorldType` | ✅ exact |
| `SoundMix.h:170` `USoundMix` (no submix, no chain) | ✅ exact |
| `Templates/Atomic.h:537` `class TAtomic final` | ✅ exact |
| **`AudioMixerSubmix.cpp:24` of `SubmixEffectStereoToQuad.cpp`; `FSubmixEffectStereoToQuad`** | ❌ **THAT FILE AND CLASS DO NOT EXIST IN 5.8.3** |

**F-1.2a (factual defect, not compile-blocking).** `GNSpatialDownmix.h:27-28` and
`GNSpatialDownmix.cpp:465` both cite `FSubmixEffectStereoToQuad` /
`SubmixEffectStereoToQuad.cpp:24` as precedent for the copy-on-bypass idiom. Grep over the
whole `Engine/Source` tree for `StereoToQuad` returns **no matches**. The idiom itself is
correct (§0.2, `:1954`); the corroborating citation is invented. Under this project's
§2.6 rule ("Truth in docs beats convenience … marked `UNVERIFIED`") a fabricated file:line in
a header is a reportable defect regardless of whether the code works.

### 1.3 Reflection macros and the API macro — correct

- `GENERATED_BODY()` / `UCLASS` / `UENUM` / `USTRUCT` / `UPROPERTY` / `UFUNCTION` usage:
  **correct.** `EGNOutputMode` is `UENUM(BlueprintType) enum class … : uint8` (`.h:98-118`)
  and is only ever used in reflected positions as a UPROPERTY (`.h:326`) and as UFUNCTION
  parameter/return (`.h:442`, `:480`, `:484`) — all legal. `FGNSpatialDownmixSettings`
  (`.h:319-353`) is a `USTRUCT(BlueprintType)` with `GENERATED_BODY()` and is used as a
  UPROPERTY member (`.h:438`) and a UFUNCTION parameter (`.h:442`) — legal. `Category=` on
  every reflected member ✅. `meta=(ClampMin=…)` values are strings ✅.
- **The seven preset virtuals.** `SoundEffectPreset.h:32-38` declares exactly seven; the
  module overrides all seven. Matches, one-for-one:

| Base | File:line | Module override |
|---|---|---|
| `bool CanFilter() const` | `SoundEffectPreset.h:32` | `.h:445` ✅ |
| `FText GetAssetActionName() const` PURE | `:33` | `.h:447` ✅ |
| `UClass* GetSupportedClass() const` PURE | `:34` | `.h:448` ✅ |
| `USoundEffectPreset* CreateNewPreset(UObject*, FName, EObjectFlags) const` PURE | `:35` | `.h:450` ✅ |
| `FSoundEffectBase* CreateNewEffect() const` PURE | `:36` | `.h:449` ✅ |
| `bool HasAssetActions() const` | `:37` | `.h:446` ✅ |
| `void Init()` PURE | `:38` | `.h:451` ✅ |

  `GetPresetColor()` (`:40`) is **not** overridden and does not need to be —
  `USoundEffectSubmixPreset` already overrides it at `SoundEffectSubmix.h:29`.
- **`FSoundEffectSubmix::Init` is `private` in the base** (`SoundEffectSubmix.h:152-156`).
  The module declares its override `public` at `GNSpatialDownmix.h:369`. This is **legal
  C++** — access is checked at the call site through the static type, and `Setup()` at
  `SoundEffectSubmix.h:135-139` (also on the base) is the only caller. Not a defect.
- **`GRANDPANIGHT_API` matches the siblings.** `.uproject` module name is `GrandpaNight` →
  `GRANDPANIGHT_API`. Consistent with `GNAudio24.h:21/64/88/105`, `GNDitCalibration.h:241`,
  `GNAudioPlayMap.h:140`, `GNShotDirector.h:148`, etc. ✅
- `UCLASS(config = Engine, hidecategories = Object, editinlinenew, BlueprintType)` at `.h:430`
  is a valid variant of the base specifiers minus `abstract, MinimalAPI`
  (`SoundEffectSubmix.h:24`) plus `hidecategories`. Compare the engine's own
  `UCLASS(ClassGroup = AudioSourceEffect, meta = (BlueprintSpawnableComponent), MinimalAPI)`
  (`AudioMixerSubmixEffectEQ.h:109`) — no UHT problem.
- Forward-declared `class USoundSubmix;` (`.h:91`) used as a `UFUNCTION` parameter
  (`.h:516`, `:520`) is standard UE practice. ✅

**No compile-blocking defect exists. This is the one part of the module that holds up.**

---

## 2. Architecture validity — the module can never run its own DSP

This is the finding that decides the verdict.

### 2.1 The reachability proof

`OnProcessAudio` clamps both widths into the same 8-slot range (`.cpp:503-504`):

```cpp
	const int32 NumChannels    = FMath::Clamp(InData.NumChannels,       1, FGNDownmixMatrix::MaxChannels);
	const int32 DeviceChannels = FMath::Clamp(InData.NumDeviceChannels, 1, FGNDownmixMatrix::MaxChannels);
```

then the single exit (`.cpp:520-529`):

```cpp
	const EGNOutputMode Mode = FGNDownmixMatrix::ResolveMode(CurrentSettings.Mode, DeviceChannels);
	…
	if (FGNDownmixMatrix::IsBypass(Mode, NumChannels, DeviceChannels))
	{
		PassThrough(In, Out, NumSamples);
		return;
	}
```

and `IsBypass` is (`.cpp:172-183`):

```cpp
	// THE CHANNEL CROSSOVER. False — i.e. actually fold — only when the device is
	// strictly narrower than the submix. …
	return DeviceChannels >= SubmixChannels;
```

**Per §0.2, `InData.NumChannels` is `FMixerSubmix::NumChannels`, which is
`MixerDevice->GetNumDeviceChannels()` (`:1341`, `:466`) — the exact same value that
`InData.NumDeviceChannels` is assigned at `:1564`.** The two are equal, so
`DeviceChannels >= SubmixChannels` is `2 >= 2`, `6 >= 6`, `8 >= 8` — **true at every
possible device width**, including the 2-channel case the module was written for.

The one documented escape, `GetDesiredInputChannelCountOverride()` (`:1925-1934`), is
**the effect's own virtual** — `GNSpatialDownmixKernel` does not override it, so it
inherits `return INDEX_NONE;` (`SoundEffectSubmix.h:114-117`). It can never fire for this
effect. And it could not help even if it did: that branch is where the *engine* downmixes
(`DownmixBuffer(…)` at `:1930`) and the output width is still `NumChannels` (`:1911`).

**The `>=` is also a strict `<` where it must be.** The comment at `.cpp:179-181` says
"False … only when the device is strictly narrower than the submix", but the code bypasses on
`>=`, i.e. it folds only when `DeviceChannels < SubmixChannels`, i.e. only when the device is
*narrower*. Those are the same thing — the comment and the code agree with each other and
both are unreachable. (`GNSpatialDownmix.h:183-188` states the rule correctly; the problem is
that the rule has no satisfiable input.)

The `FMath::Clamp(…, 1, 8)` also destroys the "12-channel world" the brief asked about:
`FMixerSubmix::ProcessAudio` hard-guards `ensure(NumChannels != 0 && NumChannels <= AUDIO_MIXER_MAX_OUTPUT_CHANNELS)`
at `AudioMixerSubmix.cpp:1351` and `AUDIO_MIXER_MAX_OUTPUT_CHANNELS == 8`
(`AudioMixer.h:70`), so no >8 input can exist. **The 7.1.4 branch is not merely unreachable —
its input is unrepresentable.** The project already retracted 7.1.4 for this exact reason
(`docs/topic/audio-and-music.md:31`).

### 2.2 The exact set of lines that can never execute

Everything from **`GNSpatialDownmix.cpp:531`** to **`:659`** is dead:

| Line | What is unreachable |
|---|---|
| `:531` | `EnsureConfiguration(...)` — so **`BuildMatrix` is never called at all** |
| `:485-488` | `GetModeOutputWidth` / `CachedOutChannels` / `BuildMatrix` |
| `:546-567` | `bBinaural` and the whole `HeadphonesBinaural` branch |
| `:581-586` | `bLfeActive` / LFE `Consumed` bit |
| `:598-623` | the per-pair near/far ILD + ITD + head-shadow loop |
| `:625-629` | the centre read |
| `:632-637` | the LFE one-pole fold |
| `:643-655` | the plain matrix pass |

`FGNDownmixMatrix::BuildMatrix` has exactly one caller in the whole tree — `.cpp:488`,
inside `EnsureConfiguration`, itself called only from `.cpp:531`. `SolveIldPair`,
`OnePoleCoefficient`, `PairRoutes`, `FGNSpatialDspState::Delayed`, `FGNSpatialDspState::LowPass`,
`FGNDownmixMatrix::IsBypass` (as a *decider* rather than a predicate) — all orphaned.

`DescribeGNSpatialOutputState` (`.cpp:850-879`) is worse than useless: it hardcodes
`AssumedSubmixChannels = FGNDownmixMatrix::MaxChannels` (`.cpp:861`) and prints
`submix<=8 bypass=yes` for **every** configuration, because `IsBypass(…, 8, DeviceChannels)`
with `DeviceChannels <= 8` is always true. The on-screen overlay the module was written to
provide would report a permanent, unchangeable, wrong diagnosis.

### 2.3 The module's "bypass = copy" is right, for a reason it should have used

`.cpp:459-467` (`PassThrough`) is correct: `ProcessAudio` returns `true`, so
`AudioMixerSubmix.cpp:1954` memcpy's the output back, and returning without writing would
leave stale content. This is a genuine, non-obvious 5.8 detail the module got right. It is
also, as written, the *only* thing the effect ever does.

### 2.4 The attach call really does target a `USoundSubmix` — the module does not claim otherwise

`AttachToMasterSubmix` (`.cpp:776-820`) calls:
- `UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(World, Effect)` — declared
  `static AUDIOMIXER_API void …(const UObject*, USoundEffectSubmixPreset*)` at
  `AudioMixerBlueprintLibrary.h:228` ✅
- `UAudioMixerBlueprintLibrary::AddSubmixEffect(World, Submix, Effect)` — declared
  `… (const UObject*, USoundSubmix*, USoundEffectSubmixPreset*)` at `:240` ✅
- `RemoveSubmixEffect` `:248` / `RemoveMasterSubmixEffect` `:232` ✅

So the attach lands where the module says: on a **submix**, i.e. at device width. It does
**not** claim to attach anywhere earlier. The brief's hypothesis "the module instead claims
to attach somewhere earlier" is **FALSE** — and that is exactly why the design fails: it
attached to the one place the engine has already folded.

Two further factual errors in the surrounding comments:
- **F-2.4a** `.h:512-514` — *"Idempotent in the sense that matters: attaching twice puts two
  identical kernels on the chain."* The engine already dedupes:
  `FMixerSubmix::AddSoundEffectSubmix` scans the whole chain for a matching
  `GetParentPresetId()` and early-returns (`AudioMixerSubmix.cpp:734-745`). The **conclusion**
  is right only because the module mints a **brand-new** `UGNSpatialDownmixEffect` on every
  call (`.cpp:788`), so `GetUniqueID()` differs and the dedupe never fires. The stated
  mechanism is wrong.
- **F-2.4b** `.cpp:830-831` — *"RemoveSubmixEffect (:248) removes every instance of the
  preset from the submix, so a double-attach is undone by one call."*
  `FMixerSubmix::RemoveSoundEffectSubmix` `return`s after the **first** match
  (`AudioMixerSubmix.cpp:783`). It removes one instance, not every instance. A double-attach
  is *not* undone by one call.

### 2.5 Project-level contradiction

`docs/topic/audio-and-music.md:31` and `:33` already record, with citations, that (a) 7.1.4 is
unreachable in principle (`SPEAKER_Count = 8`) and (b) the output width is read from the OS by
XAudio2 with no cvar/ini/property to override it (`AudioMixerPlatformXAudio2.cpp:621`), and
that *"the honest row is 'Open Windows sound settings.'"* The module's `Surround51` /
`Surround71` / `GetModeOutputWidth` machinery re-proposes a control the project has already
proven does not exist. And `README.md:728` / `docs/topic/audio-and-music.md:104` record that
the four 7.1 / 5.1 / 2.0 / binaural folds are **already rendered offline in REAPER** to
`Audio\Rendered\`. The module is a second, worse implementation of an asset that exists.

---

## 3. Is it dead code? — Yes, completely, and additionally inert

### 3.1 Call-graph evidence: zero external call sites

I grepped `Source/`, `Config/`, `Plugins/` (`.h`, `.cpp`, `.ini`, `.cs`) and `Content/`
(`.uasset`, `.umap`) for every exported symbol. **Every single hit is inside the module's
own two files.**

| Symbol | External references | Where it appears |
|---|---|---|
| `UGNSpatialDownmixEffect` | **0** | only `GNSpatialDownmix.h/.cpp` (16 internal hits) |
| `UGNSpatialDownmixLibrary` | **0** | only `GNSpatialDownmix.h:469`, `GNSpatialDownmix.cpp` (6 definitions) |
| `FGNDownmixMatrix` | **0** | only internal (41 internal hits) |
| `EGNOutputMode` | **0** | only internal (32 internal hits) |
| `FGNSpatialDownmixKernel` | **0** | only `GNSpatialDownmix.h:365`, `:449`, and its 4 definitions |
| `FGNSpatialDspState` | **0** | only internal |
| `FGNSpatialDownmixSettings` | **0** | only internal |
| `AttachToMasterSubmix` | **0** | declaration `.h:516`, definition `.cpp:776` — **never called** |
| `SetGNSpatialOutputMode` | **0** | declaration `.h:480`, definition `.cpp:740` — **never called** |

Also:
- `Content/` contains **no** asset whose name matches `GNSpatial` / `Downmix` / `Binaural`.
  There is no Blueprint that could call these nodes.
- `Config/DefaultEngine.ini:600` `bEnableSubmixEffects=True` is the only submix-effect-related
  line in the project. It does not reference this module, and enabling it does nothing
  without an attached preset.
- No `.Build.cs` / `.Target.cs` mentions the module.
- `git status --porcelain` returns `?? Source/GrandpaNight/GNSpatialDownmix.h` and
  `?? Source/GrandpaNight/GNSpatialDownmix.cpp` — **untracked**. It has never been built
  (a build would have produced a `GNSpatialDownmix.gen.cpp` and a `UHT` line; there is
  neither) and never committed.

**Conclusion: the module is currently 100 % inert.** Per `AGENTS.md` §2.6 ("No greyboxes, no
TODO stubs, no dead code in shipped content") it must not ship in this state. It is also
doubly inert: even if a Blueprint node were wired up tomorrow, §2.1 shows the effect would
`memcpy` and nothing else.

---

## 4. Is the engine's own downmix already better? — Yes, by a wide margin

The module claims (`.h:33-53`, `.cpp:193-241`) that it "defers to the engine" and only
deviates on two documented points. I read the table. The two deviations are **factually
correct**:

| Claim | Verdict |
|---|---|
| Engine drops LFE: `ToStereoMatrix` has `0.0f` in the LowFrequency column of both rows (`ChannelMap.cpp:29-30`) | ✅ **exact** — `0.0f, 0.0f` at columns 3 |
| Engine has `0.0f` LFE in `ToMonoMatrix` (`ChannelMap.cpp:17`) | ✅ **exact** |
| Engine puts `0.707f` on Centre for a stereo fold (`ChannelMap.cpp:29-30`) = −3.012 dB | ✅ **exact** |
| Surrounds already `0.707f` = −3.012 dB | ✅ **exact** |
| "Tables based on Ac-3 down-mixing" (`ChannelMap.cpp:10-11`) | ✅ **exact** |

`SignalProcessing/Private/ChannelMap.cpp:26-31`, verbatim:
```cpp
		static constexpr float ToStereoMatrix[ChannelMapMaxNumChannels * 2] =
		{
			// FrontLeft	FrontRight	Center		LowFrequency	SideLeft	SideRight	BackLeft	BackRight  
			1.0f,			0.0f,		0.707f,		0.0f,			0.707f,		0.0f,		0.707f,		0.0f,		// FrontLeft
			0.0f,			1.0f,		0.707f,		0.0f,			0.0f,		0.707f,		0.0f,		0.707f,		// FrontRight
		};
```

### 4.1 Is re-deriving the table necessary? No — and the module's own copy of it is wrong

The module did **not** re-derive the table. It calls
`Audio::FMixerDevice::Get2DChannelMap(false, In, Out, false, EngineMap)` at `.cpp:231` and
reads the numbers out. That part is the right instinct. **But the read is wrong** — see §6.1.
So the module pays all the cost of re-implementing the plumbing (validation loop, fallback,
scratch buffer, layout archaeology) and gets a *worse* answer than the one-liner.

### 4.2 Would `FMixerSubmix::DownmixBuffer` be strictly better? Yes

`FMixerSubmix::DownmixBuffer` is the engine's own fold, already public and already exported:
```cpp
// AudioMixer/Public/AudioMixerSubmix.h:367
static AUDIOMIXER_API void DownmixBuffer(const int32 InChannels, const FAlignedFloatBuffer& InBuffer, const int32 OutChannels, FAlignedFloatBuffer& OutNewBuffer);
```
```cpp
// AudioMixer/Private/AudioMixerSubmix.cpp:543-548
	void FMixerSubmix::DownmixBuffer(const int32 InChannels, const FAlignedFloatBuffer& InBuffer, const int32 OutChannels, FAlignedFloatBuffer& OutNewBuffer)
	{
		Audio::FAlignedFloatBuffer MixdownGainsMap;
		Audio::FMixerDevice::Get2DChannelMap(false, InChannels, OutChannels, false, MixdownGainsMap);
		Audio::DownmixBuffer(InChannels, OutChannels, InBuffer, OutNewBuffer, MixdownGainsMap.GetData());
	}
```
`static` + `AUDIOMIXER_API` ⇒ callable from this module, and `AudioMixer` is already a
dependency (`GrandpaNight.Build.cs:36`). It is the *correct* function to reach for, it handles
mono/quad/generic for you, it uses the engine's own validated layout, and it is already
SIMD-vectorised via `Audio::DownmixBuffer` → `BufferVectorOperations.cpp:1088-1105`.

**But it still does not solve the module's problem**, because a submix effect cannot hand it a
narrower output buffer (§0.2). So the honest verdict on question 4 is: *the engine already
does the downmix, the engine already exposes it as a public static, and the engine already
invokes it at both places a width change is legal — `:1874` (AudioBus sends) and `:2138`
(endpoints).* The project does not need a `USoundEffectSubmixPreset` to fold; it needs either
to author the fold at the asset level (already done — `README.md:728`) or to accept the OS
fold (`docs/topic/audio-and-music.md:33`).

---

## 5. No per-block heap allocation — that part is defensible

The module's realtime-safety claim survives audit.

| Claim | Verdict |
|---|---|
| `FMath::Rand` / random phase / non-determinism | ✅ **none.** Grep for `FMath::Rand\|FRand` in both files: zero hits. All state is fixed-size members (`GNSpatialDownmix.h:255-262`). Deterministic by construction. |
| Per-frame heap allocation in `OnProcessAudio` | ✅ **none.** All buffers are fixed-size stack/member arrays (`.h:255`, `:391`, `.cpp:550-551`). |
| The `EngineMap` scratch does not allocate on the audio thread | ✅ **correct, and I verified the mechanism.** `EngineMap.SetNumZeroed(64)` in `Init` (`.cpp:407`, game thread per `SoundEffectSubmix.h:153`) pre-sizes capacity. `Get2DChannelMap` does `OutChannelMap = ChannelMapCache[CacheID]` (`AudioMixerChannelMaps.cpp:73`), which routes to `TArray::operator=` → `DestructItems` + `CopyToEmpty(Other.GetData(), Other.Num(), ArrayMax)` (`Array.h:999-1004`, `:3131-3137`) → `ReallocForCopy<...>(…, NewNum, PrevMax, …)` (`Array.h:3741-3749`), which **does not call the allocator when `NewNum <= PrevMax`**. The engine's largest possible map is `In*Out <= 8*8 = 64`, so the pre-size always covers it. **Claim holds.** |

**F-5a (minor).** `Init` (`.cpp:407`) pre-sizes to `EngineMapCacheFloats = 64` and the header
(`:157-158`) justifies that as *"NumOutputChannels * ChannelMapMaxNumChannels floats
(ChannelMap.cpp:228-234)"*. The real generic length is `In*Out` (see §6.1). 64 is still a
safe over-size, so the *conclusion* is right and the *reason* is wrong.

---

## 6. DSP correctness as written

Two of these are moot (§2.1) and one is a fabricated citation (§1.2a). The other three are
real bugs in code that was never exercised.

### 6.1 HARD BUG — the engine channel map is read with the wrong stride (transposed garbage)

The module asserts (`GNSpatialDownmix.h:145-148`, `.cpp:206-208`) that
`Get2DChannelMap` returns an **output-major, stride-8** block and reads it as such:

```cpp
// GNSpatialDownmix.cpp:246
					const float Gain = Block[o * Stride + i];     // Stride == 8
// GNSpatialDownmix.cpp:267
				OutGains[o][i] = Block[o * Stride + i];
```
```cpp
// GNSpatialDownmix.cpp:44
	constexpr int32 ChannelMapStride = FGNDownmixMatrix::MaxChannels;   // == 8
```

**This is false. The engine returns input-major with stride `NumOutputChannels`.** Two
independent authoritative consumers prove it:

**Consumer 1 — `Audio::DownmixBuffer`, `SignalProcessing/Private/BufferVectorOperations.cpp:1100`:**
```cpp
					Value += InputFrame[InputChannelIndex] * Gains[InputChannelIndex * NumDestinationChannels + OutputChannelIndex];
```

**Consumer 2 — `Mix2ChannelsTo2ChannelsFast`, same file `:233-247`:**
```cpp
		const VectorRegister4Float GainVector1 = VectorLoadFloat2(Gains);      // G[0], G[1]
		const VectorRegister4Float GainVector2 = VectorLoadFloat2(Gains + 2);  // G[2], G[3]
		…
			const VectorRegister4Float Input1 = VectorSet(SourceBuffer[i * 2], SourceBuffer[i * 2], SourceBuffer[i * 2 + 2], SourceBuffer[i * 2 + 2]);
			const VectorRegister4Float Input2 = VectorSet(SourceBuffer[i * 2 + 1], SourceBuffer[i * 2 + 1], SourceBuffer[i * 2 + 3], SourceBuffer[i * 2 + 3]);
			VectorRegister4Float Result = VectorMultiply(Input1, GainVector1);
			Result = VectorMultiplyAdd(Input2, GainVector2, Result);
```
⇒ `out[0] = in[0]*G[0] + in[1]*G[2]`, `out[1] = in[0]*G[1] + in[1]*G[3]`, i.e.
`Gains[in * Out + out]`. **Input-major, stride `Out`.** Not stride 8. Not output-major.

**And the producer agrees with its consumers** — `Create2DGenericInputChannelMap`,
`ChannelMap.cpp:228-235`:
```cpp
			for (int32 InputChannel = 0; InputChannel < InNumInputChannels; ++InputChannel)
			{
				for (int32 OutputChannel = 0; OutputChannel < InNumOutputChannels; ++OutputChannel)
				{
					const int32 Index = OutputChannel * ChannelMapMaxNumChannels + InputChannel;
					OutChannelMap.Add(Matrix[Index]);
				}
			}
```
The *index* is output-major (`o*8+i`) but the **emission order is input-outer /
output-inner**, so element `k = i*Out + o` holds `Matrix[o*8+i]`. The engine is
self-consistent; the module is not. The static `OutputMajorOrder` enum (`ChannelMap.h:30`) and
`Params.Order` (`AudioMixerChannelMaps.cpp:94`) describe the *static* table and the requested
transposition, not the returned buffer's linear order — the module conflated the two.

**Concrete damage for the 8→2 fold** (`In=8, Out=2`, actual length `16`):
| | engine value | module reads |
|---|---|---|
| `OutGains[0][1]` should be | `Matrix[1]` = `0.0f` (R) | `Block[1]` = `Matrix[8]` = `0.707f` (Ls) |
| `OutGains[1][0]` should be | `Matrix[8]` = `0.707f` (Ls) | `Block[8]` = `Matrix[1]` = `0.0f` (R) |

Left goes to the right speaker, the surround bus is lost, and the LFE/Centre columns are
overwritten afterwards (`.cpp:294-298`, `:315-316`) so they are the only two that survive
intact. It is a silent permutation — no assert, no log, no NaN.

**Two knock-on defects from the same wrong assumption:**
- **F-6.1a** the length guard `.cpp:232` `if (EngineMap.Num() >= Out * Stride)` uses the
  wrong bound. For `In=2, Out=8` the real length is `16` but the guard demands `>= 64`, so it
  **fails open into the identity fallback** (`.cpp:271-280`) — a silent upmix-to-nothing.
- **F-6.1b** the validation loop `.cpp:242-258` reads the same wrong cells, so the
  "validate before trusting" defence validates the wrong numbers. It would not have caught
  the bug even had the guard passed.

**The correct read is `Block[i * Out + o]`, and the correct length is `In * Out`.**

### 6.2 The `OutputMajorOrder` claim about the quad path — CORRECT

`GNSpatialDownmix.cpp:210-216` claims the quad path "emits `4*Out` values in INPUT-major order
… despite the `OutputMajorOrder` its caller requested" and therefore excludes `In == 4`.
Verified against `Create2DQuadInputChannelMap`, `ChannelMap.cpp:319-359`: it appends all `Out`
rows of the FL column, then all `Out` rows of FR, then SL, then SR — i.e. index
`i_quad * Out + o`. **The module is right, and this is the one place it checked the layout
rather than assuming it.** It is also right that `In == 1` and `In == 4` should not be read
with a generic stride. The bug in §6.1 is that it generalised that conclusion to the generic
path too. The mono claim (`.cpp:213`, `:257`, `:263`) is also correct — every branch emits
exactly `Out` values.

### 6.3 Matrix symmetry — correct

- The engine's own stereo table is mirrored across the L/R diagonal (`ChannelMap.cpp:29-30`).
- The module's two overrides preserve it: LFE into both legs equally (`.cpp:294-298`),
  Centre at unity into both legs (`.cpp:315-316`).
- The binaural pair replacement (`.cpp:344-347`) is exactly mirrored:
  `Gains[0][L]=Near, Gains[1][L]=Far, Gains[1][R]=Near, Gains[0][R]=Far`.
- The power-preserving ILD solve (`.cpp:96-102`, `gNear = r/√(r²+1)`, `gFar = 1/√(r²+1)`)
  is algebraically correct: `gNear/gFar = r` exactly and `gNear² + gFar² = 1` exactly.

### 6.4 Bounds — safe, and the "12-channel world" cannot exist

- `Gains` is `float[8][8]` (`.h:391`). All indices are bounded by
  `o < OutChannels ≤ 8` (`.cpp:486`) and `i < NumChannels ≤ 8` (`.cpp:503`). No OOB.
- `InFrame = In + Frame * NumChannels` (`.cpp:590`) with `Frame < InData.NumFrames`,
  and `NumSamples = NumFrames * NumChannels` (`.cpp:513`).
- The output is guarded (`.cpp:515-518`): `if (OutData.AudioBuffer->Num() < NumSamples) return;`
- **`Consumed` is `uint8` with `1u << i` for `i ≤ 7`** (`.cpp:566`, `:573`, `:585`, `:648`) —
  bits 0-7 fit exactly, and the promotion to `int` in the `&` test is correct. ✅
- **The >8 case is not a bounds question, it is impossible:**
  `FMixerSubmix::ProcessAudio` guards
  `ensure(NumChannels != 0 && NumChannels <= AUDIO_MIXER_MAX_OUTPUT_CHANNELS)` at
  `AudioMixerSubmix.cpp:1351`, and `AUDIO_MIXER_MAX_OUTPUT_CHANNELS == 8`
  (`AudioMixer.h:70`). The `FMath::Clamp(…, 1, 8)` at `.cpp:503-504` is belt-and-braces.

**F-6.4a (minor, robustness).** Only the **output** buffer's size is checked (`.cpp:515`).
`InData.AudioBuffer->Num()` is never checked before `In + Frame * NumChannels` is
dereferenced. The engine guarantees `InputData.AudioBuffer = &ScratchBuffer` where
`ScratchBuffer = InAudioBuffer` (`AudioMixerSubmix.cpp:1907`), so it holds today — but the
guard is one-sided and should be `if (In->Num() < NumSamples || Out->Num() < NumSamples)`.

**F-6.4b (minor, correctness).** `bLfeActive` (`.cpp:581-582`) tests
`Gains[0][ChLFE] != 0.0f || Gains[1][ChLFE] != 0.0f` **without regard to `OutChannels`**, and
the LFE branch then unconditionally writes `OutFrame[0]` and `OutFrame[1]` (`.cpp:635-636`).
On a mono fold (`OutChannels == 1`) the LFE leaks into `OutFrame[1]`, a channel the fold has
already retired. Should be `&& (OutChannels > 1 ? Gains[1][ChLFE] : Gains[0][ChLFE]) != 0.0f`.

### 6.5 HARD BUG — the ITD delay ring reads one full ring stale, and interpolates backwards

`GNSpatialDownmix.h:287-300`:
```cpp
	inline float Delayed(int32 Pair, float In, float DelaySamples)
	{
		const int32 Whole = FMath::Clamp(FMath::FloorToInt(DelaySamples), 0, DelayRingSize - 2);
		const float Frac  = FMath::Clamp(DelaySamples - static_cast<float>(Whole), 0.0f, 1.0f);

		const int32 Read   = (DelayWrite[Pair] - Whole) & DelayRingMask;
		const float Newer  = DelayRing[Pair][Read];
		const float Older  = DelayRing[Pair][(Read - 1) & DelayRingMask];

		DelayRing[Pair][DelayWrite[Pair]] = In;
		DelayWrite[Pair] = (DelayWrite[Pair] + 1) & DelayRingMask;

		return Newer + (Older - Newer) * Frac;
	}
```

**The read happens at the write cursor, before the write lands.** Let `W = DelayWrite` on entry.
Slot `W` was last written 64 samples ago; slot `W-1` 63 samples ago; … slot `W-k`, `64-k`
samples ago. So:
- `Newer = DelayRing[W - Whole]` has age `64 - Whole`
- `Older = DelayRing[W - Whole - 1]` has age `63 - Whole` — i.e. `Older` is **one sample
  NEWER than `Newer`**, and the lerp blends **backwards in time**.
- Total delay = `64 - floor(d) + frac`. A requested `d` of 16.8 samples (0.35 ms ITD at
  48 kHz) is delivered as `64 - 16 + 0.8 = 48.8` samples = **1.02 ms**, an error of
  **+0.67 ms**, i.e. ~2× the intended maximum, and the *sign* is inverted for the left-side
  pair: the left source is given **less** delay to the right ear than to the left, which
  partially cancels the ITD it was built to create.

**F-6.5a.** The header's own justification is wrong (`.h:282-286`): *"Read happens BEFORE
write, so `DelayWrite[Pair]` still points at the oldest sample and `DelayWrite[Pair] - 1` is
the newest: a delay of 0 returns the current sample."* `DelayWrite[Pair]` points at the
**oldest** slot, and a delay of 0 returns the sample from **64 samples ago**, not the current
one. The names `Newer`/`Older` are backwards.

**Fix:** write first, then advance, then read:
```cpp
		DelayRing[Pair][DelayWrite[Pair]] = In;
		DelayWrite[Pair] = (DelayWrite[Pair] + 1) & DelayRingMask;
		const int32 Read  = (DelayWrite[Pair] - Whole) & DelayRingMask;
		const float Newer = DelayRing[Pair][Read];
		const float Older = DelayRing[Pair][(Read - 1) & DelayRingMask];
		return Newer + (Older - Newer) * Frac;
```

### 6.6 HARD BUG — both far ears share one head-shadow filter state

`GNSpatialDownmix.cpp:612-619`:
```cpp
				const float FarLeft = Dsp.LowPass(
					Dsp.FarShelfState[p],
					Dsp.Delayed(p, InFrame[LeftCh]  * Gains[1][LeftCh],  PairItdSamples[p]),
					ShelfCoefficient);
				const float FarRight = Dsp.LowPass(
					Dsp.FarShelfState[p],                                  // ← same state
					Dsp.Delayed(p, InFrame[RightCh] * Gains[0][RightCh], PairItdSamples[p]),
					ShelfCoefficient);
```

`FGNSpatialDspState::FarShelfState` is `float[NumPairs]` (`GNSpatialDownmix.h:259`) — **one
pole per pair, not per ear.** Both far-ear signals are filtered by the *same* one-pole state
sequentially, once per frame, so the state alternates between two different signals every
sample. The result is not a head shadow on either ear; it is a single filter on their
alternating sum, and the 1600 Hz corner documented at `.h:345-352` does not exist on either
output.

**Fix:** `float FarShelfState[NumPairs][2]` (or `[NumPairs*2]`), indexed `[p][0]` for the
far-left leg and `[p][1]` for the far-right leg; update `Reset()` (`.h:264-276`) to match.

### 6.7 The LFE one-pole state is reset exactly once, never on a mode change

`Dsp.Reset()` is called from **one place only** — `Init` (`.cpp:409`). `EnsureConfiguration`
(`.cpp:469-493`) rebuilds `Gains`, `LfeCoefficient`, `ShelfCoefficient` and `PairItdSamples`
when the width or the settings revision changes, and **touches no DSP state**:
```cpp
	CachedSubmixChannels = SubmixChannels;
	CachedDeviceChannels = DeviceChannels;
	CachedRevision       = Revision;      // ← no Dsp.Reset()
```

So a device hot-swap (the exact case `AudioMixerSubmix.cpp:1340` exists for) or a
`SetGNSpatialOutputMode` mid-game leaves `Dsp.LfeState` (`.h:262`), `Dsp.FarShelfState[3]`
(`.h:259`) and all three delay rings (`.h:255-256`) holding the pre-transition values. It
decays rather than sticking, so the symptom is a one-shot click on the first folded block,
not a runaway — but it is a real unreset filter state across a mode change, and the
`-10 dB` LFE bus makes it exactly the band where a click is most audible.

**Fix:** call `Dsp.Reset()` inside `EnsureConfiguration` on the rebuild path (before the
`Cached*` writes), or zero `Dsp.LfeState` / `FarShelfState` / `DelayWrite` at minimum.

### 6.8 The one-pole coefficient formula is correct; the stated error bars are conservative

`GNPrivate::OnePoleCoefficient` (`.cpp:108-111`) `A = exp(-2π·f/SR)`. For a one-pole with
pole `p`, the −3 dB point is `f3d = (SR/π)·asin((1-p)/(1+p))`. Computed:
- **120 Hz / 48 kHz:** `f3d = 120.000 Hz` → error **+0.001 %** (claimed ≤ 0.07 % ✅ honest)
- **1600 Hz / 48 kHz:** `f3d = 1603.7 Hz` → error **+0.23 %** (claimed ≤ 0.15 %, so
  **slightly optimistic** — a cosmetic over-claim in a doc comment, not a code defect)

Both `LowPass` (`.h:311-315`) and the coefficient helper (`.cpp:104-107`) repeat the claim.
The formula is right; one number in the commentary is off by 0.08 points. No action needed
beyond not asserting the tighter bound.

### 6.9 Thread-safety and lifetime — acceptable, inherited from the engine

- `TAtomic<uint8/float/uint32>` (`.cpp:69-73`) for the four cross-thread tunables is the
  right primitive; `TAtomic` requires trivial types (`Templates/Atomic.h:539`) and all four
  are ✅.
- `FCriticalSection SettingsCritSect` guards `SettingsCopy` on the game thread
  (`.cpp:673`, `:680`, `:693`), mirroring the engine's own
  `EFFECT_PRESET_METHODS` pattern (`SoundEffectBase.h:68-69`).
- The `ChannelMapCache` read from the audio thread (via `Get2DChannelMap`,
  `AudioMixerChannelMaps.cpp:12`) is the engine's own pattern — `AudioMixerSourceManager.cpp:3876`
  does the identical thing on the same thread. **Not a project-specific hazard.**
  `UNVERIFIED`: whether `InitializeChannelMaps` (`:120-145`) can run concurrently with an
  audio-thread read. It cannot in practice (it is called from `InitializeChannelAzimuthMap`
  at device setup), but I did not trace every caller.
- `NewObject<UGNSpatialDownmixEffect>(GetTransientPackage())` (`.cpp:788`) is GC-reachable
  only via the master submix's effect chain / `USoundEffectPreset::Instances`. It is not
  rooted by a UPROPERTY. If the chain drops its reference before a GC pass, the preset is
  collected and the effect stops updating. **UNVERIFIED** — I did not trace
  `FMixerDevice::AddMasterSubmixEffect` (`AudioMixerDevice.cpp:2167`) for rooting. The engine
  itself holds a raw `FSoundEffectSubmixPtr` and a `ParentPresetUniqueId`, not a strong
  UPROPERTY, so this is an engine-wide pattern, but it is the one lifetime question I could
  not close from source alone.

---

## 7. Summary of findings

### 7.1 Compile-blocking
**None.** Every include resolves, every declared entity has a definition, all reflection
macros are correct, `GRANDPANIGHT_API` matches the siblings, and all seven preset virtuals at
`SoundEffectPreset.h:32-38` are overridden with matching signatures.

### 7.2 Defects, ranked

| # | Severity | Finding | Location |
|---|---|---|---|
| D-1 | **FATAL** | `IsBypass` is provably always true ⇒ the effect is a permanent `memcpy`; `.cpp:531-659` is unreachable; `BuildMatrix` is never called; the binaural branch, the LFE fold, and the 7.1 branch never execute | `.cpp:182`, `:525-529`; proof §0.2, §2.1 |
| D-2 | **FATAL** | Dead code: zero external references anywhere in `Source/`, `Config/`, `Plugins/`, `Content/`; files untracked; never built | §3.1 |
| D-3 | **HIGH** | Engine channel map read with the wrong stride and order (`Block[o*8+i]` instead of `Block[i*Out+o]`) ⇒ every non-LFE, non-Centre channel is silently routed to the wrong speaker; the validation loop validates the wrong cells | `.cpp:246`, `:267`; §6.1 |
| D-4 | **HIGH** | ITD delay ring reads one full ring (64 samples ≈ 1.33 ms) stale and interpolates backwards ⇒ ~2× the intended delay, wrong sign of error | `.h:287-300`; §6.5 |
| D-5 | **HIGH** | Both far ears share one head-shadow one-pole state ⇒ the documented 1600 Hz shadow does not exist on either output | `.cpp:612-619`, `.h:259`; §6.6 |
| D-6 | MEDIUM | LFE filter/rings never reset on a mode or width change ⇒ click on the first folded block after a hot-swap | `.cpp:469-493`; §6.7 |
| D-7 | MEDIUM | `EngineMap.Num() >= Out*Stride` uses the wrong length ⇒ `In=2, Out=8` silently degrades to identity | `.cpp:232`; §6.1 |
| D-8 | MEDIUM | Fabricated citation: `FSubmixEffectStereoToQuad` / `SubmixEffectStereoToQuad.cpp:24` does not exist in 5.8.3 | `.h:27-28`, `.cpp:465`; §1.2a |
| D-9 | LOW | `RemoveSubmixEffect` removes **one** instance, not every instance (`return` after the first match) | `.cpp:830-831` vs `AudioMixerSubmix.cpp:783` |
| D-10 | LOW | Double-attach dedupe attributed to the wrong mechanism; the engine *does* dedupe, and the module defeats it only by minting a new object per call | `.h:512-514` vs `AudioMixerSubmix.cpp:734-745` |
| D-11 | LOW | Input buffer size is never checked; only the output is | `.cpp:511-518`; §6.4a |
| D-12 | LOW | `bLfeActive` ignores `OutChannels`; LFE leaks into a retired channel on a mono fold | `.cpp:581-582`, `:635-636`; §6.4b |
| D-13 | LOW | Header count is wrong: "the generic path emits `Out*8`" — it emits `In*Out`; `EngineMapCacheFloats` justification is wrong even though 64 is a safe over-size | `.h:157-158`, `.cpp:206` |
| D-14 | LOW | `DescribeGNSpatialOutputState` hardcodes `submix<=8`, so it prints `bypass=yes` in every configuration — a permanently wrong diagnostic | `.cpp:861-863` |
| D-15 | TRIVIAL | `SignalProcessing` unlisted in `GrandpaNight.Build.cs` though two `DSP/` headers are included; `DSP/Dsp.h` is included and entirely unused | `Build.cs`, `.h:85`, `.cpp:12` |
| D-16 | TRIVIAL | `.h:426-428` says "the four virtuals" and then lists five; seven are actually overridden | `.h:426-428` |
| D-17 | TRIVIAL | `1600 Hz` −3 dB error stated as 0.15 %, actual 0.23 % | `.h:306-309`, `.cpp:104-107` |

---

## 8. VERDICT: `WRONG-SEAM-REJECT`

The module is well-researched, unusually well-cited, compile-clean, allocation-clean, and
deterministic. It is also **a permanent no-op with two silent DSP bugs in the branch that
never runs.** Rejecting the seam is the whole finding: `GNSpatialDownmix.h:55-72` correctly
proves a submix effect cannot change buffer width, and then `.cpp:531-659` implements the
fold there anyway. Fixing D-3/D-4/D-5/D-6 would produce a *well-written permanent `memcpy`*.

**Do not patch this into existence.** Delete both files and use the seams below.

### 8.1 The correct seam — for what the project actually needs

**A binaural headphone fold. 5.1.4 → 2.0.**

The project already has this asset: `Audio\Rendered\` contains four folds —
**7.1 (8 ch), 5.1 (6 ch), 2.0 (2 ch), binaural (2 ch)**, all 48 kHz / 16-bit, all −4.00 dBTP
(`README.md:728`, `docs/topic/audio-and-music.md:104`). **The correct deliverable is a
settings row that selects among those four pre-rendered masters, not a runtime DSP pass.**
Runtime is the wrong layer because:

- `USoundEffectSubmixPreset` / `USoundEffectSubmix` — `Engine/Classes/Sound/SoundEffectSubmix.h:25` / `:85`;
  the only per-block virtual is `FSoundEffectSubmix::OnProcessAudio` at `:120`, non-virtual
  `ProcessAudio` at `:130`, and `GetDesiredInputChannelCountOverride` at `:114-117` is the
  **only** width hook, and it hands the engine the job
  (`AudioMixerSubmix.cpp:1925-1934`) while the output width stays `NumChannels` (`:1911`).
- `USoundEffectSourcePreset` / `FSoundEffectSource` — `Engine/Classes/Sound/SoundEffectSource.h:146`
  takes a bare pre-sized `float*`; the caller memcpy's `NumSamples` back
  (`AudioMixerSourceManager.cpp:3535`). **Identical lock.** Not a workaround.
- The device fold is the OS's job: `Runtime/Windows/AudioMixerXAudio2/Private/AudioMixerPlatformXAudio2.cpp:621`
  — `OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8)`, with
  **no cvar, no ini key, no property** on that path (`docs/topic/audio-and-music.md:33`).

**If a per-device runtime fold is still wanted**, the only correct in-engine seam is the
**per-source channel map**, and it must be reached through the mixer, not through a UObject:

| What | Exact seam |
|---|---|
| 2D source → device fold | `Audio::FMixerDevice::Get2DChannelMap(bIsVorbis, NumSourceChannels, NumOutputChannels, bIsCenterChannelOnly, Out)` — declared `AudioMixer/Public/AudioMixerDevice.h:274-275` (`AUDIOMIXER_API`), defined `AudioMixer/Private/AudioMixerChannelMaps.cpp:37`; the engine's own call site is `AudioMixer/Private/AudioMixerSourceManager.cpp:3876` |
| 3D source → device map | `Audio::FMixerDevice::Get3DChannelMap(...)` — `AudioMixerDevice.cpp:2983`; engine call sites `AudioMixerSource.cpp:2064`, `:2219` |
| Table source | `Audio::Create2DChannelMap(const FChannelMapParams&, TArray<float>&)` — `SignalProcessing/Public/DSP/ChannelMap.h` (declared), `SignalProcessing/Private/ChannelMap.cpp:400` (defined); `FChannelMapParams::Order` at `ChannelMap.h:16-45`; the Ac-3 tables at `ChannelMap.cpp:10-31` |
| **Read the map correctly** | `Audio::DownmixBuffer(NumSourceChannels, NumDestinationChannels, InBuffer, OutBuffer, Gains)` — `SignalProcessing/Public/DSP/BufferVectorOperations.h:125-128`, defined `BufferVectorOperations.cpp:1083-1105`. **`Gains[in * NumDestChannels + out]`** (`:1100`). This is the function to reuse instead of hand-rolling. |
| The fold API, if you must have one | `FMixerSubmix::DownmixBuffer(InChannels, InBuffer, OutChannels, OutNewBuffer)` — `AudioMixer/Public/AudioMixerSubmix.h:367` (`static AUDIOMIXER_API`), defined `AudioMixer/Private/AudioMixerSubmix.cpp:543-548`. Already invoked by the engine at `:1874` (AudioBus sends) and `:2138` (endpoints). |
| What the two genuine deviations would require, if kept | Ac-3 LFE drop: `SignalProcessing/Private/ChannelMap.cpp:17` (`ToMonoMatrix`) and `:29-30` (`ToStereoMatrix`) — both `0.0f` in the LowFrequency column. Centre at `0.707f` for a stereo fold: `:29-30`. Both are static tables; a project-local override means writing a `FMixerDevice` subclass, which the platform layer does not permit, **or** patching the two floats in REAPER — where the masters already live. |

**Bottom line for the main thread:** the two deviations the module wanted (LFE admitted at
−10 dB, centre un-ducked) are one-line edits to `ToStereoMatrix` in the REAPER fold that
already exists, or to a *copy* of that table applied in a place that is allowed to change
width. They are **not** worth a UObject, a `FSoundEffectSubmix` subclass, a `UBlueprintFunctionLibrary`,
a `UENUM`, a `USTRUCT`, and 1,400 lines. Delete `GNSpatialDownmix.h` and `GNSpatialDownmix.cpp`.

---

## 9. Verification ledger

| Claim | Method | Result |
|---|---|---|
| `USubmixEffect` / `FSubmixEffectKernel` absent | recursive grep, word-boundary, `Engine/Source` | ✅ absent |
| `FSubmixEffectStereoToQuad` absent | recursive grep, `Engine/Source` | ✅ absent — **module cites it twice** |
| Effect chain cannot change width | read `AudioMixerSubmix.cpp:1902-1961` | ✅ confirmed, 4 independent lines |
| Source effect chain cannot change width | read `AudioMixerSourceManager.cpp:3514-3537` | ✅ confirmed |
| Submix width == device width | read `AudioMixerSubmix.cpp:466`, `:1338-1341` | ✅ confirmed |
| `InData.NumChannels == InData.NumDeviceChannels` | read `AudioMixerSubmix.cpp:1563-1564`, `:1938` | ✅ **equality proven** |
| Sources folded to device width pre-master | read `AudioMixerSourceManager.cpp:803/813/3876`, `AudioMixerSource.cpp:2059/2214` | ✅ confirmed |
| `In == Out` ⇒ bypass always | arithmetic on §0.2 | ✅ **the module is inert** |
| Engine map is input-major stride `Out` | 2 independent consumers: `BufferVectorOperations.cpp:1100`, `:233-247` | ✅ **module's stride-8 read is wrong** |
| Producer agrees with consumers | read `ChannelMap.cpp:228-235` | ✅ engine self-consistent |
| Quad path is input-major | read `ChannelMap.cpp:319-359` | ✅ **module correct here** |
| Ac-3 LFE dropped / centre 0.707 | read `ChannelMap.cpp:10-31` | ✅ **module correct here** |
| Audio-thread scratch does not allocate | traced `TArray::operator=` → `CopyToEmpty` → `ReallocForCopy`, `Array.h:999-1004`, `:3131-3137`, `:3741-3749` | ✅ **module correct here** |
| Zero external call sites | grep `Source/`, `Config/`, `Plugins/`, `Content/` for 9 symbols | ✅ **zero** |
| Files never built | `git status --porcelain` → `??`; no `.gen.cpp`; no `UHT` line | ✅ untracked |
| Every engine line citation | 47 citations individually checked against source | 46 ✅, 1 ❌ (D-8) |
| `-3 dB` error bars | derived `f3d = (SR/π)·asin((1-p)/(1+p))` | +0.001 % @120 Hz ✅; +0.23 % @1600 Hz vs claimed 0.15 % (D-17) |
| `ChannelMapCache` audio-thread safety | traced `InitializeChannelAzimuthMap` callers | `UNVERIFIED` — not traced exhaustively |
| `UGNSpatialDownmixEffect` GC lifetime | `NewObject(GetTransientPackage())`, raw `FSoundEffectSubmixPtr` in the mixer | `UNVERIFIED` — `FMixerDevice::AddMasterSubmixEffect` rooting not traced |
| No build, no editor, no MCP, no UBT | obeyed | ✅ lane stayed read-only except this file |

**Files touched by this lane:** `Research/verify_wave2_downmix_module_2026-09-28.md` (this
file). No source file, no `Config/`, no `Content/`, no `git commit`/`push`, no
`UnrealEditor.exe`, no UBT, no MCP on `127.0.0.1:8000`.
