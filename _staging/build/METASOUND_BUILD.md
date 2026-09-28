# METASOUND_BUILD.md

**Outcome #12 — MetaSounds for footsteps / whispers / stingers / ambience.**
Author: offline research + authoring pass, 2026-09-27.
Engine: **UE 5.8.3** (`++UE5+Release-5.8`, CL 58210709) at `C:\Users\Ignat\UE5.8\UE_5.8`.
Companion script: `E:\GNight\_staging\build\setup_metasound.py`.

**Scope of this pass.** Two new files under `_staging\build\`. Nothing else was
touched: no editor, no MCP :8000, no build, no `Content/`, no `Config/`, no
`Source/`, no `.uasset`. Every engine claim below carries a `file:line`.

---

## 1. The verdict: what UE 5.8.3 Python can and cannot do for MetaSound

Read this section before anything else. Two of the six rows are the reason this
document exists instead of a script that "just makes the MetaSounds".

| Capability | Available in 5.8.3 Python? | Proof |
|---|---|---|
| Import WAV → `SoundWave` | **YES**, via **Interchange** | `InterchangeManager.h:474` `UCLASS(Transient, BlueprintType, …)`; `:487` `GetInterchangeManagerScripted()`; `:647` `ImportAsset(…)`; `InterchangeSourceData.h:21` `UCLASS(BlueprintType, Blueprintable, …)`, `:48` `SetFilename()`; `InterchangeManager.h:406` `USTRUCT(BlueprintType) FImportAssetParameters` |
| Set `SoundAssetCompressionType = PCM` | **YES** | `SoundWave.h:347` `UENUM(BlueprintType) enum class ESoundAssetCompressionType` |
| Read back channels / duration / peak | **YES** | `SoundWave.h:791-792` `NumChannels`, `:804-809` `SamplePeakDB` / `LUFS` — all `VisibleAnywhere` |
| `unreal.AssetToolsHelpers` (the classic import idiom) | **NO** | `IAssetTools.h:891` `UCLASS(transient) class UAssetToolsHelpers : public UObject` — no `BlueprintType` |
| MetaSound graph authoring | **NO** | `MetasoundBuilderSubsystem.h:163` `UCLASS(MinimalAPI, meta=(DisplayName=…))` — no `BlueprintType`; `PyGenUtil.cpp:1537-1559` `IsScriptExposedClass()` requires `BlueprintType` in the hierarchy |
| A `MetaSoundImportLibrary` / `MetaSoundImportFactory` | **DOES NOT EXIST AT ALL** | recursive search of `Engine\Plugins\Runtime\MetaSound\Source` → **zero hits** for all three names |

### 1.1 The one-word blocker, stated precisely

UE 5.8 ships a **complete, `BlueprintCallable` MetaSound graph-authoring API**.
It is one missing metadata word away from being scriptable.

```
MetasoundBuilderSubsystem.h:70    UCLASS(MinimalAPI, Transient, BlueprintType, …)  UMetaSoundSourceBuilder   <- EXPOSED
MetasoundBuilderSubsystem.h:52    UCLASS(MinimalAPI, Transient, BlueprintType, …)  UMetaSoundPatchBuilder    <- EXPOSED
MetasoundBuilderBase.h:124        UCLASS(MinimalAPI, Abstract, BlueprintType, …)  UMetaSoundBuilderBase     <- EXPOSED
MetasoundBuilderSubsystem.h:163   UCLASS(MinimalAPI, meta = (DisplayName = "…"))  UMetaSoundBuilderSubsystem <- NOT EXPOSED
```

`PyGenUtil.cpp:1537-1559`:

```cpp
bool IsScriptExposedClass(const UClass* InClass)
{
    for (const UClass* ParentClass = InClass; ParentClass; ParentClass = ParentClass->GetSuperClass())
    {
        if (IsBlueprintGeneratedClass(ParentClass))                                 return true;
        if (ParentClass->GetBoolMetaData(BlueprintTypeMetaDataKey) || …)             return true;
        if (ParentClass->GetBoolMetaData(NotBlueprintTypeMetaDataKey))               return false;
    }
    return false;
}
```

`UMetaSoundBuilderSubsystem` derives from `UEngineSubsystem`, which carries no
`BlueprintType`, so neither does it — and the class is therefore never emitted
into the `unreal` stub module. `CreateSourceBuilder` cannot be called from Python.
`UMetaSoundAssetSubsystem` (`MetasoundAssetSubsystem.h:261`) is identical, so
there is no Python route to the node-class registry either.

**The API that is one word away, in full:**

| Function | Line | Signature (trimmed) |
|---|---|---|
| `CreateSourceBuilder` | `MetasoundBuilderSubsystem.h:182` | `(FName, out NodeOutputHandle OnPlay, out NodeInputHandle OnFinished, out TArray<NodeInputHandle> AudioOut, out Result, EMetaSoundOutputAudioFormat = Mono, bool bIsOneShot = true)` |
| `AddNodeByClassName` | `MetasoundBuilderBase.h:179` | `(FMetasoundFrontendClassName, out Result, int32 MajorVersion = 1) → FMetaSoundNodeHandle` |
| `AddGraphInputNode` | `MetasoundBuilderBase.h:137` | `(FName, FName DataType, FMetasoundFrontendLiteral, out Result, bool bIsConstructorInput = false) → OutputHandle` |
| `AddGraphOutputNode` | `MetasoundBuilderBase.h:142` | `(FName, FName DataType, FMetasoundFrontendLiteral, out Result, …) → InputHandle` |
| `ConnectNodes` (handles) | `MetasoundBuilderBase.h:197` | `(NodeOutputHandle, NodeInputHandle, out Result)` |
| `ConnectNodes` (by name) | `MetasoundBuilderBase.h:237` | `(FMetaSoundNodeHandle Src, FName OutName, FMetaSoundNodeHandle Dst, FName InName, out Result)` |
| `SetNodeInputDefault` | `MetasoundBuilderBase.h:512` | `(NodeInputHandle, FMetasoundFrontendLiteral, out Result)` |
| `FindNodeInputByName` / `FindNodeOutputByName` | `:286` / `:298` | for probing before wiring |
| `BuildAndOverwriteMetaSound` | `MetasoundBuilderBase.h:579` | `(TScriptInterface<IMetaSoundDocumentInterface>, bool bForceUniqueClassName = false)` |
| `CreateObjectMetaSoundLiteral` | `MetasoundBuilderSubsystem.h:220` | `(UObject*) → FMetasoundFrontendLiteral` — how a `SoundWave` reference becomes a literal |
| `CreateFloat/Int/Bool/String…Literal` | `:202-229` | primitive literals |

**Two ways to unblock, both one small change:**

- **(A) Engine patch (1 word).** Add `BlueprintType` to
  `UMetaSoundBuilderSubsystem` in `MetasoundBuilderSubsystem.h:163`. Makes the
  whole authoring API scriptable immediately. *Not done here* — patching the
  engine install is outside this task's write scope and would desync the install
  from Epic's build.
- **(B) Project-side forwarder (recommended, ~30 lines, survives engine
  updates).** A `UBlueprintFunctionLibrary` in `GrandpaNight` exposing
  `CreateSourceBuilder`. `UBlueprintFunctionLibrary` is itself `UCLASS(Abstract,
  MinimalAPI)` (`Kismet/BlueprintFunctionLibrary.h:14`) with no `BlueprintType`,
  so a library is **also** invisible to Python — the forwarder must instead be a
  `UFUNCTION(BlueprintCallable)` on an existing `BlueprintType` class, or the
  authoring must be driven from C++ / a Blueprint utility actor, which is the
  honest recommendation: **the graphs are a sound-design task, not a scripting
  task.** See §8.

### 1.2 `USoundWave` has no "bypass external serializer" switch

Searched: `Engine\Source` for `xternal [Ss]erializer` → **zero hits**.
`SoundWave.h` has no such `UPROPERTY`. The nearest things are `bInlineChunk`
(`SoundWave.h:132`) and the deprecated `StreamingPriority` (`:433`). The question
is moot; nothing to set. Recorded so nobody goes looking again.

### 1.3 Three API traps that would have produced silent no-ops

These are the same failure class as `r.NGX.DLSS.*` and `gc.AssetClustreringEnabled`
(AGENTS.md §2.6). Each is proven, not suspected.

1. **`unreal.SoundGroup` does not exist.** `ESoundGroup` is a plain `UENUM()`
   (`Engine/Source/Runtime/Engine/Classes/Sound/SoundGroups.h:9`), and
   `PyGenUtil.cpp:1583-1599 IsScriptExposedEnum()` returns true *only* for a
   Blueprint-generated enum or one with `BlueprintType`. So
   `USoundWave::SoundGroup` — although it *is* reachable as a property, because
   `EditAnywhere` sets `CPF_Edit` and `PyGenUtil.cpp:1804-1810` exports `CPF_Edit`
   properties while `GIsEditor` — has no nameable Python enum to assign. The
   script probes for it and, if absent, reports a one-click manual step rather
   than pretending it applied. Manual fix: select the asset → Details → **Info →
   Group = Effects**.
2. **`unreal.SoundAssetCompressionType` *does* exist** (`SoundWave.h:347` is
   `UENUM(BlueprintType)`). This is the one that actually matters, and it works.
3. **A UFUNCTION with both a return value and an out-parameter may or may not
   arrive as a tuple.** The script does not bet on either shape: it unpacks
   defensively and then falls back to `unreal.load_asset(<path>)`
   (`PyCore.cpp:1571`, `:2077`), which is unambiguous.

---

## 2. The asset tree this pass produces

`SW_` prefix is deliberate — see §5.2. Nothing else in the project uses it.

```
/Game/Audio/
├── Ambience/                                  8 SoundWave  (6 beds + 2 thunder)
│   ├── SW_Park_Ambience
│   ├── SW_Rain_Bed_Medium
│   ├── SW_Rain_Bed_Heavy
│   ├── SW_Wind_Bed_Low
│   ├── SW_Wind_Bed_Gusty
│   ├── SW_Factory_RoomTone
│   ├── SW_Distant_Thunder
│   └── SW_Distant_Thunder_Close
│
└── SFX/                                       41 SoundWave
    │
    ├── Footsteps/  (18)  SW_Footstep_WetConcrete_01 … _06
    │                     SW_Footstep_Gravel_01      … _06
    │                     SW_Footstep_MetalGrate_01  … _06
    │
    ├── Props/     (11)  SW_Metal_Creak_01/02/03, SW_Door_Swing, SW_Chain_Rattle,
    │                     SW_Valve_Hiss, SW_Ratchet_Clank, SW_Paper_Rustle,
    │                     SW_Glass_Break, SW_Bucket_Drop, SW_Ladder_Rung
    │
    ├── Stingers/   (4)  SW_Stinger_Approach, SW_Stinger_Whisper,
    │                     SW_Stinger_Jumpscare, SW_Stinger_Death
    │
    └── Endo/       (8)  SW_Endo_Step_Metal_01 … _04, SW_Endo_Servo_Whine,
                          SW_Endo_Jaw_Open, SW_Endo_Jaw_Clack, SW_Endo_Metal_Impact
```

**Total 49 SoundWave.** Verified 49/49 against `Audio\Generated\` and against
`MANIFEST.md` §2 — ids, durations, peaks, RMS, true-peaks, sample rates and the
six-file loop set all match with zero discrepancies.

> The script flattens the four sub-groups into `SFX/` as one folder rather than
> creating the four sub-folders above, because **UE 5.8 exposes no Python
> directory-creation API** (`UEditorAssetSubsystem::MakeDirectory` exists at
> `EditorAssetSubsystem.h:339` but that class is `UCLASS(MinimalAPI)` and not
> script-exposed). If you want the sub-folders, create them in the Content
> Browser first — the import is a drag-drop away and the settings table in §3
> applies unchanged.

**And the four graphs, which do not exist yet:**

```
/Game/Audio/MetaSounds/
├── MS_Footstep        (Mono one-shot)      <- recipes in section 4.1
├── MS_Ambience_Bed    (Mono, looping)      <- recipes in section 4.2
├── MS_Stinger         (Stereo one-shot)    <- recipes in section 4.3
└── MS_Endo            (Mono one-shot)      <- recipes in section 4.4
```

---

## 3. Import settings table

All 49 assets get the same three settings plus the looping flag. The reasons are
in `setup_metasound.py`'s header; the short version:

| Setting | Value | Engine property | Why |
|---|---|---|---|
| Compression | **PCM** (lossless) | `SoundAssetCompressionType` (`SoundWave.h:467-468`) | All sources are procedurally generated 16-bit PCM; re-encoding to a perceptual codec would be a second lossy generation for no size problem at 9.5 MB total (`MANIFEST.md` §4). Matches `DefaultEngine.ini:500 DefaultAudioCompressionType=PCM`. |
| Sound group | **Effects** | `SoundGroup` (`SoundWave.h:446-447`) | `SOUNDGROUP_Effects`, matching what `UGNAudioDirector` already assigns at `GNAudioDirector.cpp:915`. **Requires the manual step in §3.1.** |
| Looping | **true for the 6 beds only**, false for the other 43 | `bLooping` (`SoundWave.h:449-451`) | The six beds are built on a **circular timeline** — every noise field is periodic, every filter is an exact-length circular FFT convolution, every one-shot event wraps (`MANIFEST.md` §1) — and all six pass the seam test. The engine's own sample-exact loop therefore reproduces the verified seam with no re-queue logic. |
| Sample rate | *(not set)* | `SampleRateQuality` (`SoundWave.h:440-441`) | Inert: `DefaultEngine.ini:35 bResampleForDevice=False`, files are already 48 kHz (`DefaultEngine.ini:23`, `:36`). Setting it would imply resampling that never happens. |
| Compression quality | *(not set)* | `CompressionQuality` (`SoundWave.h:427-429`) | Its `EditCondition` is `SoundAssetCompressionType != PCM && != ADPCM` — **ignored for PCM**. Writing a value would be cosmetic noise in the details panel. |
| Channels | **1 (mono)** | read-only, `SoundWave.h:791-792` | `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`) and the 16-bit-per-channel gate (`SoundWave.cpp:1812-1817`) make 7.1.4 unrepresentable; mono + in-engine spatialisation is strictly more useful (`MANIFEST.md` §6). |
| Bit depth | **16** | enforced by the importer | `SoundWave.cpp:1812-1817` returns false for anything else. |
| `AudioMaxChannels` | **untouched, stays 32** | `DefaultEngine.ini:26` | It is a **voice** cap (`WindowsTargetSettings.h:96-99`, "channels (voices)"), not a channel count. This script writes no config and no cvar. |

### 3.1 The one manual per-asset step

For each of the 49: **Details → Info → Group = Effects.** 49 clicks, or select
all 49 in the folder and set it once (the details panel multi-edits). The reason
is §1.3 trap 1 — not a missing feature, a missing metadata word on the enum.

---

## 4. Node-graph recipes

**Node class names are `(Namespace, Name, Variant)` triples.** Both namespaces in
this plugin are the literal string `"UE"`:
`MetasoundEngineNodesNames.cpp:9` (`EngineNodes::Namespace`) and
`MetasoundStandardNodesNames.cpp:11` (`StandardNodes::Namespace`). The
audio-processing node variant is the literal `"Audio"`
(`MetasoundStandardNodesNames.cpp:12`, `AudioVariant`).

**The single best reference is in-engine:** `MetasoundRandomizerTemplate.cpp:196-278`
is a complete C++ implementation of "random wave player with a pitch jitter",
built through the same builder API. Read it before building anything.

### 4.0 Verified node reference

| Class name triple | Source |
|---|---|
| `("UE", "Wave Player", "Mono" \| "Stereo" \| "Quad" \| "5dot1" \| "7dot1")` | `MetasoundWavePlayerNode.cpp:147`; variants `MetasoundEngineNodesNames.cpp:11-15` |
| `("Array", "Random Get", <arrayTypeName>)` | `MetasoundArrayRandomNode.cpp:39`; `MetasoundRandomizerTemplate.cpp:229` |
| `("Array", "Get", <arrayTypeName>)` | `MetasoundArrayNodes.cpp:199` |
| `("UE", "RandomFloat", "")` | `MetasoundRandomizerTemplate.cpp:242` |
| `("UE", "Multiply", "Audio")` | `MetasoundMathNodes.cpp:1415` (class-name macro at `:33`) |
| `("UE", "Multiply", "Audio by float")` | `MetasoundMathNodes.cpp:1417` (macro at `:46`) — **this is the Gain node**; its keywords include "gain" (`:70-75`) |
| `("UE", "Add", "Audio")` | `MetasoundMathNodes.cpp:1403` |
| `("UE", "Limiter", "Audio")` | `MetasoundLimiterNode.cpp:83` |
| `("Delay", "Delay", "AudioBufferDelayTime")` | `MetasoundDelayNode.cpp:73` — note the **namespace is `Delay`, not `UE`** |
| `("Crossfade", "Trigger Route (<DataTypeName>, <NumInputs>)", <DataTypeName>)` | `MetasoundCrossfadeNode.cpp:186`, operator name built at `:179` |
| `("UE", "TriggerRepeat", "")` | `MetasoundTriggerRepeatNode.cpp:204` |
| `("UE", "Trigger Once", "")` | `MetasoundTriggerOnceNode.cpp:164` |
| `("UE", "Trigger Delay", "")` | `MetasoundTriggerDelayNode.cpp:152` |
| `("UE", "Trigger Control", "")` | `MetasoundTriggerControlNode.cpp:202` |
| `("UE", "Trigger Filter", "")` | `MetasoundTriggerCoinNode.cpp:204` |
| `("UE", "Trigger Counter", "")` | `MetasoundTriggerCounterNode.cpp:226` |
| `("UE", "TriggerOnThreshold", <valueType>)` | `MetasoundTriggerOnThresholdNode.cpp:269` |
| `("UE", "One-Pole Low Pass Filter", "Audio")` | `MetasoundBasicFilters.cpp:529` |
| `("UE", "Biquad Filter", "Audio")` | `MetasoundBasicFilters.cpp:819` |
| `("UE", "Ladder Filter", "Audio")` | `MetasoundBasicFilters.cpp:165` |
| `("UE", "State Variable Filter", "Audio")` | `MetasoundBasicFilters.cpp:347` |
| `("UE", "Stereo Delay", "Audio")` | `MetasoundStereoDelayNode.cpp:368` |
| `("UE", "Stereo Panner", "")` | `MetasoundStereoPannerNode.cpp:212` |
| `("UE", "InterpTo", "Audio")` | `MetasoundInterpToNode.cpp:143` |
| `("UE", "Envelope Follower", "")` | `MetasoundEnvelopeFollowerNode.cpp:232` |
| `("UE", "Diffuser", "Audio")` | `MetasoundDiffuserNode.cpp:42` |
| `("UE", "WaveShaper", "Audio")` | `MetasoundWaveShaperNode.cpp:159` |
| `("UE", "Noise", "Audio")` | `MetasoundNoiseGenerator.cpp:215` |
| `("UE", "LFO", "Audio")` | `MetasoundOscillatorNodes.cpp:968` |
| `("UE", "Sine" \| "Saw" \| "Square" \| "Triangle", "Audio")` | `MetasoundOscillatorNodes.cpp:308, 449, 725, 856` |
| `("UE", "Decibels to Linear Gain", <DataTypeName>)` | `MetasoundDecibelsToLinearGain.cpp:104` (operator name at `:99`) |
| `("UE", "Get Wave Duration", " ")` | `MetasoundWaveInfoNode.cpp:82` — **the variant is a single space character.** A real trap. |
| `("Output", "Audio:Mono" \| "Audio:Stereo", <accessVariant>)` | `MetasoundAudioFormats.cpp:421, 191` |
| `("Input", "Audio:Mono" \| "Audio:Stereo", <accessVariant>)` | `MetasoundAudioFormats.cpp:545, 316` |
| `("Literal", <DataTypeName>, "")` | `MetasoundLiteralNode.cpp:34` |

**Wave Player pin names** — `MetasoundWavePlayerNode.cpp:26-57`:

- inputs: `Play`, `Stop`, `Wave Asset`, `Start Time`, `Pitch Shift`, `Loop`,
  `Loop Start`, `Loop Duration`, `Maintain Audio Sync`
- outputs: `On Play`, `On Finished`, `On Nearly Finished`, `On Looped`,
  `On Cue Point`, `Cue Point ID`, `Cue Point Label`, `Loop Percent`,
  `Playback Location`, `Playback Time`, and the audio outs
  `Out Mono` / `Out Left` / `Out Right` / `Out Front Left` / `Out Front Right` /
  `Out Front Center` / `Out Low Frequency` / `Out Side Left` / `Out Side Right` /
  `Out Back Left` / `Out Back Right`

**Data type names** — `MetasoundPrimitives.cpp:114-120`,
`MetasoundEngineModule.cpp:51`, `MetasoundAudioFormats.cpp:628-629`:

| Type | Registered name |
|---|---|
| `FWaveAsset` | `WaveAsset` |
| `FAudioBuffer` (in-node, channel-agnostic) | `Audio` |
| `FMonoAudioFormat` (graph interface) | `Audio:Mono` |
| `FStereoAudioFormat` (graph interface) | `Audio:Stereo` |
| primitives | `Bool`, `Int32`, `Float`, `String`, `Trigger`, `Time` |

> **`UNVERIFIED` — the `Random Get` variant string.** The class name is built from
> `GetMetasoundDataTypeName<TArray<FWaveAsset>>()`
> (`MetasoundRandomizerTemplate.cpp:37`, `:227`), and that template resolves
> through `TDataReferenceTypeInfo<TArray<T>>::TypeName`
> (`MetasoundGraphCore/Public/MetasoundDataTypeGetTraits.h:34-40`) whose array
> specialisation I did not locate a literal for. It is very likely
> `"WaveAsset[]"`. **What would settle it, in 30 seconds:** add a node in the
> editor, right-click it → *Copy Class Name*, or read the graph's `ClassNames`
> in the asset's details. Do not hand-type the recipe into C++ until it is read
> off a real node.

---

### 4.1 `MS_Footstep` — surface-switched player, Mono, one-shot

**Graph inputs** (Int32 / Int32 / Float):

| Name | Type | Range | Meaning |
|---|---|---|---|
| `InSurface` | `Int32` | **0–2** | `0=WetConcrete, 1=Gravel, 2=MetalGrate` |
| `InThreatState` | `Int32` | 0–4 | mirrors `EGNThreatState` (`GNGameTypes.h:9-16`) |
| `InIntensity` | `Float` | 0–1 | gait / effort |

> ⚠ **`InSurface` disagrees with `audio_execution_plan.md:65`.** The plan
> specifies `0=Gravel, 1=Puddle, 2=Grass, 3=Wood, 4=Metal` — five surfaces, three
> of which (`Puddle`, `Grass`, `Wood`) **do not exist as audio at all**
> (`MANIFEST.md` §7), and whose ordinals disagree with the shipped enum. The
> C++ is the authority: `EGNSurface` is `WetConcrete=0, Gravel=1, MetalGrate=2`
> (`GNAudioDirector.h:113-121`), pinned by nothing but its own declaration.
> **The recipe below follows the C++. The plan's §2.2 row is stale and should be
> amended, not the enum.** See §5.3.

**Graph** (3 parallel surface chains, summed):

```
UE.Source.OnPlay ──────────────────────────────────┬─► [Trigger Once] ─┐
                                                    │                   │
InSurface (int32) ─► [Crossfade ("Trigger Route (Audio, 3)", "Audio")]
                        Crossfade Value ◄──────────┘   (0.0 / 0.5 / 1.0 selects
                                                        exactly one branch)
```

Per-surface chain, ×3:

| # | Node | Pins set | Notes |
|---|---|---|---|
| 1 | `("Array", "Random Get", "WaveAsset[]")` | `In Array` ← literal of 6 `SoundWave` refs; `Next` ← the trigger | 6 variants per surface (`MANIFEST.md` §2) |
| 2 | `("UE", "RandomFloat", "")` | `Min` = 0.92, `Max` = 1.08 | ±8 % pitch — matches `GNAudioDirector::FootstepPitchJitter = 0.08` (`GNAudioDirector.h:376`) |
| 3 | `("UE", "Wave Player", "Mono")` | `Wave Asset` ← node 1 `Value`; `Play` ← node 1 `On Next`; `Pitch Shift` ← node 2 `Value`; `Loop` = false | |
| 4 | `("UE", "Multiply", "Audio by float")` | `AdditionalOperands` = the per-surface trim | |

**Per-surface trim — from the measured sample peaks, not by ear:**

| Surface | Measured peak | Trim | Linear |
|---|---|---|---|
| `MetalGrate` | −7.50 dBFS | **+0.00 dB** (reference) | 1.000 |
| `WetConcrete` | −9.50 dBFS | **+2.00 dB** | 1.259 |
| `Gravel` | −11.00 dBFS | **+3.50 dB** | 1.498 |

These three numbers are **byte-identical to `UGNAudioDirector::SurfaceGainOffsetDb`**
(`GNAudioDirector.cpp:670-692`), so the graph and the director cannot disagree.
The equalisation holds on true peak too: after the trim the three worst-case
true peaks are MetalGrate −6.64, WetConcrete −6.68, Gravel −6.73 dBTP, all still
5.6 dB under the −1 dBTP budget (`MANIFEST.md` §2).

**Anti-machine-gun:** the `Random Get` already gives 6 distinct variants, and the
±8 % pitch jitter is what stops the *same* variant landing twice in a row and
keeps 0.31 s clips from phase-locking into a buzz. That is the same reasoning as
`GNAudioDirector.cpp:722-731`. **Do not add a no-repeat window** — the plan
suggests one (`audio_execution_plan.md:65`); with 6 variants at ≤5 steps/s
(`GNAudioDirector.h:373`) the birthday probability of an immediate repeat is 1/6
and pitch jitter already breaks the ear's ability to pair them.

**Output:** 3 × `Multiply("Audio by float")` → `("UE", "Add", "Audio")` ×2 →
graph output `("Output", "Audio:Mono", <access>)`, pin `Out Mono`.
`Wave Player.On Finished` → graph output `On Finished` (one-shot interface,
per `MetasoundRandomizerTemplate.cpp:268-271`).

---

### 4.2 `MS_Ambience_Bed` — six looping beds with crossfade, Mono, looping

**This is NOT a channel bed.** The plan (§2.2, §2.3) specified a multichannel
7.1.4 bed. That is closed negative: `SPEAKER_Count = 8` with no height speakers
(`AudioSpeakers.h:5-16`) means 7.1.4 has no representation at all
(`audio_integration_gap_2026-09-27.md` §0.1). **Mono + in-engine spatialisation
per source** is the correct substitute and is what the six source files are
(`MANIFEST.md` §6).

**Graph inputs** (Float / Float): `InStormIntensity` 0–1, `InThreatTension` 0–1.

**Per bed, ×6** — `Rain_Bed_Medium`, `Rain_Bed_Heavy`, `Wind_Bed_Low`,
`Wind_Bed_Gusty`, `Factory_RoomTone`, `Park_Ambience`:

| # | Node | Pins |
|---|---|---|
| 1 | `("UE", "Wave Player", "Mono")` | `Wave Asset` = the `SoundWave`; **`Loop` = true**; `Loop Start` = 0; `Loop Duration` = negative (whole file) |
| 2 | `("UE", "Multiply", "Audio by float")` | per-bed trim from `MANIFEST.md` §2 RMS |

**Why `Loop` = true is right here, not a convenience:** the six beds are built on
a circular timeline, and all six pass a three-part seam test where the seam step
falls inside the file's own interior step distribution
(`MANIFEST.md` §1, all six `PASS`). The engine's sample-exact loop therefore
reproduces the verified seam. The generator's own loop check is regression-tested
— 6 as-built files accepted, 12 injected holes rejected, every run.

**Crossfade between states** — the plan's "smooth crossfade between states" is
one node per channel:

```
("Crossfade", "Trigger Route (Audio, 2)", "Audio")
   In 0 ◄── current bed chain
   In 1 ◄── incoming bed chain
   Crossfade Value ◄── smoothed float driven by InStormIntensity
   Out ──► graph output
```

> The smoothing of that `Crossfade Value` is a design decision, not a node I have
> verified. The only `Interpolate` family class name confirmed from source is
> `("UE", "InterpTo", "Audio")` (`MetasoundInterpToNode.cpp:143`) and its variant
> is `"Audio"`, so it is an **audio** Interpolate-To, not a float one — it will
> not drive a scalar pin. **`UNVERIFIED`:** the float-typed interpolation node.
> Settle it by searching the node browser for `Interpolate` and reading the
> class name off a float-typed instance. Whatever it is, it must be a
> *smoothed* follower, not `InStormIntensity` wired straight in — the point of
> the crossfade is that a state change ramps, and the C++ reference uses
> `EAudioFaderCurve::SCurve` for exactly this reason
> (`GNAudioDirector.cpp:564`, `:981`).

Build **three** of these — one per ambience channel — to mirror the C++'s
`EGNAmbienceChannel { Rain, Wind, Room }` (`GNAudioDirector.h:124-133`) and its
per-state mix table (`GNAudioDirector.cpp:397-458`). That table is already
RMS-derived and is the right source for the trims:

| State | Rain | Wind | Room | Stinger |
|---|---|---|---|---|
| Wander | `Park_Ambience` −6 | `Wind_Bed_Low` −9 | — | — |
| Stalk | `Rain_Bed_Medium` −5 | `Wind_Bed_Low` −6 | `RoomTone` −12 | `Stinger_Approach` −4 |
| Charge | `Rain_Bed_Heavy` −3 | `Wind_Bed_Gusty` −5 | `RoomTone` −14 | `Stinger_Whisper` −8 |
| Attack | `Rain_Bed_Heavy` 0 | `Wind_Bed_Gusty` −2 | `RoomTone` −12 | `Stinger_Jumpscare` 0 |
| Retreat | `Park_Ambience` −8 | `Wind_Bed_Low` −12 | `RoomTone` −8 | — |

**Randomised loop point.** The plan's `Trigger Repeat (Random 25–70 s)` for distant
thunder becomes `("UE", "TriggerRepeat", "")` feeding a second `Random Get` over
`[SW_Distant_Thunder, SW_Distant_Thunder_Close]` and a one-shot Wave Player with
`Loop` = false. **Leave the beds themselves on whole-file looping** — randomising
a bed's loop point inside a file that was *built* to be seamless would trade a
proven seam for an unproven one.

**Distant thunder** is wired but **not scheduled**, matching
`GNAudioDirector.cpp:204-209`: a thunder roll wants weather state the project does
not have, and a timer would be a guess.

---

### 4.3 `MS_Stinger` — four stingers with a mix-safe limiter, Stereo, one-shot

**Graph input:** `InVariant` (Int32, 0–3; 3 = "no override, pick at random").

| # | Node | Pins |
|---|---|---|
| 1 | `("Array", "Random Get", "WaveAsset[]")` | 4 entries: Approach, Whisper, Jumpscare, Death |
| 2 | `("UE", "Wave Player", "Stereo")` | `Wave Asset` ← node 1 `Value`; `Play` ← `UE.Source.OnPlay`; `Pitch Shift` = 0 |
| 3 | `("UE", "Limiter", "Audio")` | **the mix-safety node — see below** |

**Limiter settings** (`MetasoundLimiterNode.cpp:23-29` — inputs `Audio`,
`Input Gain dB`, `Threshold dB`, `Release Time`, `Knee`; output `Audio`):

| Pin | Value | Why |
|---|---|---|
| `Threshold dB` | **−1.5** | `Stinger_Jumpscare` is already normalised to a **measured −1.50 dBTP** (16× oversampled), `MANIFEST.md` §4 |
| `Input Gain dB` | **+1.0** | 1 dB of make-up so a −1.5 dBTP source still reaches a usable level |
| `Release Time` | **0.050 s** | short enough that a 0.78 s stinger is not audibly ducked after the hit (`T` = 11 ms) |
| `Knee` | soft | a hard knee on a 6–9 kHz-heavy file clicks |

> **Do not add an extra trim to `Stinger_Jumpscare`.** It is the only file in the
> batch normalised on true peak rather than sample peak: **−6.49 dBFS sample,
> −1.50 dBTP**, i.e. it already carries 0.50 dB of margin under the −1 dBTP
> budget (`MANIFEST.md` §4). A −1 dBFS *sample* limit would have let it through
> **5 dB hot** — that is the entire reason it was normalised the way it was.
> `GNAudioDirector.cpp:437-445` also adds zero trim for the same reason.

The plan's "50–100 ms silent pre-roll baked in" (`audio_execution_plan.md:67`)
is **already satisfied upstream**: the generator attack for this stinger is
`T = 11 ms` and the same recipe is documented at `MANIFEST.md` §5. There is no
dead air to fix, and adding pre-roll would only delay it.

Output: → graph output `("Output", "Audio:Stereo", <access>)`, pins
`Out Left` + `Out Right`. `On Finished` → graph output.

---

### 4.4 `MS_Endo` — eight Grandpa layers, Mono, one-shot

**This replaces the plan's `MS_Whisper`.** The brief's `MS_Endo` is the right
name for what actually exists: `MANIFEST.md` §7 is explicit that
`Stinger_Whisper` is "a single 1.9 s breathy bed, not the 13 whisper files
`SFX_SOURCING_PLAN.md` 2.1 asks for". Naming it `MS_Endo` keeps the asset name
honest about its content.

**Graph inputs:** `InLayer` (Int32 0–7), `InJawOpen` (Float 0–1).

| # | Layer | Loop | Role |
|---|---|---|---|
| 0–3 | `SW_Endo_Step_Metal_01…04` | via `Random Get` | **his primary early-warning channel** |
| 4 | `SW_Endo_Servo_Whine` | yes | 210→690 Hz gear whine, rising |
| 5 | `SW_Endo_Jaw_Open` | no | 1.05 s ratchet-unwind |
| 6 | `SW_Endo_Jaw_Clack` | no | 0.28 s hollow snap |
| 7 | `SW_Endo_Metal_Impact` | no | 88 Hz 8-partial cluster |

**Graph:**

| # | Node | Pins |
|---|---|---|
| 1 | `("Array", "Random Get", "WaveAsset[]")` | `In Array` = the 4 `Endo_Step_Metal_*`; `Next` ← `UE.Source.OnPlay` |
| 2 | `("UE", "RandomFloat", "")` | `Min` = 0.92, `Max` = 1.08 |
| 3 | `("UE", "Wave Player", "Mono")` | `Wave Asset` ← 1 `Value`; `Play` ← 1 `On Next`; `Pitch Shift` ← 2 `Value` |
| 4 | `("UE", "Wave Player", "Mono")` | `Wave Asset` = `SW_Endo_Servo_Whine`; `Play` ← a `("UE", "Trigger Repeat", "")`; `Loop` = true |
| 5 | `("UE", "Wave Player", "Mono")` | `Wave Asset` = `SW_Endo_Jaw_Open`; `Play` ← `InJawOpen` rising edge |
| 6 | `("UE", "Wave Player", "Mono")` | `Wave Asset` = `SW_Endo_Jaw_Clack`; `Play` ← `("UE", "Trigger On Threshold", "Float")` on `InJawOpen` |
| 7 | `("UE", "Wave Player", "Mono")` | `Wave Asset` = `SW_Endo_Metal_Impact`; `Play` ← `("UE", "Trigger Once", "")` |
| 8–11 | `("UE", "Add", "Audio")` ×3 | sum 3+4+5, +6, +7 |

**The ±8 % pitch jitter on the steps is not polish, it is the feature.**
`Endo_Step_Metal_01…04` are 0.628–0.671 s and he emits them on a cadence, so
unvaried they phase-lock into a machine hum. The same reasoning and the same
constant is already in the C++ at `GNAudioDirector.cpp:794-802`, which applies
`FootstepPitchJitter` to Endo one-shots specifically.

**The jaw clack is wired to `InJawOpen`, not to a trigger.** `Endo_Jaw_Open`
descends across its 1.05 s (a jaw sustains while its resonance falls —
`MANIFEST.md` §5, which is why its amplitude ADSR was removed) and
`Endo_Jaw_Clack` is the transient at its end. Driving the clack off a threshold
on `InJawOpen` keeps the two locked to the same gesture instead of letting them
drift as two independent one-shots.

**Where it plays:** `PlayEndoOneShot` is the *spatial* path in the C++
(`GNAudioDirector.cpp:786-820`) with `EndoFalloffCm = 6000` and a logarithmic
curve, chosen so he is audible across the whole approach band
(`NearProximityDistance` 3600 cm, `CloseProximityDistance` 1200 cm —
`GrandpaNightGameMode.h:88-90`). A MetaSound that plays the Endo layers 2D would
delete the game's core information channel, because **he hunts by sound**.

> **Occlusion is NOT wired and must not be pretended.** `PlayEndoOneShot` is
> distance-aware but not occlusion-aware
> (`GNAudioDirector.cpp:809-816`): there is no occlusion path in the module, and
> the Resonance plugin that would provide one has **no ReverbVolumes yet**. See §7.

---

## 5. Mismatch check against `GNAudioDirector`

### 5.1 The clip ids match — 49/49, exactly

`UGNAudioDirector::GClipTable` (`GNAudioDirector.cpp:165-210`) lists 49 explicit
ids, and each is **the filename stem** of a file in `Audio\Generated\`.
`ClipFilePath` builds `FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) /
"Audio/Generated" / (ClipId + ".wav")` (`GNAudioDirector.cpp:1064-1066`).

**Verified programmatically against the manifest and the directory: 49 ids, no
duplicates, zero ids in one place and not the other, zero value discrepancies on
duration / peak / RMS / true-peak / sample rate, and the six-file loop set
matches exactly.** The six looping ids and the 43 one-shot ids are exactly the
`bLooped` column in `GClipTable`.

### 5.2 …but the director never reads `/Game`, so asset names are a *separate* namespace

**This is the finding that matters most for anyone wiring this up later.**

`UGNAudioDirector` streams PCM off disk into `USoundWaveProcedural` and never
touches `Content/` at all — by design (`GNAudioDirector.h:1-7`, and
`.cpp:1046-1063`, which explains there is no pak and no `/Game/` mount for
`Audio/Generated`). The 49 `SoundWave` assets this pass imports are therefore an
**additive second audio path**, not a replacement.

Consequences, stated so nobody trips on them:

- The `SW_` prefix keeps the two namespaces disjoint on purpose. A `SoundWave`
  named `Rain_Bed_Medium` and a director clip id `Rain_Bed_Medium` would be two
  different things with one name, and the director's log line
  (`GNAudioDirector.cpp:1113`) would read ambiguously.
- **No change to `GNAudioDirector` is needed or proposed.** It already names all
  49 clips, already applies the per-surface trims, already randomises pitch and
  level, already rate-limits footsteps, already crossfades beds, and already logs
  its whole mixer state to one greppable line. The MetaSounds are for a *future*
  decision about which path owns playback — not a prerequisite for audio existing.
- If that decision is ever made, the mapping is mechanical and complete:
  clip id `X` → `/Game/Audio/{Ambience,SFX}/SW_X`. §2 is that table.

### 5.3 The mismatches that DO exist

| # | Mismatch | Detail | Verdict |
|---|---|---|---|
| 1 | **`InSurface` enum** | Plan `audio_execution_plan.md:65` says `0=Gravel, 1=Puddle, 2=Grass, 3=Wood, 4=Metal`. C++ `GNAudioDirector.h:113-121` says `WetConcrete=0, Gravel=1, MetalGrate=2`. Three of the plan's five surfaces **have no audio at all** (`MANIFEST.md` §7 lists WetAsphalt, WoodPlank, StandingWater as still missing; Puddle/Grass are not in the batch at all). | **C++ wins. Amend the plan.** The recipes in §4 follow the enum. |
| 2 | **Asset names** | Plan §3.4 wants `MS_Footstep` / `MS_Whisper` / `MS_Stinger` / `MS_Ambience` in `/Game/GrandpaNight/Audio/MetaSounds/`. Brief wants `MS_Footstep` / `MS_Endo` / `MS_Stinger` / `MS_Ambience_Bed` in `/Game/Audio/`. | **Brief wins** on names and root: `MS_Endo` is honest about content that is Endo layers and not 13 whisper files, and `/Game/Audio/` is where the assets actually go. Folder root is now consistent between script, plan and reality. |
| 3 | **MetaSound count** | Plan §3.1 lists 4 MetaSoundSources. The brief lists 4, with `MS_Whisper` → `MS_Endo`. | Same count, one substitution. No conflict. |
| 4 | **Footstep count** | Plan §2.2 wants 5 surfaces × 5 states × ≥3 variants = 75+. Batch has 3 surfaces × 6 variants = 18, **no state axis** (`GNAudioDirector` only distinguishes gaits — no `EPhysicalSurface` trace, no seam to report one; `MANIFEST.md` §6). | **Open, honestly.** A `<state>` slot in the filename would be a lie today. 18 of 75. |
| 5 | **Bed format** | Plan §2.3 / §2.2 want a 7.1.4 channel bed. Engine caps at 8 channels, 16-bit (`AudioSpeakers.h:5-16`, `SoundWave.cpp:1812-1823`). | **Closed negative.** Mono + per-source spatialisation. See §4.2. |
| 6 | **Loudness targets** | Plan §2.5 targets are LUFS-based (−28 rain, −32 wind, −24 footsteps, −16 stinger). `MANIFEST.md` §7: "BS.1770-4 integrated loudness is not implemented here, so those targets are `UNVERIFIED`". | **Open.** Peak and RMS are measured; LUFS is not. Do not quote the plan's targets as met. |
| 7 | **Reverb** | Plan §2.4 wants 4 reverb zones. Zero exist. | **Open.** See §7. |
| 8 | **Beds are stopgaps** | `MANIFEST.md` §7: 10–12 s beds repeat ~30–50× per 6-hour night (`GrandpaNightGameMode.h:33`, 60 real seconds per game hour). "A 10 s bed is the right length to *prove* a loop is seamless and the wrong length to ship." | **Open.** Long variants + a crossfade chain are owed. |

---

## 6. Reverb zones — the gap nothing in this pass can close

**Zero `ReverbEffect` assets and zero `AudioVolume` actors exist in the project.**
Confirmed by `audio_integration_gap_2026-09-27.md` §1.3 (a name-filtered sweep of
the whole project for `Sound|Audio|Meta|Reverb|Ambient|…` returned only
`M_MetalPlates006` false positives) and §3.3 / §3.4.

**Neither can be created from Python, and for different reasons:**

- **`ReverbEffect` is a data asset** with a Resonance-authored parameter payload.
  `ReverbPlugin=Resonance Audio` is already correct at `DefaultEngine.ini:30` and
  the plugin is installed, so the asset type exists — but the parameters are
  authored in an editor UI, and there is no Python constructor path for a
  Resonance reverb preset.
  **UNVERIFIED:** that the literal string `Resonance Audio` resolves to
  `ResonanceAudio.uplugin` in 5.8.3 — inherited from the gap audit §8 and not
  re-traced. What would settle it: open any ReverbEffect asset and confirm the
  Resonance editor opens, or trace the `ReverbPlugin` read in
  `Runtime/Engine/Private/Audio.cpp` to its registration call.
- **`AudioVolume` is a level actor.** It has to be *placed* in
  `L_ParkNight.umap` / `L_FactoryNight.umap`. That is a map edit, and both the
  maps and `Content/` were explicitly out of scope for this pass.

**The four presets, with the plan's RT60 starting points
(`audio_execution_plan.md:95`):**

| Asset | Zone | RT60 |
|---|---|---|
| `Reverb_Park_Open` | open field | 0.8 s |
| `Reverb_Park_TreeLine` | tree line | 1.2 s |
| `Reverb_Kiosk_Interior` | kiosk interior | 2.2 s |
| `Reverb_Utility_Structure` | utility structure | 3.5 s |

Place as `AV_Reverb_*` actors, 4–8 of them, each carrying one effect.

**The one line not to touch:** `DefaultEngine.ini:30 ReverbPlugin=Resonance
Audio`. It is already right. Blanking it while adding reverb zones would break
them.

**Until this exists, the honest statement about the mix is:** distance-attenuated
but not occluded, dry beds, dry VO. `GNAudioDirector.cpp:809-816` says so in
code, and the beds are dry by design because "the rooms come from ReverbVolumes
in-engine, and those do not exist yet" (`MANIFEST.md` §7).

---

## 7. What is still blocked on the plan's own terms

| Plan stage | Reality | Verdict |
|---|---|---|
| §5 Stage 1 — engine scaffolding | 49 `SoundWave` + 0 MetaSounds after this pass; the plan's "fix `AudioMaxChannels` 8 → 96" is **stale and wrong** — the file says 32, and it is a **voice** cap (`WindowsTargetSettings.h:96-99`; gap audit §0.2) | partially unblocked; **do not "fix" that ini line** |
| §5 Stage 5 — footsteps / whispers / stingers | 18 + 4 + 8 = 30 of the required 75+ footstep files; no `wh_*` set at all | partial |
| §5 Stage 6 — fill MetaSounds, wire threat state | 0 graphs; **blocked on §1.1**; and the C++ director already wires threat state without any MetaSound (`GNAudioDirector.cpp:461-492`) | blocked / partly moot |
| §5 Stage 7 — mix pass, ducking | blocked on SoundClass/Submix assets (0 exist) and on the LUFS gap (#6) | blocked |
| §5 Stage 8 — QA matrix | needs the graphs | blocked |

---

## 8. Build order for the main thread, with a verification step per stage

Each stage has a **verification that can fail**. Do not advance on a stage whose
verification is unproven.

### Stage 0 — create the two folders *(manual, 20 s)*

Content Browser → right-click `Content` → **Create Folder** → `Audio`; inside it
`SFX` and `Ambience`.

- **Verify:** both folders visible in the tree.
- **Why manual:** UE 5.8 has no Python directory API (§2). Skipping this is the
  single most likely cause of a failed first import run — the script detects the
  case and says so, but a folder that exists removes the question.

### Stage 1 — run the import script

Editor → **Tools → Execute Python Script…** → `E:\GNight\_staging\build\setup_metasound.py`
(or the Python console: `py "E:/GNight/_staging/build/setup_metasound.py"`).

- **Verify — the script prints its own report, and it must show:**
  1. `[0] API CAPABILITY PROBE` — `InterchangeManager`, `InterchangeSourceData`,
     `ImportAssetParameters`, `SoundWave` all **YES**.
  2. `[1] SOURCE CHECK` — "clip table matches the directory exactly (49 ids)".
  3. `[2] IMPORT` — **49** `OK` lines, zero `FAIL`, zero `SKIP`.
  4. `[3] READBACK VERIFICATION` — **49** rows, and every `ch` column reads **1**.
     A `2` anywhere means a channel-count surprise; stop and investigate.
  5. `[4] PROPERTY-NAME PROBE LOG` — at least one `OK` line for
     `sound_asset_compression_type` and for `bLooping`. **Record which spelling
     won** — that is now the correct name for this build.
  6. `[5] METASOUND GRAPH ASSETS` — "NOT BUILT", with the §1.1 reason, and the
     four recipes listed. **This is the expected and correct output.**
  7. A report file at `_staging\build\setup_metasound_report.txt`.
- **If `[2]` shows FAIL on every row**, the cause is almost certainly the
  destination folder (Stage 0) or Interchange being disabled
  (`Interchange.Import`-family cvar; `UInterchangeManager::IsInterchangeImportEnabled()`
  is a non-UFUNCTION static at `InterchangeManager.h:497`, so it is not callable
  from Python and must be checked in the console).

### Stage 2 — save

**File → Save All** (or `Ctrl+Shift+S`).

- **Verify:** `Content\Audio\` contains `Ambience\` and `SFX\` with `.uasset`
  files on disk; the editor title bar shows no unsaved-changes marker.
- **Why it is a separate stage:** there is **no Python save API in 5.8**
  (§1, `UEditorAssetSubsystem` / `EditorAssetLibrary` are both not exposed). Until
  you save, the assets exist only in memory and a crash loses all 49.

### Stage 3 — the one manual per-asset setting

Select all 49 assets → Details → **Info → Group = Effects**.

- **Verify:** no asset reports `Group = Default`; and the console shows no
  `[GNLog]` line about a bed that "could not start".

### Stage 4 — listen before wiring anything

In the Content Browser, double-click one asset of each family and confirm:
`Rain_Bed_Medium` loops seamlessly at the seam; `Stinger_Jumpscare` hits hard but
does not distort; `Endo_Jaw_Clack` is a short snap, not a swell.

- **Verify:** by ear, once each. This is the first point at which any of the 49
  files is heard inside the engine, and the whole batch is machine-verified but
  **has never been heard in-engine** — `MANIFEST.md` §8 is explicit that the
  visual gate was the gate that was run.

### Stage 5 — author `MS_Footstep` *first*, alone

Right-click `Content\Audio\MetaSounds` → **Miscellaneous → MetaSound Source**,
format **Mono**, then build the §4.1 recipe by hand. Read
`MetasoundRandomizerTemplate.cpp:196-278` first — it is the same graph in C++.

- **Verify:** the graph compiles with **no** unresolved-input warnings; pressing
  Play alternates variants rather than repeating; switching `InSurface` audibly
  changes timbre and **not** level (that is what the +2.00 / +3.50 / 0.00 trims
  are for — if the level jumps, a trim is wired twice or not at all).
- **Do not build the other three until this one is right.** One graph, three
  surfaces, six variants each is already the whole learning curve.

### Stage 6 — `MS_Ambience_Bed`, `MS_Stinger`, `MS_Endo`

In that order. §4.2, §4.3, §4.4.

- **Verify each:**
  - `MS_Ambience_Bed` — all six beds loop with no audible seam; a state change
    crossfades rather than cuts; **`InStormIntensity` does nothing to a dry
    one-shot** (only to the beds).
  - `MS_Stinger` — `InVariant` 0–3 selects the right stinger; the limiter's LED
    (if shown) does not stay lit on `Stinger_Jumpscare`, i.e. the −1.5 dBTP
    ceiling is not being hit continuously.
  - `MS_Endo` — the four step variants never machine-gun over 30 s of triggering;
    `InJawOpen` produces a clack, not a second swell.

### Stage 7 — reverb zones (§6)

Four `ReverbEffect` assets + 4–8 `AudioVolume` actors in the two existing maps.

- **Verify:** walk the player from open field into the kiosk and hear the RT60
  change; confirm `DefaultEngine.ini:30` is still `ReverbPlugin=Resonance Audio`.
- **Only after this** does occlusion become expressible, and only then is it
  honest to say Grandpa is muffled behind a wall.

### Stage 8 — decide the playback path (§5.2)

`UGNAudioDirector` already plays all 49 clips with no `Content/` dependency. The
MetaSounds exist alongside it. Choosing one path over the other is a design
decision for LO, not a prerequisite — and it is the decision that would make
Stage 0–7 either the foundation or the discarded branch.

---

## 9. Explicitly `UNVERIFIED`

Carried forward honestly rather than resolved by assumption.

1. **`Random Get`'s array variant string** — `GetMetasoundDataTypeName<TArray<FWaveAsset>>()`
   (`MetasoundRandomizerTemplate.cpp:37`). Probably `"WaveAsset[]"`. Settle by
   right-clicking the node in the editor → *Copy Class Name*.
2. **`Crossfade`'s exact operator name for a given arity** — the string is built
   at `MetasoundCrossfadeNode.cpp:179` as
   `FString::Printf(TEXT("Trigger Route (%s, %d)"), *DataTypeName, NumInputs)`,
   so `("Crossfade", "Trigger Route (Audio, 2)", "Audio")` for two inputs — but
   whether the wire `Audio` or `Audio:Mono` is the in-node type is worth reading
   off a real node.
3. **Whether `bLooping`'s Python name is `bLooping` or `looping`.** The script
   probes both and reports the winner. Settled by Stage 1's verification.
4. **Whether `ReverbPlugin=Resonance Audio` resolves to the installed plugin** —
   inherited from gap audit §8, not re-traced.
5. **`FMetaSoundBuilderBase::Build(Parent, Options)`** (`MetasoundBuilderBase.h:566`)
   creates the MetaSound with `RF_Public | RF_Transient` in a transient package
   (`.cpp:679-680`), and its `DisplayName` says "Parent no longer supported and
   field is ignored". Whether the resulting transient object can be made into a
   saved asset without `BuildAndOverwriteMetaSound` on a pre-existing asset is not
   settled, and it is the exact step any future scripting attempt must get right.
6. **The Python `try_build_metasounds()` body in `setup_metasound.py`** has never
   executed — it is unreachable in 5.8.3. It is a reviewed draft, labelled as such
   in the code, not tested code. When it becomes reachable, run it for
   `MS_Footstep` alone and confirm every `Add*` / `Connect*` / `Set*` reports
   `Succeeded` before letting it near the other three.
7. **LUFS loudness of the batch.** Peak and RMS are measured; BS.1770-4 is not
   (`MANIFEST.md` §7). The plan's §2.5 targets stay open.
8. **A float-typed interpolation / smoothing node** for the `MS_Ambience_Bed`
   crossfade value (see §4.2). Only the audio-typed `("UE", "InterpTo", "Audio")`
   is confirmed.
9. **`Endo_Step_Metal_04`'s late peak** (`T = 38 ms` against 2.6–9.3 ms for its
   siblings) is a rattle event, not the strike, being the loudest thing in that
   file. Known, uncorrected, documented at `MANIFEST.md` §7.

---

*Two new files. No editor, no MCP, no build, no `Content/`, no `Config/`, no
`Source/`, no `.uasset` touched.*
