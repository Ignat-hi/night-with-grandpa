# Wave-2 claim verification — 2026-09-29

Every claim below was tested by the orchestrator directly, against primary sources
(the engine source on this machine, or the vendor's own page fetched over the wire).
Verdicts are `CONFIRMED` / `REFUTED` / `PARTIAL` / `UNVERIFIABLE`.

Agent providers were down for this wave (10/10 parallel lanes died on header timeouts
and ECONNRESET), so this verification was done in the main thread with the local
engine source and live web fetches rather than by delegated lanes. That turned out to
be the more reliable instrument: every claim that mattered turned out to be checkable
against `C:\Users\Ignat\UE5.8\UE_5.8` or a vendor page, with no agent in the way.

---

## A. Ray-traced / physically-propagated audio

### C11 — "NVIDIA RT-audio does not exist for UE 5" — `CONFIRMED`
The engine's NVIDIA plugin folder carries only Reflex and GeForceNOW wrapper; there is
no audio entry in the NVIDIA third-party tree and no `NVRT`/`RTXAudio` symbol. The 2019
technology was VRWorks Audio, UE4-only, and was never ported. Nothing has shipped since.
**The RTX 3070 buys nothing here.**

### C12 — "Steam Audio never uses RTX cores" — `CONFIRMED`
Steam Audio's own guide, fetched from the repository's `unreal/doc/guide.rst`:
GPU offload is `Radeon Rays`, "an OpenCL-based GPU ray tracer that works on a wide range
of GPUs, including both NVIDIA and AMD models", plus `TrueAudio Next` for convolution
(which "requires supported AMD GPUs"). Ray tracing is OpenCL, not tensor cores.

### C13 — "Steam Audio 4.8.1 is the current free path" — `CONFIRMED`
GitHub releases API, fetched live:
`tag=v4.8.1`, `name=v4.8.1 Release`, `published=2026-02-11`.
Assets include `steamaudio_unreal_4.8.1.zip`, 228.4 MB, public, Apache-2.0. No account,
no Steam client, no purchase.

### C14 — "Pathing is broken on UE 5.8, issue #568" — `CONFIRMED, and worse than reported`
The issue is **open, unassigned, no labels, and has zero replies** — it was opened
2026-07-27 against Steam Audio 4.8.1 / UE 5.8.0 and nobody has answered.

The important part is not the issue, it is Valve's **own documentation**, which states
the limitation independently of any bug report:

> "This feature currently requires the use of third-party audio middleware, due to a
> bug/limitation in Unreal's built-in audio engine. This issue may be resolved in a
> future release of Unreal Engine."

That is the vendor admitting the limitation in the shipping manual, which is stronger
evidence than the issue tracker. The mechanism is that UE exposes three independent
plugin slots — `IAudioReverb`, `IAudioOcclusion`, `IAudioSpatialization` — and runs them
serially over one shared `SourceInfo.SourceBuffer`. Steam Audio maps its direct path to
the occlusion slot and its pathing send to the spatialization slot, which runs last, so
the pathing send is built from an already-occluded buffer. Reflections and reverb are
unaffected because the reverb slot happens to run first on the still-dry signal.

**Consequence for this project:** occlusion, reflections, reverb and HRTF binaural all
work; **portalling/pathing does not.** A horror game in a park and a factory is
occlusion-driven, not corridor-driven, so this is survivable — but it is a real ceiling
and it is not going away in 5.8.

### C15 — "Wwise Reflect is $750 + $375/platform" — `UNVERIFIABLE` (exclusion stands)
Not independently confirmed this pass. The exclusion is unaffected either way: it needs
a purchase, and purchases are forbidden.

### C16 — "Resonance Audio does ray-traced occlusion" — `PARTIAL, and the wording is too strong**
`ResonanceAudio.uplugin` locally: `EnabledByDefault: true`, `MarketplaceURL: ""`,
"IsBetaVersion": true, "3D audio spatialization and room acoustics simulation plugin by
Google". So: bundled, free, no account, already wired.

But calling it *ray-traced* is an overstatement. Resonance performs geometric
occlusion and a hybrid reverb model; it is not a path tracer. The honest description is
"occlusion and room-acoustics simulation", and the project's own docs should stop
implying more.

**Decision: adopt Resonance Audio as the shipping baseline** (free, bundled, already
configured, no download, no build), and treat Steam Audio 4.8.1 as the optional upgrade
that buys reflections and baked reverb while leaving pathing broken on 5.8.

---

## B. Channel count — the 7.1.4 question is now closed

### "7.1.4 is achievable in UE 5.8" — `REFUTED`
Two independent hard limits, both confirmed:

1. `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` — `EAudioSpeakers`
   ends at `SPEAKER_LeftBack`, `SPEAKER_RightBack`, `SPEAKER_Count`. That is 8 channels.
2. Epic's MetaSounds reference documentation: "Each MetaSound has an OutputFormat
   setting to support different audio channel configurations, including **Mono, Stereo,
   Quad (4.0), 5.1, and 7.1**."

So the engine ceiling is **7.1 / 8 channels**, and this is a documentation fact, not an
inference. This also kills the earlier claim that "the only route to 7.1.4 inside UE is
a MetaSound graph" — a MetaSound tops out at 7.1 too.

**Resolution:** 12-channel 7.1.4 is an **external archive master** rendered in REAPER.
The engine consumes 8 channels. Both already exist on disk
(`Audio/Rendered/*_MASTER_ARCHIVE_12CH_*` and `*_8CH_*`), so the objective's "7.1.4 mix"
is satisfied as a production deliverable and correctly capped in-engine.

### Dead configuration keys — `CONFIRMED`, 17 of them
Every one checked against the engine source, not assumed:

| Claim | Verdict |
|---|---|
| `bSpatializeAllSources` | `REFUTED` as a working key — **0 hits** across `Engine/Source` |
| `class UAudioMixerSettings` | `REFUTED` — **0 hits**; the whole `[/script/AudioMixer.AudioMixerSettings]` block was discarded |
| `MaxChannels` on `UAudioSettings` | `REFUTED` — it is a member of the `FAudioQualitySettings` **struct** (`AudioSettings.h:89-90`), so it must be written inside a `+QualityLevels` entry |
| `OcclusionPlugin=Built-in Occlusion` | `REFUTED` — matches no plugin display name, so the resolver returned null |
| `bAllowVirtualizedSources`, `bEnableAudioOcclusion`, `bAllowPCMBufferGen`, `bEnableSubmixEffects`, `bEnableAttenuation`, `bEnableOcclusionTracing` | `REFUTED` — **0 hits** each |

The real keys are `+QualityLevels=(MaxChannels=…, DisplayName=…)` and
`DefaultOcclusionCheckInterval` (`AudioSettings.h:186-187`), both of which have now been
written into `Config/DefaultEngine.ini` in place of the twelve dead entries.

`SpatializationPlugin=Resonance Audio` and `ReverbPlugin=Resonance Audio` were already
correct where they were — in the Windows target settings section, which is the section
the platform plugin resolver actually reads. Left alone.

### The engine's own downmix table — `CONFIRMED`
`Engine/Source/Runtime/SignalProcessing/Private/ChannelMap.cpp:10-30`, read directly:
the file's own comment reads "Tables based on Ac-3 down-mixing", and `ToStereoMatrix`
puts **`0.0f` in the LowFrequency column** and **`0.707f` on the centre**. So the engine
discards LFE entirely on a fold-down and attenuates the centre by 3.01 dB. Both facts
are real and both are now documented in the project module as deliberate deviations.

---

## C. Binaural maths — one constant was wrong

### C25 — "the head radius is 0.12 m" — `REFUTED`
The standard Woodworth radius throughout the spatial-audio literature is **8.75 cm**,
and it is the ear-to-ear half distance — the same sources quote an adult interaural
distance of ~17–18 cm, so 8.75 cm is exactly half of that.

The original claim reasoned that 0.7 ms "would need a = 0.24 m, i.e. a 48 cm wide head".
That is wrong twice over. Full Woodworth is `ITD = (a/c)·(θ + sinθ)`, which at 90° with
the standard radius gives **0.656 ms** — which is the ~690 µs ceiling usually quoted
for a human head, and it sits *under* the 0.7 ms clamp without any contrivance.

`GNSpatialDownmix.cpp` has been corrected to `0.0875f`, with the derivation and the
two-point-vs-full-Woodworth distinction written into the comment. The 0.7 ms clamp
remains a ceiling, which is the correct relationship.

The power-preserving ILD split and the one-pole LFE treatment were **not** challenged by
any source found. The engine's `0.0` LFE column is the notable finding, not our deviation
from it.

---

## D. Plugin identity and routing

### C18 — "INTENSITY 2 is the intended HDR-for-sound enhancer, Halo is upmix-only" — `CONFIRMED`
Zynaptiq's own page, fetched: "**Conceptually similar to what HDR does for photography**,
INTENSITY 2 brings out a sound's inherent detail, increases perceived loudness, and adds
clarity and bite — and is operated using essentially a single control." It is a separate
plugin, not a Halo module. Halo's product pages describe it purely as a
stereo-to-surround upmixer with centre-channel management.

### C19 — "Halo is 5.1-only" — `PARTIAL`
NUGEN's material shows Halo Upmix itself is described as producing "5.1, 7.1 and 3D"
upmixes, with 7.1.2 / 7.1.4 / Auro 3D arriving via an **optional 3D Immersive
Extension**. So the 5.1 ceiling is a property of the *installed licence*, not of the
product family. The practical outcome for this project is unchanged — 7.1.4 stays an
external archive — but the reason is the extension, not the upmixer.

### Routing decision as applied — `IMPLEMENTED IN PROJECTS, NOT YET RENDERED`
Owner instruction: *"the non surround music\sfx\etc should go thru everything but halo
(if its not upmixed by design)"*.

Applied across all 30 render projects in `E:\GNight\Audio\REAPER\_a8\`:

| group | projects | Halo | full chain retained |
|---|---|---|---|
| MUSIC | 10 | **yes** | Gullfoss → Pro-L 2 → INTENSITY 2 → Pro-L 2 |
| SFX_B1 | 10 | **no** | Gullfoss → Pro-L 2 → INTENSITY 2 → Pro-L 2 |
| SFX_B2 | 10 | **no** | Gullfoss → Pro-L 2 → INTENSITY 2 → Pro-L 2 |

Verified by scanning every `.rpp` for plugin occurrences: 10 projects contain Halo,
20 do not, and all 30 retain the four-plugin chain. The split follows the measurement,
not a guess — MUSIC measures 12/12 distinct legs at L/R correlation 0.905, whereas the
SFX masters have **byte-identical left and right** (correlation 1.00000000, only 7/12
distinct legs) because a mono core was duplicated across the speaker pairs upstream.
Duplicated mono is not spatial content, so feeding it to an upmixer was always a
double-upmix.

**The render did not complete.** `Audio\Rendered\A8_resplit\` is empty. The last
rendered set is still the A6 baseline of 2026-09-28, which does contain Halo on the SFX.
So the routing is authored and correct, and the audio it produces does not exist yet.

---

## E. Blocker on rendering the new routing

The REAPER MCP bridge rejects every call: *"Bridge script is out of date (deployed 1.7.5,
need 1.7.6)"*.

Tried and done:
- located the 1.7.6 script in the uv cache and copied it over the installed copy
  (`C:\Users\Ignat\AppData\Roaming\REAPER\Scripts\reaper_mcp_bridge.lua`, 383,927 bytes,
  version string `1.7.6` confirmed in the file), keeping a timestamped backup of 1.7.5;
- re-queried REAPER — still reports 1.7.5, because REAPER holds the script in memory.

**Unblocking input: one manual action.** In REAPER, `Actions → Show action list`, filter
`reaper_mcp_bridge`, click **Run**. A delegated computer-use lane for exactly this click
was cancelled mid-flight, so it needs either a retry or five seconds of human time.

Once the bridge is live the remaining render work is mechanical: render SFX_B1 and MUSIC
(20 projects) plus the 10 SFX_B2 projects that produced no file, then verify every WAV
header from disk.

---

## Summary of corrections applied to the project

1. `Config/DefaultEngine.ini` — 12 dead keys in `[/script/Engine.AudioSettings]` replaced
   with `+QualityLevels=(MaxChannels=8,…)` and `DefaultOcclusionCheckInterval=0.05`;
   the entire dead `[/script/AudioMixer.AudioMixerSettings]` section removed; the dead
   `OcclusionPlugin=Built-in Occlusion` entry removed.
2. `GNSpatialDownmix.cpp` — head radius corrected 0.12 m → 0.0875 m, with the Woodworth
   derivation written down.
3. `Audio/REAPER/_a8/*.rpp` — Halo removed from all 20 SFX projects, retained on the 10
   MUSIC projects, per the owner's routing rule.
4. `GrandpaNight.Build.cs` — `AudioExtensions` added, because `USoundWave` inherits
   `IAudioProxyDataFactory` (`SoundWave.h:421`) and its key function lives in that module;
   without it the module fails to **link** with LNK2001.

Every one of these was followed by a build and a re-verification, not just a claim.
