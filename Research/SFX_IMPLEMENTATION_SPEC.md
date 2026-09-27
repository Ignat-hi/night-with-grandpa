# SFX_IMPLEMENTATION_SPEC — MetaSound design for todo #11

> **Lane:** Sequencer + SFX spec owner. **Written:** 2026-09-26.
> **Scope:** specify the MetaSound assets, the footstep→surface mapping, the puddle and rain-mask systems, and the submix structure for 7.1.4. **Build nothing.** No editor, no REAPER, no Blender was launched.
> **Engine:** UE **5.8.3**. Every node class, parameter and enum quoted from `Engine\Plugins\Runtime\Metasound\` and `Engine\Plugins\Runtime\AudioSynesthesia\` with a `file:line`. **No MetaSound node is invented.**

---

## 0. Scope, and the one document that already owns half of this

### 0.1 There is a self-recording spec already. I am not duplicating it, I am specifying on top of it.

`E:\GNight\.tools\audio\SFX_SHOOT_LIST.md` — 390 lines, 24 650 B, 2026-09-26 00:03, owned by the audio lane (Agent 4, revised Agent 5). It already specifies, with evidence: the **6 surfaces × 2 gaits** footstep matrix, the 20-minute wind bed, whispers, drips, the three rain replacements, the procedural stinger recipes, the spatialisation convention, the armed 12-channel REAPER project, the QuadCast S, and the NUGEN Halo Upmix parameter map.

**That document owns "how to get the samples". This one owns "what the MetaSound graph looks like, what parameters a designer exposes, how it routes, and how you know it is right".** Where they overlap I cite it rather than restate it. Where I need something it does not cover, I say so.

### 0.2 There is no sound in this project. At all.

| Path | Contents |
|---|---|
| `Content/` | **0** MetaSound sources, **0** SoundCues, **0** SoundWaves, **0** PhysicalMaterials, **0** ReverbVolumes, **0** AudioBus assets, **0** Niagara systems |
| `Audio\Raw\` | 3 FLAC, all REPLACE (provenance destroyed) |
| `Audio\QUARANTINE_NONSHIPPABLE\` | 4 FLAC, all NO |
| `Audio\Voice\` | 44 WAV, all NO (CPML reaches outputs) |
| `Audio\REAPER\` | a 12-ch project, armed, **not yet rendered** |

**`AUDIO_SOURCES.md` (2026-09-26): 51 files inventoried, 0 YES, 48 NO, 3 REPLACE.** Not one licence-clear audio asset exists in the project. Everything below is therefore specified as `[PROPOSED]` with self-record as the default, because — quoting `SFX_SHOOT_LIST.md:0` — *"a self-recording is licence-proof by construction: the rights are yours, so there is no provenance row that can later turn out to be somebody's commercial album."*

🔶 **Three verdicts hardened by `FOR_RESEARCHER.md` (verification pass 2, 2026-09-26; full licence texts read from primary sources). Two are worse than the ledger above. One opens a door.**

| Asset | `AUDIO_SOURCES.md` said | `FOR_RESEARCHER.md` **verifies** | Consequence for this spec |
|---|---|---|---|
| 4 × Sangam FLAC | `NOT LICENCE-CLEARED` | 🔴 **PROHIBITED.** Bandcamp ToU verbatim: *"a worldwide, non-exclusive, non-sublicensable and non-transferable license to use, modify and reproduce the Content, **solely for personal, non-commercial use**."* (F8) | Not "unclear" — **affirmatively prohibited** in a shipped game. Non-sublicensability means the licence cannot even be passed to end users. Only a direct licence from Sangam would clear it. |
| `silero_backup\` | `UNVERIFIED` (HF card 401) | 🔴 **CC BY-NC-SA 4.0, confirmed.** §3(b)(1) requires the Adapter's License to carry **the same License Elements: Attribution, NonCommercial *and* ShareAlike.** (F7) | **Not a slightly worse option — a trap.** In audio the adapted material **is the game**, so ShareAlike propagates onto the shipped game itself. Incompatible with commercial distribution at all, independent of Fab §6(a). |
| 44 XTTS-v2 lines | `NO` — CPML reaches outputs | ✅ **NO, and the re-record question is answered.** CPML is scoped verbatim to *"the model **or its output**"*; a human re-performing a script is **neither**, and so falls outside the licence's scope altogether. (F10) | 🔴 **The door.** **The 44 lines are a re-record script, not a shippable asset set.** Scripts exist and subtitle timings are already synchronised (`AGENTS.md` §3.1), so this is likely the cheapest licence-clean path in the project. **Audio lane's and LO's call, not mine — and it does not make the beds available.** |

**So: all 12 bed slots in §8 need recording or synthesis, and the 44 voice lines need re-recording. Nothing in the project's audio ships as it stands.**

### 0.3 The engine facts this spec rests on, all verified

| Fact | Evidence |
|---|---|
| `MetaSound` plugin is **`EnabledByDefault: true`**, 8 modules, depends on `AudioWidgets`, `AudioSynesthesia`, `WaveTable` | `Engine/Plugins/Runtime/Metasound/Metasound.uplugin` |
| Two **shipped, ready-made engine MetaSound sources** exist | `Engine/Plugins/Runtime/Metasound/Content/DefaultAssets/Sources/MSS_PlayRandom_Loop.uasset` and `MSS_PlayRandom_Oneshot.uasset` |
| The engine ships a **`Noise` node** — a real procedural noise generator | `MetasoundNoiseGenerator.cpp:215` → `TEXT("Noise")`; class `UMetasoundNoiseGenerator`, `MetasoundNoiseGenerator.h` |
| `Wave Player` node display names stop at **7.1** | `MetasoundWavePlayerNode.cpp:660 Mono` / `:676 Stereo` / `:693 Quad` / `:712 5.1, Surround` / `:733 7.1, Surround` |
| `EngineNodes` namespace declares **no variant wider than `SevenDotOneVariant`** | `MetasoundEngineNodesNames.h:11-18` |
| `Audio Bus` reader/writer nodes are format-parameterised | `MetasoundAudioBusReaderNode.cpp:72` → `"Audio Bus Reader ({0})"` with `NumChannels` |
| Real trigger nodes exist and are named | `Trigger Repeat` (`:207`), `Trigger Chance` (`MetasoundTriggerCoinNode.cpp:204`), `Trigger Delay` (`:152`), `Trigger Once`, `Trigger Counter` (`:226`), `Trigger Toggle` (`:150`), `Trigger Pipe` (`:135`), `Trigger Control` (`:143`), `TriggerOnThreshold` (`:269`), `Trigger On Value Change` (`:152`) |
| Real DSP nodes exist and are named | `Ladder Filter`, `State Variable Filter`, `One-Pole Low Pass Filter`, `One-Pole High Pass Filter`, `Biquad Filter` (`MetasoundBasicFilters.cpp:165/347/529/664/819`); `Limiter` (`:83`); `WaveShaper` (`:159`); `Envelope Follower` (`:232`); `Delay` (`:131`); `Stereo Delay` (`:368`); `Flanger` (`:39`); `GrainDelayNode` (`:149`); `Diffuser` (`:42`); `ITD Panner` (`:266`); `Stereo Panner` (`:212`); `MidSide`; `Band Splitter`; `Bitcrusher`; `Compressor`; `Subharmonizer` (`:291`); `RingMod`; `DopplerPitchShift`; `Perlin Noise`; `Lfo Frequency Noise` (`:124`); `Sample and Hold`; `Clamp`; `Abs`; `Min`; `Max`; `MapRange`; `InterpTo`; `Crossfade`; `SwitchAndRamp`; `BPM to Seconds`; `Decibels to Linear Gain` / `Linear Gain to Decibels` |
| Math and oscillator nodes exist | `Add` / `Subtract` / `Multiply` / etc. (`MetasoundMathNodes.cpp:80,97,114`); `Sine` / `Saw` / `Square` / `Triangle` / `LFO` (`MetasoundOscillatorNodes.cpp:308/449/725/856/968`); `SuperOscillatorMono` / `SuperOscillatorStereo` (`:425/550`); `Additive Synth`; `Random` (float/int32/bool/time variants, `MetasoundRandomNode.cpp:16-26`) |
| Mixers are N-channel | `Audio Mixer (Mono, N)` / `Audio Mixer (Stereo, N)` / `Audio Mixer (N-Channel, M)` — `MetasoundMixerNode.cpp:113/124/135` |

---

## 1. The surface list and what the C++ actually does

### 1.1 🔴 `GNCharacter` does not distinguish surfaces. It distinguishes gaits.

`CUTSCENE_SPECS.md` and my brief both anticipated this. Confirmed by reading `Source/GrandpaNight/Character/GNCharacter.cpp` in full (379 lines):

**The function is `AGNCharacter::EmitFootstepNoise()` — `GNCharacter.cpp:327-349`:**

```cpp
void AGNCharacter::EmitFootstepNoise()
{
    const float GaitLoudness = IsCrouched()
        ? FootstepNoiseLoudness * CrouchedNoiseMultiplier
        : FootstepNoiseLoudness;

    // GDD §2.2: "Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство."
    // 120/40 = 3.0, so sprinting triples the emitted loudness.
    //
    // KNOWN GAP (Agent 6, 2026-09-25): AGNThreat::OnPerceptionUpdated ignores
    // stimulus loudness and hard-codes LastNoiseLoudness = 1.0 …
    const float Loudness = bSprintActive
        ? GaitLoudness * SprintNoiseLoudnessMultiplier
        : GaitLoudness;

    // Real hearing-sense event: registered by Grandpa's AI Perception.
    UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);
}
```

And the call site, `GNCharacter.cpp:113-127`:

```cpp
    if (!bDead && GetVelocity().Size() > 40.0f)
    {
        const float DistSinceLastStep = FVector::Dist(GetActorLocation(), LastFootstepLocation);
        if (DistSinceLastStep >= FootstepIntervalDistance)
        {
            LastFootstepLocation = GetActorLocation();
            EmitFootstepNoise();
            OnFootstepTaken(IsCrouched());
        }
    }
```

**The complete, exhaustive list of distinctions it makes — three, and all three are gaits:**

| Axis | Values | Source |
|---|---|---|
| **Gait** | crouched (×`CrouchedNoiseMultiplier`) · walking · sprinting (×`SprintNoiseLoudnessMultiplier` = 3.0) | `.cpp:329-345`; `GNCharacter.h:225` `FootstepNoiseLoudness = 0.55f` |
| **Trigger** | distance-based, every `FootstepIntervalDistance` = 120 cm, gated on speed > 40 cm/s | `.cpp:118-126`; `GNCharacter.h:222` |
| **The hook** | `OnFootstepTaken(bool bCrouched)` — a `BlueprintImplementableEvent` | `GNCharacter.h:120-121` |

**What is absent, exhaustively:**
- ❌ no `EPhysicalSurface`
- ❌ no `UPhysicalMaterial` / `GetPhysicalMaterial()`
- ❌ no surface trace, no `LineTrace` for the floor under the foot
- ❌ no puddle query
- ❌ no **parameter at all** on `OnFootstepTaken` beyond `bCrouched` — so even the Blueprint hook cannot be told what the player is standing on
- ❌ no `AudioComponent` / `USoundWave` / MetaSound trigger anywhere in `GNCharacter`

**So: the entire surface dimension of the footstep system is unimplemented, and there is no parameterised seam to hang it on.** That is the gap, and it is a real one.

### 1.2 The `OnFootstepTaken` hook — its exact limitation, and why it matters

`OnFootstepTaken(bool bCrouched)` fires at exactly the right moment (same frame, same place as the noise event) and **is already `BlueprintImplementableEvent`**, so it is the correct seam. But:

1. **It carries no location.** The Blueprint gets no `FVector` for the foot. It can use the pawn's own location, which is the capsule centre at 82 cm half-height (`GNCharacter.cpp:23`) — **about 80 cm above the actual foot.** For a puddle test that traces downward, that is a usable starting point; for a per-foot L/R it is useless.
2. **It fires on both the noise path and the audio path simultaneously**, and it fires **for Grandson's steps too if `GNThreat` ever uses the same pattern** — it does not; `GNThreat` has no footstep emitter at all (verified: no `ReportNoiseEvent` outside `GNCharacter`, no footstep sound in `GNThreat.cpp`). **Grandpa has no footsteps. `GDD.md:119` says «шаги Деда (динамический NotifyQueue)» is a plan, and `GDD.md:124` says «Отсутствуют полностью: … 25 групп шагов» — 25 groups of footsteps, absent entirely.** **So `SFX_SHOOT_LIST.md` §1.1's whole Grandpa gait column has no emitter to attach to.** That is a bigger gap than the player's.

### 1.3 🔴 The gap to specify against — and the three ways to close it, ranked

**The specification, stated as a requirement:**

> `OnFootstepTaken` must become able to say **what surface**, so a single Blueprint can pick the right MetaSound Source and the right loudness, and so the same call can feed both the audio and the AI loudness.

**Three closures. I am not implementing any of them — `Source/` is not my file — but the SFX spec has to name one.**

| Option | What changes | Cost | Verdict |
|---|---|---|---|
| **1. Do a `LineTrace` down from the pawn in `OnFootstepTaken`'s C++ caller and pass `EPhysicalSurface` as a new parameter** | `GNCharacter.h:120-121` gains a param; `GNCharacter.cpp:125` computes it. Then `UPhysicalMaterial` assets (0 exist) name the six surfaces. | ~15 lines of C++ + 6 `PhysicalMaterial` assets. **The trace already exists in spirit** — nothing new architecturally. | ✅ **RECOMMENDED.** It is the smallest change that makes the surface dimension real, and it gives §1.2's missing location for free. |
| 2. Trace in Blueprint inside `OnFootstepTaken` | No C++. | Blueprint traces every step (~1/s) — cheap. But `0` `PhysicalMaterial` assets still needed, and the loudness path in `EmitFootstepNoise` stays surface-blind, so **audio and AI would disagree about the surface**, which is worse than either being blind. | 🟡 workable, but it forks the truth |
| 3. Per-surface `AudioComponent`s placed on level geometry, playing on overlap | No code at all. | **Breaks the moment the player leaves a placed volume**; 25 footstep groups across a park is unmanageable; does nothing for the AI loudness. | ❌ |

**My recommendation is Option 1, and I am explicitly not making it** — `Source/` belongs to the C++ lane. What I *am* specifying is the contract the audio side needs, so whoever owns the C++ can build to it:

> **The contract, for the C++ lane:** `OnFootstepTaken` should gain an `EPhysicalSurface SurfaceType` parameter (or a Blueprint-callable `GetFootstepSurfaceType()` that does the trace). `EPhysicalSurface` is stock engine (`Engine/Source/Runtime/PhysicsCore/Public/PhysicalMaterials/PhysicalMaterial.h`) and its `SurfaceType1..5` names are the project's to assign. **Six names, and they should match `SFX_SHOOT_LIST.md` §1.2 exactly:** `SurfaceType1 = WetConcrete` (dominant), `SurfaceType2 = WetAsphalt`, `SurfaceType3 = Gravel`, `SurfaceType4 = MetalCatwalk`, `SurfaceType5 = WoodPlank`, `SurfaceType6 = StandingWater`. **`SurfaceType1` is wet concrete, not wet asphalt** — `SFX_SHOOT_LIST.md:1` explicitly corrects the earlier plan: *"the dominant surface in a wet 1979 USSR park/factory is wet concrete, not grass."*
>
> **Until that lands, the MetaSound Sources in §2 are surface-agnostic and the selection is a Blueprint switch on a designer-set enum.** That is the honest interim: it delivers the audio today and it is trivially replaced by the trace later.

### 1.4 Loudness mapping — what the SFX needs from the C++ *today*

The values exist and are correct, and they are the bridge between the SFX and the AI:

| State | Emitted loudness | Source |
|---|---|---|
| Walking | `0.55` | `GNCharacter.h:225` `FootstepNoiseLoudness = 0.55f` |
| Crouched | `0.55 × CrouchedNoiseMultiplier` | `GNCharacter.cpp:330-331` |
| Sprinting | `0.55 × 3.0 = 1.65` (or crouch-multiplied) | `GNCharacter.cpp:343-345`, `GNCharacter.h:172` `SprintNoiseLoudnessMultiplier = 3.0f` |

🔴 **And the AI does not use them.** `GNThreat.cpp:154-164` — `OnPerceptionUpdated` hard-codes `LastNoiseLoudness = 1.0f`, with `HearingRange = 4000.0f` set once at `GNThreat.cpp:24` and never varied. **So today every footstep, crouched or sprinting, is the same stimulus to Grandpa.** The `SprintNoiseLoudnessMultiplier` exists, is documented, and does nothing. `CUTSCENE_SPECS.md`/the C++ lane both flag this (`GNCharacter.cpp:336-342` says so in a comment). **The SFX side must not assume loudness is doing anything in the AI** — §4's rain mask is specified as a *separate* live threshold precisely because of this.

🔶 **Two engine facts `FOR_RESEARCHER.md` F5 established about the hearing model, both of which change how §1.4's numbers should be read:**

1. **The model is `Distance ≤ HearingRange × Loudness` — linear**, verified verbatim at `AISense_Hearing.cpp:140-154`, and Epic's own comment at `:145` calls the loudness multiplication *"the old behavior"*. **It is still the shipped path in 5.8.3.** So the loudness values in the table above are **linear distance multipliers**: `0.55` at `HearingRange = 7273` gives 4000 cm = 40 m, and `1.65` gives 12000 cm = 120 m exactly. `FOR_RESEARCHER.md` O7 records that `HearingRange = 7273` is arithmetically correct for both and is on its way into `GNThreat.h`.
2. 🔴 **There is a SECOND loudness-scaled clamp that the earlier AI analysis missed** — `AISense_Hearing.cpp:150-154`: `else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))`. **`ReportNoiseEvent` leaves `MaxRange` at its default, so it should be `0` and the clamp should be inert — but this is `FOR_RESEARCHER.md` O7's one open fact, and it gates both the `7273` derivation and this spec's §4.2 rain mask.** It is a single read of one struct default. **Highest value-per-second open item touching audio, and it is not my file.**

---

## 2. MetaSound Source specifications

**Every source below is `[PROPOSED]`.** Names are mine; node classes are verified; the "Exposed parameters" column is what a designer should see in the MetaSound **Input** list, and each one is a `UParameter` the graph can read.

### 2.1 `MS_Footstep_<Surface>` — one source per surface, 6 total

**Why a source per surface rather than one source with a surface enum:** `SFX_SHOOT_LIST.md` §1.2 wants each surface to carry a *different recording* (squelch vs ring vs crunch vs clank vs knock vs splash). A `Wave Player` picks one wave; switching the wave per step is not a MetaSound feature. Six sources, selected by a Blueprint switch, is the only clean route. **[PROPOSED]**

| Surface | `SFX_SHOOT_LIST.md` § | Character | Exposed parameters |
|---|---|---|---|
| `MS_Footstep_WetConcrete` | S2 — **dominant** | Bright, hard, ringing tail; carries room reverb most; cold | `SurfaceLoudness` 0..1 (default 1.0) · `GaitLoudness` 0..1 · `Wetness` 0..1 (film thickness) · `Variation` 0..1 (playback-rate spread) · `ReverbSend` 0..1 |
| `MS_Footstep_WetAsphalt` | S1 | Dark, dull, no ring; slight stickiness on lift | as above + `SquelchAmount` 0..1 |
| `MS_Footstep_Gravel` | S3 | Broadband irregular crunch; two flavours (loose-dry, wet) | as above + `GravelSize` 0..1 (dry↔wet) |
| `MS_Footstep_MetalCatwalk` | S4 | Ringing hollow clank + sympathetic decay + rattle; **loud and bright, cuts the bed** | as above + `RattleAmount` 0..1 · `RingTime` 0..3 s |
| `MS_Footstep_WoodPlank` | S5 | Hollow knock, mid decay; one creaking variant | as above + `CreakAmount` 0..1 |
| `MS_Footstep_StandingWater` | S6 | **The wade**: entry splash + exit drip; two cues | as above + `IsExit` bool · `WaterDepth` 0..1 · `DripAmount` 0..1 |

**Graph shape (identical skeleton, different wave and filter constants):**

```
                                   [ Play ]  (trigger in)
                                      │
                        ┌─────────────┴──────────────┐
                        │                            │
                 [ Trigger Repeat ]            [ Random (float) ]
                 Rate = 1/GaitInterval          Min 0.97  Max 1.03
                        │                            │
                        └──────────┬─────────────────┘
                                   ▼
                         [ Wave Player (1.0, Mono) ]
                         Loop = off   ← one-shots, always
                                   │
                 ┌─────────────────┼──────────────────┐
                 ▼                 ▼                  ▼
          [ WaveShaper ]   [ Biquad Filter ]   [ Stereo Panner ]
           (Saturation)     (Surface EQ)         (Width/Pan)
                 │                 │                  │
                 └────────┬────────┴──────────────────┘
                          ▼
                  [ Audio Mixer (Mono, 3) ]
                          │
                          ▼
                    [ Gain ]  ← SurfaceLoudness × GaitLoudness
                          │
              ┌───────────┴────────────┐
              ▼                        ▼
      [ Mono Out (dry) ]      [ Audio Bus Writer ]  ← ReverbSend
```

**Why each node, and what it buys:**

| Node | Verified name | Why it is here |
|---|---|---|
| `Trigger Repeat` | `MetasoundTriggerRepeatNode.cpp:207` | Continuous mode, rate driven by `GaitInterval`. **But see §2.6 — for footsteps, `Play` from outside is better.** |
| `Random` | `MetasoundRandomNode.cpp:16-26`, float variant | Sample-accurate playback-rate variation. **A footstep that plays at exactly 1.0 every time is the single loudest tell that a sound is synthetic.** ±3 % is the standard and it costs one node. |
| `Wave Player (1.0, Mono)` | `MetasoundWavePlayerNode.cpp:660` | Mono, because `SFX_SHOOT_LIST.md` §0 mandates mono per source and spatialize in-engine. |
| `WaveShaper` | `MetasoundWaveShaperNode.cpp:159` | Saturation for the *impact* transient. Puts a 2nd/3rd harmonic on a hard heel so it cuts through rain without raising level. |
| `Biquad Filter` | `MetasoundBasicFilters.cpp:819` | Per-surface EQ. **Concrete needs a high-shelf lift around 3–5 kHz; asphalt needs a low-pass around 1.5 kHz** — that is the whole difference between "bright hard" and "dark dull" and it is one filter. |
| `Audio Mixer (Mono, N)` | `MetasoundMixerNode.cpp:113` | Sum the three branches. |
| `Gain` | `MetasoundGain.h` | One place for loudness, so the C++ loudness values from §1.4 map to one parameter. |
| `Audio Bus Writer (N)` | `MetasoundAudioBusWriterNode.cpp:52` | Sends to a reverb bus instead of a built-in node. **Preferred over `Plate Reverb`** because the project wants convolution room IRs (GDD `GDD.md:105`: «импульсы "парк под ливнем", "железный цех"»), and those live on a submix, not in a node. |

**Output:** `Mono Out` + one bus send. The Blueprint sets `GaitLoudness` from the same three-state value `EmitFootstepNoise` already computes, so **audio loudness and AI loudness stay derived from one source of truth the moment the AI is fixed.**

### 2.2 `MS_Water_Wade` — the puddle system, and why it is one source with `IsExit`

`SFX_SHOOT_LIST.md` §1.2 S6 wants **two cues: enter and exit**, and notes *"the exit is quieter and higher"*. That is one graph with a `SwitchAndRamp` (`MetasoundSwitchAndRampNode.cpp:38`) selecting between two waves, **not two sources** — because entering and leaving a puddle is a state, and a state belongs in one graph.

```
      [ Play ]
         │
    [ Trigger Toggle ]  ← IsExit in; drives a persistent state
         │
         ├──────────────┬──────────────┐
         ▼              ▼              ▼
  [ Wave Player ]  [ Wave Player ]  [ Trigger Repeat ]
   (splash, in)     (drip, out)      Rate = DripInterval
   Loop = off       Loop = off           │
         │              │               ▼
         └──────┬───────┘        [ Wave Player ]
                │                (drip, one-shot)
                ▼                     │
        [ SwitchAndRamp ] <──────────┘
                │                IsExit
                ▼
         [ Gain ]  × WaterDepth
                │
                ▼
        [ Mono Out ] + [ Audio Bus Writer ]
```

`IsExit` is a **bool input, not an internal toggle** — the C++/Blueprint knows the state, and a persistent internal toggle would desync from the player's actual position. Exposed: `IsExit` · `WaterDepth` 0..1 · `DripRate` Hz · `SquelchAmount` 0..1 · `Loudness`.

### 2.3 `MS_Whisper_Bed` — ambience, distinct from the 22 spoken lines

**Explicitly not the voice.** `SFX_SHOOT_LIST.md` §2.2: *"Close-mic, **breath only, no words**"*, recorded at two distances (3-inch "inside your head" and ~40 cm "across the room"). Two moods, and the distance is a real design axis, not a volume difference.

| Mood | `Wave Player` | `ReverbSend` | `Spatialisation` |
|---|---|---|---|
| `MS_Whisper_Close` | 3-inch takes | low | **ON**, point source near the listener |
| `MS_Whisper_Far` | 40 cm takes | high | **ON**, wide point source |

```
   [ Play ] ──► [ Wave Player (2.0, Stereo) ] ──► [ Biquad Filter ] ──┐
                              (Looping = on)      (Air/LPF 4-8kHz)  │
                                                                     ▼
                                            [ Audio Mixer (Stereo, 2) ]
                                                                     │
                                                        ┌────────────┴────────────┐
                                                        ▼                         ▼
                                                [ Stereo Panner ]          [ Audio Bus Writer ]
                                                 (Random LFO pan)           (ReverbSend)
```

**Exposed:** `Density` 0..1 (a `Trigger Repeat` gate in front of the wave, so whispers arrive in irregular clusters rather than a steady hiss) · `PanSpread` 0..1 · `AirCut` Hz · `Loudness` · `DistanceMode` (Close/Far, selects the wave).

**Why `Stereo Panner` driven by an LFO and not a static pan:** a whisper that sits still is a loop. `SFX_SHOOT_LIST.md` §2.2 says *"various intensities"*; the graph supplies the movement. `Lfo Frequency Noise` (`MetasoundLowFrequencyNoise.cpp:124`) is the verified node for a non-repeating LFO.

### 2.4 `MS_Rain_Bed` — the bed that cannot legally exist yet

⚠ **Status: `[PROPOSED]` and licence-blocked.** `SEQUENCER_BUILD_SPEC.md` §8 has the full gap. The graph below is specified so that when the recording exists it drops straight in — and, critically, **so the bed can be synthesised as a stopgap**, which is a real option here because rain is close to white noise shaped by a resonant filter.

```
   [ Play ] ──► [ Audio Mixer (7.1, Surround, 7) ]   ← 7 mono layers, one per speaker
                    │  │  │  │  │  │  │
        ┌───────────┘  │  │  │  │  │  └───────────┐
        ▼              ▼  ▼  ▼  ▼  ▼              ▼
   [ Wave Player ]  [ Noise ]  [ Noise ] ... [ Wave Player ]
    (1.0, Mono) ×2   (RainBody) (DropletDetail)   (1.0, Mono) ×2
    L / R front     LFE-ish    transient
        │              │              │
        └──────────────┴──────┬───────┘
                                ▼
                    [ Biquad Filter ]  ← RainEQ, the "ducked under the pan" control
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
             [ Gain ] (level)      [ Audio Bus Writer ]
                                        ↑
                            SEQUENCER_BUILD_SPEC §8.3: the
                            volume/filter keys that duck it per shot
```

**Exposed:** `RainIntensity` 0..1 (the master, and the "rain eases" curve in `CS_FINALE`) · `DropletDensity` 0..1 · `HighShelf` dB (the "filtered down over 40 s" of `CS_FINALE` shot 1) · `Loudness` · `MuffleAmount` 0..1 (the low-pass that opens as intensity drops — a rain bed that only gets quieter reads as a fader, not as weather) · `LoopCrossfade` s.

🔴 **Verified limitation, and it forces the design above:** **`Wave Player` stops at `7.1, Surround`** (`MetasoundWavePlayerNode.cpp:733`) and `MetasoundEngineNodesNames.h:17` declares nothing wider. **A 12-channel (7.1.4) wave cannot be played by a Wave Player node.** The 7-way `Audio Mixer (N-Channel, M)` fan-out above is therefore not a stylistic choice — **it is the only way to build a spatially-distributed bed in MetaSound.** Each speaker layer is a separate mono source, positioned by the engine. `SFX_SHOOT_LIST.md` §6.1 records that the REAPER session already masters at 12-ch 7.1.4, so the assets will exist; **the graph consumes them as 7 mono layers, not as one 12-ch file.** That is a real, verified constraint and it is good news: per-layer control is what makes the bed duckable.

**Stopgap, honestly labelled:** a `Noise` node through a `State Variable Filter` with a slow LFO on cutoff is a *plausible* rain bed and it costs nothing and has no licence. **[PROPOSED] it is a stopgap, not the deliverable** — `SFX_SHOOT_LIST.md` §2.4 is explicit that a synthetic 20-minute rain loop will not survive a listen, and it is right.

### 2.5 `MS_Wind_Bed` — 20 minutes, seamless, and the loop problem

Same skeleton as rain minus the droplet layer, with one addition: `SFX_SHOOT_LIST.md` §2.1's **"no time-stretching — it kills the realism"** and **"a slow-moving squall/gust structure keeps the loop from being obvious."**

```
   [ Play ] ──► [ Wave Player (2.0, Stereo) ] Loop = on
                    │
                    ▼
             [ Biquad Filter ] ── cutoff from [ Lfo Frequency Noise ]
                    │                     (0.03-0.08 Hz — a gust, non-repeating)
                    ▼
             [ Stereo Panner ] ── width from [ Lfo Frequency Noise ]
                    │
                    ▼
              [ Gain ] × WindIntensity
                    │
                    ▼
        [ Stereo Out ] + [ Audio Bus Writer ]
```

**Exposed:** `WindIntensity` 0..1 · `GustRate` Hz · `CutoffLo` Hz · `CutoffHi` Hz · `Width` 0..1 · `Loudness`.

**The loop-length rule, which is arithmetic and not taste:** a 20-minute stereo bed looped inside a 90-second cutscene repeats **2.7 times**, and inside a 6-hour gameplay loop **18 times**. A designer will hear the repeat long before 20 minutes at 90 s per viewing. **Recommendation: record 3 beds of different lengths (20 min / 7 min / 3 min) and crossfade between them, or accept that gameplay needs a different asset than the cutscene.** `[PROPOSED]`, and it is a recording-session instruction, so it belongs to the audio lane — recorded here because it changes what should be recorded.

### 2.6 Stingers — `[PROPOSED]` **procedural**, and `SFX_SHOOT_LIST.md` §3 already says so

*"These are synthesised, not recorded. Do not shoot these… Do not spend mic time here."* Agreed and adopted. The value of a sting being inaudible-as-a-sample is precisely that it can be keyed to the night clock in `GrandpaNightGameMode` at any length.

| Cue | `SFX_SHOOT_LIST.md` §3 recipe | MetaSound graph |
|---|---|---|
| **Braam** (night clock, death) | 2 detuned saws + sine sub, fast attack, long release, heavy comp + resonant HPF sweep | `Saw ×2` (detune via `Pitch Shift`) + `Sine` sub → `Add` → `ADSR Envelope` (`MetasoundADSREnvelopeNode.cpp`) → `Biquad Filter` (HPF, cutoff from `Trigger Repeat` LFO) → `Limiter` (`MetasoundLimiterNode.cpp:83`) |
| **Riser** (chase incoming) | Noise + rising resonant BPF, 6–12 s | `Noise` → `State Variable Filter` in band-pass, cutoff ramped by `WaveTable Envelope` (`MetasoundWaveTableEnvelopeNode.cpp:82`) over `Duration` → `Gain` ramp |
| **Jaw-open cue** (Grandpa's tell) | S4 catwalk clank resampled down 3–4 octaves + reversed envelope | `Wave Player` with `Pitch Shift` = −3 to −4 octaves → `Envelope Follower` (`:232`) → `WaveShaper` to invert the envelope. **Reuses the S4 recording — zero extra mic time, per the shoot list.** |
| **Dawn cue** (6 h, survived) | Warm major-add9 pad, slow swell, large hall, LPF opening up | `Additive Synth` or 4 `Sine` partials → `WaveTable Envelope` slow swell → `Biquad Filter` LPF opening → `Audio Bus Writer` (large hall) |
| **Heartbeat / breath** | Sine ~55 Hz, fast double-thump | `Sine` 55 Hz → `ADSR Envelope` with a double-thump curve → `Gain` |

**Shared sting input — one source, five variants, or five sources?** `[PROPOSED]` **one MetaSound source per cue**, with a `VariantIndex` int input and a `SwitchAndRamp`, because they all want the same limiter and the same bus. **But keep the cues as separate *sources***, not one source with a cue enum, so the Sequencer can put them on different audio-track sections and key them independently.

**A sting is 2D. Exposed `Loudness` and nothing else — and `bSpatializeAllSources` must be off for it to stay 2D.** See §6.

### 2.7 🔴 The `CS_FINALE` carousel creak — the one source with a hard cross-system contract

`SEQUENCER_BUILD_SPEC.md` §8.3 and §6.3 establish the requirement: shot 5's creak must decelerate in lockstep with the carousel's rotation, and **a `UMovieSceneAudioSection` cannot read an animation curve.** The mechanism:

```
   [ RotationRate ]  ← ⭐ INPUT, bound to a Sequencer user parameter
         │
         ├──► [ Pitch Shift ]  (maps RPM → Hz, e.g. × 40)
         │          │
         │          ▼
         │    [ Wave Player (1.0, Mono) ]  ← the creak recording, looped
         │          │
         └─────────► [ Gain ]  (also from RotationRate — a slowing wheel is quieter)
                    │
                    ▼
              [ Mono Out ] + [ Audio Bus Writer ]
```

**And the contract that makes it work:** the **same** `RotationRate` parameter must drive the `PROP_Carousel` 3D Transform section's rotation key. A Sequencer user parameter (`UMovieSceneParameterTrack` / `UMovieSceneParameterSection`, verified in §1.1 of the Sequencer spec) can be keyed on a curve, and the transform key can be driven from it. **If the two curves are hand-authored independently they will drift, and the drift is audible.** This is the only place in the project where a sound and an animation must agree, and it is the most likely thing to be built wrong by a build agent who does not know it matters.

**Exposed:** `RotationRate` (RPM, 0..30) · `CreakLength` 0..1 (the sample's pitch range) · `Loudness` · `ReverbSend`.

⚠ **`RotationRate` bound to a Sequencer parameter from inside MetaSound is `[PROPOSED]` and unverified.** MetaSound graph inputs are settable from Blueprint and from Sequencer, but the specific binding of a *user* parameter to a graph *input* is not something I verified. **Check it in the same smoke sequence as the Event track** — if a graph input can be driven from a Sequencer curve, great; if not, the fallback is a Blueprint that reads the carousel's current rotation each frame and pushes it to the input, which definitely works and is 5 lines.

---

## 3. Parameter tables, consolidated

Every input a designer would see, by source. **`GaitLoudness` and the surface enum come from the C++; everything else is a designer's.**

| Source | Inputs | Bound to |
|---|---|---|
| `MS_Footstep_*` (×6) | `GaitLoudness`, `SurfaceLoudness`, `Wetness`, `Variation`, `ReverbSend`, + per-surface (`SquelchAmount`/`GravelSize`/`RattleAmount`/`RingTime`/`CreakAmount`/`IsExit`/`WaterDepth`/`DripAmount`) | `GaitLoudness` ← C++ loudness (§1.4) |
| `MS_Water_Wade` | `IsExit`, `WaterDepth`, `DripRate`, `SquelchAmount`, `Loudness` | `IsExit`/`WaterDepth` ← puddle query (§4.1) |
| `MS_Whisper_Close` / `_Far` | `Density`, `PanSpread`, `AirCut`, `Loudness`, `DistanceMode` | design |
| `MS_Rain_Bed` | `RainIntensity`, `DropletDensity`, `HighShelf`, `MuffleAmount`, `LoopCrossfade`, `Loudness` | `RainIntensity` ← Sequencer per-shot keys |
| `MS_Wind_Bed` | `WindIntensity`, `GustRate`, `CutoffLo`, `CutoffHi`, `Width`, `Loudness` | design |
| `MS_Creak_Carousel` | `RotationRate`, `CreakLength`, `Loudness`, `ReverbSend` | `RotationRate` ← Sequencer parameter ⚠ |
| Stingers (×5) | `Loudness`, `VariantIndex`, (+ per-cue: `Duration`, `SweepTime`, `PitchShift`) | `VariantIndex`/`Duration` ← Sequencer |
| **System-wide** | `MasterLoudness`, `AmbienceBusGain`, `FootstepBusGain`, `StingerBusGain` | design — one place to hit the mix |

**No loudness target exists.** `SFX_SHOOT_LIST.md:384-388` is explicit and I am not filling the gap with a guess: *"**No loudness target has ever been specified for this project.** … I measured LUFS; I am **not** inventing a target."* `E:\GNight\.tools\audio\measure_wav.py` reports true ITU-R BS.1770-4 integrated loudness and is the tool to verify against whatever LO picks. **Recorded as a real open gap.**

---

## 4. Puddles and the rain mask

### 4.1 🔴 Neither exists. `GDD.md:40` names both.

`GDD.md:40`, verbatim:

> **2. Тихо двигайся (WASD, крадучись — C):** каждый шаг создаёт noise event. Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство. **Лужи (уникальная механика дождя) — динамический шум: ливень маскирует шаги (порог слышимости падает), но собственная лужь под ногами звенит.**

Two mechanics in one sentence, and they pull in opposite directions:

1. **Rain masks footsteps** — *"ливень маскирует шаги (порог слышимости падает)"* — the hearing **threshold falls**.
2. **Your own puddle rings** — *"но собственная лужь под ногами звенит"* — and it is louder than the surface you are on.

**Verified: neither is implemented.** No puddle actor, volume, or query in `Source/`. No rain-intensity variable anywhere. `GNCharacter` has no reference to weather. And `GDD.md:28` adds the inverse case for the factory: *"Фонарик тут почти бесполезен (всё отражается в лужах и маскирует)"* — in the drying shop the flashlight is near-useless because **everything reflects in the puddles and masks**, so puddles must also be a *visual* system, not only an audio one. **[PROPOSED] scope note: that second half is a rendering concern, not this spec's, and it is recorded so the puddles are not built as audio-only and then found to need decals and reflections.**

### 4.2 The rain mask — a live threshold, and 🔶 **my original reasoning here was WRONG and is corrected below**

**Design constraint adopted from the gameplay lane:** the rain mask is a threshold on the stimulus, not a change to `HearingRange`. I still recommend a loudness multiplier, **but not for the reason I first gave, and the reason I first gave was wrong.** `FOR_RESEARCHER.md` **F5** (verification pass 2, 2026-09-26) verified the engine's hearing model from local source and it invalidates my argument:

```
local: Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp:140-154
  :142   const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);
  :143   const FVector::FReal DistToSoundSquared = FVector::DistSquared(Event.NoiseLocation, Listener.CachedLocation);
  :145   // Limit by loudness modified squared range (this is the old behavior)
  :146   if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))
  :149       continue;
```
which is `Distance ≤ HearingRange × Loudness`. **Linear, and Epic's own comment calls the loudness multiplication "the old behavior" — it is still the shipped path in 5.8.3.**

🔴 **So: scaling loudness down by a rain factor and scaling `HearingRange` down by the same factor are mathematically identical for the hearing test.** My claim that *"a threshold does not move the GDD's 40 m figure while a `HearingRange` change does"* is **false in this engine.** Both move it. I withdraw it.

**The corrected reasoning, which is a different argument and a weaker one — stated honestly:**

| | loudness multiplier (my recommendation) | `HearingRange` change (rejected) |
|---|---|---|
| Scope | **Per-stimulus.** Multiplies the footstep and nothing else. | **Global.** `HearingRange = 4000.0f` is read for *every* noise source — the flashlight click (`GNThreat.cpp:185`), props, everything. Rain would silently mask the whole game. |
| Requires a per-frame or per-stimulus write | Yes — one multiply at the emit site | No |
| Blasts the AI tuning if wrong | One sound | **Every** sound, including the two figures the GDD states |

**So the argument is *scope*, not arithmetic.** A loudness multiplier is the narrow instrument; `HearingRange` is a sledgehammer that would also mask the flashlight and the door. That is a real reason and it survives the correction. It is not the reason I originally gave.

**And the honest consequence, which I should have said the first time:** 🔶 **under rain, the effective hearing distance *does* fall — in any correct implementation.** A 40 % loudness cut is a 40 % distance cut. `GDD.md:40` **already says this**: *«ливень маскирует шаги (**порог слышимости падает**)»* — "the rain masks footsteps, **the hearing threshold falls**." So the 40 m figure is the *clear-weather* figure and rain is a stated modifier on it. **My §4.2 verification test below is corrected accordingly: the "40 m survives" check is wrong and has been replaced.**

**The specified mechanism (unchanged in form, corrected in justification):**

> **[PROPOSED] A `RainMaskFactor` applied to the emitted footstep loudness before `ReportNoiseEvent`, driven by one world rain-intensity scalar.**
>
> ```
>  L_emitted  =  L_gait  ×  (1 − RainMaskStrength × RainIntensity)
>  report     =  UAISense_Hearing::ReportNoiseEvent(World, Loc, L_emitted, this)
>  ```
>
> `RainMaskStrength` 0..1, `RainIntensity` 0..1, both designer-tunable. Worked example, `RainMaskStrength = 0.6`, `RainIntensity = 1.0`: walking `0.55 → 0.22`, i.e. **40 % quieter, which against `Distance ≤ HearingRange × Loudness` is a 40 % distance cut** — the difference between heard-at-40 m and not, **with no change to any tuning constant and no effect on any other sound in the game.**

🔴 **Two engine facts that gate this, both new from F5 and neither in my first draft:**

1. 🔴 **`GNThreat::OnPerceptionUpdated` hard-codes `LastNoiseLoudness = 1.0f`** (`GNThreat.cpp:164`) — so **no loudness-based mechanic works today, rain or not.** The mask is correctly specified and **inert** until the AI reads loudness. **Both fixes must land together or neither lands.**
2. 🔴 **There is a SECOND clamp the AI-side analysis missed: `MaxRange`.** `AISense_Hearing.cpp:150-154` — `else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))`. **If `GNCharacter` reports its noise with a non-zero `MaxRange`, that ceiling is also scaled by loudness and the whole model changes.** `ReportNoiseEvent` leaves `MaxRange` at its default, so it should be `0` — but **`FOR_RESEARCHER.md` O7 flags this as the one open fact that can break the `HearingRange = 7273` derivation, and it is the same fact that gates my rain mask.** **One read of `GNCharacter.cpp` settles both.** Highest value-per-second open item in the project, and I am not the lane that owns it.

⚠ **A live number that is moving under me:** `FOR_RESEARCHER.md` O7 records that `HearingRange = 7273` is arithmetically correct for 40 m / 120 m (`4000 / 0.55 = 7272.7`; `× 1.65 = 12000` exactly) and is **on its way into `GNThreat.h`**. If it lands, `GNThreat.cpp:24`'s `4000.0f` becomes `7273.0f` and **the GDD's 40 m / 120 m pair becomes true simultaneously for the first time** — which also means **the rain mask's percentage is now relative to 40 m exactly, not approximately.** My worked example above holds either way, because it is a ratio.

**One scalar, three consumers** — this rule is unchanged and is the most important line in the section: `MS_Rain_Bed.RainIntensity`, `MS_Wind_Bed.WindIntensity`, and the AI mask factor must read the **same** value. **If the audio rain and the gameplay rain use different numbers, the player hears heavy rain and walks quietly, and the mechanic silently lies.**

### 4.3 The puddle system

```
                         ┌──────────────────────────────┐
                         │  puddle volume (Niagara or   │
                         │  a flat water-plane material) │
                         └──────────────┬───────────────┘
                                        │  overlap test
                                        ▼
                             IsInPuddle : bool
                             WaterDepth : float 0..1   (0 = edge, 1 = centre)
                                        │
              ┌─────────────────────────┼─────────────────────────┐
              ▼                         ▼                         ▼
     audio: MS_Footstep_           audio: MS_Water_Wade      AI: footstep loudness
     StandingWater                 IsExit / WaterDepth        × PuddleBoost
     (the ring)                     (enter/exit)              (GDD: "звенит")
```

| Element | `[PROPOSED]` | Note |
|---|---|---|
| **Representation** | Flat water-plane meshes (`Single Layer Water` per `GDD.md:93`) with **overlap events**, not a global "am I wet" trace | Overlap is cheap, exact, and gives a `WaterDepth` for free from the overlap's penetration depth. A per-frame trace is also fine and cheaper to retrofit. **Both are acceptable; I am not mandating.** |
| **Audio selection** | `IsInPuddle` → `MS_Footstep_StandingWater` instead of the surface source | **[PROPOSED]** and it is the *whole* mechanic: `GDD.md:40`'s "your own puddle rings" is a **source swap**, not a volume bump. A puddle is the loudest thing you can step in. |
| **AI effect** | `footstep loudness × PuddleBoost` (designer-set, `[PROPOSED]` 2.0–3.0) | 🔴 **Note the tension and resolve it in favour of the GDD:** §4.2's rain mask *lowers* your effective loudness; stepping in a puddle *raises* it. **Standing in a puddle during heavy rain is the worst place to be, and that is exactly the design.** The GDD says both in one sentence and the tension is the feature, not a contradiction. |
| **The exit cue** | `IsExit` rising-edge → `MS_Water_Wade` | `SFX_SHOOT_LIST.md` §1.2 S6: *"the exit is quieter and higher"* |
| **Not implemented here** | the *visual* puddle (reflections, the flashlight-masking of `GDD.md:28`) | Rendering lane. Recorded in §4.1. |

---

## 5. 🔴 What the C++ does today, and the gap — the one-paragraph version

`AGNCharacter::EmitFootstepNoise()` at **`GNCharacter.cpp:327-349`** is the whole footstep-noise system. It distinguishes **three gaits** (crouched / walking / sprinting, `.cpp:329-345`) and triggers on **distance** (every 120 cm above 40 cm/s, `.cpp:118-126`), and it reports a real `UAISense_Hearing::ReportNoiseEvent` with a loudness of 0.55 / crouched-scaled / 1.65 sprinting (`GNCharacter.h:225,172`). It calls `OnFootstepTaken(bool bCrouched)` — a `BlueprintImplementableEvent` (`GNCharacter.h:120-121`) — at the same instant. **It distinguishes no surfaces at all**: no `EPhysicalSurface`, no `UPhysicalMaterial`, no floor trace, no puddle query, no sound trigger, and the Blueprint hook's only parameter is `bCrouched`, so **there is no seam through which a surface could be reported even if the Blueprint wanted one.** Meanwhile **Grandpa has no footsteps whatsoever** — `GNThreat.cpp` contains no noise report and no footstep sound, against `GDD.md:119`'s «шаги Деда» and `GDD.md:124`'s «Отсутствуют полностью: … 25 групп шагов» — which means `SFX_SHOOT_LIST.md` §1.1's entire Grandpa-gait recording column has no emitter to attach to. And the loudness that *is* computed is discarded by the AI: `AGNThreat::OnPerceptionUpdated` hard-codes `LastNoiseLoudness = 1.0f` (`GNThreat.cpp:164`).

**Three gaps, in the order they should be closed:**

| # | Gap | Owner | Blocks |
|---|---|---|---|
| **G1** | No surface dimension and no seam to add one | C++ lane | The entire surface system: 6 of the 6 footstep sources are selected by a designer-set enum until this lands |
| **G2** | AI ignores loudness (`LastNoiseLoudness = 1.0f`) | C++ / AI lane | The rain mask (§4.2) **and** the sprint multiplier **and** the puddle boost — all three are loudness-based and all three are inert |
| **G3** | Grandpa has no footsteps | C++ / AI + audio | The whole Grandpa gait column of the shoot list, and `GDD.md:119` |

**G2 is the highest-leverage single line in the entire audio-mechanic stack** — one assignment, and three designed mechanics start working.

---

## 6. Submix / SoundClass structure for 7.1.4, and the binaural caveat

### 6.1 🔴 The current configuration is binaural and will fold a 12-channel bed to stereo

Verified from `Config/DefaultEngine.ini` and confirmed at runtime:

```
Config/DefaultEngine.ini:28,30
    SpatializationPlugin=Resonance Audio
    ReverbPlugin=Resonance Audio
Config/DefaultEngine.ini:321,323,327
    bEnableAudioOcclusion=True
    MaxChannels=96
    bSpatializeAllSources=True

Saved/Logs/NightWithGrandpa.log:2543-2547
    LogAudioMixer: Display: 	Max Channels (voices):				  32
    LogAudio: Display: AudioDevice MaxSources: 32
    LogAudio: Display: Audio Spatialization Plugin: Resonance Audio is external send: 1
    LogAudio: Display: Audio Reverb Plugin: Resonance Audio
    LogAudioMixer: Display: FAudioMixerWasapiRenderStream::InitializeHardware audio mixer
                    requested num channels: 2, Wasapi render stream hardware supports num channels: 2
```

⚠ **`GDD.md:104` already states the conflict and states it correctly:** *«Спатиализация (текущая конфигурация — бинаральная, не 7.1.4): `SpatializationPlugin=Resonance Audio` + `bSpatializeAllSources=True` … Это **наушничный HRTF**, который даунмиксит в 7.1.4. … **7.1.4 и HRTF взаимоисключающие** — старый текст утверждал и то, и другое в соседних строках.»* **Confirmed and adopted verbatim.**

**The mechanism, stated precisely so nobody has to reason about it again:**

`bSpatializeAllSources = True` means **every** source — including a 12-channel ambience bed — is routed through the Resonance HRTF spatializer, which exists to turn any input into a **binaural** headphone render. A 7.1.4 bed fed through it is **downmixed to 2 channels before it ever reaches the output**, and its carefully-placed rear and height channels are discarded. **The 7.1.4 goal is not merely unachieved under the current config — it is actively prevented by it.**

**`[PROPOSED]` recommendation, and it is the same one `SFX_SHOOT_LIST.md` §5 reached independently:**

> **Set `bSpatializeAllSources = False`. Then re-enable spatialisation per source, on the sources that need it.**
>
> - **OFF** (stay 2D / native channel layout): `SC_Ambience` — the 12-ch rain and wind beds. `SFX_SHOOT_LIST.md` §5's reason is the right one: *"A bed that is spatialised sounds like it is stuck to one wall."*
> - **ON** (HRTF point sources): Grandpa's footsteps, rattles and servos; whispers; all one-shots; props.
>
> **Do not flip `SpatializationPlugin`.** Resonance is a good HRTF and it is what you want for the point sources. The bug is the *blanket*, not the plugin.

⚠ **`Config/` is not my file and I am not making this change.** It is the audio lane's or the orchestrator's, and it needs to be a deliberate decision with the reasoning above attached, because the failure mode of *not* doing it is a bed that sounds plausible in headphones and is quietly mono.

### 6.2 ⚠ The `AudioMaxChannels` figure in `AGENTS.md` is a half-truth

`AGENTS.md` §2.5/§2.6 says *"Note `AudioMaxChannels` is now 32."* Verified, and that is **only half of it:**

| Setting | Value | Location |
|---|---|---|
| `AudioMaxChannels` | **32** | `DefaultEngine.ini:26`, inside `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` — a **platform override** |
| `Engine.AudioSettings.MaxChannels` | **96** | `DefaultEngine.ini:323` |
| `AudioMixer.AudioMixerSettings.AudioMixerMaxChannels` | **96** | `DefaultEngine.ini:339` |

**The platform override wins on Windows, and the runtime confirms it: `Max Channels (voices): 32` / `AudioDevice MaxSources: 32` (log:2543, 2545).** So the effective value is 32 and the doc is right about the number — but **it is right by accident, via a platform override, while the engine-level value is 96.** Anyone who edits `Engine.AudioSettings.MaxChannels` and expects the change to take effect will see nothing happen and draw a false conclusion. **Recording this because it is exactly the class of quiet misconfiguration `AGENTS.md` §2.6 warns about with the inert-cvars.**

**And 32 voices is genuinely tight for this game**, which is a finding rather than a complaint: 6 footstep sources + rain + wind + 2 whisper beds + Grandson's own steps + props + 8 `ReverbVolume`s (`CUTSCENE_SPECS.md:364`) + UI, at 32 concurrent voices, on a scene whose dominant surface (wet concrete, `SFX_SHOOT_LIST.md` §1) is *"the most exposed surface — carries the room reverb most."* **[PROPOSED] raise the Windows platform override toward the engine-level 96** — but note it is a platform-override edit in `Config/`, not my file, and it costs CPU. **No measurement of actual voice count exists** — `[PROPOSED] the verification is §7.5.**

### 6.3 The proposed submix tree

```
MASTER
│
├── SUB_MIX_7_1_4                    ← the 12-channel bed bus  (§6.4)
│     ├── SUB_SFX_Ambience            ← MS_Rain_Bed (7 layers), MS_Wind_Bed
│     │     Reverb: Convolution "park under rain"        (GDD.md:105)
│     │     Spatialisation: **OFF**   ← the whole point
│     ├── SUB_SFX_Props              ← doors, chains, valves  (§4 of shoot list)
│     │     Reverb: per-zone sends
│     │     Spatialisation: OFF (prop buses are already positioned by the game)
│     └── SUB_SFX_Foley              ← footsteps, water, drips
│           Reverb: per-surface sends (metal = long, wood = short)
│           Spatialisation: OFF (positional, via attenuation not HRTF)
│
├── SUB_MIX_SPATIAL_HRTF             ← everything that needs Resonance HRTF
│     ├── SUB_SFX_Grandpa            ← his footsteps, rattles, servos  ❌ G3
│     │     Spatialisation: ON
│     ├── SUB_SFX_Whispers           ← MS_Whisper_Close / _Far
│     │     Spatialisation: ON
│     └── SUB_SFX_OneShots           ← stings-adjacent props, mechanical hits
│           Spatialisation: ON
│
├── SUB_SFX_VOICE                    ← GNVoiceSubsystem
│     ⚠ VERIFIED: this path does NOT need a bus. The voice is a raw
│       USoundWaveProcedural on a UAudioComponent parented to the pawn,
│       with bAllowSpatialization=false and bIsUISound=true hard-coded
│       (GNVoiceSubsystem.cpp:308-309). It bypasses SoundClasses entirely
│       because it never becomes a USoundBase.
│
├── SUB_MIX_STINGER                  ← the 5 procedural cues
│     Spatialisation: OFF. A sting must not be locatable.
│     ⚠ 2D requires bSpatializeAllSources=False (§6.1) — another reason that fix matters.
│
└── SUB_MIX_UI                       ← menus, subtitles
```

**Verified constraint on the voice bus:** `UGNVoiceSubsystem` never creates a `USoundBase` — it streams raw PCM into a `USoundWaveProcedural` on a directly-constructed `UAudioComponent` (`GNVoiceSubsystem.cpp:289-313`). **There is no `SoundClass` to assign and no submix to route it through short of setting the component's `SoundClass`/submix at construction.** **So `SUB_MIX_VOICE` as drawn above is `[PROPOSED]` and requires a one-line C++ change in the subsystem.** Until then the voice goes wherever the default is, and **`bIsUISound = true` already keeps it out of spatialisation**, which is the part that actually matters. Recording it so nobody spends an hour looking for a SoundClass to assign.

### 6.4 🔴 The 7.1.4 bed cannot be a 12-channel Wave Player — verified

Already stated in §2.4 and repeated here because it is the load-bearing fact of the whole section:

- `MetasoundWavePlayerNode.cpp:660/676/693/712/733` — the registered wave players are **Mono, Stereo, Quad, 5.1, 7.1.** That is the complete list.
- `MetasoundEngineNodesNames.h:11-18` — the `EngineNodes` namespace declares `MonoVariant`, `StereoVariant`, `QuadVariant`, `FiveDotOneVariant`, `SevenDotOneVariant`. **Nothing wider.**

**So: 7.1.4 is reachable in MetaSound only as an N-channel mix of positioned mono/stereo sources** (the 7-way `Audio Mixer (N-Channel, M)` of §2.4), or via an **`Audio Bus`** whose channel configuration is set wider than 7.1 — `Audio Bus Reader ({0})` / `Audio Bus Writer ({0})` are format-parameterised by `NumChannels` (`MetasoundAudioBusReaderNode.cpp:72`, `MetasoundAudioBusWriterNode.cpp:52`), so a 12-channel bus is a configuration question, not a code question. **The second route is the right one for a bed and needs one verification: what channel configurations the 5.8 `AudioBus` asset accepts.** That is `UNVERIFIED` and it is the single check that decides between the two routes.

**This is genuinely good news for the project, and it is worth saying why:** per-layer sources are *more* controllable than one 12-channel file. `CS_FINALE` needs the rain to decay over 12 s, return for one line, and thin again — with 7 independent layers each with its own `Gain` and filter, that is three parameter curves. With one 12-ch file it is one volume key and no timbral movement. **The verified limitation pushes the design toward the better answer.**

### 6.5 The monitoring problem, which is real and is not mine to solve

`SFX_SHOOT_LIST.md` §6.1 and §7 measured it: `ks_nch_out=2` on this machine's device, and the UE log agrees independently (**`requested num channels: 2, Wasapi render stream hardware supports num channels: 2`**, log:2560). **7.1.4 cannot be monitored through this machine's speakers, in REAPER or in UE.** `SFX_SHOOT_LIST.md` §7 records that offline render *is* independent of the device (a 12-ch/48k/24-bit file renders correctly), and that a `CABLE In 16ch` endpoint exists **whose maximum channel count is explicitly `UNVERIFIED`** — *"the '16ch' is a user-set endpoint name, not a measured maximum. Do not cite '16 channels' as fact."*

**Consequence for verification (§7): you cannot A/B this mix on this machine through speakers.** Every acceptance test in §7 is therefore written to be **measurable or file-inspectable, not ear-on-speakers**, and where it needs ears it says so and names the honest limitation.

---

## 7. Verification method per SFX — how you know it is right, with no automated audio test

There is no automated audio test in this project and I am not proposing one. Instead: **each SFX gets a check that either produces a number or produces a file, plus one that produces a screenshot.** A mix you cannot measure is a mix you cannot ship.

### 7.1 Per-source checks

| SFX | Verification | Produces |
|---|---|---|
| **`MS_Footstep_*` (×6)** | **Trigger `Play` 20× in rapid succession with `Variation = 0` then `Variation = 1` and compare the waveforms.** Identical waveforms at `Variation = 0` proves the `Random` node is wired; visible spread at `Variation = 1` proves it is doing work. | 2 PNGs of the MetaSound **Waveform** view, or 2 exported `.wav`s diffed |
| | **Set `Loudness` to 0 and confirm true digital silence** — not "quiet", zero. A MetaSound graph with an unwired input can output a DC offset or a silent-but-present signal that still costs a voice. | a number |
| | **Confirm `Spatialisation` is OFF on the footstep bus** (§6.3) — if a footstep localises in headphones it is in the wrong bus | one screenshot of the bus |
| **Wet concrete dominance** | Walk `L_ParkNight` and log the surface enum for 60 s. **`SurfaceType1 = WetConcrete` must be the majority.** If gravel dominates, the level contradicts `SFX_SHOOT_LIST.md` §1 and the recording priorities are wrong. | a count |
| **`MS_Water_Wade`** | Toggle `IsExit` and confirm the graph switches waves, not just level. Then set `WaterDepth = 0` and confirm it is inaudible — a puddle at the volume of a plaza is wrong. | 2 exports + 1 number |
| | **Verify the visual/audio agree:** walk into a puddle and confirm the splash fires on the *overlap* frame, not a frame late. | a screenshot pair |
| **`MS_Whisper_Close` / `_Far`** | **Distance must be audible as distance, not volume.** Test: `ReverbSend` at 0 and at 1, same `Loudness`. If the far whisper is only quieter, the distance is not in the graph and `_Far` is `_Close` quieter. | 2 exports |
| | **No words.** Listen for formant structure. `SFX_SHOOT_LIST.md` §2.2 is emphatic: *"breath only, no words."* A word in the ambience bed is a rights problem *and* a narrative problem — the player will think it is a line. | an ear, honestly |
| **`MS_Rain_Bed`** | **Loop-seam test: render 2× the loop length and cross-correlate the join.** A visible spike in the correlation at the seam = an audible click. This is a number, not an opinion. | a correlation plot |
| | **Confirm 7 layers are active**, not 1: solo each layer in the MetaSound editor. | 7 screenshots |
| | **"Filtered down over ~40 s":** animate `MuffleAmount` 0→1 over the shot and confirm the spectrum *narrows*, not just the fader moves. **A rain bed that only gets quieter reads as a fader, not as weather** (§2.4). | an export + a spectrum |
| **`MS_Wind_Bed`** | **The 20-min-in-90-s problem (§2.5):** render 90 s and count audibly-identical cycles. **> 2 identical cycles fails.** | an ear + a number |
| | **No time-stretch artefacts**, per `SFX_SHOOT_LIST.md` §2.1's hard rule. | an ear |
| **`MS_Creak_Carousel`** 🔴 | **The lockstep test.** Drive the Sequencer parameter curve, `Render Shot` `CS_FINALE` shot 5, and check that the creak's pitch and the wheel's rotation stay locked **through the deceleration to zero**. Then confirm **both reach exactly zero at the same frame.** | **a rendered shot — the strongest single test in this document** |
| | **If the pitch does not track, do not paper over it with a manual curve.** That is the failure this test exists to catch (§2.7). | — |
| **Stingers (×5)** | **Length independence:** render each at 2× and 0.5× its intended length. A procedural sting should not sound like a stretched sample — that is the whole reason it is procedural. | 2 exports per cue |
| | **No clipping:** `Limiter` (`MetasoundLimiterNode.cpp:83`) is in the chain. Render and check peak ≤ −1 dBTP with `E:\GNight\.tools\audio\measure_wav.py`. | a number |
| | **"Dawn cue must not be dark"** (`SFX_SHOOT_LIST.md` §3) — an art judgement. **LO's call, explicitly not mine.** | an ear + LO |

### 7.2 Per-mechanic checks

| Mechanic | Verification | Produces |
|---|---|---|
| **Rain mask** | **The number test:** at `RainIntensity = 0`, `L = 0.55`. At `RainIntensity = 1, RainMaskStrength = 0.6`, `L_emitted = 0.22`. **Log both.** If they are equal, the mask is not wired — and per `GNThreat.cpp:164` **they will be equal, because the AI hard-codes `1.0f`.** This test is designed to fail today and that is its purpose. | 2 log lines |
| | 🔶 **The distance test, corrected.** My original "does 40 m survive?" check was **wrong** — under `Distance ≤ HearingRange × Loudness` the distance *must* fall with the mask, in any implementation. The correct check: **at `RainMaskStrength = 0.6, RainIntensity = 1.0`, the walk stimulus must fall to 0.22 and the audible distance must fall by the same 40 %** — i.e. 40 m → 24 m (or 7273 → 4364 if `FOR_RESEARCHER.md` O7's `HearingRange = 7273` has landed). **`GDD.md:40` says the threshold falls; the test is that it falls by the designed amount and by nothing else.** | 2 numbers, compared |
| | **Scope test — this is the one that actually justifies the design:** while the rain mask is at maximum, **a non-footstep noise must be unaffected.** Report a flashlight click (`GNThreat.cpp:185` triggers on one) and confirm its loudness is untouched. **If the flashlight is also masked, someone implemented the mask on `HearingRange` instead of on the footstep, and every other sound in the game is now weather-dependent.** | 1 comparison |
| | **Audio/AI intensity agreement:** crank rain to 1.0 and confirm `MS_Rain_Bed.RainIntensity` and the AI mask factor read the **same scalar**. Two different numbers means the mechanic lies. | one shared variable read |
| | 🔴 **`MaxRange` is zero:** confirm `ReportNoiseEvent` is called without a non-zero `MaxRange` on `GNCharacter`'s noise event. **Per `FOR_RESEARCHER.md` F5 there is a second loudness-scaled clamp at `AISense_Hearing.cpp:150-154`, and O7 flags this as the one fact that can break the `7273` derivation too.** One read settles both my mechanic and the AI tuning. | 1 source read |
| **Puddles** | 🔴 **The design tension test:** stand in a puddle in heavy rain. Your *effective* loudness should be **higher** than on dry ground in light rain, not lower. If rain-in-puddle is quieter than dry, one of the two multipliers has the wrong sign. | a number |
| | **`IsInPuddle` → source swap fires:** step from concrete into a puddle and confirm the source changes, audibly, on the transition frame. | an ear + a log |
| **Stamina / chase** | Per `CHASE_SPECS.md` §4.5 the heartbeat music **does not exist and cannot ship** — it must be one of the §2.6 procedural cues. Verify it is keyed to the *chase* state, not to the base loop, or it re-opens sprint to the base game that `GDD.md:§12` forbids. | a screenshot of the key placement |

### 7.3 Per-bus checks

| Check | How | Produces |
|---|---|---|
| **`bSpatializeAllSources` is actually `False`** | 🔶 **Corrected method — my first draft here was wrong.** I wrote "look for `Set CVar [[bSpatializeAllSources:0]]` in the boot log". `FOR_RESEARCHER.md` **REFUTED-1** (2026-09-26) proves that unsound in **both** directions: `Set CVar` is emitted **only on a change** (`ConfigUtilities.cpp:388`, gated on `bChanged` / `bFirstSet`), so a cvar already holding the target value logs **nothing**; and `deferred - dummy variable created` does **not** mean a dead cvar — the value and its `SetBy` are held by a dummy and transferred on real registration (`ConfigUtilities.cpp:412-426`, `ConsoleManager.cpp:3326-3346`). **A boot log cannot establish a cvar's state in either direction.** **The correct check is the editor console: `SearchCVars bSpatializeAllSources`**, which reports the effective value *and* the `ECVF_SetBy` priority. | one console screenshot |
| **A 12-ch bed is not folded to binaural** | Put a marker on a rear-height channel only, play the bed, and confirm the marker is in the output. **Cannot be heard on this machine (§6.5)** — so: render offline, or inspect with Resonance's own plugin UI. | a render + a plugin screenshot |
| **Voice is not on a bus I cannot route** | Confirm `bIsUISound = true` and `bAllowSpatialization = false` on the live component (they are hard-coded, `GNVoiceSubsystem.cpp:308-309`). | 2 lines of source already verified |
| **Every sound class is assigned** | `Content/` has 0 SoundClasses. Each bus in §6.3 needs one, or sources default to the master. | an asset count |
| 🔶 **The `sg.*` scalability interlock (new, from `FOR_RESEARCHER.md` F2 — and it outranks everything above)** | `ConfigUtilities.cpp:337-346`: an `sg.*` key targeting a cvar without `ECVF_Scalability` or `ECVF_ScalabilityGroup` is **dropped with an `ensureMsgf`**. `DefaultScalability.ini` has **650 keys** authored 2026-09-25. **This is the project's most likely real silent-no-op and the project has been auditing the wrong thing.** It is not audio, but **a dropped `sg.*` key can change a channel count or a reverb setting**, so it lands in this register. | a static ini-vs-flags audit |

### 7.4 What cannot be verified here, stated rather than hidden

| Claim | Why not | Honest status |
|---|---|---|
| "The mix sounds right" | **7.1.4 cannot be monitored on this machine** (§6.5). | **Requires an ear on a multichannel output, or LO's judgement on a stereo fold.** I am not going to claim a mix is correct from numbers alone. |
| "The ambience is not fatiguing over 6 hours" | The 6-hour loop does not exist yet. | Needs a real soak session. `AGENTS.md` §4 item 12 has the precedent — the 17-hour RT session in `rt_evidence.md`. |
| "The rain is the right rain" | Art. | **LO's call. `SFX_SHOOT_LIST.md` §2.4 calls it *"the highest-value single recording in the project"* and it is right — but whether it is right is a listening judgement, not a measurement.** |

### 7.5 The one measurement I would add, because nothing measures it

**Actual concurrent voice count.** `Max Channels (voices): 32` is the ceiling and nothing in the project counts against it. **[PROPOSED] one number, taken once:** play the busiest scene (wet concrete, `GDD.md:28`'s factory interior, rain at full, sprinting) and read the UE audio channel-count stat. **If it approaches 32, §6.2's raise is not optional.** It is a single statistic from a single PIE session and it is the difference between a guess and a decision about the platform override.

---

## 8. UNVERIFIED register

| # | Item | Status | Exact check |
|---|---|---|---|
| 1 | **`AudioBus` channel configurations in 5.8** — can a bus be 12-channel? | **Decides §6.4's whole route.** | Create an `Audio Bus` asset and read its channel-configuration enum. |
| 2 | MetaSound graph input ← Sequencer **user parameter** binding | `[PROPOSED]` in §2.7. | Same smoke sequence as the Event track: key a user parameter, bind it to a graph input, press play. |
| 3 | `EPhysicalSurface` surface names as the C++ contract (§1.3) | My proposed mapping; `SurfaceType1..6` are stock slots, the *names* are the project's. | C++ lane assigns them; read back from the created `PhysicalMaterial` assets. |
| 4 | Whether `bSpatializeAllSources = False` breaks anything already working | Not tested. The voice is protected by `bIsUISound` (`GNVoiceSubsystem.cpp:309`), which is the only thing I can verify protects it. | Flip it and re-run a PIE session with voice + one 3D source. |
| 5 | The `AudioMaxChannels` raise (§6.2) | Not measured, and it costs CPU. | §7.5. |
| 6 | `MS_Footstep_*` source count vs. voice budget | 6 sources is fine if only 1–2 play per step, but a Blueprint switch that leaves 5 playing by mistake is 5 wasted voices. | `Set Loudness = 0` on all 6 and confirm the voice count drops by 6. |
| 7 | `SoundClass` per bus | 0 exist; each bus needs one or sources default to master. | Create and assign. |
| 8 | Whether the Grandfather gait recordings have an emitter at all | **They do not — `GNThreat.cpp` has no footstep sound** (gap G3, §5). | C++/AI lane. Until then §2.1's Grandpa column is recorded but unusable. |
| 9 | `MS_Creak_Carousel`'s `Pitch Shift` node name | I verified `MetasoundDopplerPitchShiftNode.cpp` and `MetasoundSemitoneToFreqMultiplierNode.cpp:114` (`"Semitone to Frequency Multiplier"`) exist but did not confirm a plain `Pitch Shift` node's display name. | Open a MetaSound graph and search the node list. |
| 10 | A loudness target | **Refuses to be invented.** `SFX_SHOOT_LIST.md:384-388` records the gap explicitly and I am not filling it with a plausible-looking number. | LO picks one; `E:\GNight\.tools\audio\measure_wav.py` measures BS.1770-4 integrated loudness against it. |
| 11 | 🔴 **`MaxRange` on `GNCharacter`'s reported noise** | **New, and it gates my §4.2 rain mask.** `FOR_RESEARCHER.md` F5 found a second loudness-scaled clamp at `AISense_Hearing.cpp:150-154` that the earlier AI analysis missed. O7 flags it as the one fact that can also break the `HearingRange = 7273` derivation. | **Read `ReportNoiseEvent`'s event struct default in `GNCharacter.cpp:348`.** One read, two questions answered. Highest value-per-second item in this file. |
| 12 | `FOR_RESEARCHER.md` — **read it; it arrived mid-session** | It was **absent** when I started (00:5x) and **present at 00:59:42**, 62 011 B. It **corrected this document twice**: REFUTED-1 killed the cvar-audit method in §7.3, and F5 invalidated my original §4.2 rain-mask reasoning. Both are fixed above. **Anyone acting on this spec must read it too** — it is the standing ledger and this document is subordinate to it. | — |
| 13 | The `sg.*` scalability interlock vs. audio keys in `DefaultScalability.ini` | `FOR_RESEARCHER.md` F2 + O10. Not audio-owned, but a dropped key can be a channel count. | The ini-vs-cvar-flags static audit, priority #3 on their list. |

---

*End of `SFX_IMPLEMENTATION_SPEC.md`. Written 2026-09-26. Every MetaSound node name is quoted from `Engine\Plugins\Runtime\Metasound\` with a `file:line`; every C++ claim is quoted from `Source\GrandpaNight\` with a `file:line`; every runtime claim is quoted from `Saved\Logs\NightWithGrandpa.log` with a line number. `Source\`, `Config\`, `Content\`, `Audio\` and the `.uproject` were read, not written. No editor, Blender, REAPER, UBT build, download, llama-server or ask-eyes was launched. The recording methodology in `E:\GNight\.tools\audio\SFX_SHOOT_LIST.md` is owned by the audio lane and is cited, not duplicated or contradicted.*
