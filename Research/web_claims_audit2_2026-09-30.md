# Web Claims Audit 2 — Independent Confirmation Lane — 2026-09-30

**Lane:** WEB-CONFIRMATION. **File owner:** this file only.
**Task:** independently confirm or overturn five refutations, settle two unresolved items, and
settle two cheap follow-ups. Where I disagree with
`Research/web_claims_audit_2026-09-30.md`, I say so and produce my own evidence.

**Headline: I overturn 3 of the 5 refutations. 2 stand, one with a correction.**
The single most consequential finding is that the prior lane's *audio* refutation is wrong on
three separate counts, and its remedy — "raise the ini ceiling, 64 is plenty" — would not have
worked, because the value it points at is a **dead constant** and the setting it names is a
**voice** limit.

---

## 0. What was different about this lane: the engine source is NOT as partial as reported

The prior lane recorded (`web_claims_audit_2026-09-30.md:11-12, :601-604`) that the local engine
tree is a 55 MB partial install missing `ClothComponent.h`, `MetaSoundSource.h`,
`SoundFieldAsset.h` and `ESpeakerMode`, and concluded Claims 8, 9 and 11 were therefore
"web-only verdicts."

**Measured this session — the tree is far more complete than reported.** Of the four files it
claimed absent:

| File | Prior lane | Measured |
|---|---|---|
| `ClothComponent.h` | MISSING | **PRESENT** — `Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothComponent.h` |
| `MetaSoundSource.h` | MISSING | **PRESENT** |
| `SoundFieldAsset.h` | MISSING | **MISSING** (confirmed) |
| `ESpeakerMode` | "could not be read" | **Does not exist in this engine at all** — 0 hits for `ESpeakerMode` across `Engine\Source` |

**Root cause of the prior lane's error: it searched the wrong paths.** ChaosCloth is at
`Engine\Plugins\ChaosCloth\Source\ChaosCloth\`, **not** `Plugins\Runtime\ChaosClothPlugin\`
(which does not exist). Material expressions are at
`Engine\Source\Runtime\Engine\Public\Materials\` (273 `MaterialExpression*.h` present), **not**
`Classes\Materials\` (which does not exist). `LevelSequenceEditorSubsystem` is at
`Engine\Plugins\MovieScene\LevelSequenceEditor\`, **not** `Source\Editor\LevelSequenceEditor\`.

Consequence: **the three claims the prior lane could only settle by web are now settled from
source, and two of the three flip.** I did not re-run its searches; I ran different ones.

Genuinely absent from this install (stated so it is not re-chased): `SoundFieldAsset.h`,
`ChaosClothSolver.cpp`, `ChaosClothAsset.h`, and — notably — **all
`MaterialExpression*Occlusion*` headers**. `MaterialExpressionAbs.h` and 272 others are present,
so the instrument is proven; the AO expression headers specifically are not shipped here.

---

# PART 1 — THE FIVE REFUTATIONS

## ⛔ 1. Audio: "SPEAKER_Count = 8, so in-engine 7.1.4 is impossible"

> **MY VERDICT: I OVERTURN THE REFUTATION. The prior lane's refutation is wrong in three
> independent ways. The project's *conclusion* nonetheless stands — but for a much better
> reason than the one it now has, and the "8" is a real engine invariant the prior lane
> incorrectly declared fictitious.**

This is the highest-stakes item, so here is the whole chain.

### 1a. `MAX_AUDIOCHANNELS 64` is a DEAD CONSTANT. The prior lane's entire remedy rests on it.

`Runtime\AudioMixerCore\Public\AudioDefines.h:7-10`
```cpp
/**
 * Maximum number of channels that can be set using the ini setting
 */
#define MAX_AUDIOCHANNELS				64
```

The comment is itself suspicious — an "ini setting" ceiling for a *voice* budget is a category
error, not a speaker budget. I swept the whole engine to test it:

```
MAX_AUDIOCHANNELS across Engine\Source + Engine\Plugins (excluding ThirdParty/Intermediate):
  Runtime\AudioMixerCore\Public\AudioDefines.h:10: #define MAX_AUDIOCHANNELS   <-- the ONLY hit
```

**One occurrence in the entire engine: its own `#define`.** It gates nothing. The prior lane
read this constant at `:10`, called it "the ini setting's documented ceiling", and built the
re-opening recommendation on it (`:43-44`, `:67`, `:617-619`). **Setting it, or any value near
it, would change no behaviour whatsoever.**

### 1b. `AudioMaxChannels` is a limit on VOICES, not output speakers

Three independent confirmations, the first of them the engine's own log string:

1. **The engine prints the word "voices" itself** —
   `Runtime\AudioMixer\Private\AudioMixerDevice.cpp:2113`
   ```cpp
   UE_LOGF(LogAudioMixer, Display, "	Max Channels (voices):				  %d", ...);
   ```
2. **The property's own doc comment** —
   `Source\Runtime\AudioPlatformConfiguration\...\WindowsTargetSettings.h:97-99`
   ```cpp
   /** The max number of channels (voices) to limit for this platform. The max channels used will
    * be the minimum of this value and the global audio quality settings. A value of 0 will not
    * apply a platform channel count max. */
   UPROPERTY(config, EditAnywhere, Category = "Audio", ...)
   int32 AudioMaxChannels;
   ```
   Note also: it is a **platform target setting** (`WindowsTargetSettings.h`, plus
   `MacTargetSettings.h:140`, `AndroidRuntimeSettings.h:620`, `IOSRuntimeSettings.h:565`) read
   from the *platform* config file at `AudioMixer.cpp:1262` — finer-grained than the prior lane
   described.
3. **`FAudioDevice`'s own member comments** — `Runtime\Engine\Public\AudioDevice.h:2055-2059`
   ```cpp
   /** The maximum number of sources.  Value cannot change after initialization. */
   int32 MaxSources;
   /** The maximum number of concurrent audible sounds. Value cannot exceed MaxSources. */
   int32 MaxChannels;
   ```

And it is *structurally* a voice budget, not merely labelled as one:
- `AudioDevice.cpp:481` — `MaxChannels = MaxSources;`
- `AudioDevice.cpp:896` — `return FMath::Clamp(static_cast<int32>(OutMaxChannels * MaxChannelScalarToApply), 1, MaxSources);`
- `AudioDevice.cpp:4904-4909` — `GetMaxChannels()` feeds the stat `STAT_AudioMaxChannels`
  sitting immediately beside `STAT_AudioSources` (`Sources.Num() - FreeSources.Num()`) and
  `STAT_WaveInstances`.
- `AudioDevice.cpp:46` — the `au.SetAudioChannelCount` cvar's own help text: *"Max value is
  clamped to the MaxChannelCount the audio engine was initialize with."* — i.e. clamped to
  `MaxSources`, the voice array size, again.

**The prior lane's advice (`:63-67`) — "7.1.4 needs 12 discrete channels; the ini ceiling of 64
does not rule it out" — is a category error.** Raising a 64-channel *voice* budget to 64 has no
bearing on a 12-channel *output speaker* layout. The two numbers are not comparable.

### 1c. The project's `SPEAKER_Count = 8` is a REAL, COMPILE-TIME-ENFORCED ENGINE INVARIANT

The prior lane's central move (`:36-44`) was: "`SPEAKER_Count = 8` … is wrong, because
`SPEAKER_COUNT` is 6." **These are two different symbols that differ only in letter case.**

`Runtime\Engine\Public\Audio\AudioSpeakers.h:5-16`
```cpp
enum EAudioSpeakers  : int
{							//	4.0	5.1	6.1	7.1
	SPEAKER_FrontLeft,		//	*	*	*	*
	SPEAKER_FrontRight,		//	*	*	*	*
	SPEAKER_FrontCenter,	//		*	*	*
	SPEAKER_LowFrequency,	//		*	*	*
	SPEAKER_LeftSurround,	//	*	*	*	*
	SPEAKER_RightSurround,	//	*	*	*	*
	SPEAKER_LeftBack,		//			*	*		If there is no BackRight channel, this is the BackCenter channel
	SPEAKER_RightBack,		//				*
	SPEAKER_Count
};
```

`SPEAKER_Count` == 8, and it is **statically asserted** —
`Runtime\SignalProcessing\Private\WavFormatUtils.cpp:508-520`
```cpp
	const TCHAR* LexToShortString(const EAudioSpeakers InSpeaker)
	{
		static const TCHAR* Names[SPEAKER_Count] =
		{ TEXT("FL"), TEXT("FR"), TEXT("FC"), TEXT("LFE"), TEXT("SL"), TEXT("SR"), TEXT("BL"), TEXT("BR") };
		static_assert (SPEAKER_Count == 8);
		check(InSpeaker >= 0 && InSpeaker < SPEAKER_Count);
```
A `static_assert` is a *compile error* if the value is ever wrong. **The project was citing a real
engine invariant. The prior lane refuted it by matching a symbol that differs only in case.**

`SPEAKER_COUNT 6` (`AudioDefines.h:22`, comment "Some defaults to help cross platform
consistency") is a **different, legacy** constant. Its 11 uses are all cooker/editor channel-array
loops — `SoundFactory.cpp:520-531`, `SoundDerivedData.cpp:1984-2306`, `SoundWave.cpp:1789-1823`,
`EditorExporters.cpp:269-274`. It is not the speaker-count ceiling.

**What `SPEAKER_Count == 8` actually means:** look at the column headers — `4.0  5.1  6.1
7.1`. **There is no 7.1.4 column.** Eight *discrete surround speakers*; the top of the ladder is
**7.1**. Height speakers — the ".4" — do not exist anywhere in `EAudioSpeakers`.

### 1d. So: is 7.1.4 in-engine possible? Precise answer.

**Via the normal spatialization path: no.** The speaker model tops out at 7.1 (8 channels), and
it is a compile-time invariant. `FAudioSpatializationInterfaceInfo::MaxChannelsSupportedBySpatializationPlugin`
defaults to **1** (`AudioDevice.h:2017`).

**But 7.1.4 is not absent from the engine.** I swept for it and found exactly two real hits
(the other two are npm `glob ^7.1.4` noise, excluded):

1. `Runtime\SignalProcessing\Private\WavFormatUtils.cpp:123-124`
   ```cpp
   { Surround_7_1_4,    TEXT("Surround 7.1.4") },
   { Surround_7_1_Side, TEXT("Surround 7.1.4) (sides)") },
   ```
   A WAV `WAVE_FORMAT_EXTENSIBLE` speaker-mask constant — for **file import and metadata**, in
   the SignalProcessing module. Not an output device configuration.
2. `Engine\Plugins\Experimental\MetasoundExperimental\Content\Schemas\ChannelAgnostic\Discrete\Atmos7Dot1Dot4.json:2`
   ```json
   "FriendlyName": "Dolby Atmos 7.1.4",
   ```
   A **MetaSound channel-agnostic schema** — a graph data type, in an **Experimental** plugin.

**What would actually have to change, in order of cost:**
1. *For 7.1 (8ch) in-engine:* nothing. Already representable. (Presumably why the project is on
   REAPER-side fold-down and not asking for this.)
2. *For 7.1.4 (12ch) as a graph type:* enable the `MetasoundExperimental` plugin and use the
   `Atmos7Dot1Dot4` schema. It is a **data type inside a graph**, not a hardware output route.
3. *For 7.1.4 as an actual output:* a custom **spatialization plugin** (see
   `Engine\Plugins\Runtime\Spatialization\`, `Runtime\Spatialization\`, and the Ambisonics
   machinery in `Runtime\SignalProcessing\Public\DSP\Ambisonics.h` +
   `Plugins\Runtime\ResonanceAudio\...\ambisonics\`), exporting
   `MaxChannelsSupportedBySpatializationPlugin >= 12`. Ambisonics schemas run to order 7
   (`MetasoundExperimental\...\Soundfield\AmbisonicsOrder{1..7}.json`), but note **order 1 is 4
   channels** (`AmbisonicsOrder1.json`: `"NumOrders": 1`) — first-order Ambisonics is *not*
   7.1.4.

### ⛔ What the project should do

1. **Leave the audio/voice lane CLOSED.** The prior lane's recommendation to re-open it
   (`:68-69`, `:617-619`) rests on a dead constant. I do not agree.
2. **Correct the stated reason, not the verdict.** Write: *"`EAudioSpeakers` is compile-time
   fixed at 8 discrete surround speakers (`AudioSpeakers.h`, `static_assert` at
   `WavFormatUtils.cpp:519`); 7.1.4's four height channels are not in the model. `AudioMaxChannels`
   and `GetMaxChannels()` are voice budgets and are irrelevant to output layout."*
3. **Delete `MAX_AUDIOCHANNELS 64` from every note.** It gates nothing (1 hit, its own `#define`).
4. **Never write `SPEAKER_COUNT` where you mean `SPEAKER_Count`.** The first is a legacy cooker
   default of 6; the second is the enforced enum sentinel of 8. This confusion is the whole
   reason the prior lane thought the project was wrong.
5. If 7.1.4 is ever genuinely required, the route is **Experimental MetaSound + a spatialization
   plugin** — a real engineering project, not an ini change. Record it as such.

---

## ⛔ 2. MetaSound node names `RandomInt32` and `Trigger Select (6)`

> **MY VERDICT: BOTH PRIOR-LANE CLAIMS ARE WRONG. I overturn this refutation outright. The
> project's written-but-unexecuted MetaSound change must NOT be rewritten — it was built on two
> real, engine-registered node names.**

The prior lane refuted these from a *web tutorial* and never checked the source it was given
(`web_claims_audit_2026-09-30.md:71-101`). Both names are in the engine.

### 2a. `RandomInt32` IS a real node class name

`Engine\Plugins\Runtime\Metasound\Source\MetasoundStandardNodes\Public\MetasoundRandomNode.h:41-90`
```cpp
	template<>
	struct TRandomNodeSpecialization<int32>
	{
		static FName GetClassName()
		{
			return FName("RandomInt32");
		}
		static FText GetDisplayName()
		{
			return METASOUND_LOCTEXT("RandomNode_Int32RandomValueDisplayName", "Random (Int)");
		}
		static FText GetDescription()
		{
			return METASOUND_LOCTEXT("RandomNode_Int32RandomDescription", "Generates a seedable random integer in the given value range.");
		}
```
Registered as a node class at `:295-315`:
```cpp
		static const FNodeClassMetadata& GetNodeInfo()
		{
			...
				Info.ClassName = { StandardNodes::Namespace, TRandomNodeSpecialization<ValueType>::GetClassName(), "" };
				Info.MajorVersion = 1;
				Info.MinorVersion = 1;
				Info.DisplayName = TRandomNodeSpecialization<ValueType>::GetDisplayName();
				...
				Info.CategoryHierarchy.Emplace(NodeCategories::RandomUtils);
```
Pins (`MetasoundRandomNode.h:22-33`): inputs `Next`, `Reset`, `Seed`, `Min`, `Max`; outputs
`On Next`, `On Reset`, `Value`. Seed default `-1` = randomise (`:251`,
`EvaluateSeedChanges()` at `:461-481`).

Its four siblings, same file: `RandomFloat` "Random (Float)" `:97`, `RandomBool` "Random (Bool)"
`:149`, `RandomTime` "Random (Time)" `:197`.

### 2b. `Trigger Select (6)` IS a real, engine-generated node name — and the `(6)` is the point

`Engine\Plugins\Runtime\Metasound\Source\MetasoundStandardNodes\Private\MetasoundTriggerSelectNode.cpp:160-181`
```cpp
	template<uint32 NumOutputs>
	const FNodeClassMetadata& TTriggerSelectOperator<NumOutputs>::GetNodeInfo()
	{
		auto InitNodeInfo = []() -> FNodeClassMetadata
		{
			FName OperatorName = *FString::Printf(TEXT("Trigger Select (%d)"), NumOutputs);
			FText NodeDisplayName = METASOUND_LOCTEXT_FORMAT("TriggerSequenceDisplayNamePattern", "Trigger Select ({0})", NumOutputs);
			const FText NodeDescription = METASOUND_LOCTEXT("TriggerSequenceDescription", "Passes triggers through to the currently selected output trigger.");
			FNodeClassMetadata Info;
			Info.ClassName = { StandardNodes::Namespace, OperatorName, TEXT("") };
```

**The `(6)` is `NumOutputs`** — it is generated by the engine and baked into the node's
`ClassName`. `Trigger Select (6)` is a Trigger Select node with six output trigger pins. It is a
correct, precise node identifier.

The prior lane's reasoning here (`:95-98`) was that the `(6)` suffix is "the shape of a pin index
or an auto-generated name, not a node label — a strong sign the value was read off a serialized
property rather than a node type." **That is exactly backwards.** It *is* auto-generated — by
Epic, in `GetNodeInfo()`, as the node's class name.

### 2c. And `Random Get` is *also* real — the prior lane was not wrong about that

`Engine\Plugins\Runtime\Metasound\Source\MetasoundFrontend\Private\MetasoundArrayRandomNode.cpp:39`
```cpp
	const FLazyName ArrayRandomOperatorName{"Random Get"};
```
with display name `:74` — `Random Get ({0})` over the element type, e.g. **"Random Get
(WaveAsset)"**, matching Epic's footfalls tutorial verbatim. Confirmed in use by
`MetasoundEngine\Private\DocumentTemplates\MetasoundRandomizerTemplate.cpp:229`:
```cpp
	const FMetasoundFrontendClassName RandomClassName = FMetasoundFrontendClassName("Array", "Random Get", WaveArrayTypeName);
```
Note the namespace: **`Array`**, not `StandardNodes`.

### ⛔ What the project should do

**Do not rewrite the graph.** Both prior-lane refutations are false.

More usefully — **the prior lane's recommended replacement would have destroyed functionality.**
`Random Get` picks one element of an array and you play it. `RandomInt32` → `Trigger Select (6)`
is the **fan-out** pattern: six discrete branches, so you can do something *different* per wave
(gain, processing, a different sting). A randomised-variation system needs the fan-out; `Random
Get` alone cannot express it.

| Need | Correct node(s) |
|---|---|
| Pick one of N waves and just play it | `Array` → **`Random Get (WaveAsset)`** → `Wave Player`'s `Wave Asset` |
| Pick one of N and treat each differently | **`Random (Int)`** (class `RandomInt32`, `Min=0 Max=N-1`) → **`Trigger Select (6)`** |
| Randomise timing / avoid repetition | `Random (Time)`, or `Seed` + `Reset` on `Random (Int)` |

The prior lane's own closing advice (`:99-100`) — "add a test that asserts the graph's *node
types*, not a string the build script wrote" — is good and should be kept. But the premise it
was attached to was wrong.

---

## 🟠 3. Chaos Cloth "cannot simulate only when in frame"

> **MY VERDICT: the conclusion stands — suspension is real and Blueprint-callable. But I OVERTURN
> the prior lane's *evidence class*, and I SETTLE the follow-up with a firmer answer than it gave.**

### 3a. Suspension is real — now source-cited, and it is `BlueprintCallable`

`Runtime\Engine\Classes\Components\SkeletalMeshComponent.h:1401-1411`
```cpp
	/** Stops simulating clothing, but does not show clothing ref pose. Keeps the last known simulation state */
	UFUNCTION(BlueprintCallable, Category="Clothing", meta=(UnsafeDuringActorConstruction))
	ENGINE_API void SuspendClothingSimulation();

	/** Resumes a previously suspended clothing simulation, teleporting the clothing on the next tick */
	UFUNCTION(BlueprintCallable, Category = "Clothing", meta=(UnsafeDuringActorConstruction))
	ENGINE_API void ResumeClothingSimulation();

	/** Gets whether or not the clothing simulation is currently suspended */
	UFUNCTION(BlueprintCallable, Category = "Clothing")
	ENGINE_API bool IsClothingSimulationSuspended() const;
```

Bodies — `Runtime\Engine\Private\Components\SkeletalMeshComponent.cpp:5043-5057`
```cpp
void USkeletalMeshComponent::SuspendClothingSimulation()  { bClothingSimulationSuspended = true; }
void USkeletalMeshComponent::ResumeClothingSimulation()
{
	bClothingSimulationSuspended = false;
	ForceClothNextUpdateTeleport();
}
```
Consumed at `SkeletalMeshComponent.cpp:2059`:
`if (!CVarEnableClothPhysics.GetValueOnGameThread() || bClothingSimulationSuspended)` → early out.

**Note the anti-popping behaviour is built in.** The header says suspend "**Keeps the last known
simulation state**" and resume "**teleporting the clothing on the next tick**". So the Intel
"dropping banner" artefact the prior lane warned about (`:126-132`) is structurally avoided by
the *resume* side; what remains is only the concern about freezing mid-air, which is a *delay*
tuning question, not a capability gap.

### 3b. ⛔ The prior lane cited the WRONG CLASS as evidence

It rested its refutation on `unreal.ClothGeneratorComponent` exposing `suspend_simulation`
(`web_claims_audit_2026-09-30.md:107-114`). From source,
`Engine\Plugins\Animation\MLDeformer\ChaosClothGenerator\Source\ChaosClothGenerator\Private\ClothGeneratorComponent.h:28-32`:
```cpp
/**
 * Cloth data generation component.
 */
UCLASS()
class UClothGeneratorComponent : public UChaosClothComponent
```
It is an **offline asset-generation** component, and a search of its whole module for
`suspend_simulation` / `bSuspendSimulation` / `enable_simulation` returns **0 hits** — those
Python names are the snake_case projection of the *parent* `UChaosClothComponent`'s properties,
which do exist, correctly, on
`Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Public\ChaosClothAsset\ClothComponent.h`:
`:148-149` `void SuspendSimulation() { bSuspendSimulation = true; }` ·
`:151-153` `ResumeSimulation()` ·
`:160` `IsSimulationSuspended()` ·
`:164` `SetEnableSimulation(bool)` ·
`:459` `uint8 bEnableSimulation : 1;` ·
`:461` `/** Whether to suspend the simulation and use the last simulated pose. */` ·
`:463` `uint8 bSuspendSimulation : 1;`

The claim survives; the citation does not. Cite `UChaosClothComponent` / `USkeletalMeshComponent`,
never `UClothGeneratorComponent`.

### 3c. ✅ THE FOLLOW-UP, SETTLED: no visibility tie exists — the project must drive it

I swept the **entire** ChaosCloth runtime plugin
(`Engine\Plugins\ChaosCloth\Source\ChaosCloth\`):

```
"Visib" in ChaosCloth plugin (non-Intermediate):   ZERO HITS
"Suspend" in ChaosCloth plugin:                    3 hits, all incidental comments
  ChaosClothingSimulation.cpp:700  "...the ReferenceSpaceTransform can be suspended..."
  ChaosClothingSimulation.cpp:721  "If the LOD has changed while the simulation is suspended..."
  ChaosClothingSimulation.cpp:813  "The component could be moving while the simulation is suspended..."
```

**There is no visibility-driven cloth suspension anywhere in Chaos Cloth.** No
`bVisible`/`IsVisible` gate, no "suspend when off-camera". The project must drive it.

**But it must not invent its own visibility test.** The engine already has the right signal, and
it is used for the *pose* on the same component —
`Runtime\Engine\Private\Components\SkeletalMeshComponent.cpp:1904-1915`:
```cpp
	// Allow tick pose if there is any montage playing and has corresponding visibility based tick option while not rendered
	const bool bShouldTickBasedOnMontage = (VisibilityBasedAnimTickOption == EVisibilityBasedAnimTickOption::OnlyTickMontagesWhenNotRendered || ...)
		&& !bRecentlyRendered
		&& (GetAnimInstance() && GetAnimInstance()->IsAnyMontagePlaying());
	...
	const bool bShouldTickBasedOnVisibility = (bShouldTickBasedOnMontage || (VisibilityBasedAnimTickOption <= EVisibilityBasedAnimTickOption::AlwaysTickPose) || bRecentlyRendered || IsPlayingNetworkedRootMotionMontage());
	return (bShouldTickBasedOnVisibility && bShouldTickBasedOnAutonomousCheck && IsRegistered() && ...);
```

**Recommendation:** mirror this. Use `bRecentlyRendered` (or `GetLastRenderTimeOnScreen()` /
`WasRecentlyRendered()`) as the input to `SuspendClothingSimulation()` /
`ResumeClothingSimulation()`, plus a settle delay before suspending. That is the engine's own
convention, one component, no trace. `IsSimulationSuspended()` (`:160`) is available for
idempotent guards.

Also worth knowing for the project: cloth state is *retained* across suspension correctly —
`ChaosClothingSimulation.cpp:700` notes the suspended local-space location must be used to get
data back into reference space, and `:721` handles LOD change while suspended.

---

## 🟠 4. Nanite Foliage "ships in UE 5.8"

> **MY VERDICT: I AGREE with the conclusion, and I CORRECT the prior lane on a material omission
> — it is labelled Experimental by Epic in the doc *and* by the engine's own property name.**

Fetched and read: `https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage?lang=en-US`
— **13 174 characters of real content** (instrument verified; not the "Table of Contents" stub).

Confirmed by the doc:
- Project Settings > Rendering > check **Nanite Foliage**; "You'll need to restart the editor";
  "**Nanite Foliage is not enabled by default** for projects. If the engine encounters a Nanite
  Assembly asset without it enabled, a pop-up warning appears."
- Three systems: **Nanite Assemblies**, **Nanite Voxels**, **Nanite Skinning**.
- Voxelize: Details panel → **Nanite Settings** → **Shape Preservation** → **Voxelize**.
- WPO, alpha masking and 100%-Nanite-triangle representation are all called out as not working
  well. WPO reasons given: "adds per vertex calculations and forces sub-optimal cluster bounds";
  "each material is binned into separate dispatches, which has associated GPU costs"; artists must
  pad "Max WPO Displacement" → "overly conservative bounds that contribute to high overdraw cost".

### ⛔ CORRECTION: it is Experimental, and the engine says so in code

The doc's **first line** — which the prior lane did not report — is:
> "Learn to use this **Experimental** feature, but use caution when shipping with it."

And the engine's own property label agrees —
`Source\Runtime\Engine\Classes\Engine\RendererSettings.h:1550-1553`
```cpp
	ConsoleVariable = "r.Nanite.Foliage", DisplayName = "Nanite Foliage (Experimental)",
	...
	uint32 bEnableNaniteFoliage : 1;
```

So the actionable config the prior lane did not give:
```ini
[/Script/Engine.RendererSettings]
r.Nanite.Foliage=1
```
then restart the editor. (Per §2.1 rule 5, that is an editor/config change — one editor lane, and
it is a *config* edit, so it belongs to whoever owns `Config/`.)

### 🟠 Hard limitations the prior lane did not report, two of which matter to *this* game

- **Voxel shading overwrites vertex colour alpha.** "Currently that is stored in the **vertex color
  alpha channel meaning it will override whatever was there**." Any foliage material relying on
  vertex alpha loses it once Voxelize is on.
- **Dynamic Wind has no collision.** "Adding more physically based simulation, such as near field.
  **Only has support for global wind direction. No collision with players or objects.** Dynamic
  Wind Skeletal Data must be imported with a JSON file." The plugin is itself **experimental**
  (Plugins browser → Rendering category). For a horror game whose antagonist is a physical
  chaser, trees will not react to the player or to Grandpa.
- Voxelize sub-settings: "not intended for most, if anyone, to adjust… **Some are still in
  development and don't actually work as intended yet, if at all.**"
- Assemblies **need a skeleton** and work on static *and* skeletal meshes; up to 65k part
  instances. Reference implementation: the Witcher 4 Technical Demo forest (41M triangles, 2160
  assembly part instances, 850 skeletal bones).
- Wind stops below a screen-size threshold — `Animation Min Screen Size` on the component, or
  `r.Skinning.DefaultAnimationMinScreenSize` (global default 0.1). "Virtual Shadow Map (VSM)
  performance requires you to disable animation in the distance."

**Net:** the prior lane's action item is right and cheap. But it should be recorded as
"**Experimental**, and wind will not react to the player", not as a shipping system.

---

## ⛔ 5. DLSS Super Resolution preset "L"

> **MY VERDICT: OVERTURNED. Preset L is real and current in DLSS 4.5 — and NVIDIA's own guidance
> for the project's exact GPU says NOT to use it.**

The prior lane refuted "L" against a **February 2023** NVIDIA blog (DLSS 2.x era, presets A–F)
and, to its credit, flagged the caveat that "The 4.5 plugin (Sept 2026) may have extended the
range" (`:266-271`). It then still wrote `:274` — "Remove the 'L' from any doc until a 4.5-era
primary source shows it." **That 4.5-era primary source exists, and I read it.**

Primary source: NVIDIA GeForce News, *NVIDIA DLSS 4.5 Super Resolution Available Now*,
Andrew Burnes, **January 14, 2026**,
`https://www.nvidia.com/en-us/geforce/news/dlss-4-5-super-resolution-available-now/`
— **7 639 characters of real content** (instrument verified).

> "Simply select "**DLSS Override - Model Preset**" in the Graphics tab, on a per-program or
> global basis, and choose "**Recommended**," which sets **Preset M to DLSS Performance mode,
> Preset L to DLSS Ultra Performance mode, and Preset K to the remaining modes**."
>
> "Model M is optimized for DLSS Super Resolution Performance mode, and **Model L is optimized
> for 4K DLSS Super Resolution Ultra Performance mode**."
>
> "While both models are supported for both DLSS Super Resolution Quality and Balanced modes, and
> DLAA, users will see the best quality vs. performance benefits in Performance and Ultra
> Performance modes."

### ⛔ The part that actually changes the project's decision

> "**Please note that GeForce RTX 20 and 30 Series GPUs lack native FP8 support, so Models M and
> L carry a heavier performance impact for these GPUs. Those users may therefore prefer to remain
> on Model K (DLSS 4), for an optimal balance of performance and image quality.**"

**The project is on an RTX 3070 — RTX 30 Series.** NVIDIA explicitly advises that GPU class to
**remain on Preset K**. So the corrected guidance is the opposite of the prior lane's on both
counts:

| Question | Prior lane said | **Measured** |
|---|---|---|
| Does SR preset "L" exist? | No — not among A–F | **Yes.** DLSS 4.5 Model L, optimised for **4K Ultra Performance** |
| What should this project use? | "Keep F" (DLSS 2.x default) | **Preset K.** NVIDIA's explicit recommendation for RTX 30-series |
| Preset table | A–F (2023) | **K / L / M** are the 4.5-generation set; K is the transformer model = "DLSS 4" |

Two further corrections to the prior lane's half-table (`:275-277`): "F is the default for Ultra
Performance and DLAA, D is the default for Performance/Balanced/Quality" is the **DLSS 2.x**
table. In 4.5, "Recommended" **replaces** "Latest" and maps to **M** (Performance), **L** (Ultra
Performance), **K** (everything else, incl. Quality/Balanced/DLAA).

⚠️ **Scope caveat, and it matters:** the passage above is about the **NVIDIA App's per-program
"DLSS Override – Model Preset"** control — a *consumer, out-of-game* override. The project's
in-game choice is a different surface: the DLSS Unreal Engine plugin's DLSS Mode + NGX ini
settings. I have **not** read the 4.5 plugin's UE-side preset table (the two mirrors the prior
lane hit are still behind 403/JS walls, and I did not re-cite them). So: **"L exists" is
CONFIRMED from a primary source; "which preset the project's UE plugin exposes" is
`UNVERIFIED`.** Settle it by reading the installed plugin's own settings object, not a web page.

---

# PART 2 — THE UNRESOLVED ONE

## ✅ 6. Sequencer spawnable bindings — SETTLED FROM SOURCE, and it explains the contradiction

> **MY VERDICT: I AGREE with the prior lane on the mechanism (open-then-close; the deprecated path
> is not the fix). I OVERTURN its characterisation of the failure mode — and this is the point
> that matters: two of the four failure paths are genuinely SILENT, so the project's "silent
> no-op" report was correct all along.**

The forum quote the prior lane relied on (`web_claims_audit_2026-09-30.md:218-220`) is **verbatim
in the engine source**, which independently corroborates it:

`Engine\Plugins\MovieScene\LevelSequenceEditor\Source\LevelSequenceEditor\Private\LevelSequenceEditorSubsystem.cpp:1647-1680`
```cpp
FMovieSceneBindingProxy ULevelSequenceEditorSubsystem::AddSpawnableFromClass(UMovieSceneSequence* Sequence, UClass* ClassToSpawn)
{
	TSharedPtr<ISequencer> Sequencer = GetActiveSequencer();
	if (Sequencer == nullptr)
	{
		return FMovieSceneBindingProxy();                        // <-- SILENT. no log at all
	}

	UMovieSceneSequence* FocusedSequence = Sequencer->GetFocusedMovieSceneSequence();
	if (!FocusedSequence)
	{
		return FMovieSceneBindingProxy();                        // <-- SILENT. no log at all
	}

	if (FocusedSequence != Sequence)
	{
		UE_LOGF(LogLevelSequenceEditor, Error, "AddSpawnableFromClass requires that the requested sequence %ls be open in the editor", *GetNameSafe(Sequence));
		return FMovieSceneBindingProxy();                        // <-- LOGGED
	}

	if (!ClassToSpawn)
	{
		UE_LOGF(LogLevelSequenceEditor, Error, "AddSpawnableFromClass requires a valid ClassToSpawn");
		return FMovieSceneBindingProxy();                        // <-- LOGGED
	}
	...
	FGuid Guid = FSequencerUtilities::CreateBinding(Sequencer.ToSharedRef(), *ClassToSpawn, Params);
	FMovieSceneBindingProxy BindingProxy(Guid, Sequence);
	return BindingProxy;
}
```

**The prior lane's line 216 — "The newer subsystem version does not fail silently. It raises a
logged error" — is wrong for the case the project actually hit.** In a headless /
MCP-scripted context with no Sequencer window open, you take the **first** branch: an empty proxy,
and **not one byte of logging**. The project's report of "returns an empty proxy and creates
nothing" is precisely correct, and its inference that something silently no-opped was sound. The
prior lane told the project it had mis-described its own observation.

Also: the deprecation is in the source, and the version is **5.5**, not the 5.6 the forum claimed —
`Engine\Plugins\MovieScene\SequencerScripting\Source\SequencerScripting\Public\ExtensionLibraries\MovieSceneSequenceExtensions.h:433-435`
```cpp
	UE_DEPRECATED(5.5, "AddSpawnableFromClass is deprecated. Please use AddSpawnableFromClass in the Level Sequence Editor Subsystem")
	UFUNCTION(BlueprintCallable, Category="Sequencer|Sequence", meta=(ScriptMethod, DeprecatedFunction, DeprecationMessage = "AddSpawnableFromClass is deprecated. Please use AddSpawnableFromClass in the Level Sequence Editor Subsystem"))
	static FMovieSceneBindingProxy AddSpawnableFromClass(UMovieSceneSequence* Sequence, UClass* ClassToSpawn);
```

**Why the deprecated path works at all** — it never touches the sequencer. It mutates the asset
directly — `...\SequencerScripting\Private\ExtensionLibraries\MovieSceneSequenceExtensions.cpp:852-868`
```cpp
	FGuid NewGuid = Sequence->AllowsSpawnableObjects() ? Sequence->CreateSpawnable(ClassToSpawn) : FGuid();
	return FMovieSceneBindingProxy(NewGuid, Sequence);
```
Its only two error strings are `Cannot call AddSpawnableFromClass on a null sequence` and
`…on a null class`. **There is no "must be open" check** — which is exactly why the project
found it "works".

### ✅ Which explanation accounts for `bindings=1` vs `binding_count 0`

**Both. They are two different code paths, and the source above makes them mutually exclusive and
diagnosable.**

- `binding_count 0` = the **subsystem** path ran and returned a default-constructed proxy. Nothing
  was added. Whether it took the silent branch (no sequencer open) or the logged branch (wrong
  sequence focused), the sequence asset was untouched.
- `bindings 1` from a **fresh process** = a **different** path ran. Either the deprecated
  extension library, or the sequence was opened first. The "fresh process" detail is the
  giveaway: the two runs did not execute the same code.

The prior lane asserted (`:241-244`) this "should be the first thing tested". I agree — and I can
now make the test **exact and mutually exclusive**, because each path emits a *different, disjoint*
set of strings:

### The single test that settles it

**Grep the build log for the three disjoint string families. Exactly one will be present.**

| If the log contains | Then the run took | And the binding count of 0 is explained by |
|---|---|---|
| `LogLevelSequenceEditor: Error: AddSpawnableFromClass requires that the requested sequence … be open in the editor` | subsystem, **line 1663** | sequence not open/focused — **the fix is open→add→close** |
| `AddSpawnableFromClass requires a valid ClassToSpawn` | subsystem, **line 1669** | null `ClassToSpawn` — `generated_class()` returned nothing |
| `Cannot call AddSpawnableFromClass on a null sequence` / `…on a null class` | **deprecated** `MovieSceneSequenceExtensions` (`:856`, `:862`) | the deprecated path was used, and it *would* have added a binding |
| **none of the above** | subsystem, **silent branch** `:1650` or `:1656` | no Sequencer window was open at all — **and this is invisible by design** |

Per this project's own instrument rule (`AGENTS.md` §2.4), a "none of the above" result is only
meaningful if the grep is proven: confirm on the same file that the string `AddSpawnableFromClass`
*is* present, before concluding "no log line was emitted". Do not report a zero from a run that
did not also produce a positive control.

**Then act:**
1. If family 1 or 4 → wrap in `LevelSequenceEditorBlueprintLibrary.open_level_sequence(sequence)`
   … `add_spawnable_from_class(…)` … `close_level_sequence()`. The prior lane's open/close recipe
   (`:226-231`) is correct and I endorse it; it is the *only* correct fix.
2. If family 3 → the project is on the deprecated path, which explains `bindings=1` and means the
   "fix" is not needed for correctness but **should be done anyway** before 5.5-era removal bites.
3. Independently of the log, **re-save the three cutscenes** before counting. A binding added to an
   in-memory asset that was never saved will read as `0` from a fresh process. Given the project
   saw `1` from a fresh process and `0` earlier, a dirty-asset count is a live alternative
   hypothesis that the log test alone will not eliminate.

---

# PART 3 — THE TWO CHEAP FOLLOW-UPS

## ✅ 7. Loading screens between levels — pure C++ is a first-class route. No Widget Blueprint required.

The sibling lane authoring one in C++ is on a **supported** path, not a workaround. From
`Runtime\MoviePlayer\Public\MoviePlayer.h:131-175`:

```cpp
/** Struct of all the attributes a loading screen will have. */
struct FLoadingScreenAttributes
{
	...
	/** The widget to be displayed on top of the movie or simply standalone if there is no movie. */
	TSharedPtr<class SWidget> WidgetLoadingScreen;          // :144

	/** The movie paths local to the game's Content/Movies/ directory we will play. */
	TArray<FString> MoviePaths;                              // :147

	float MinimumLoadingScreenDisplayTime;                   // :150
	bool bAutoCompleteWhenLoadingCompletes;                  // :153
	bool bMoviesAreSkippable;                                // :156
	bool bWaitForManualStop;                                 // :159
	bool bAllowInEarlyStartup;                               // :162
	bool bAllowEngineTick;                                   // :165
	TEnumAsByte<EMoviePlaybackType> PlaybackType;            // :168

	/** True if there is either a standalone widget or any movie paths or both. */
	MOVIEPLAYER_API bool IsValid() const;                    // :170-171

	/** Creates a simple test loading screen widget. */
	static MOVIEPLAYER_API TSharedRef<class SWidget> NewTestLoadingScreenWidget();   // :173-174
};
```

Four things answer the question directly:

1. **`WidgetLoadingScreen` is a Slate `SWidget`, not a `UUserWidget`** (`:144`). A loading screen
   built from Slate widgets in C++ is the native shape of this API. A UMG widget is *admissible*
   (you can wrap one and take its `TSharedPtr<SWidget>`), but it is **not required**.
2. **`:170-171` explicitly supports widget-only screens** — "a standalone widget **or** any movie
   paths **or both**". The project does not need to author a video.
3. **`:173-174` `NewTestLoadingScreenWidget()` is a shipped `MOVIEPLAYER_API` factory** — the engine
   itself constructs a loading-screen widget in C++. Pure C++ is unambiguously the intended route.
4. **`:141` `MinimumLoadingScreenDisplayTime(-1.0f)`** — the project wants a *diegetic* night-load,
   so a **minimum display time** is the field that stops the screen flashing for a fast load.
   This is the single most likely field the sibling lane will need.

Interface — same header:
- `:195` `virtual void SetupLoadingScreen(const FLoadingScreenAttributes&) = 0;`
- `:230` `virtual void WaitForMovieToFinish(bool bAllowEngineTick = false) = 0;`
- `:239` `virtual bool LoadingScreenIsPrepared() const = 0;`
- `:241-242` `virtual void SetupLoadingScreenFromIni() = 0;` — the ini route
- `:250` `FOnPrepareLoadingScreen` event, for the prepare hook

**The engine drives the boot-time screen itself** —
`Runtime\Launch\Private\LaunchEngineLoop.cpp:3564-3567`
```cpp
	SCOPED_BOOT_TIMING("GetMoviePlayer()->SetupLoadingScreenFromIni");
	...
	GetMoviePlayer()->SetupLoadingScreenFromIni();
```
and `:4892-4893` `GetMoviePlayer()->WaitForMovieToFinish();` · `:5901-5902`
`WaitForMovieToFinish(true)`.

**⚠️ A real gotcha, straight from the engine's own comment** —
`Runtime\MoviePlayer\Private\DefaultGameMoviePlayer.cpp:683-698`
```cpp
void FDefaultGameMoviePlayer::BlockingFinished()
{
	if (bIsPlayOnBlockingEnabled)
	{
		// Only call WaitForMovieToFinish if we are playing a movie,
		// as WaitForMovieToFinish has side effects if a movie is not playing,
		// and this can cause a hang.
		if (LoadingScreenIsPrepared() && IsMovieCurrentlyPlaying())
		{
			...
			WaitForMovieToFinish();
		}
```
**Guard every `WaitForMovieToFinish()` with `IsMovieCurrentlyPlaying()`.** With a
widget-only screen there *is* no movie, and the unguarded call **can hang the game**. This is
exactly the widget-only case the sibling lane is building. Hand this to them.

**Also:** `MoviePlayerSettings.h:27-36` — `bWaitForMoviesToComplete`, `bMoviesAreSkippable`,
`StartupMovies` are all `UPROPERTY(globalconfig, EditAnywhere, Category="Movies")`, so the
startup-screen behaviour is `DefaultEngine.ini`-settable.

**On "the canonical way"**: `FLoadingScreenAttributes` + `SetupLoadingScreen` +
`WaitForMovieToFinish` is the engine's own path, called from `LaunchEngineLoop`. A C++ lane
implementing exactly that is aligned with the engine, not working around it. (`FMoviePlayer` is
the class; `IGameMoviePlayer` is the interface — Epic's own doc summary for both is "An interface
to the movie player we will use for loading screens and gameplay movies", which is a statement
about intent, and supports the reading that this API exists *for* loading screens.)

---

## 🟠 8. Getting ambient occlusion into a material in UE 5.8

> **MY VERDICT: the project is looking for an asset property that is not required. There is no
> need to find an AO channel in a texture set. And I must flag honestly that I could NOT read a
> primary page naming the specific material node.**

### 8a. The finding that should change the project's approach

The project's premise was "no cast-concrete texture set with an AO channel". In UE the material
`AmbientOcclusion` input is fed from the **Static Mesh's own AO map slot**, not from a channel that
must exist in the texture set you happen to have downloaded. A mesh with no AO texture simply has
none bound. Two consequences: the blocker is not an asset-acquisition problem, and any "find a
texture with AO" plan is solving a problem UE does not have.

⚠️ **UNVERIFIED in this session, stated as such:** I could not read a primary source naming the
specific material-graph node. Two attempts on `dev.epicgames.com` both returned the
`"Table of Contents"` stub (17 chars) — see §4. And the AO material-expression headers are absent
from this engine install (§0). I am not going to name a node class I could not read. **What
follows is the supported surface I *did* verify.**

### 8b. Verified routes, in order of cost

**Route 1 — Mesh Distance Fields + the Material Editor. (Best fit; already half-enabled.)**

Epic, *Mesh Distance Fields in Unreal Engine* (UE 5.8 docs), fetched and read,
`https://dev.epicgames.com/documentation/unreal-engine/mesh-distance-fields-in-unreal-engine?lang=en-US`
— **9 940 characters of real content**:
> "the Mesh Distance Field representation of an Actor can be used for other features like GPU
> particle collision or **even with the Material Editor** to create dynamic flow maps and much more."

This is the confirmation that the **Material Editor consumes the scene's mesh distance field** —
i.e. a *dynamic, scene-wide* occlusion signal is available inside a material, with no baked AO
texture anywhere. Enabling it (same page):
> "click Edit on the Main menu and select Project Settings. Navigate to the Engine section and
> select Rendering. Under the **Software Ray Tracing** category, toggle the checkbox next to
> **Generate Mesh Distance Fields**… When you enable this, you will be prompted to restart your
> project."

**Note this is the *same* project setting the Lumen software-RT fallback needs** (the prior lane
found it at Claim 4). One toggle, two payoffs. Budget it once.

Limitations on this page that bind this project specifically:
- "**Materials that deform the mesh through World Position Offset or displacement may cause
  self-shadowing artifacts**, as the Distance Field representation is generated offline and does
  not know about these deformations." → **The project is building WPO-driven wet-asphalt and rain
  surfaces. DFAO will self-shadow artefact on exactly those.** Read this before adopting it.
- "Non-uniform scaling cannot be handled correctly (although, mirroring is ok)."
- "Only casts shadows from **rigid meshes**. For Skeletal Meshes, you can use Capsule Shadows for
  indirectly lit areas with DFAO" → **Grandpa is a SkeletalMesh.** His cloth/his contact with the
  ground will not get true DF shadowing.
- "Only supports Static Mesh, Instances Static Mesh, Foliage, and Landscape (Heightfield)."
- "**All Mesh Distance Field features have been disabled on Intel cards**" (no action — the
  project is on RTX 3070).
- Quality caveat: "The Mesh Distance Field quality will be best for levels that are built out of
  meshes with similar size, as **large meshes tend to create errors**." The project's factory walls
  are 9 m and the tower is tall — exactly the large-mesh case.
- Max volume texture per mesh: 8 MB at `128x128x128`.

**Route 2 — DFAO via Sky Light (scene-level, cheapest, already in the Lumen path).**

Epic, *Using Distance Field Ambient Occlusion in Unreal Engine* (UE 5.8 docs), fetched and read,
`https://dev.epicgames.com/documentation/unreal-engine/using-distance-field-ambient-occlusion-in-unreal-engine?lang=en-US`
— **2 185 characters of real content** (short, but substantive — not the stub):
> "Distance Field Ambient Occlusion (DFAO) is a fully dynamic AO method using Mesh Distance Fields
> for movable Static Meshes. It is also not limited to only being used in dynamically lit worlds;
> **it can be used with precomputed lighting**."
>
> "This feature requires that **Generate Mesh Distance Fields** be enabled in your Project Settings
> in the Rendering section."
>
> "Start by navigating to the Place Actors panel, then in the **Lights** tab, select and drag a
> **Sky Light**… With the Sky Light selected, navigate over to its Details panel and set its
> **Mobility to Movable**. End Result Once the Sky Light is set to Movable, **Distance Field
> Ambient Occlusion will automatically be enabled** for your level."

**Important framing: DFAO is a Sky Light feature, not a material input.** It gives scene-wide sky
occlusion. It does **not** answer "put AO into a material". If the project wants *per-material* AO,
Route 1 is the one — and the fact that DFAO is a SkyLight toggle explains why searching for a
material-side AO and finding only SkyLight settings felt like a dead end.

**Route 3 — Engine-shipped AO assets. (Evidence of the supported surface.)**

I enumerated what this engine actually ships:
```
 14 266 B  Engine\Content\BufferVisualization\AmbientOcclusion.uasset
 13 698 B  Engine\Content\MaterialTemplates\LayerBlends\LayerBlend_AmbientOcclusion.uasset
 72 582 B  Engine\Plugins\Experimental\PanoramicCapture\Content\Materials\AmbientOcclusion.uasset
 87 668 B  Engine\Plugins\MovieScene\MovieRenderPipeline\Content\Materials\MovieRenderQueue_AmbientOcclusion.uasset
```
Two honest observations:
- `Engine\Content\PostProcessMaterials\` **does not exist in this install** — so there is no
  engine-shipped AO post-process material to copy from. The classic "AO post-process material on
  a PostProcessVolume blendable" is a *project* asset, not a stock one. Budget for authoring it.
- `LayerBlend_AmbientOcclusion.uasset` is a stock **Material Templates** layer-blend, which is the
  sanctioned path for blending AO-derived masks in a material layer workflow.

### ⛔ What the project should do

1. **Retire "no cast-concrete AO channel" as a blocker.** It is not a required property. Either
   the mesh has an AO map bound, or it does not, and you can bake one **inside the engine** (the
   Static Mesh editor bakes AO to that slot) — which needs no new download at all, and the
   project's existing polyhaven/ambientCG meshes are already on disk.
2. **Enable `Generate Mesh Distance Fields` once** (Project Settings > Engine > Rendering >
   Software Ray Tracing). It serves Lumen's software-RT fallback *and* Route 1 *and* DFAO. Restart
   required. This is the highest value-per-minute action in this section.
3. **Then pick by intent:** scene-wide grounding → DFAO (Sky Light, Movable). Per-material,
   dynamic → the Material Editor's distance-field path. Texture-baked, art-directed → bake the AO
   slot in the Static Mesh editor.
4. **Do not adopt DF on the WPO surfaces.** The documented WPO self-shadowing artefact is a
   predictable outcome on this project's wet asphalt and rain. Split the materials: DF-friendly
   opaque surfaces get distance fields, WPO surfaces do not.
5. **Next session, close the one gap:** read the specific material-graph AO node name from a
   source that returns real content, or from a full engine install that ships
   `MaterialExpression*Occlusion*.h`. I have not verified it and have not guessed it.

---

# 4. Fetch failures and instrument notes — reported, not papered over

I hit the prior lane's documented failure modes and reproduced both. Stating them so no zero is
trusted:

| Source | Outcome | Consequence |
|---|---|---|
| `dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/Materials/UMaterialExpressionDistanceFieldOcclusion` | **HTTP 200, body = `"Table of Contents"` (17 chars)** | Specific AO material node name **UNVERIFIED**. Did not guess. |
| `dev.epicgames.com/documentation/en-us/unreal-engine/using-material-properties-in-materials-in-unreal-engine` | **HTTP 200, body = `"Table of Contents"` (17 chars)** | Same. Second independent reproduction. |
| `dev.epicgames.com/community/learning/tutorials/bOEy/material-ambient-occlusion-ao-in-unreal-engine-5` | **71 chars — title only** | Could not use the source the prior lane leaned on for AO. |
| `manuals.plus/…` DLSS 4.5 getting-started mirrors | Not re-attempted (prior lane: 403) | UE-side DLSS plugin preset table remains `UNVERIFIED`. Correctly bounded in §5. |

**On whole-tree searches:** I did not run one. §1a's "one hit in the entire engine" claim for
`MAX_AUDIOCHANNELS` is a sweep of `Engine\Source` + `Engine\Plugins` with `Intermediate|ThirdParty`
excluded, and the same sweep style *did* return hits for other patterns — so the instrument is
proven in both directions, and the zero is a real zero. Likewise §3c's "no `Visib` in ChaosCloth"
was a sweep of a single plugin directory, and the identical sweep style returned 3 `Suspend` hits
and 30+ `Visib`-less matches elsewhere in the same run.

**Instrument validation performed:** `SPEAKER_Count == 8` is a `static_assert`. A wrong value would
be a compile error, not a log line. **This is the strongest form of evidence available on this
machine**, and it is the opposite of the "8 is a number a lane read off a log" framing.

---

# 5. What changes, in one list

Ordered by downstream work unblocked or re-blocked.

1. **⛔ Audio: the prior lane's refutation is OVERTURNED; the audio/voice lane stays CLOSED.**
   `MAX_AUDIOCHANNELS 64` is a dead constant (1 hit, its own `#define`). `AudioMaxChannels`,
   `GetMaxChannels()` and `au.SetAudioChannelCount` are **VOICE** budgets — the engine's own log
   says `Max Channels (voices)`. The project's `SPEAKER_Count = 8` is a **real, `static_assert`-
   enforced** invariant (`WavFormatUtils.cpp:519`) meaning 8 discrete surround speakers, top of
   ladder **7.1**. `SPEAKER_COUNT 6` is a different, legacy symbol. **Never confuse the two.**
   7.1.4 exists in-engine only as a WAV speaker-mask constant and an **Experimental** MetaSound
   schema; real 7.1.4 output needs a custom spatialization plugin. Re-opening the lane on the
   strength of the "64" number would have been a wasted cycle.
2. **⛔ MetaSound: OVERTURNED. Do NOT rewrite the graph.** `RandomInt32` ("Random (Int)") and
   `Trigger Select (6)` are both real engine-registered node names, and the `(6)` is the
   engine-generated output count. `Random Get (WaveAsset)` is *also* real. They are different
   tools: `Random Get` picks one and plays it; `RandomInt32 → Trigger Select (6)` is the fan-out
   pattern for per-wave variation. Replacing one with the other would **lose functionality**.
3. **⛔ DLSS preset "L": OVERTURNED — L is real (DLSS 4.5 Model L, 4K Ultra Performance).**
   And NVIDIA explicitly tells **RTX 20/30 Series — the project's 3070 — to stay on Preset K**.
   The prior lane's "remove the L" would have pushed the project the wrong way. The 4.5 table is
   M/L/K, and "Recommended" replaces "Latest". The prior lane's D/F table is DLSS **2.x**-era.
   (Which presets the *UE plugin* exposes: `UNVERIFIED` — read the installed plugin, not a page.)
4. **🟠 Sequencer: mechanism CONFIRMED from source, and the "silent no-op" framing was WRONG.**
   The forum-quoted error is verbatim in `LevelSequenceEditorSubsystem.cpp:1663`. But
   `:1650-1653` and `:1656-1659` return an empty proxy with **no log at all** — which is what the
   project hit, and what made its report correct. Deprecation is **5.5**, not 5.6. The deprecated
   path works because it mutates the asset directly and has **no** "must be open" check. The
   single settling test is a log grep across three **disjoint** string families (§6), plus a
   re-save before counting, because an unsaved in-memory binding also reads as 0.
5. **🟠 Nanite Foliage: CONFIRMED, but it is EXPERIMENTAL** — flagged by the doc's first line *and*
   by the engine's own `DisplayName = "Nanite Foliage (Experimental)"` at
   `RendererSettings.h:1550`. Config: `r.Nanite.Foliage=1` under `[/Script/Engine.RendererSettings]`,
   restart required. New caveats that matter here: **voxel shading overwrites vertex colour alpha**,
   and **Dynamic Wind has no collision with players or objects** — so trees will not react to the
   player or to Grandpa.
6. **🟠 Cloth: conclusion CONFIRMED from source; evidence class CORRECTED.** Cite
   `UChaosClothComponent` / `USkeletalMeshComponent`, never `UClothGeneratorComponent` (an offline
   generator). And the follow-up is now settled: **Chaos Cloth has zero visibility-driven
   suspension** — the project must drive it, using the engine's own `bRecentlyRendered` signal
   rather than inventing a test. `ResumeClothingSimulation()` already teleports, so the pop risk is
   a settle-*delay* question, not a capability gap.
7. **✅ Loading screen: the sibling lane's C++ route is fully supported, not a workaround.**
   `FLoadingScreenAttributes::WidgetLoadingScreen` is a Slate `SWidget` (`:144`), widget-only
   screens are explicitly valid (`:170-171`), and the engine ships a C++ factory
   `NewTestLoadingScreenWidget()` (`:173-174`). Set `MinimumLoadingScreenDisplayTime` (`:150`,
   default `-1.0f`) for a diegetic load. **⚠️ Give the lane this: guard every
   `WaitForMovieToFinish()` with `IsMovieCurrentlyPlaying()`** — the engine's own comment
   (`DefaultGameMoviePlayer.cpp:687-689`) warns it "has side effects if a movie is not playing,
   and this can cause a hang", which is precisely the widget-only case.
8. **🟠 AO in a material: retire the "no AO channel in the texture set" blocker** — it is not a
   required property; bake the mesh's AO slot in-engine instead of hunting downloads. Enable
   `Generate Mesh Distance Fields` **once** (serves Lumen software-RT *and* material distance
   fields *and* DFAO). **Do not adopt it on the project's WPO surfaces** — Epic documents WPO
   self-shadowing artefacts, and the wet asphalt/rain is exactly that case. DFAO is a **Sky Light**
   feature (set Mobility = Movable), not a material input — which is why a material-side search
   kept landing on SkyLight settings. `Engine\Content\PostProcessMaterials\` does not exist in this
   install, so an AO post-process material is a project asset to author, not a stock one.
9. **Process note for the next web lane:** the local engine tree at
   `C:\Users\Ignat\UE5.8\UE_5.8\Engine\` is **substantially more complete than the prior lane
   recorded**, and three of its refutations were web-only for a reason that was a *path* error, not
   an absent install. Search `Plugins\MovieScene\`, `Plugins\ChaosCloth\`, and
   `Source\Runtime\Engine\Public\Materials\` — the intuitive paths do not exist. Genuinely absent:
   `SoundFieldAsset.h` and all `MaterialExpression*Occlusion*` headers.
10. **Open for the next lane:** the UE-side DLSS 4.5 plugin preset table; the specific AO material
    graph node name; `nanite-landscape` (still unread — the prior lane's Claim 12b remains open
    and I did not attempt it); and whether the three cutscenes' bindings survive a **save**.
