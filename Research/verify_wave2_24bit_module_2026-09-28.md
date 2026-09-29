# W6 verification — `GNAudio24` module + `audio_24bit_engine_audit` (2026-09-28)

**Lane W6, code review, read-only.** One file written: this one. No source file touched, no
`UnrealEditor.exe`, no UBT, no MCP. Every engine API was opened in
`C:\Users\Ignat\UE5.8\UE_5.8` before being called correct. Unverifiable items are marked
`UNVERIFIED`.

## Verdicts, up front

| Subject | Verdict |
|---|---|
| `GNAudio24.h` / `.cpp` | **`DEAD-CODE-REJECT`** — the C++ is *correct* (including the 24-bit sign extension) and it compiles-plausibly, but it is a **parallel second WAV parser with zero call sites anywhere in the repository** |
| `Research/audio_24bit_engine_audit_2026-09-28.md` | **ACCEPT with 3 minor corrections** — every `file:line` resolves to what is claimed; both verdicts are supported; three sentences overreach |

---

# Subject 1 — `Source/GrandpaNight/GNAudio24.h` (163 lines) / `.cpp` (559 lines)

## 1.1 Compile plausibility — PASS, with one fragility worth recording

| Check | Result | Evidence |
|---|---|---|
| `CoreMinimal.h` | resolves | — |
| `Subsystems/GameInstanceSubsystem.h` | resolves | — |
| `Sound/SoundWaveProcedural.h` | resolves | exists, `Engine/Classes/Sound/SoundWaveProcedural.h` |
| `AudioMixerTypes.h` | resolves **only by transitive luck** | file is `Runtime/AudioMixerCore/Public/AudioMixerTypes.h:8-17`; `AudioMixerCore` is **absent** from `GrandpaNight.Build.cs:12-67`; it resolves because `Engine.Build.cs:23` lists `AudioMixerCore` in `PublicIncludePathModuleNames` and the project has `Engine` as a **public** dep (`GrandpaNight.Build.cs:17`) |
| `GNAudioDirector.h` → `LogGNLog` | resolves | `GNAudioDirector.h:97` `DECLARE_LOG_CATEGORY_EXTERN(LogGNLog, Log, All);`, defined `GNAudioDirector.cpp:24` — same module, links |
| `AudioDefines.h` → `MAX_AUDIOCHANNELS` | resolves, same transitive route | `Runtime/AudioMixerCore/Public/AudioDefines.h:10` `#define MAX_AUDIOCHANNELS 64` — **the `AudioDefines.h:10` citation in `GNAudio24.h:139` and `GNAudio24.cpp:464` is correct** |
| `Misc/App.h` → `FApp::CanEverRenderAudio` | resolves | `Core/Public/Misc/App.h:431` `FORCEINLINE static bool CanEverRenderAudio()` |
| `Misc/FileHelper.h`, `Misc/Paths.h` | resolve | — |
| `UE_ARRAY_COUNT` | resolves | `Core/Public/Templates/UnrealTemplate.h:222` |
| `FMath::IsFinite` / `FMath::IsNearlyEqual` / `FMath::Clamp` | resolve | `Core/Public/Math/UnrealMathUtility.h` |
| `FMemory::Memcpy` | resolves | — |

**Declarations vs definitions — all paired:**

| Declared | Defined | Note |
|---|---|---|
| `FGNWaveReader::ReadHeader` `GNAudio24.h:67` | `GNAudio24.cpp:319` | ✓ |
| `FGNWaveReader::ReadInterleavedFloats` `GNAudio24.h:74` | `GNAudio24.cpp:332` | ✓ |
| `UGNFloatProceduralWave` ctor `GNAudio24.h:93` | `GNAudio24.cpp:436` | ✓ |
| `UGNFloatProceduralWave::GetGeneratedPCMDataFormat` `GNAudio24.h:95` | `GNAudio24.cpp:441` | ✓ |
| `UGNAudio24Subsystem::Deinitialize` `GNAudio24.h:110` | `GNAudio24.cpp:454` | ✓ |
| `GetGNEngineMaxChannels` `GNAudio24.h:145` | `GNAudio24.cpp:462` | ✓ |
| `IsHighPrecisionPathAvailable` `GNAudio24.h:153` | `GNAudio24.cpp:473` | ✓ |
| `GetWaveInfo` `GNAudio24.h:136` | `GNAudio24.cpp:482` | ✓ |
| `CreateFloatVoiceFrom24BitWave` `GNAudio24.h:132` | `GNAudio24.cpp:487` | ✓ |

**UHT usage:** `USTRUCT(BlueprintType)` + `GENERATED_BODY()` on `FGNWaveInfo` (`:20-23`) ✓;
`UCLASS()` + `GENERATED_BODY()` on both classes (`:87-90`, `:104-107`) ✓;
`#include "GNAudio24.generated.h"` is last, `GNAudio24.h:17` ✓; the plain non-`USTRUCT`
`struct GRANDPANIGHT_API FGNWaveReader` (`:64`) is legal — UHT ignores un-annotated structs.
`UFUNCTION(BlueprintCallable)` with `FString&` / `float&` out-params (`:131-132`, `:135-136`)
and `UFUNCTION(BlueprintPure) static` (`:144-145`, `:152-153`) are all legal forms.
`UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundWaveProcedural>>` (`:161-162`) is a
valid reflected container.

**Export macro:** `GRANDPANIGHT_API` at `GNAudio24.h:21, 64, 88, 105` matches the module
`GrandpaNight` (`GrandpaNight.Build.cs:6`) and the sibling spelling at `GNAudioDirector.h:396`,
`GNThreat.h:24`, `GNAudioPlayMap.h:140`, `GNSpatialDownmix.h:365`. **Correct.**

**Engine members written by the module — all real and all public:**

| Written at | Member | Engine declaration | Access |
|---|---|---|---|
| `GNAudio24.cpp:441` | `override GetGeneratedPCMDataFormat()` | `SoundWave.h:1326` (public region, `public:` at `:1256`) | ✓ |
| `GNAudio24.cpp:541` | `SetSampleRate(uint32)` | `SoundWave.h:1260` `ENGINE_API void SetSampleRate(uint32, bool=false);` | public, `:1256` ✓ |
| `GNAudio24.cpp:542` | `NumChannels` | `SoundWave.h:792` `UPROPERTY(...) int32 NumChannels;` | public, `:757` ✓ |
| `GNAudio24.cpp:543` | `Duration` | `SoundBase.h:202` `UPROPERTY(...) float Duration;` | public, `:114` ✓ |
| `GNAudio24.cpp:544` | `SoundGroup` | `SoundWave.h:447` `TEnumAsByte<ESoundGroup> SoundGroup;` | public, `:431` ✓ |
| `GNAudio24.cpp:545` | `bCanProcessAsync` | `SoundWave.h:696` `uint8 bCanProcessAsync : 1;` | public, `:684` ✓ |
| `GNAudio24.cpp:549` | `QueueAudio(const uint8*, int32)` | `SoundWaveProcedural.h:84` | public, `:58` ✓ |
| `GNAudio24.cpp:458` | `Deinitialize()` override | `Subsystems/GameInstanceSubsystem.h` → `USubsystem::Deinitialize` | ✓ |

**No references to types or members that do not exist.** No compile blocker found.
Subclassing `UCLASS(MinimalAPI) USoundWaveProcedural` across a module boundary is the pattern
`USynthSound` already ships (`SynthComponent.h:44-45`, in `AudioMixer`), so it is sound.

**D-1 — MEDIUM (fragility, not a build break).** `GNAudio24.h:15` `#include "AudioMixerTypes.h"`
and `GNAudio24.cpp:6` `#include "AudioDefines.h"` both resolve **only** because
`Engine.Build.cs:23` exports `AudioMixerCore` as a public include-path module. `AudioMixerCore`
is not in `GrandpaNight.Build.cs:12-67`, and `AudioMixer`'s own dependency on it is **private**
(`AudioMixer.Build.cs:28`), so the private `"AudioMixer"` entry at `GrandpaNight.Build.cs:36`
contributes nothing here. If `Engine` is ever demoted to a private dep, both includes fail.
Record `"AudioMixerCore"` in `PrivateDependencyModuleNames` to make it honest.

## 1.2 The 24-bit → float conversion — **CORRECT**

**Scaling constant.** `GNAudio24.cpp:43`
```cpp
constexpr float GN24BitInv = 1.0f / 8388608.0f;     // 2^23
```
`1/8388608 = 2^-23`. Correct: 24-bit signed full scale is `0x7FFFFF` positive and `0x800000`
negative, so the denominator is 2^23, not `0x7FFFFF`. Verified exact in binary32
(`2^-23` needs 1 mantissa bit).

The sibling constants `GN16BitInv = 1/32768` (`:42`) and `GN32BitInv = 1/2147483648` (`:44`) are
also exact powers of two, so the comment's claim at `:39-41` ("both the reciprocal and the
multiply are exact in binary32") is **true**.

**Assembly and sign extension.** `GNAudio24.cpp:405-414`:
```cpp
const uint8* const P = Src + (Index * 3);
const uint32 Raw = static_cast<uint32>(P[0])
    | (static_cast<uint32>(P[1]) << 8)
    | (static_cast<uint32>(P[2]) << 16);
Out[Index] = static_cast<float>(SignExtend24(Raw)) * GN24BitInv;
```
`GNAudio24.cpp:105-108`:
```cpp
FORCEINLINE int32 SignExtend24(uint32 Raw)
{
    return AsSigned<int32>((Raw & 0x00800000u) != 0u ? (Raw | 0xFF000000u) : Raw);
}
```
`GNAudio24.cpp:90-96` `AsSigned<TSigned>` is a `Memcpy` of `sizeof(TSigned)` bytes out of the
low bytes of `Raw` — for `int32` that is all 4, so on little-endian the int32 *is* the
sign-extended 24-bit value. **Correct, and free of implementation-defined casts.**

### Hand-traced proof — executed, not asserted

I re-implemented the code's exact three operations (`|`/`<<` assembly, the `0x00800000` test,
the `| 0xFF000000` set, the 4-byte two's-complement reinterpret, the `× 2^-23`) and ran the
concrete byte layouts:

| true 24-bit value | bytes `P[0] P[1] P[2]` | `Raw` | after `SignExtend24` | `Signed` | `× 2^-23` | expected | verdict |
|---|---|---|---|---|---|---|---|
| −8388608 (FS−) | `00 00 80` | `0x00800000` | `0xFF800000` | −8388608 | **−1.0** | −1.0 | **MATCH** |
| −4194304 | `00 00 C0` | `0x00C00000` | `0xFFC00000` | −4194304 | −0.5 | −0.5 | **MATCH** |
| **−1** | `FF FF FF` | `0x00FFFFFF` | `0xFFFFFFFF` | **−1** | **−1.1920929e-07** | −1.1920929e-07 | **MATCH** |
| 0 | `00 00 00` | `0x00000000` | `0x00000000` | 0 | 0.0 | 0.0 | **MATCH** |
| +1 | `01 00 00` | `0x00000001` | `0x00000001` | 1 | +1.1920929e-07 | +1.1920929e-07 | **MATCH** |
| +8388607 (FS+) | `FF FF 7F` | `0x007FFFFF` | `0x007FFFFF` | 8388607 | +0.99999988 | +0.99999988 | **MATCH** |

The decisive rows:

- **−1.** The sign bit is bit 23, i.e. the top bit of `P[2]`, i.e. `0x00800000` in the assembled
  `Raw`. For −1 the three bytes are `FF FF FF`, so `Raw = 0x00FFFFFF`. `Raw & 0x00800000` is
  non-zero → the code ORs in `0xFF000000` → `0xFFFFFFFF` → the `int32` is **−1**. Had the branch
  been inverted or absent, the output would have been `+0xFFFFFF / 2^23 = +127.99999` and
  `ClampUnit` is **not** applied on the integer paths (`GNAudio24.cpp:405-427` bypasses
  `ClampUnit` at `:111-114`), so the wrong value would reach the mix buffer unclamped.
- **−8388608.** Bytes `00 00 80` → `Raw = 0x00800000`, exactly the sign bit alone.
  `0x00800000 | 0xFF000000 = 0xFF800000` → `0xFF800000 − 0x100000000 = −8388608` → `× 2^-23 =
  −1.0` exactly. Full-scale negative lands on −1.0 with no rounding and no clamping, which is
  the correct symmetric ceiling against +0.99999988 on the positive side.

**Interleave stride also verified.** A stereo 24-bit frame `{00 00 80, FF FF 7F}` walked with
the code's `Index * 3` stride yields `frame0 ch0 = −1.0`, `frame1 ch1 = +0.9999999` — i.e. the
3-byte-per-channel walk, *not* a 4-byte one. `FrameBytes = NumChannels * (BitsPerSample / 8)`
at `GNAudio24.cpp:291` gives `3 * 2 = 6` and the sample index is flat over
`NumFrames * NumChannels` (`:360`), so interleaving is right.

**REFUTED: there is no sign-extension bug.** The premise in the brief does not hold for this
code. The 16-bit and 32-bit PCM branches (`:396-404`, `:416-427`) use the same `AsSigned`
helper and are equally correct.

## 1.3 `WAVE_FORMAT_EXTENSIBLE`, chunk order, truncation

**EXTENSIBLE (0xFFFE) — structurally correct, one validation gap.**

- `GNAudio24.cpp:32` `GNExtensibleSubFormatOffset = 24`. Verified against the layout: the
  `WAVEFORMATEX` fixed part is 18 bytes, then `wValidBitsPerSample` (2) + `dwChannelMask` (4)
  = 24, so the `SubFormat` GUID starts at byte 24 of the `fmt ` payload. **Offset is correct.**
- `GNAudio24.cpp:33` `GNExtensibleFmtSize = 40`; guarded at `:139-144` before the `Seek`, so
  `ReadU16()` at `:148` touches bytes 24-25 only when 26 ≤ 40. **In bounds.**
- `GNAudio24.cpp:148` `OutInfo.FormatTag = static_cast<int32>(Cursor.ReadU16())`. The GUID's
  `Data1` is a DWORD whose first two little-endian bytes carry the real tag: PCM GUID
  `00000001-0000-0010-8000-00AA00389B71` is on disk `01 00 00 00 …` → `ReadU16()` → `0x0001` = 1
  ✓. IEEE-float GUID `00000003-…` → `0x0003` ✓. **Correct on little-endian, which is every
  platform UE 5.8.3 targets here (x86-64).**

**D-2 — MEDIUM. The SubFormat GUID tail is not validated.** `GNAudio24.cpp:148` reads only the
low word of `Data1`. The engine validates the full GUID —
`Runtime/Engine/Private/Audio.cpp:1809` `FMemory::Memcmp((uint8*)&FmtChunkEx->SubFormat + 4,
(uint8*)&GUID + 4, sizeof(GUID) - 4) != 0` → "subformat identifier not recognized". A file
declaring 0xFFFE whose subformat is *not* PCM but whose `Data1` low word happens to be 1 would
be decoded here as 24-bit PCM instead of rejected. Fix: `memcmp` bytes `+4` of the GUID against
`0000-0010-8000-00AA00389B71` (PCM) or the `0003-…` (float) tail, as `Audio.cpp:1809` does.

**D-3 — LOW. `wValidBitsPerSample` disagreement is not rejected.** The engine hard-fails when
it differs from `wBitsPerSample` (`Audio.cpp:1803-1807`, "actual bit rate does not match the
container size"). `GNAudio24.cpp` never reads it. A 24-valid-bits-in-32 container would be
decoded as 32-bit — arithmetically defensible, but it diverges from the engine's own rule
silently. (Secondary to D-2; the same 6 bytes hold both.)

**D-4 — LOW. `data`-before-`fmt ` is rejected, which is stricter than the existing parser.**
`GNAudio24.cpp:259-266` fails the file outright. `GNAudioDirector.cpp:137-141` explicitly
supports the other order ("a chunked writer may emit them the other way round"). This is a
behavioural *regression* against the module it is meant to replace, even though the guard's own
rationale (`:261-263`) is sound.

**Truncation — correct, and better than the existing parser.**

| Guard | Line | Verdict |
|---|---|---|
| `< 12` bytes → "a RIFF header needs 12" | `:208-212` | ✓ |
| `ChunkDataOffset + ChunkSizeRaw > Bytes.Num()` → per-chunk message | `:235-240` | ✓, and the comment at `:241` is right: the line above bounds `ChunkSizeRaw` by an `int32`-sized file, so the narrowing cast at `:242` is safe |
| odd payload → one pad byte, then `Seek` | `:279` | ✓ matches the RIFF word-align rule |
| `Cursor.Remaining() >= 8` before each header read | `:229` | ✓ prevents a 4-byte tail read |
| `NumFrames <= 0` → "less than one …-byte frame" | `:299-305` | ✓ |
| short trailing frame dropped **and logged** | `:306-310` | ✓ better than `ParsePcmWav`, which drops it silently (`GNAudioDirector.cpp:207-209`) |
| `BlockAlign < FrameBytes` | `:292-297` | ✓ |
| second `fmt ` / second `data` | `:246-250`, `:267-272` | ✓ |

**D-5 — LOW (nit).** `FCursor::ReadU16` / `ReadU32` (`GNAudio24.cpp:70-86`) have **no internal
bounds check**. Every call site happens to be pre-guarded (`:122` for the 16-byte fixed read,
`:139-144` before the GUID read), so there is no live OOB. The sibling `GNAudioDirector.cpp:150-154`
guards the equivalent walk. Not a defect; a difference in defensiveness.

**D-6 — LOW. The reader reads the whole file into RAM before validating anything**
(`GNAudio24.cpp:325`, `:338`). A 6 GB "wav" would be fully materialised. `ParsePcmWav` has the
same shape (`GNAudioDirector.cpp:1811-1818`); not a regression.

## 1.4 `QueueAudio` semantics vs. the real engine — **the module's assumptions are correct**

**Real signature** — `SoundWaveProcedural.h:84`:
```cpp
/** Add data to the FIFO that feeds the audio device. */
ENGINE_API void QueueAudio(const uint8* AudioData, const int32 BufferSize);
```
There is **no `TArray<float>` overload** and no ownership-taking overload.

**Copy or take ownership — deep copy, caller keeps ownership.**
`SoundWaveProcedural.cpp:40-45`:
```cpp
TArray<uint8> NewAudioBuffer;
NewAudioBuffer.AddUninitialized(BufferSize);
FMemory::Memcpy(NewAudioBuffer.GetData(), AudioData, BufferSize);
QueuedAudio.Enqueue(MoveTemp(NewAudioBuffer));
AvailableByteCount.Add(BufferSize);
```
The module's comment at `GNAudio24.cpp:546-548` ("QueueAudio copies the bytes into its own
TArray, so the local Samples array is free the moment this returns") is **exactly right**.

**Sample width is derived, not chosen — and that is the whole trick.**
`SoundWaveProcedural.cpp:32-33` (in `QueueAudio`) and `:68-69` (in `GeneratePCMData`):
```cpp
Audio::EAudioMixerStreamDataFormat::Type Format = GetGeneratedPCMDataFormat();
SampleByteSize = (Format == Audio::EAudioMixerStreamDataFormat::Int16) ? 2 : 4;
```
The base `USoundWave` returns `Int16` (`SoundWave.h:1326`) and `USoundWaveProcedural` does
**not** override it — an exhaustive engine-wide grep for `GetGeneratedPCMDataFormat` returns
exactly **6** sites, of which only **2** are declarations: `SoundWave.h:1326` (base, Int16) and
`SynthComponent.h:56` (USynthSound). So a stock `USoundWaveProcedural` hard-requests 2 bytes per
sample and would misread a float payload. **The module's override at `GNAudio24.cpp:441-448` is
the minimum correct fix, and it mirrors the engine's own precedent**
(`SynthComponent.cpp:82-86` returns `Float`).** The claim in `GNAudio24.h:81-85` is accurate.

**Channel count and frame count are NOT inferred by `QueueAudio`.** There is no
`NumChannels` argument and no inference anywhere in `SoundWaveProcedural.cpp`. The caller must
set it. The module does, at `GNAudio24.cpp:542` `Voice->NumChannels = Info.NumChannels;`, and
sets `Duration` at `:543` and `SetSampleRate` at `:541`. Correct. The mixer then sizes each
procedural pull as `MONO_PCM_BUFFER_SAMPLES * NumChannels`
(`AudioMixerSourceBuffer.cpp:273`) and the float branch writes straight into
`FAlignedFloatBuffer` with no conversion (`:342-343`).

**The `ensure` on buffer size is satisfied.** `SoundWaveProcedural.cpp:35-38` drops a buffer
whose size is not a multiple of `SampleByteSize`. `GNAudio24.cpp:549-550` passes
`Samples.Num() * sizeof(float)`, and `sizeof(float) == 4 == SampleByteSize`, so
`% 4 == 0` always. The int32-representability guard is at
`GNAudio24.cpp:47` (`GNMaxQueuedFloats = MAX_int32 / 4`) and enforced at `:361-366`. Correct.

**No render-thread assert on this path.** `SoundWaveProcedural.cpp:74`
`check(SamplesToGenerate >= NumBufferUnderrunSamples)` — `NumBufferUnderrunSamples = 512`
(`:17`), `NumSamplesToGeneratePerCallback = 1024` (`:18`, `SoundWaveProcedural.h:21`).
`SamplesToGenerate = FMath::Min(1024, SamplesNeeded)`, and `SamplesNeeded` is
`MONO_PCM_BUFFER_SAMPLES * NumChannels` where `MONO_PCM_BUFFER_SAMPLES = 4800`
(`Engine/Public/AudioDecompress.h:20`, used at `AudioMixerSourceBuffer.cpp:273`).
So `SamplesToGenerate = 1024 ≥ 512` for any channel count. **The check cannot fire here.**

**D-7 — MEDIUM. The module builds and queues a voice but never plays it.**
`CreateFloatVoiceFrom24BitWave` (`GNAudio24.cpp:487-559`) creates the wave, sets the four
fields, calls `QueueAudio`, caches, logs, returns. There is no `UAudioComponent`, no
`SetSound`, no `Play`. That is a defensible split (the function is documented as returning a
voice, `GNAudio24.h:120-130`), but it means integration is *not* finished by this file alone —
`GNAudioDirector.cpp:1560-1633` shows the component/attenuation/fade half that would still be
needed. Recorded so nobody reads the module as a drop-in.

**D-8 — LOW. Peak memory is ~2× the float payload, with no streaming.**
`ReadInterleavedFloats` materialises the whole file as `TArray<float>`
(`GNAudio24.cpp:372`), `QueueAudio` deep-copies it (`:40-43` of the engine `.cpp`), and the
wave's `AudioBuffer` grows again as `PumpQueuedAudio` appends (`SoundWaveProcedural.cpp:52-55`).
For this project's music cues (60-86 s, stereo, 48 kHz) that is ~23-33 MB per voice, transiently
~2×. `GNAudioDirector.cpp` has the same whole-file `TArray<uint8>` shape, so this is not a
regression — but float doubles it. For 12 simultaneous music cues that is a real budget item.

**D-9 — LOW. Every call reads and re-parses the file twice.**
`GNAudio24.cpp:515` `ReadHeader` → `:325` `LoadFileToArray`; then `:523`
`ReadInterleavedFloats` → `:338` `LoadFileToArray` again, plus a second
`ParseWaveHeader` (`:346`) and a full field-by-field comparison against the caller's `Info`
(`:350-358`). The re-parse is a *deliberate* safety decision, documented at `:343-344`, and it
is good. The duplicate `LoadFileToArray` is the avoidable half: passing the already-loaded
`TArray<uint8>` would halve the I/O without weakening the check.

## 1.5 Is it dead code — **YES. Call graph proven.**

### The new module's own symbols

`Get-ChildItem E:\GNight\Source, E:\GNight\Config, E:\GNight\Plugins -Recurse -Include *.cpp,*.h,*.cs,*.ini,*.uplugin`
scanned for `GNAudio24`, `UGNAudio24Subsystem`, `FGNWaveReader`, `UGNFloatProceduralWave`,
`FGNWaveInfo`, `CreateFloatVoiceFrom24BitWave`:

```
  24  E:\GNight\Source\GrandpaNight\GNAudio24.cpp
  13  E:\GNight\Source\GrandpaNight\GNAudio24.h
```

**Two files. Both are the module itself. Zero references from any other `.cpp`, any header,
`Config/*.ini`, any `Plugins/` source, any `Plugins/*.uplugin`, or `GrandpaNight.Target.cs` /
`GrandpaNightEditor.Target.cs`.**

### Test coverage

`Source/GrandpaNight/Tests/GNTestAccessors.h` (77 lines) declares accessors for
`FGNCharacterTestAccessor` and `FGNGameModeTestAccessor` only. `Tests/GNAudioDirectorTests.cpp`
(84 644 B) contains **zero** occurrences of `GNAudio24`, `FGNWaveInfo`, `SignExtend24`,
`ParsePcmWav` or `Narrow24To16` except one prose mention at `:1398`. **The parser has no test
whatsoever.**

### Git state

```
$ git -C E:\GNight status --porcelain -- Source/GrandpaNight/GNAudio24.h \
      Source/GrandpaNight/GNAudio24.cpp Source/GrandpaNight/GNSpatialDownmix.h \
      Source/GrandpaNight/GNSpatialDownmix.cpp
?? Source/GrandpaNight/GNAudio24.cpp
?? Source/GrandpaNight/GNAudio24.h
?? Source/GrandpaNight/GNSpatialDownmix.cpp
?? Source/GrandpaNight/GNSpatialDownmix.h
```

All four are **untracked and uncommitted**. The module has never been in a build the orchestrator
built — consistent with the editor-lane build ordering in `AGENTS.md` §2.3.

### The audio that actually plays, and its single WAV parser

The live path, proven by symbol:

1. `UGNAudioDirector::ResolveClip` — `GNAudioDirector.cpp:1777` (comment `:1779-1785` states the
   voice guard explicitly: "the only caller of QueueAudio in this file is StartClipOnVoice").
2. → `GNDirectorPrivate::ParsePcmWav` — defined `GNAudioDirector.cpp:107`, **called at
   `GNAudioDirector.cpp:1818`**. This is the only WAV parser in the module.
3. → `UGNAudioDirector::StartClipOnVoice` — `GNAudioDirector.cpp:1508-1644`:
   `NewObject<USoundWaveProcedural>` `:1530` · `SetSampleRate` `:1553` · `NumChannels` `:1554` ·
   `Duration` `:1557` · **`QueueAudio` `:1558`** · `NewObject<UAudioComponent>` `:1562` ·
   `FadeIn` `:1625` or `SetVolumeMultiplier`+`Play(0.0f)` `:1632-1633`.
4. The second `QueueAudio` in the file is the looped-bed re-queue pump at
   `GNAudioDirector.cpp:804` (declared "Re-queues one looped voice's PCM",
   `GNAudioDirector.h:929`), which re-uses a wave already built at `:1530`.
5. Voice lines go through a **third, separate** path: `GNVoiceSubsystem.cpp:569-576`
   (`NewObject<USoundWaveProcedural>` `:569`, `NumChannels = 1` `:571`,
   `Duration = Pcm.Num() / (2.0f * SampleRate)` `:573`, `QueueAudio` `:576`), gated
   16-bit-only at `:146-149` and mono-only at `:142-145`.

### Cross-check against `Research/audio_code_audit_2026-09-28.md`

Every citation in that report that this lane was asked to check is **real**:

| Claim | Cited | Verified |
|---|---|---|
| parser accepts 16 or 24 | `GNAudioDirector.cpp:172` | ✓ `if (BitsPerSample != 16 && BitsPerSample != 24)` |
| the narrower | `GNAudioDirector.cpp:87` | ✓ `FORCEINLINE int16 Narrow24To16(const uint8* Sample)` |
| the 24→16 loop | `GNAudioDirector.cpp:207-226` | ✓ 3-byte stride, `Memcpy` of the int16, 20 lines exactly |
| the load log names the source depth | `GNAudioDirector.cpp:1834` | ✓ `"… source %d-bit -> 16-bit%s"` |
| `StartClipOnVoice` is the only play path | `GNAudioDirector.cpp:1508-1644` | ✓ 137 lines, ends at `return true;` |

So `GNAudio24` is a **parallel second RIFF/WAVE parser, in a second `USoundWaveProcedural`
subclass, reached by nobody.** `AGENTS.md` §2.6 forbids this outright: *"No greyboxes, no TODO
stubs, no dead code in shipped content."*

**D-10 — HIGH. `GNAudio24` is unreachable dead code and a duplicate parser.** It is also *worse*
than a stub: it duplicates `GNAudioDirector.cpp:107-227` while adding a 559-line second
implementation of the same job, and it is the only WAV reader in the project with no test.

### `GNSpatialDownmix.*` — same verdict, different subject

`GNSpatialDownmix.h` (365) `FGNSpatialDownmixKernel : FSoundEffectSubmix` · (431)
`UGNSpatialDownmixEffect : USoundEffectSubmixPreset` · (469)
`UGNSpatialDownmixLibrary : UBlueprintFunctionLibrary`. `GNSpatialDownmix.cpp` returns **zero**
hits for `RIFF`, `0x46464952`, `BitsPerSample`, `QueueAudio`, `USoundWaveProcedural`,
`8388608`, `ParsePcmWav`, `GetGeneratedPCMDataFormat`. **It is not a WAV parser** — it is a
submix downmix matrix, a different concern. But it is **equally dead**: 30 self-hits in the
`.cpp`, 31 in the `.h`, **zero** from any other file in `Source/`, `Config/` or `Plugins/`, and
untracked in git. Same HIGH finding, same rule.

## 1.6 Subject 1 verdict

# `DEAD-CODE-REJECT`

Not `USABLE-AFTER-FIXES`. The blockers are not bugs — the parser is right, the sign extension is
right, the `QueueAudio` contract is right, and nothing blocks a build. **The blocker is that it
executes zero times.** A correct function nobody calls is the exact shape `AGENTS.md` §2.6
prohibits, and shipping a second WAV parser beside the first is a permanent maintenance trap:
the next person who fixes a RIFF edge case will fix one of them.

### Defect list, by severity

| # | Sev | Location | Defect |
|---|---|---|---|
| D-10 | **HIGH** | whole module; `GNAudio24.h:1-163`, `GNAudio24.cpp:1-559` | Dead code + duplicate of `GNAudioDirector.cpp:107-227`. Zero call sites, zero tests, untracked in git. Primary reason for the verdict. |
| D-2 | MEDIUM | `GNAudio24.cpp:148` | EXTENSIBLE `SubFormat` GUID tail not validated; engine does at `Audio.cpp:1809`. |
| D-7 | MEDIUM | `GNAudio24.cpp:487-559` | Builds and queues a voice; never creates a component or plays it. Integration incomplete by construction. |
| D-1 | MEDIUM | `GNAudio24.h:15`, `GNAudio24.cpp:6` | `AudioMixerCore` headers resolve only via `Engine.Build.cs:23`; the module does not declare the dependency. |
| D-3 | LOW | `GNAudio24.cpp:137-149` | `wValidBitsPerSample` disagreement not rejected (engine: `Audio.cpp:1803-1807`). |
| D-4 | LOW | `GNAudio24.cpp:259-266` | Rejects `data`-before-`fmt `; `GNAudioDirector.cpp:137-141` accepts it. Regression vs. the module it would replace. |
| D-5 | LOW | `GNAudio24.cpp:70-86` | `FCursor` reads are unguarded; safe at every current call site. |
| D-6 | LOW | `GNAudio24.cpp:325`, `:338` | Whole file in RAM before any validation. |
| D-8 | LOW | `GNAudio24.cpp:372` + engine `:40-43` | ~2× float payload peak, no streaming. |
| D-9 | LOW | `GNAudio24.cpp:515` + `:523` | File read and header parsed twice per call. |
| — | — | `GNAudio24.cpp:42-44`, `:90-108`, `:396-427` | **No defect.** Scaling constants and sign extension verified correct by execution. |

### The correct integration instead

**`GNDirectorPrivate::ParsePcmWav` — `GNAudioDirector.cpp:107` — must be the single owner of WAV
decoding.** Do not add a second reader. Do this instead, **two files, zero new parsers**:

1. **Delete** `GNAudio24.h` and `GNAudio24.cpp` outright.
2. **Keep** the one genuinely load-bearing idea — the float-format override — and move it into
   `GNAudioDirector.h` as a ~15-line `UGNFloatProceduralWave : public USoundWaveProcedural` with
   the single `GetGeneratedPCMDataFormat()` override (the same shape
   `SynthComponent.h:45-56` ships).
3. **Invert `ParsePcmWav`'s 24-bit branch** at `GNAudioDirector.cpp:207-226` from
   *"narrow 24 → 16"* (`Narrow24To16`, `:87`) to *"widen 24 → float"*, using the **already-verified**
   `SignExtend24` + `× 2^-23` arithmetic from `GNAudio24.cpp:105-108` and `:43`, and widening
   `OutPcm` from `TArray<uint8>` to `TArray<float>`. The `#if`-style `BytesPerSample = 3` split at
   `:210-226` becomes `sizeof(float)`.
4. **In `StartClipOnVoice`**, `GNAudioDirector.cpp:1530` becomes
   `NewObject<UGNFloatProceduralWave>(this)`, and `:1558`
   `QueueAudio(Clip->Pcm.GetData(), Clip->Pcm.Num() * sizeof(float))`.
5. **Fix the one duration expression.** `GNDDirectorPrivate::BytesPerSecond`
   (`GNAudioDirector.cpp:33`, used at `:1828` and `:793`) is 2 bytes/sample; it must become
   `sizeof(float)`, or `Clip->Duration` at `:1827-1828` comes out 2× long. This is the same trap
   already documented for the voice lane at `GNVoiceSubsystem.cpp:573`.
6. **Loudness tables re-measure.** `GNAudioDirector.cpp:1834` already reports
   `source %d-bit -> 16-bit`; with the branch inverted it must read the other way, and every
   `dBFS`/`dBTP` figure measured against the 16-bit lane stops being comparable to this lane.
7. **Add the tests this module never got** — `SignExtend24` against the six hand-traced rows in
   §1.2 (especially `FF FF FF` → −1.1920929e-07 and `00 00 80` → −1.0) plus the truncated-chunk
   guards, in the existing `Tests/GNAudioDirectorTests.cpp`.

`GNSpatialDownmix.*` gets the same treatment on its own merits: it is untracked, unreferenced, and
untested. It is not a duplicate of anything, so it is *unshippable dead code* rather than a
conflicting implementation — but it is not on any call path either.

---

# Subject 2 — `Research/audio_24bit_engine_audit_2026-09-28.md` (244 lines)

## 2.1 Citation audit

I opened every cited engine file and every cited project file. **62 citations checked; 59 exact;
3 imprecise. Zero fabricated. Zero wrong line numbers.**

### §1 — WAV import path

| # | Citation | Verdict |
|---|---|---|
| 1.1 | `SoundFactory.cpp:173` `FactoryCreateBinary` / `:236` `CreateObject` | ✓ exact |
| 1.2 | `SoundFactory.cpp:152-161` | ✓ exact — `wav` at `:152`, the six `#if WITH_SNDFILE_IO` extensions at `:155-160`, `#endif` at `:161` |
| 1.3 | `AudioEditor.Build.cs:97` Win64 / `:111` Mac / `:125` Linux / `:130` else=0 | ✓ exact, all four |
| **1.4** | **`SoundFactory.cpp:392`** `if (*WaveInfo.pBitsPerSample != 16 \|\| !WaveInfo.IsFormatSupported())` | ✓ **exact, character for character.** The load-bearing gate is real. |
| 1.5 | `SoundFile.h:58` inside `CreateDefault()` at `:55-64` | ✓ exact — line 58 is `Default.Format = Audio::ESoundFileFormat::WAV \| Audio::ESoundFileFormat::PCM_SIGNED_16;` |
| 1.6 | `SoundFileIO.cpp:91-92`, `:131-140`, `:71-77` | ✓ lines exact. See C-2 for the "dither" wording. |
| 1.7 | `SoundFactory.cpp:394-415`, `:410` `ensure` | ✓ `:410` is `ensure(ConvertedNumSamples == OrigNumSamples);` exactly. See C-1. |
| 1.8 | `SoundFactory.cpp:426` `check(*WaveInfo.pBitsPerSample == 16);` | ✓ exact |
| 1.9 | `SoundFactory.cpp:418-422` | ✓ exact — `:419` is the quoted string |
| 1.10 | `Audio.cpp:2216-2223` `IsFormatSupported` | ✓ exact — five tag comparisons, no depth test |
| 1.11 | `Audio.cpp:1785-1808` | ✓ exact — `:1785` `if (INTEL_ORDER32(RiffChunk->ChunkLen) >= 40 && FmtChunk->wFormatTag == 0xFFFE)`, `:1803-1807` the `wValidBitsPerSample` rejection, `:1809` the GUID `Memcmp` |
| 1.12 | `AudioFormatADPCM.cpp:158` `wBitsPerSample = 16`, `:156` `nBlockAlign`, `LPCM` at `:149-172` | ✓ all three exact |
| 1.13 | `FSoundWaveRawPCMData` → 0 files; `AudioMixerSourceBuffer.h:19` `struct FRawPCMDataBuffer` | ✓ both exact. `FSoundWaveRawPCMData` really does not exist in this install. |

### §2 — Runtime format limit

| # | Citation | Verdict |
|---|---|---|
| 2.1 | `AudioMixerTypes.h:8-17` | ✓ exact — `{ Unknown, Float, Int16, Unsupported }` |
| 2.2 | `AudioMixerSourceBuffer.cpp:322-325` | ✓ exact |
| 2.3 | `:337-338`; `AudioDerivedData.cpp:76` | ✓ exact — `void ArrayPcm16ToFloat(TArrayView<const int16>, TArrayView<float>)` at `:76` |
| 2.4 | `:342-343` | ✓ exact |
| 2.5 | `:373` `RawPCMDataBuffer.NumSamples = … / sizeof(int16);` | ✓ exact |
| 2.6 | `:412`, `:429-430`, `:445` | ✓ all three exact |
| 2.7 | `SoundWave.h:1326`; doc `:1320-1325` | ✓ both exact — the doc really does say the float route is mixer-only and "Audio mixer will convert from int16 to float internally" |
| 2.8 | `SynthComponent.h:56` → `SynthComponent.cpp:82-86` | ✓ exact |
| 2.9 | "exhaustive grep → 2 declaration sites only" | ✓ **confirmed independently**: whole-`Engine/Source` grep returns 6 sites, of which exactly 2 are declarations (`SoundWave.h:1326`, `SynthComponent.h:56`). `USoundWaveProcedural` does not override. |
| 2.10 | `AudioMixerSourceBuffer.h:158`, `:151` | ✓ exact |

### §3 — Channels and project settings

| # | Citation | Verdict |
|---|---|---|
| 3.1 | `AudioSpeakers.h:5-16`, `SPEAKER_Count` at `:15` | ✓ exact — 8 enumerators, `SPEAKER_Count` is the 9th |
| 3.2 | `SoundFactory.cpp:534-572` (4 / 6 / 8 / `:569-570`) | ✓ all four exact |
| 3.3 | `SoundFactory.cpp:429-434` ambiX / FuMa must be 4 ch | ✓ exact |
| 3.4 | `SoundWave.cpp:1237-1248`, no clamp | ✓ exact — the whole function is 12 lines, no `Clamp`, no range check |
| 3.5 | `AudioSettings.h:90`, `:93` `MaxChannels(32)`; `AudioMixerDevice.cpp:1382`, `:2107-2113` | ✓ all exact |
| §3 table | `DefaultEngine.ini:23,24,25,26,27,28,30,599,649,653,654,655,656` | ✓ **all 13 exact.** I dumped `:22-43`, `:594-610`, `:648-657`; every value matches, including `AudioMaxChannels=32` and `MaxChannels=96`. |
| §3 note | `bAllowCenterChannel3DPanning=True` at `:650` | ✓ exact |

### §4 — the procedural escape hatch

| # | Citation | Verdict |
|---|---|---|
| 4.1 | `SoundWaveProcedural.h:33` `TQueue<TArray<uint8>> QueuedAudio;` | ✓ exact |
| 4.2 | `SoundWaveProcedural.h:84` | ✓ exact, and the "no `TArray<float>` overload exists anywhere" negative claim is true |
| 4.3 | `SoundWaveProcedural.cpp:40-43` deep copy | ✓ exact |
| 4.4 | `:35-38` `ensure(BufferSize % SampleByteSize == 0)` | ✓ exact |
| 4.5 | `:32-33`, `:68-69`; field public at `SoundWaveProcedural.h:96` | ✓ all exact |
| 4.6 | `SoundWaveProcedural.h:81`; call at `:82` | ✓ exact |
| 4.7 | `AudioMixerSourceBuffer.cpp:327`, `:336` | ✓ exact |
| 4.8 | `GNVoiceSubsystem.cpp:571` `ActiveWave->NumChannels = 1;` | ✓ exact |
| 4.9 | `SoundWaveProcedural.cpp:127-130`; `= 512` at `:17` | ✓ exact |
| **4.10** | `SoundWaveProcedural.cpp:74`; `1024` at `SoundWaveProcedural.h:21` | ⚠ **line citations correct, trigger condition wrong.** See C-3. |
| 4.11 | `SoundWaveProcedural.cpp:174-178`, `:195-199` | ✓ exact |

### §5 — the project's audio on disk

| Citation | Verdict |
|---|---|
| Zero source-audio files under `Content/` | ✓ **confirmed** — `*.wav/aif/aiff/ogg/flac/opus/mp3` under `Content/` → empty |
| 225 `.uasset` under `Content/` (doc's "72" stale) | ✓ **confirmed** — exactly 225 (Art 82, Audio 61, Audio_Lossy 61, GN_Character 21) |
| `Audio/Voice` 44 × `tag=1 ch=1 sr=48000 bits=16` | ✓ confirmed (see D-stale below) |
| `Audio/Generated` 49 × 16-bit mono 48 k | ✓ confirmed |
| `Audio/Music` 12 × **24-bit** stereo 48 k, e.g. `CS_INTRO_Arrival.wav` 17 280 044 B | ✓ **independently reproduced the exact byte count**, and it is internally consistent: 17 280 044 − 44 = 17 280 000 = 2 880 000 frames × 6 B (24-bit stereo) = 60.000 s @ 48 kHz |
| `Audio/Music/PCM16` 12 × 16-bit, e.g. 11 520 044 B | ✓ exact — 11 520 044 − 44 = 11 520 000 = 2 880 000 × 4 B, exactly half. Consistent to the byte. |
| `ingest_audio.py:92-94` | ✓ exact |
| `ingest_audio.py:96-99` — *re-verifies* `SoundFactory.cpp:426` and `:392-415` / `:394` | ✓ **the script's own citation is correct**, and this lane re-verified it a second time independently |
| `ingest_audio.py:100-102` | ✓ exact |
| `ingest_audio.py:134`, `:269` `TARGET_SR = 48000` | ✓ both exact — `:134` is the 48 kHz gate, `:269` is the literal `TARGET_SR = 48000` |
| `ingest_audio.py:135-140`, `:602-606` (channels 1 or 2) | ✓ exact — `:602` `if rec["channels"] not in (1, 2):` |
| `ingest_audio.py:592-597` accepts tag ∈ (1, 0xFFFE), bits ∈ (16, 24) | ✓ exact, both conditions verbatim |
| `ingest_audio.py:405-440` `read_wav_samples`; `:432-436` 3-byte LE → int32 → `/ 8388608.0` | ✓ exact — and the Python's `raw[:,2].astype(np.int8)` is a *correct* independent sign extension, i.e. the project's existing measurement path already got this right |
| `ingest_audio.py:451` full-scale, `0.9999695` for 24 | ✓ exact |
| `ingest_audio.py:560-580` `pick_source` + the libsndfile note | ✓ exact — `:578-579` is the quoted note |
| `ingest_audio.py:264-266` no bit-depth-relevant option | ✓ exact |
| `GNVoiceSubsystem.cpp:146-149` 16-bit-only gate | ✓ exact — `:148` is `"bits=%u, only 16-bit PCM is supported"` |
| `GNVoiceSubsystem.cpp:573` hard-coded `2.0f` | ✓ exact — `Duration = Pcm.Num() / (2.0f * SampleRate)`. **The warning about this line is correct and important.** |

### §6–§7

| Citation | Verdict |
|---|---|
| `Audio.h:936-948` `pBitsPerSample`, `pChannels`, `pSamplesPerSec`, `pFormatTag`, `SampleDataStart/End` | ✓ exact — all present in that window |
| `Audio.cpp:1739-1808` `ReadWaveInfo` | ✓ exact |
| `SoundWaveProcedural.h:27-97` | ✓ exact — the class spans 97 lines |
| `SoundWaveProcedural.h:35` contract / `:40-43` copy | ✓ exact |
| `AudioMixerSourceBuffer.cpp:340-344` float branch | ✓ exact |
| `SoundWaveProcedural.cpp:164-167` `HasCompressedData` → false | ✓ exact |
| `DefaultEngine.ini:598` `bAllowPCMBufferGen=True` | ✓ exact |
| `SynthComponent.h:45-56` | ✓ exact |
| §7 item 3: *"Add `AudioMixer` to `PublicDependencyModuleNames` … **Verify before adding**"* | ✅ **the hedge was right and the answer is: do not add it.** `AudioMixerCore` is already exported through `Engine.Build.cs:23` `PublicIncludePathModuleNames`, and `AudioMixer` keeps `AudioMixerCore` **private** (`AudioMixer.Build.cs:28`), so adding `"AudioMixer"` would not even help. This is the same finding as D-1. |

## 2.2 Do the verdicts hold?

### `NATIVE-24BIT-REJECTED` — **SUPPORTED**

The verdict is "not rejected with an error on Win64; silently truncated to 16 bits by a
libsndfile re-encode, and re-truncated at cook." The chain is fully cited and every link checks
out:

`SoundFactory.cpp:392` diverts any `pBitsPerSample != 16` → `Audio::SoundFileUtils::ConvertAudioToWav`
→ target format hard-wired to `WAV | PCM_SIGNED_16` at `SoundFile.h:58` → success path
`SoundFactory.cpp:413-415` copies the converted bytes with **no** `Warn->Logf` → `check(...== 16)`
at `:426` → and the cook-side `LPCM::Encode` writes `Format.wBitsPerSample = 16` and
`nBlockAlign = nChannels * sizeof(int16)` at `AudioFormatADPCM.cpp:156-158` regardless.

I checked the "no setting, cvar or property can change it" claim by reading
`FSoundFileConvertFormat` in full (`SoundFile.h:43-65`): the struct exposes `Format`, `SampleRate`,
`EncodingQuality`, `bPerformPeakNormalization` and nothing else, and `CreateDefault()` at `:55-64`
is the only construction path wired into `ConvertAudioToWav` (`SoundFileIO.cpp:74`). **The claim
holds.** The verdict does not overreach.

### `FLOAT-PROCEDURAL-VIABLE` — **SUPPORTED, with the one qualifier the audit already states**

"not through stock `USoundWaveProcedural`" is the load-bearing half and it is right: the engine
has exactly two `GetGeneratedPCMDataFormat` declarations, the base returns `Int16`
(`SoundWave.h:1326`), and `USoundWaveProcedural` does not override — so `SampleByteSize` locks to
2 (`SoundWaveProcedural.cpp:32-33`) and the mixer takes the `ArrayPcm16ToFloat` path
(`AudioMixerSourceBuffer.cpp:323-338`), destroying the extra precision. The audit correctly
identifies the *only* existing float override (`USynthSound`, `SynthComponent.h:56`) and models
the required patch on it. **The prescription in §7 item 1 is the minimum correct change and it is
sufficient** — I traced the whole chain for `GNAudio24` independently and reached the same
conclusion.

The audit's own risk list (§7 "Consequences that must be accepted") is also sound, and its
`UNVERIFIED` on `bAllowPCMBufferGen` × float procedural (`:242-244`) is the right thing to leave
open.

**Does it overreach? Three places, all minor.**

## 2.3 Every citation or claim that does not fully check out

| # | Sev | Location | What it says | What is actually there |
|---|---|---|---|---|
| **C-1** | LOW | `audio_24bit_engine_audit:22` (claim 1.7) | "No `Warn->Logf` in the `WITH_SNDFILE_IO` branch — the only check is a sample-count sanity `ensure`." | Literally false: `SoundFactory.cpp:403` **is** a `Warn->Logf(… "Failed to convert to 16 bit WAV source on import.")`, inside the `#if WITH_SNDFILE_IO` block opened at `:394`. The *meaning* survives — that log only fires when the conversion **fails**, so a successful 24→16 downconvert is indeed silent. Wording, not substance. |
| **C-2** | LOW | `audio_24bit_engine_audit:21` (claim 1.6) | "…so it is a *re-encode*, not a truncation. One truncation-and-dither step." | The re-encode claim is fully supported (`:91-92` float `ProcessBuffer`, `:131-140` read+normalise, writer `Init`ed from `NewSoundFileDescription` built at `:71-77`). The word **"dither"** is not supported by any cited line — TPDF dithering happens inside libsndfile's writer, which is not in the cited window. Drop the word or cite the writer. |
| **C-3** | LOW | `audio_24bit_engine_audit:106` (claim 4.10) | "A hard `check` in the render thread: `check(SamplesToGenerate >= NumBufferUnderrunSamples)` — lowering `NumBufferUnderrunSamples` above `NumSamplesToGeneratePerCallback` crashes." | Both **line citations are correct** (`SoundWaveProcedural.cpp:74`, `SoundWaveProcedural.h:21` = 1024). The **trigger is misdiagnosed**. `SoundWaveProcedural.cpp:72` is `SamplesToGenerate = FMath::Min(NumSamplesToGeneratePerCallback, SamplesNeeded)`, so the check fires whenever `SamplesNeeded < NumBufferUnderrunSamples` — it has nothing to do with the relationship between the two members. And it **cannot fire on any procedural path**: `SamplesNeeded` is `MONO_PCM_BUFFER_SAMPLES * NumChannels` (`AudioMixerSourceBuffer.cpp:273`) = 4800·ch (`AudioDecompress.h:20`), so `SamplesToGenerate` is always 1024 ≥ 512. Additionally `NumBufferUnderrunSamples` is `protected` (`SoundWaveProcedural.h:50`), so an outside caller cannot lower it at all. The claim does not affect any verdict, but it would send a reader hunting for a crash that cannot happen. |

### Stale-but-was-true data — not an error

`audio_24bit_engine_audit:123-126` gives exact per-lane WAV counts and byte sizes. I reproduced
the byte sizes exactly, so the numbers were real when written. Since then the working tree
changed **during this verification wave**:

```
$ git -C E:\GNight status --porcelain -- Audio
 D Audio/Music/CS_INTRO_Arrival.wav          (and 11 siblings)
 D Audio/Music/PCM16/CS_INTRO_Arrival.wav    (and 11 siblings)
 D Audio/Generated/Bucket_Drop.wav
 … 24 deletions total, all unstaged
```

`Audio/Music/` and `Audio/Music/PCM16/` now contain **0** `.wav` files (only `_build/`,
`LOSSY_TIER_OGG/`, `PCM16/`, `peaks/` subdirectories). **Not an audit defect** — but note that
`GNAudioDirector.cpp`'s 12-row music lane (`Audio/Music/PCM16/*.wav`) is now unloadable, which is
a live regression someone else in this wave caused. Two count refinements for precision: the
audit's 44 / 49 are **recursive** counts; top-level is 43 in `Audio/Voice` and 48 in
`Audio/Generated`, the remainder sitting under `_regen/`, `silero_backup/`, `peaks/` and
`SFX_Batch2/`.

### One thing the audit got right that its own predecessor did not

`audio_24bit_engine_audit:28` (claim 1.13) refutes a premise in the original task brief —
that a `FSoundWaveRawPCMData` container exists. I confirmed it does not: `FSoundWaveRawPCMData`
returns **0 hits** across all of `Engine/Source`, and `AudioMixerSourceBuffer.h:19`
`struct FRawPCMDataBuffer` is the real mixer-side type. Refuting a bad premise with a negative
grep is exactly the discipline `AGENTS.md` §2.6 demands, and it is the strongest single item in
the document.

## 2.4 Subject 2 verdict

**`ACCEPT` with three wording corrections (C-1, C-2, C-3).** 62 citations checked, 59 exact, 3
imprecise in wording only, 0 fabricated, 0 wrong line numbers. Both verdicts —
`NATIVE-24BIT-REJECTED` and `FLOAT-PROCEDURAL-VIABLE` — are **supported** and do not overreach.
The §7 patch shape is correct and is *sufficient*, and its §7 item 3 self-hedge
("Verify before adding") resolves to **do not add `AudioMixer`** — `AudioMixerCore` is already
public through `Engine.Build.cs:23`. File the three corrections against the document and it is
sound. Its `UNVERIFIED` markers (`bAllowPCMBufferGen` × float procedural, `:242-244`) are
correctly scoped.

The audit also independently reached the same conclusion as this lane's Subject 1: the 24-bit
precision has to arrive through a `GetGeneratedPCMDataFormat()` override, and no existing code
in the project does that.

---

# Cross-lane note — a live regression found in passing

`git status --porcelain -- Audio` shows **24 unstaged deletions** of `.wav` files, including all
12 of `Audio/Music/` and all 12 of `Audio/Music/PCM16/`. `GNAudioDirector.cpp` resolves its music
lane from `Audio/Music/PCM16/*.wav` (per `ingest_audio.py:93` and the `pick_source` preference at
`ingest_audio.py:569-575`). **The 12 music cues are currently unloadable.** This is not a
`GNAudio24` defect and not an audit defect; it is live damage in the working tree. Flagging it
because the main thread will build after this wave and a build will not catch it. I did not
restore anything — restoration is not this lane's call.

---

# What this lane did not do

- Did not build. `rebuild_and_launch.ps1` was not run; no UBT invocation; no editor. Every
  compile statement above is a header/Build.cs/source trace, so the word "plausible" is
  deliberate. **A green build would not have caught the D-10 finding anyway** — untracked files
  are compiled but unreferenced, and `GNAudio24.*` will compile clean.
- Did not run PIE. No runtime claim is made or refuted here.
- Did not restore the 24 deleted WAVs.
- Did not touch any file other than this report.
- `UNVERIFIED`: `GNAudio24`'s runtime float round-trip through a live mixer (the whole point of
  the module) — untestable without a build and a PIE session, and untestable in practice because
  nothing calls it. The arithmetic is proven; the playback is not.
