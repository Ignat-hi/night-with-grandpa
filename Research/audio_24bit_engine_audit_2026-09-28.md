# UE 5.8.3 — can it ingest 24-bit / 48 kHz? (lane A1 audit, 2026-09-28)

**Verdict: `NATIVE-24BIT-REJECTED` — the editor importer silently truncates 24-bit PCM to 16-bit.
Secondary: `FLOAT-PROCEDURAL-VIABLE`, but *not* through stock `USoundWaveProcedural`; it needs a
subclass that overrides `GetGeneratedPCMDataFormat()`.**

Engine root `C:\Users\Ignat\UE5.8\UE_5.8`, project `E:\GNight`. Every claim below carries a
`file:line` or a literal command result. Nothing here is inferred from documentation or memory.

---

## 1. WAV import path

| # | Fact | Citation |
|---|---|---|
| 1.1 | The editor sound factory is **not** in `UnrealEd/Private/Factories/`. It lives in the `AudioEditor` module: `Engine/Source/Editor/AudioEditor/Private/Factories/SoundFactory.cpp`, class `USoundFactory`. | `SoundFactory.cpp:173` `FactoryCreateBinary`, `:236` `CreateObject` |
| 1.2 | `.wav` is the only in-engine-parsed format; `aif/aiff/ogg/flac/opus/mp3` are only registered when `WITH_SNDFILE_IO` is 1. | `SoundFactory.cpp:152-161` |
| 1.3 | `WITH_SNDFILE_IO=1` on **Win64**: the Windows branch of the platform switch adds it. | `Engine/Source/Editor/AudioEditor/AudioEditor.Build.cs:97` (Win64/…, also `:111` Mac, `:125` Linux, `:130` else → 0) |
| 1.4 | **THE DECISION.** Anything whose `pBitsPerSample != 16` — or whose format tag is unknown — is routed into the libsndfile converter. | `SoundFactory.cpp:392` `if (*WaveInfo.pBitsPerSample != 16 \|\| !WaveInfo.IsFormatSupported())` |
| 1.5 | The converter target is hard-coded to 16-bit signed PCM. There is no setting, cvar or property to change it. | `SoundFile.h:58` `Default.Format = Audio::ESoundFileFormat::WAV \| Audio::ESoundFileFormat::PCM_SIGNED_16;` (inside `FSoundFileConvertFormat::CreateDefault()`, `SoundFile.h:55-64`) |
| 1.6 | The converter decodes to `float` and re-encodes — 24→float→16, so it is a *re-encode*, not a truncation. One truncation-and-dither step. | `SoundFileIO.cpp:91-92` `TArray<float> ProcessBuffer`, `:131-140` read+normalise, writer `Init`ed with `NewSoundFileDescription` built at `:71-77` |
| 1.7 | **The downconvert is silent.** No `Warn->Logf` in the `WITH_SNDFILE_IO` branch — the only check is a sample-count sanity `ensure`. | `SoundFactory.cpp:394-415`; the sole guard is `SoundFactory.cpp:410` `ensure(ConvertedNumSamples == OrigNumSamples);` |
| 1.8 | After conversion the factory *asserts* 16-bit unconditionally. A 24-bit file that somehow skipped conversion would assert here. | `SoundFactory.cpp:426` `check(*WaveInfo.pBitsPerSample == 16);` |
| 1.9 | Only on a platform with `WITH_SNDFILE_IO=0` is 24-bit *rejected with an error* instead of converted. Windows is not that platform. | `SoundFactory.cpp:418-422` `"Only 16 bit WAV source files are supported on this editor platform."` |
| 1.10 | `IsFormatSupported()` does **not** reject 24-bit on its own — it is a `wFormatTag` test only (PCM/ADPCM/DVI_ADPCM/IEEE_FLOAT/OODLE). The 24→16 loss is imposed by 1.4, not by this function. | `Audio.cpp:2216-2223` |
| 1.11 | `WAVE_FORMAT_EXTENSIBLE` (tag `0xFFFE`, which is what a true 24-bit file normally uses) is unwrapped to its subformat GUID before the tag test, and **rejected** if `wValidBitsPerSample` disagrees with `wBitsPerSample`. | `Audio.cpp:1785-1808` |
| 1.12 | **The PCM cook encoder also hard-writes 16 bits.** So even a hand-placed 16-bit `RawData` blob cannot become 24-bit at cook time. | `AudioFormatADPCM.cpp:158` `Format.wBitsPerSample = 16;` and `:156` `nBlockAlign = nChannels * sizeof(int16)` (namespace `LPCM::Encode`, `:149-172`) |
| 1.13 | `FSoundWaveRawPCMData` **does not exist in this install** — grep for it across all of `Engine/Source` returns 0 files. The brief's premise is wrong; the raw-PCM container is `FRawPCMDataBuffer` (mixer side) and `FSoundWaveRawPCMData` was replaced/renamed. | `rg`-equivalent `Select-String` over `Engine/Source` for `FSoundWaveRawPCMData` → *no output*; `AudioMixerSourceBuffer.h:19` `struct FRawPCMDataBuffer` |

**Answer to "what happens to a 24-bit `fmt ` chunk":** it is read fine (1.10, 1.11), then **silently
re-encoded to 16-bit by libsndfile** (1.4 → 1.5 → 1.7). No warning, no error, no user-visible
dialog. 8 bits of precision are destroyed on import.

---

## 2. Runtime format limit (decoded `USoundWave` audio)

| # | Fact | Citation |
|---|---|---|
| 2.1 | The *entire* runtime sample-format vocabulary is 4 enum values. There is no 24-bit, no 32-bit-int, nothing. | `AudioMixerTypes.h:8-17` `namespace EAudioMixerStreamDataFormat { enum Type { Unknown, Float, Int16, Unsupported }; }` |
| 2.2 | **The class that rejects anything else** is `FMixerSourceBuffer`'s procedural worker. If the format is not `Float`, it asserts it is `Int16`, then converts 16→float. | `AudioMixerSourceBuffer.cpp:322-325` `const EAudioMixerStreamDataFormat::Type FormatType = SoundWave->GetGeneratedPCMDataFormat(); if (FormatType != ...::Float) { check(FormatType == ...::Int16); }` |
| 2.3 | The Int16 → float conversion is `Audio::ArrayPcm16ToFloat`. | `AudioMixerSourceBuffer.cpp:337-338`; impl `AudioDerivedData.cpp:76` |
| 2.4 | The float branch writes the generator's bytes **straight into the float mix buffer** — zero conversion, zero loss. | `AudioMixerSourceBuffer.cpp:342-343` `GeneratePCMData((uint8*)ProceduralTaskData.AudioData, …)` / `NumSamplesWritten = NumBytesWritten / sizeof(float);` |
| 2.5 | The **asset** (non-procedural) path is hard-wired to int16 independently of 2.1: sample count is computed by dividing byte size by `sizeof(int16)`. | `AudioMixerSourceBuffer.cpp:373` `RawPCMDataBuffer.NumSamples = RawPCMDataBuffer.DataSize / sizeof(int16);` |
| 2.6 | The asset path's precache/realtime branches are int16 too, then converted. | `AudioMixerSourceBuffer.cpp:412` `NumSamples * sizeof(int16)`; `:429-430`, `:445` `ArrayPcm16ToFloat` |
| 2.7 | `USoundWave` itself never picks float. The base default is Int16, and the doc comment says the float route is mixer-only and deliberately bypasses conversion. | `SoundWave.h:1326` `virtual Audio::EAudioMixerStreamDataFormat::Type GetGeneratedPCMDataFormat() const { return Audio::EAudioMixerStreamDataFormat::Int16; }` — doc at `SoundWave.h:1320-1325` |
| 2.8 | The **only** float override in the engine is `USynthSound`. | `SynthComponent.h:56` `AUDIOMIXER_API virtual … GetGeneratedPCMDataFormat() const override;` → impl `SynthComponent.cpp:82-86` `return Audio::EAudioMixerStreamDataFormat::Float;` |
| 2.9 | `USoundWaveProcedural` does **not** override it — verified by exhaustive grep: the only two declarations in the engine are `SoundWave.h:1326` (USoundWave) and `SynthComponent.h:56` (USynthSound). So a stock procedural wave is Int16. | grep `GetGeneratedPCMDataFormat` → 2 declaration sites only |
| 2.10 | The mixer is 32-bit **float** end to end, so float in = full float precision out. | `AudioMixerSourceBuffer.h:158` `TArray<TSharedPtr<FAlignedFloatBuffer,…>> SourceVoiceBuffers;`; `:151` `SubmitBuffer(TSharedPtr<FAlignedFloatBuffer,…>)` |

**Net:** a 24-bit `USoundWave` asset is not representable. 16-bit int is the only asset format; the
only way to get more than 16 bits of source precision into the graph is the **procedural float**
branch at `AudioMixerSourceBuffer.cpp:340-344`.

---

## 3. Channels & the project's actual settings

| # | Fact | Citation |
|---|---|---|
| 3.1 | A `USoundWave` asset is hard-capped at **8 channels**. `SPEAKER_Count` is the 9th enumerator → 8 speakers. | `Audio/Engine: Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` (8 speakers, `SPEAKER_Count` at `:15`) |
| 3.2 | On import, >2 channels takes a deinterleave path that accepts **only 4, 6 or 8**; anything else is a hard error. | `SoundFactory.cpp:534-572` — `:534` (4), `:543` (6), `:554` (8), `:569-570` `Warn->Logf(ELogVerbosity::Error, TEXT("Wave file '%s' has unsupported number of channels %d"), …); return nullptr;` |
| 3.3 | Ambisonics files (`_ambix` / `_fuma` suffix) must be exactly 4 channels. | `SoundFactory.cpp:429-434` |
| 3.4 | `USoundWave::SetSampleRate` performs **no clamping** — any rate the file declares is stored verbatim. Sample rate is therefore *not* a 48 kHz risk; only bit depth is. | `SoundWave.cpp:1237-1248` (no `Clamp`, no range check) |
| 3.5 | `MaxChannels` is a **voice-count** cap, not a per-wave channel cap. | `AudioSettings.h:90` `int32 MaxChannels;` default `:93` `MaxChannels(32)`; used as voices at `AudioMixerDevice.cpp:1382` `TEXT("NumSources"), PlatformSettings.MaxChannels,` and `:2107-2113` `GetHighestMaxChannels()` |

### What the project sets (`E:\GNight\Config\DefaultEngine.ini`)

| Setting | Value | Line |
|---|---|---|
| `AudioSampleRate` | `48000` | `:23` |
| `AudioCallbackBufferFrameSize` | `1024` | `:24` |
| `AudioNumBuffersToEnqueue` | `1` | `:25` |
| `AudioMaxChannels` | `32` | `:26` |
| `AudioNumSourceWorkers` | `4` | `:27` |
| `SpatializationPlugin` | `Resonance Audio` | `:28` |
| `ReverbPlugin` | `Resonance Audio` | `:30` |
| `[/script/Engine.AudioSettings] MaxChannels` | `96` | `:599` |
| `[/script/Engine.AudioSettings] DefaultAudioCompressionType` | `PCM` | `:649` |
| `[/script/AudioMixer.AudioMixerSettings] AudioMixerSampleRate` | `48000` | `:653` |
| `AudioMixerCallbackBufferFrameSize` | `256` | `:654` |
| `AudioMixerMaxChannels` | `96` | `:655` |
| `bAllowAudioMixer` | `1` | `:656` |

No `Spatialization`/`Audio2D` key beyond `:28`/`:650` (`bAllowCenterChannel3DPanning=True`).
Project rate is 48 kHz everywhere, and `bAllowAudioMixer=1`, so the mixer float path is live.

---

## 4. The float escape hatch — `USoundWaveProcedural`

**It is byte-oriented, not `TArray<float>`. This is the single most important correction to the
task brief.**

| # | Fact | Citation |
|---|---|---|
| 4.1 | The queue is `TQueue<TArray<uint8>>` — raw bytes. | `SoundWaveProcedural.h:33` `TQueue<TArray<uint8>> QueuedAudio;` |
| 4.2 | Public push API is `void QueueAudio(const uint8* AudioData, const int32 BufferSize)` — **no `TArray<float>` overload exists anywhere in the class.** | `SoundWaveProcedural.h:84` |
| 4.3 | **Copy semantics: deep copy, caller keeps ownership.** It `AddUninitialized` + `Memcpy` into a fresh `TArray<uint8>` and `MoveTemp`s *that* into the queue. The caller's buffer is not retained, not aliased, and may be freed on return. | `SoundWaveProcedural.cpp:40-43` |
| 4.4 | The byte size must be a whole multiple of the sample size, enforced with `ensure`; a non-multiple is **dropped on the floor silently**. | `SoundWaveProcedural.cpp:35-38` `if (BufferSize == 0 \|\| !ensure((BufferSize % SampleByteSize) == 0)) { return; }` |
| 4.5 | **`SampleByteSize` is derived, not chosen by the caller** — 2 for Int16, 4 for Float, read from `GetGeneratedPCMDataFormat()`. Since `USoundWaveProcedural` inherits Int16 (2.9), a stock instance hard-rejects float-width buffers. | `SoundWaveProcedural.cpp:32-33` and `:68-69` `SampleByteSize = (Format == …Int16) ? 2 : 4;`; field declared public at `SoundWaveProcedural.h:96` |
| 4.6 | The alternative fill path is `virtual int32 OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples)` — also `uint8`, also byte-typed. | `SoundWaveProcedural.h:81`; impl call at `SoundWaveProcedural.cpp:82` |
| 4.7 | Interleaving: the mixer sizes the request as `NumChannels * NumSamples * sizeof(int16)`, so `GeneratePCMData` must be fed `NumChannels` interleaved samples per frame, and its return value is a **total-sample** count (bytes ÷ sample size). | `AudioMixerSourceBuffer.cpp:327` `ByteSize = NumChannels * ProceduralTaskData.NumSamples * sizeof(int16);`, `:336` `NumSamplesWritten = NumBytesWritten / sizeof(int16);` |
| 4.8 | For mono (this project's only procedural use) interleaving is moot. | `GNVoiceSubsystem.cpp:571` `ActiveWave->NumChannels = 1;` |
| 4.9 | Underflow is *not* a stall: it writes `NumBufferUnderrunSamples` zeroed samples and returns that count. | `SoundWaveProcedural.cpp:127-130`; `NumBufferUnderrunSamples = 512` at `:17` |
| 4.10 | A hard `check` in the render thread: `check(SamplesToGenerate >= NumBufferUnderrunSamples)` — lowering `NumBufferUnderrunSamples` above `NumSamplesToGeneratePerCallback` crashes. | `SoundWaveProcedural.cpp:74`; buffer size `1024` at `SoundWaveProcedural.h:21` |
| 4.11 | No compressed data, no cook, nothing is written to disk. `GetCompressedData` returns `nullptr`; `InitAudioResource(FByteBulkData&)` is `check(false)`. | `SoundWaveProcedural.cpp:174-178`, `:195-199` |

**Can it carry 24-bit-precision-as-float at 48 kHz? Yes, conditionally.** The mixer is float
(2.10) and the float branch copies bytes in with no conversion (2.4). A 24-bit source converted
once to `float` and delivered through 2.4 retains 24-bit precision; delivering the same data
through the Int16 branch destroys it at `ArrayPcm16ToFloat`. But `USoundWaveProcedural` will
*not* take the float branch without an override (4.5, 2.9).

---

## 5. Raw asset path & the project's audio on disk

| Fact | Result |
|---|---|
| `.wav` (or any audio file) shipped under `E:\GNight\Content\` | **ZERO.** `Get-ChildItem Content -Recurse -Include *.wav,*.aif,*.aiff,*.ogg,*.flac,*.opus,*.mp3` → empty. |
| `.uasset` under `E:\GNight\Content\` | **225** (the project doc's "72" is stale; noted, not my lane to fix). |
| `E:\GNight\Audio\Voice` | 44 `.wav`, all `tag=1 ch=1 sr=48000 bits=16` (header-read, e.g. `grandma_01_en.wav`, 299420 bytes). |
| `E:\GNight\Audio\Generated` | 49 `.wav`, all `tag=1 ch=1 sr=48000 bits=16` (e.g. `Bucket_Drop.wav`, 74924 bytes). |
| `E:\GNight\Audio\Music` | 12 `.wav`, all **`bits=24`**, `ch=2 sr=48000 tag=1` (e.g. `CS_INTRO_Arrival.wav`, 17280044 bytes). |
| `E:\GNight\Audio\Music\PCM16` | 12 `.wav`, all `bits=16`, `ch=2 sr=48000` (e.g. `CS_INTRO_Arrival.wav`, 11520044 bytes). |

`ingest_audio.py` (`E:\GNight\_staging\build\ingest_audio.py`) — what it does about format:

| Line(s) | Behaviour |
|---|---|
| `:92-94` | Source preference is declared: `Audio/Generated` (16-bit), `Audio/Music/PCM16` (16-bit), fallback `Audio/Music` (**24-bit, "engine-converted"**). |
| `:96-99` | It states the engine reason itself and cites it: *"USoundFactory hard-requires 16 bits and reaches 24-bit only through libsndfile: `check(*WaveInfo.pBitsPerSample == 16)` at SoundFactory.cpp:426, with the conversion at :392-415 inside `#if WITH_SNDFILE_IO` (:394)."* — **this citation is correct; I re-verified both lines.** |
| `:134`, `:269` | Hard-codes `TARGET_SR = 48000`; a non-48 kHz file is a REFUSE. |
| `:135-140`, `:602-606` | Hard-codes 1 or 2 channels only. |
| `:592-597` | `validate()` accepts `wFormatTag in (1, 0xFFFE)` and `bits in (16, 24)`. It **accepts 24** and lets the engine convert. |
| `:405-440` | `read_wav_samples()` reads 16- and **24-bit** payloads correctly (`:432-436` manual 3-byte LE→int32 → `/8388608.0`). Measurement is full 24-bit-precision; only the *import* loses bits. |
| `:451` | Full-scale reference is bit-depth aware (`0.9999695` for 24-bit). |
| `:560-580` | `pick_source()` prefers PCM16 and, when forced onto a 24-bit master, returns the note *"the importer will convert through libsndfile"*. |
| `:264-266` | Sets **no** bit-depth-relevant importer option — because none exists (§1.5). It sets only `SoundAssetCompressionType` (PCM / OPUS) and `CompressionQuality`, both of which are *codec/quality* knobs, orthogonal to source bit depth. |

**The script's line 98-99 is the correct, already-published answer to this whole task.** It was
found independently and it is accurate.

The voice runtime path is **also** 16-bit-locked, by choice:
`GNVoiceSubsystem.cpp:146-149` `if (Bits != 16) { return Fail(… "only 16-bit PCM is supported" …); }`,
and `GNVoiceSubsystem.cpp:573` `Duration = Pcm.Num() / (2.0f * SampleRate)` — the `2.0f` is a
hard-coded 2-bytes-per-sample, so widening the format requires changing this line too.

---

## 6. Verdict

### `NATIVE-24BIT-REJECTED`

A 24-bit `fmt ` PCM chunk is **not rejected with an error on Win64** — it is **silently truncated to
16 bits by a libsndfile re-encode** at import time, and re-truncated by the cook-side LPCM encoder
regardless.

- Gate: `SoundFactory.cpp:392` — `*WaveInfo.pBitsPerSample != 16` diverts to the converter.
- Conversion target is hard-wired: `SoundFile.h:58` — `WAV | PCM_SIGNED_16`, no override exists.
- It is silent: `SoundFactory.cpp:394-415` contains no warning; the only guard is the sample-count
  `ensure` at `:410`.
- The factory then asserts the result: `SoundFactory.cpp:426` — `check(*WaveInfo.pBitsPerSample == 16);`
- Even a bypassed import cannot survive the cook: `AudioFormatADPCM.cpp:158` — `Format.wBitsPerSample = 16;`
- There is **no** 24-bit representation in the runtime vocabulary at all:
  `AudioMixerTypes.h:8-17` has exactly `{Unknown, Float, Int16, Unsupported}`, and
  `AudioMixerSourceBuffer.cpp:325` `check(FormatType == EAudioMixerStreamDataFormat::Int16);` is the
  line that would fire on any attempt to introduce one.

**Plain statement: importing a 24-bit/48 kHz WAV into this project as a `USoundWave` asset destroys
8 bits of dynamic range without telling anyone. There is no editor flag, cvar, import option or
project setting that prevents it.**

### `FLOAT-PROCEDURAL-VIABLE`

Viable, but **not** with the stock class. `USoundWaveProcedural` inherits the Int16 default from
`USoundWave` (`SoundWave.h:1326`) and never overrides it — the sole float override in the engine is
`USynthSound` (`SynthComponent.h:56` / `SynthComponent.cpp:82-86`). Getting 24-bit-as-float
through the procedural path therefore **requires new code**: a subclass that overrides
`GetGeneratedPCMDataFormat()` to return `Audio::EAudioMixerStreamDataFormat::Float`, which makes
`SampleByteSize` become 4 (`SoundWaveProcedural.cpp:33`) and routes the mixer to the no-conversion
branch (`AudioMixerSourceBuffer.cpp:340-344`) writing straight into `FAlignedFloatBuffer` float
audio.

---

## 7. Patch shape for a 24-bit → float `USoundWaveProcedural` ingestion path

Engine types and functions involved, all verified above:

| Layer | Type / function | Where |
|---|---|---|
| Container parse | `FWaveModInfo::ReadWaveInfo` → `pBitsPerSample`, `pChannels`, `pSamplesPerSec`, `pFormatTag`, `SampleDataStart/End` | `Audio.h:936-948`, `Audio.cpp:1739-1808` |
| Sample decode | manual 24-bit LE → int32 → float (`/8388608.0f`), or `Audio::SoundFileUtils` | project-side; the working reference is `ingest_audio.py:432-436` |
| Carrier | `USoundWaveProcedural` (byte FIFO) | `SoundWaveProcedural.h:27-97` |
| **Format switch (the required change)** | `GetGeneratedPCMDataFormat()` → return `Float` | override target `SoundWave.h:1326`; precedent `SynthComponent.h:56` |
| Fill | `QueueAudio(const uint8* /*float32 LE*/, Bytes)` with `Bytes % 4 == 0` | `SoundWaveProcedural.h:84`, contract `:35`, copy `:40-43` |
| Mixer hand-off | `FMixerSourceBuffer::AudioProceduralWorker` float branch | `AudioMixerSourceBuffer.cpp:340-344` |

**Files to touch (three; the third is the audio-free one):**

1. **`Source/GrandpaNight/GNFloatSoundWave.h` (new, ~20 lines).**
   `class UGNFloatSoundWave : public USoundWaveProcedural` with exactly one override:
   ```cpp
   virtual Audio::EAudioMixerStreamDataFormat::Type GetGeneratedPCMDataFormat() const override
   { return Audio::EAudioMixerStreamDataFormat::Float; }
   ```
   Nothing else. This is the whole engine-facing change; it mirrors `USynthSound`
   (`SynthComponent.h:45-56`) without dragging in `USynthComponent`.

2. **`Source/GrandpaNight/GNVoiceSubsystem.cpp` (extend, do not rewrite).**
   - `ParseWav` (`:73-154`): replace the `Bits != 16` refusal at `:146-149` with a 16/24/32-float
     accept, and on 24-bit run the 3-byte→int32→float widening (mirror `ingest_audio.py:432-436`).
   - `LoadPcmFromDisk` (`:448-463`) return type becomes `TArray<float>`.
   - `PlayLine` (`:569-576`): swap `NewObject<USoundWaveProcedural>` → `NewObject<UGNFloatSoundWave>`;
     `QueueAudio((const uint8*)Pcm.GetData(), Pcm.Num() * sizeof(float))`; and the hard-coded `2.0f`
     at `:573` becomes `4.0f`.

3. **`Source/GrandpaNight/GrandpaNight.Build.cs` (additive).**
   Add `"AudioMixer"` to `PublicDependencyModuleNames` — `USoundWaveProcedural` lives in `Engine`
   but the float format enum comes from `AudioMixerCore` (`AudioMixerTypes.h:8`) and is already
   reachable through `Engine`'s public headers, so this is only needed if the enum is named
   directly. **Verify before adding.**

**Consequences that must be accepted, not discovered later:**

- **A/B no longer holds.** `Audio/Music/PCM16/` (16-bit, 12 files) exists precisely so disk-loaded
  and asset-loaded audio are "sample-for-sample identical" (`ingest_audio.py:100-102`). Converting
  the 12 24-bit masters in `Audio/Music/` to float breaks that symmetry — those two lanes will
  differ by the 16-bit quantisation step. That is a *deliberate* fidelity gain, but it must be
  decided, and the note at `ingest_audio.py:100-102` updated in the same change.
- **True-peak / loudness tables are no longer comparable.** `ingest_audio.py:451` computes
  full-scale against 24-bit. Float delivery raises the ceiling by ~48 dB, so every
  `dBFS`/`dBTP` figure measured against the 16-bit lane needs re-measuring before it can be quoted
  next to a float-lane figure.
- **Memory.** Float is 2× the bytes of 16-bit for the same duration. 12 music files at ~24 MB
  24-bit-on-disk is ~48 MB as float32; the 44 voice lines go from ~11 MB to ~22 MB total.
- **Cook.** This path ships nothing: `HasCompressedData` returns false (`SoundWaveProcedural.cpp:164-167`),
  `GetCompressedData` returns `nullptr` (`:174-178`). All 44 lines and any float-streamed cue must
  therefore be **loaded from disk at runtime**, exactly as they are today. Any float audio that
  must be *inside the pak* cannot use this path — it would need `bAllowPCMBufferGen=True`
  (already set, `DefaultEngine.ini:598`) plus a different carrier. `UNVERIFIED`: the interaction of
  `bAllowPCMBufferGen` with a float-format procedural wave was not traced and is not claimed here.
