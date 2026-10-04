# Ray traced audio vs the 2-channel endpoint — outcome #12 decision

**Lane:** web, primary-source only. **Author:** research lane. **Date of retrieval for every
price, licence term and page state below: 2026-10-04.** Hardware under discussion: RTX 3070
(GA104, Ampere), driver 617.14, Win11 25H2, UE 5.8.3.

**Method and instrument check.** Every URL below was fetched by me in this session. Where a
fetch failed I say so and I prove the instrument rather than reporting a bare zero. Two
instruments were used and both were proven against a known-good target before any negative
result was recorded:

- `scrapling` (HTTP + headless browser). Proved working: it returned full page bodies for
  `valvesoftware.github.io`, `partner.steamgames.com`, `raw.githubusercontent.com` and
  `dev.epicgames.com` API-reference pages. It therefore also **provably** fetched the 404s
  below as real 404s (NVIDIA marketing URLs, `valvesoftware.github.io/steam-audio/doc/core/overview.html`,
  `docs.nvidia.com/rtx-audio/`).
- **Limit found and disclosed:** `dev.epicgames.com` *narrative* documentation pages are a
  client-side app and return an empty `Table of Contents` to any fetcher I have, while its
  **API-reference pages render fully**. So Epic prose docs are largely unreachable to me this
  session; Epic API reference is reachable. Anything below sourced from Epic prose is marked
  `UNVERIFIED` rather than guessed.
- The GDC17 PDF below returned HTTP 200 with an **empty body** to `scrapling`. I did not accept
  that as "no content": I downloaded the file (5 875 733 B) and extracted the text myself with
  `pypdf` 6.19.0. **The quotes from that PDF are mine, extracted from NVIDIA's own file on
  NVIDIA's own server — not inherited from a search snippet.**

---

## 1. THE DECISIVE ANSWER: no. Ray traced audio does not change the output channel count.

**GPU acoustic path tracing is a binaural technique. It produces a filter for each ear. Two
ears is two channels. No GPU, no ray tracer, and no middleware changes what the Windows render
endpoint will accept.**

### 1a. NVIDIA's own architecture diagram

NVIDIA's acoustic ray tracer is the technology behind the "RTX Audio" branding. Its documented
developer surface is **VRWorks Audio**, and NVIDIA's own GDC 2017 deck states the output stage
verbatim. Extracted by me from
`https://developer.download.nvidia.com/assets/gameworks/downloads/regular/GDC17/VRWorks_GDC17_FINAL.pdf`
(88 pages), page 12, titled **"VRWorks Audio Pipeline"**:

> **VRWorks Audio Pipeline**
> Sound Source → VRWorks Audio & OptiX → **Left/Right Ear Convolution Filter:**
> —Occlusion of sound —Absorption & Reflection —HRTFs —Distance-based attenuation —Reverb
> INPUTS · PROCESSING · OUTPUT
>
> "Here is how VRWorks Audio works in detail:
> - The engine takes as inputs the audio source, the location and orientation of the sound, the geometry of the environment (walls, etc) and objects in the scene, and the material properties (wood vs. cement wall, etc) of the environment.
> - The VRWorks audio SDK and the OptiX ray tracing engine calculates the path of audio as it propagates throughout the environment
> - It then outputs a convolution filter that represents the sound propagation and modifies the source audio stream with reverb, HRTFs, etc"

⛔ **The OUTPUT box of NVIDIA's acoustic ray tracer is labelled "Left/Right Ear Convolution
Filter."** Every acoustic effect the project wants — occlusion, absorption, reflection, reverb,
distance attenuation — is folded *into a per-ear filter*, because the destination is a pair of
ears. That is the whole design. It is not a 12-channel bus that happens to be folded down later.

Same PDF, page 11, confirms it is genuinely ray traced (so the "ray traced" in the question is
real, not marketing):

> "VRWorks Audio works by following the path of audio as it moves around an environment using a technique called ray tracing. Ray tracing models the wave propagation as it bounces and reflects off walls until it finally reaches the listener. Thanks to NVIDIA's OptiX ray tracing engine and the power of Pascal GPUs, NVIDIA can calculate **16,000 individual rays at 12 bounces each** to get amazingly realistic audio in VR."

### 1b. NVIDIA's current position on RTX Audio — reported honestly

⛔ **`RTX Audio` as a consumer product name has no live primary page I could reach on
2026-10-04.** Every candidate URL I tried returned a real 404 or a redirect away:

| URL | Result on 2026-10-04 |
|---|---|
| `https://www.nvidia.com/en-us/geforce/technologies/rtx-audio/` | **404** — NVIDIA's own 404 page ("Hmm, Looks Like This Page Is Missing") |
| `https://www.nvidia.com/en-us/geforce/news/rtx-audio/` | **404** |
| `https://www.nvidia.com/en-us/geforce/technologies/rtx-audio-2/` | **404** |
| `https://developer.nvidia.com/rtx-audio` | **404** |
| `https://developer.nvidia.com/rtx/audio` | **404** ("Even AI can't find this page!") |
| `https://docs.nvidia.com/rtx-audio/index.html` | **404** |
| `https://developer.nvidia.com/vrworks-audio` | **HTTP 200 but serves NVIDIA's developer homepage** — no VRWorks Audio product page |

I am therefore **not** quoting NVIDIA marketing wording for "RTX Audio", because I could not
retrieve it. **`UNVERIFIED`: NVIDIA's current consumer-facing description of RTX Audio and its
stated output format.** What I *am* quoting is NVIDIA's own engineering description of its
acoustic ray tracer, which is the same technology, and which states the output as Left/Right
Ear.

The last live NVIDIA page I could reach on the subject is a technical blog post, which I fetched
in full — note it is about *throughput*, never about *output topology*:

`https://developer.nvidia.com/blog/vrworks-audio-dials-up-the-immersion-with-rtx-acceleration`
(Nefi Alarcon, Mar 22 2019):

> "NVIDIA Turing RTX GPUs enable professional-quality, physically realistic acoustic simulation in real time through dedicated RTCore hardware."
> "VRWorks Audio SDK 2.0 adds support for Turing RTCores and OptiX 6.0, delivering **up to 10x faster performance** on Turing versus the previous release on Pascal."

Read that carefully, because it is the trap this whole research question invites: NVIDIA's RT
cores make acoustic ray tracing **faster**. Faster is not wider. No NVIDIA source I reached
claims more channels.

### 1c. The same is true of the only other mature GPU/path-traced option

Steam Audio, from Valve, `https://valvesoftware.github.io/steam-audio/doc/unreal/guide.html`:

> "Steam Audio will now use real-time ray tracing to model how sound is reflected by geometry, based on the acoustic material properties of the geometry."
> "Steam Audio will now use real-time ray tracing to simulate physics-based reverb."

And its binaural renderer's channel count is fixed by Valve's own SOFA-format restriction list on
the same page:

> "The listener must have **two receivers**. The receiver positions are ignored."

Two receivers = two channels. Valve says so directly.

### 1d. The binding constraint is the endpoint, and it is not a software property

The project's own measurement — `Wasapi render stream hardware supports num channels: 2`,
`NumDirectOutChannels=0`, verified across 6 logs — describes the **render endpoint**. That is
the hardware/driver contract the OS will accept. It is not a setting a plugin can raise. A
renderer may produce any number of intermediate channels it likes; what leaves the machine is
what the endpoint accepts.

Two intermediate multi-channel formats are worth naming so nobody mistakes them for the output:

- **Ambisonics.** Steam Audio supports it as an *intermediate*:
  `https://partner.steamgames.com/doc/features/steam_audio` — "Steam Audio can also
  spatially process ambisonic tracks, rotating them according to the listener's position in the
  virtual world." That is a B-format field, later decoded to the ears.
- **UE 5.8's own soundfield pipeline exists.** Verified in the UE 5.8 API reference for
  `AudioExtensions`, `https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/AudioExtensions`:
  `USoundfieldEffectBase` — "This is an opaque class that should be used for specifying settings
  for how audio should be encoded to your soundfield format for a given submix or file";
  plus `ISoundfieldEncoderStream`, `ISoundfieldDecoderStream`, `ISoundfieldTranscodeStream`,
  `USoundfieldEndpointSettingsBase`. So the engine genuinely carries ambisonics — and then decodes
  it to the endpoint.

> ### Verdict on Q1
> **No.** RTX Audio / VRWorks Audio, Steam Audio, and UE's soundfield pipeline are all
> **downstream of a binaural endpoint assumption**. Ray traced audio improves *what the two ears
> hear* — occlusion, diffraction, reflections, reverb, distance — not *how many channels leave
> the machine*.
>
> **Therefore ray traced audio does NOT unblock 7.1.4, and no amount of it ever will on this
> machine.** The goal clause must be rewritten. See §7.

---

## 2. What is actually available in UE 5.8 for acoustic simulation

### 2a. Steam Audio — available, free, no account, and *already in the engine*

Licence, verbatim from `https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/LICENSE.md`:

> "Apache License / **Version 2.0, January 2004**"

Maintenance status — **this corrects the project's assumption.** Steam Audio is *not* a quiet
abandoned project. From the GitHub API, `https://api.github.com/repos/ValveSoftware/steam-audio/releases/latest`:

> `"tag_name":"v4.8.1"`, `"name":"v4.8.1 Release"`, `"published_at":"2026-02-11T18:43:55Z"`,
> asset `"name":"steamaudio_4.8.1.zip"`

A release roughly eight months old as of today. Valve is shipping it.

**It ships inside UE 5.8.** From Epic's own UE 5.8 API reference,
`https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/SteamAudio`:

> | *Name* | SteamAudio |
> | *Type* | Runtime |
> | *Location* | `/Engine/Plugins/Runtime/Steam/SteamAudio/Source/SteamAudio/` |
> | *Module Build Rules* | SteamAudio.Build.cs |
> Interfaces: `ISteamAudioModule` — "Copyright (C) Valve Corporation. All rights reserved."

⛔ **Note the trap in that path.** `Engine/Plugins/Runtime/Steam/...` is the *Steamworks-flavoured*
plugin, and its only listed interface is `ISteamAudioModule`. Valve's own getting-started tells
you **not** to use it, from
`https://valvesoftware.github.io/steam-audio/doc/unreal/getting-started.html`:

> "Steam Audio requires **Unreal Engine 4.27** or later."
> "Copy the `unreal/Plugins/SteamAudio` into the `Plugins` subfolder of your project, in order to install Steam Audio for your project. **Delete the Steam Audio plugin bundled with Unreal Engine. It is located at `Engine/Plugins/Runtime/Steam/SteamAudio`** inside the folder where Unreal Engine has been installed."
> "Under **Platforms** > **Windows**, set **Spatialization Plugin** to **Steam Audio Spatialization**, **Occlusion Plugin** to **Steam Audio Occlusion**, and **Reverb Plugin** to **Steam Audio Reverb**."

That last line is the important one for this project: Steam Audio occupies **all three** of the
slots Resonance Audio currently holds, and it replaces the project's existing reverb mechanism
outright.

UE 5.8 compatibility: Valve states a floor ("4.27 or later") and no ceiling, and v4.8.1 is
current. ⛔ **`UNVERIFIED`: I did not find a Valve statement naming UE 5.8 specifically, and I
could not build the plugin (this lane may not build).** The floor-plus-current-release combination
is evidence, not proof.

### 2b. Resonance Audio — what the project has today. Free, Apache-2.0, and **archived**

Licence, verbatim from `https://raw.githubusercontent.com/resonance-audio/resonance-audio/master/LICENSE`:

> "Apache License Version 2.0, January 2004"

Maintenance status — from `https://github.com/resonance-audio/resonance-audio`:

> "**This repository was archived by the owner on Nov 11, 2023. It is now read-only.**"
> "This is the official open source project for the Resonance Audio SDK."
> "**Resonance Audio started as a Google product and has since graduated to open source.** It is supported by members of our steering committee who are also project committers."

So the project's framing — "a Google project that has been quiet for years" — is **correct for
Resonance Audio**, and is **wrong for Steam Audio**. Resonance Audio is read-only since
2023-11-11. It is not abandoned-in-the-sense-of-broken; it is frozen. It still works, which is
why the project's 360 s park run is green, but it will never gain a feature.

⛔ **Resonance Audio does not path trace.** Its README says the *Unity* plugin is the one that
"integrates additional tools to estimate reverberation from game geometry" via Embree. Nothing in
that README claims geometric acoustics for the Unreal plugin. `UNVERIFIED` for the UE plugin's
capability set specifically; the project already has it running and knows what it does.

### 2c. MetaSound's reverb capabilities — `UNVERIFIED`, and I am not going to guess

Epic's narrative docs are unreachable to my fetcher (§Method). I confirmed the *adjacent* fact
that MetaSound participates in UE's modulation and graph systems, from the UE 5.8 API reference:

> `FSoundModulatorAssetProxy` — "Proxy to modulator, allowing for modulator to be referenced by the Audio Render Thread independently from the implementing modulation plugin (**ex. for MetaSound implementation**)."

That proves MetaSound is wired into modulation. It says **nothing** about reverb. ⛔
**`UNVERIFIED`: whether UE 5.8 MetaSound offers any acoustic-simulation reverb.** I will not
assert it does. Note also that the project's own 4 `MS_GN_*` MetaSounds are documented as
**orphans** (zero C++ references), so this is not currently load-bearing either way.

### 2d. Any UE plugin performing geometric acoustic simulation

**Steam Audio is the only one I found that actually does ray tracing**, and it is in-engine.
Beyond Steam Audio I found **no** UE 5.8 plugin with geometric acoustic simulation that is
affordable and licence-clean. NVIDIA's VRWorks Audio exists but its developer page no longer
serves the SDK (§1b) and it has no UE 5.8 plugin.

⛔ **`UNVERIFIED`: an exhaustive census of UE 5.8 Marketplace/fab audio plugins.** I checked the
official NVIDIA and Valve surfaces and Epic's audio documentation; I did not enumerate Fab.

**Does any of this help a horror game indoors?** Yes, specifically, and Valve says why — this is
the part that matters for a game about listening:

`https://valvesoftware.github.io/steam-audio/doc/unreal/guide.html`:

> "Physics-based reverbs are *directional*, which means they can model the direction from which a distant echo can be heard, and keep it consistent as the player looks around. **Physics-based reverbs also model smooth transitions between different spaces in your level, which is crucial for maintaining immersion as the player moves.**"

A leather factory with a drying room, a loft and a corridor is exactly the case Valve describes.
The project's 13 hand-authored `AudioVolume` zones with RT60s from 0.30 s to 3.20 s are the
*parametric* approximation of this; Steam Audio computes it from geometry instead.

---

## 3. Steam Audio specifically

| Question | Answer | Primary source |
|---|---|---|
| Licence | **Apache License 2.0** | `raw.githubusercontent.com/ValveSoftware/steam-audio/master/LICENSE.md` |
| Free? | **Yes** — open source, no charge stated anywhere | same |
| Steamworks account needed? | **Not for the plugin.** It is on GitHub releases as `steamaudio_4.8.1.zip`, outside Steamworks | `api.github.com/repos/ValveSoftware/steam-audio/releases/latest` |
| Purchase needed? | **No.** Nothing in the licence or the docs mentions payment | as above |
| UE 5.8 support | Floor stated as **UE 4.27+**; latest release **v4.8.1, 2026-02-11**; UE 5.8 specifically `UNVERIFIED` | `valvesoftware.github.io/steam-audio/doc/unreal/getting-started.html`; GitHub API |
| HRTF mode | Yes — "Steam Audio will apply **HRTF-based binaural rendering** to the Audio Source" | `…/doc/unreal/guide.html` |
| Custom HRTF | Yes, from **SOFA** files (AES standard), with a restricted subset | `…/doc/unreal/guide.html` |
| Path tracing | Yes — reflections and physics-based reverb, real-time ray traced or baked | `…/doc/unreal/guide.html` |
| **Output channels** | **2. "The listener must have two receivers."** | `…/doc/unreal/guide.html` |

### Performance cost, in Valve's own words

`https://valvesoftware.github.io/steam-audio/doc/unreal/guide.html`:

> "Simulating and rendering complex sound propagation effects is very compute-intensive. For example, rendering long convolution reverbs with high Ambisonic order, or rendering many sources with reflections enabled, can cause the audio thread to use significant CPU time, **which may lead to audible artifacts**. And while Steam Audio runs real-time simulation in a separate thread, simulating large numbers of sources or tracing many millions of rays may result in a noticeable lag between the player moving and the acoustics updating to match."

That is Valve warning about **audible artifacts** — i.e. dropouts on a game whose entire mechanic
is *listening*. It is a real cost and must be managed by baking, not by turning everything on.

### GPU offload — and a hardware detail that matters for the RTX 3070

Valve offers two distinct GPU paths, and **they are not the same path**, and **one of them does
not work on this machine**:

> "Under **Ray Tracer Settings**, set **Scene Type** to **Radeon Rays**. [Radeon Rays](https://gpuopen.com/radeon-rays)
> is an OpenCL-based GPU ray tracer that works on a wide range of GPUs, including both NVIDIA and
> AMD models. Radeon Rays support in Steam Audio is available on Windows 64-bit only."

> "Under **Reflection Effect Settings**, set **Reflection Effect Type** to **TrueAudio Next**.
> [TrueAudio Next](https://gpuopen.com/true-audio-next) is an OpenCL-based GPU convolution tool
> **that requires supported AMD GPUs.** TrueAudio Next support in Steam Audio is available on
> Windows 64-bit only."

⛔ **On an RTX 3070 the ray-tracing offload (Radeon Rays, OpenCL) is available, but the GPU
convolution offload (TrueAudio Next) is not — Valve restricts it to AMD.** That asymmetry is easy
to miss and would have been discovered late and expensively.

### One documented functional limitation

> "**Note** / This feature currently requires the use of third-party audio middleware, due to a
> bug/limitation in Unreal's built-in audio engine. This issue may be resolved in a future release
> of Unreal Engine."

That note sits above **"Model sound paths from a moving source to a moving listener"** — i.e.
Steam Audio's *pathing* (the feature that makes sound arrive from the correct doorway around a
twisting corridor) **does not work on UE's built-in audio engine** without FMOD/Wwise. FMOD is a
paid licence, so for this project **pathing is off the table**; occlusion, reflections and
baked physics-based reverb are not affected by that note. Doc is © 2017-2023, so treat the note
as possibly stale — `UNVERIFIED` whether 5.8 fixed it.

---

## 4. Does UE 5.8 itself have anything?

**No ray-traced or path-traced acoustics. Epic ships the extension architecture, not an
implementation.** Verified from the UE 5.8 API reference for `AudioExtensions`
(`https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/AudioExtensions`).
Epic's own slots, verbatim:

- `IAudioOcclusion` / `IAudioOcclusionFactory` — the occlusion plugin interface
- `UOcclusionPluginSourceSettingsBase` — "This is a class which should be overridden to provide
  users with settings to use for **individual sounds**"
- `UReverbPluginSourceSettingsBase` — same, for reverb
- `USpatializationPluginSourceSettingsBase` — same, for spatialization
- `IAudioSourceDataOverride` — "Interface to allow a plugin to override a sound's actual position
  and **simulate propagation (e.g. traversal around corners, etc)**"
- `FSpatializationParams` — "Struct for retrieving parameters needed for computing spatialization
  and **occlusion** plugins"
- `EAudioPlugin` — "Enumeration of audio plugin types"

⛔ **The renderer having ray tracing tells you nothing about audio.** These are separate
subsystems and separate plugins. The project already knows this lesson from the navmesh and from
`r.RayTracing=True` not implying anything about audio. It is restated here because it is the exact
inference this question invites, and NVIDIA's RT cores make it feel true.

**What UE 5.8 does have natively:**

- **`AudioVolume` reverb** — `Settings` of type `FReverbSettings`. This is the engine's built-in
  parametric reverb, and it is what the project's 13 volumes use. See §6.
- **The Audio Mixer** and submixes — `SubmixOverrideSettings` / `SubmixSendSettings` on
  `AudioVolume` let a volume push a submix send, which is the engine-native way to build
  zone-dependent wet/dry without any plugin.
- **`MetaSound`** — a DSP graph and modulation host. Reverb capability `UNVERIFIED` (§2c).
- **A soundfield (ambisonics) encode/decode pipeline** — `USoundfieldEffectBase`,
  `ISoundfieldEncoderStream`, `ISoundfieldDecoderStream`, `ISoundfieldEndpointSettingsBase`. Real,
  and relevant to intermediates only.

⛔ **`UNVERIFIED`: which plugins register against `EAudioPlugin` in a stock UE 5.8 install.** I
did not enumerate them from primary source. What is *not* `UNVERIFIED` is that the project's own
logs show Resonance Audio registering as spatialization and reverb plugin — that is local
evidence, and it is why the project has HRTF today.

---

## 5. What would actually improve this game, given 2 channels

**The brief's own hypothesis is correct: HRTF binaural is sufficient, and the project already
has it.** Valve — the authors of the most mature binaural renderer in this space — describe
precisely what it delivers, and it is precisely the FNAF-4 mechanic:

`https://partner.steamgames.com/doc/features/steam_audio`:

> "Steam Audio **binaurally renders direct sound using HRTFs** to accurately model the direction
> of a sound source relative to the listener. **Users can get an impression of the height of the
> source, as well as whether the source is in front of or behind them.**"

That is front/back disambiguation and elevation, named by the vendor, as the delivered
capability. `GDD.md`'s *"слушай → оцени → двигайся"* — hear, assess, move — needs exactly that
and nothing more. **Grandpa's footsteps being locatable by ear does not need a seventh channel.
It needs an occlusion model and a reverb that is actually audible.**

### What modern binaural rendering cannot do

- **It is not a 12-speaker render.** No amount of HRTF quality reconstructs a discrete 7.1.4
  field. Two ears receive two signals, always.
- **It is per-listener-pair, so the "mix" is a binaural render, not a channel layout.** Any
  document calling the deliverable a "7.1.4 mix" is describing something the output cannot carry.
- ⛔ **`UNVERIFIED`: whether Windows Sonic and Dolby Atmos for Headphones differ materially from
  engine-side HRTF.** My Microsoft support URL returned a real **404** on 2026-10-04 and I did not
  find a live primary page. I will not characterise them from memory. Structurally, both are
  OS-level spatialisers that would sit *on top of* an engine already doing HRTF — double
  processing is a known way to get smeared, doubled images, so the correct default for this project
  is to leave them **off**. That is a design judgement, flagged as such, not a verified claim.

### The highest-value affordable audio work, in order

1. **Make the 13 authored `AudioVolume` zones audible.** The project's own measurement is that
   `ReverbSendLevel` never leaves its ctor default of 0.0 because `bReverb` is a bare bitfield on
   a zeroed `UAudioComponent` and no `USoundClass` exists to open `SoundWave.cpp:3899`'s gate.
   **13 rooms with authored RT60s from 0.30 s to 3.20 s, already built, currently silent.** This is
   the single largest unrealised asset in the project and it costs nothing but wiring. It is also
   the fix that makes an indoor leather factory sound like a leather factory.
2. **Wire the 4 unreferenced `ATT_GN_*` attenuation assets.** Footsteps need distance falloff and
   a spatial blend to be locatable. The assets exist; nothing points at them.
3. **Then, and only then, consider Steam Audio** — because it replaces both of the above with
   something computed from geometry, and adopting it before the cheap fixes are understood would
   make it impossible to tell which change fixed what.

⛔ **A note on the `bReverb` patch, because it points at the real fix.** The lane's
`Component.bReverb = !bDry2D` at `GNAudioDirector.cpp:1780` is per-component and therefore can
only ever reach the 49 wet spatial props; beds, stingers and all 44 voice lines stay dry. Steam
Audio's reverb path is **listener-centric through a submix**, not per-component — Valve's steps
are "set **Reverb Submix** to … Sound Submix", then "Under **Submix Preset**, check **Apply
Reverb**", then add a `Steam Audio Listener` with "**Simulate Reverb**". So Steam Audio fixes the
*class* of defect rather than one instance of it. That is the structural argument for it, and it
is independent of the channel-count question, which it does not touch.

---

## 6. The occlusion / per-space attenuation claim — **VERIFIED TRUE**

⛔ **The lane's claim is correct.** From Epic's UE 5.8 API reference for `AAudioVolume`,
`https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/AAudioVolume`,
the class carries **exactly six** properties, and `Attenuation` is not among them:

| Property | Type | Epic's remark |
|---|---|---|
| `AmbientZoneSettings` | `FInteriorSettings` | "Impacts sounds that have "Apply Ambient Volumes" set to true in their Sound Class…" |
| `bEnabled` | `uint32` | "Whether this volume is currently enabled and able to affect sounds" |
| `Priority` | `float` | "Priority of this volume." |
| `Settings` | `FReverbSettings` | "Reverb settings to use for this volume." |
| `SubmixOverrideSettings` | `TArray<FAudioVolumeSubmixOverrideSettings>` | "Submix effect chain override settings." |
| `SubmixSendSettings` | `TArray<FAudioVolumeSubmixSendSettings>` | "Submix send settings to use for this volume." |

No `Attenuation`. **Per-space attenuation is not an `AudioVolume` feature in UE 5.8 and never was.**

### The supported mechanism in 5.8: per-SOURCE attenuation, plus a per-source occlusion plugin

Epic's `UOcclusionPluginSourceSettingsBase` says it outright: "settings to use for **individual
sounds**". Valve documents the exact user-facing path, from
`https://valvesoftware.github.io/steam-audio/doc/unreal/guide.html`:

> "In the Details tab, under **Attenuation (Occlusion)**, check **Enable Occlusion**."
> "Click the **+** icon next to **Occlusion Plugin Settings**, then use the drop-down that appears
> to select an existing Occlusion Plugin Settings asset, or create a new one."
> "Steam Audio will now use **raycast occlusion** to check if the source is occluded from the
> listener by any geometry."

⛔ **So there is no per-space attenuation to wire — the concept does not exist on `AudioVolume`.
The 4 `ATT_GN_*` assets are not "unwired per-space attenuation"; they are ordinary per-source
Sound Attenuation assets that belong on the footsteps, and they are unreferenced because nobody
has assigned them.** That reframing matters: the fix is smaller and cheaper than the brief
assumed.

**What is available natively in 5.8, in order of cost:**

1. **Sound Attenuation asset (or `Override Attenuation` on the component)** — distance falloff,
   inner/falloff radius, spatialization blend, and the occlusion plugin settings. This is the
   supported, free, native answer, and it is where the 4 existing assets belong.
2. **Occlusion via the engine's own query.** `UAudioComponent` carries
   `OcclusionCheckInterval` — "The interval at which to re-test occlusion (in seconds)."
   (UE 5.8 API reference, `UAudioComponent`). Paired with the project's already-measured 44 radius
   and the capsule sizes, a simple trace-based occlusion with a low-pass on occluded sounds is
   achievable in C++ with no plugin at all.
3. **`AudioVolume` submix sends** — for zone-dependent reverb without any plugin.
4. **Steam Audio** — replaces all of the above with geometry-derived acoustics. Best fidelity,
   most work, and **still 2 channels**.

**Does Steam Audio replace this entirely?** Mostly yes for *acoustics* — Valve supplies occlusion,
transmission, reflections, physics-based reverb and acoustic materials, all ray traced. But
⛔ **not for pathing on UE's built-in engine** (§3): sound arriving from the correct doorway around
a corridor requires FMOD or Wwise, i.e. a purchase the project will not make.

---

## 7. Recommendation and the honest bottom line

### Can outcome #12's "7.1.4 mix" be met on this machine?

# **No.**

Not "not yet", and not "with the right plugin". Three independent reasons, each from a primary
source:

1. **The endpoint is 2-channel** and that is a hardware/driver contract, not a setting.
2. **NVIDIA's acoustic ray tracer outputs a Left/Right Ear convolution filter** — NVIDIA's own
   pipeline diagram, §1a. The technology is binaural *by construction*.
3. **Valve's renderer has exactly two receivers** — Valve's own SOFA constraint list, §1c.

The only ways to actually get 7.1.4 output are a multi-channel-capable render endpoint plus a
multi-channel-capable device — an AV receiver or interface with 12 pre-outs, or a hardware 7.1
monitor. Both are purchases. **The project cannot buy anything** (AGENTS.md §2.6), so this
question is closed on cost grounds as well as technical ones.

### Exact wording the documentation should carry instead

> ⛔ **REPLACE** outcome #12's clause *"7.1.4 mix"*.
>
> **"Binaural HRTF stereo render (2-channel). A 7.1.4 mix is impossible on the target machine:
> the Windows render endpoint reports `Wasapi render stream hardware supports num channels: 2` and
> `NumDirectOutChannels=0`, and `AudioSpeakers.h` caps `SPEAKER_Count` at 8. This is not a
> limitation of the audio middleware and cannot be lifted by any of them — NVIDIA's acoustic ray
> tracer emits a per-*ear* convolution filter (NVIDIA GDC17 VRWorks deck, p12) and Steam Audio's
> binaural renderer has exactly two receivers (Valve's SOFA constraint list). Delivering 7.1.4
> would require a multi-channel render endpoint and a multi-channel output device; neither is in
> scope. The 44 archived 12-channel WAVs remain **archive-only** and never reach the output."**

And a companion clause so the reverb half of #12 is honestly tracked:

> **"Reverb zones: 13 authored `AudioVolume` actors (RT60 0.30–3.20 s) are bound but currently
> inaudible — `ReverbSendLevel` never leaves its ctor default 0.0 because `SoundWave.cpp:3899`'s
> gate requires a `USoundClass` that does not exist. Make them audible before evaluating any
> acoustic-simulation plugin."**

### What is the highest-value affordable audio improvement, honestly

**Not a plugin. The wiring.** In order:

1. **Open the reverb gate.** Create the `USoundClass` (or set the relevant flags) so the 13
   authored zones actually sound. Thirteen rooms, already modelled, currently silent. Zero cost.
   Highest value by a wide margin, and it is the precondition for measuring anything else.
2. **Assign the 4 `ATT_GN_*` assets** to Grandpa's footsteps and the other positional sources.
   Footstep locatability *is* the core mechanic; it needs falloff and a spatial blend, not more
   speakers.
3. **Add a low-pass-on-occlusion path** via the engine's own query, using
   `OcclusionCheckInterval`. This is what makes a footstep behind a wall read as *behind*.
4. **Only if 1–3 are done and measured: evaluate Steam Audio.** It is Apache-2.0, free, no
   account, actively released (v4.8.1, 2026-02-11), and it is the one option with real path
   tracing. It would replace the whole reverb/occlusion stack with geometry-derived acoustics —
   **and it would still be 2-channel.** Budget for: pathing unavailable without paid middleware;
   GPU convolution offload unavailable on AMD-only TrueAudio Next.

⛔ **Explicitly not recommended:** anything requiring a purchase, an account, or a licence the
project cannot hold. That rules out FMOD and Wwise (paid), which rules out Steam Audio's pathing,
and it rules out nothing on the reverb/occlusion side.

### Standing caveat

This lane is web-primary-source only and **did not build, run, or open the editor**. Nothing here
is an in-engine measurement. Where I could not reach a primary source I have written
`UNVERIFIED` and named what would close it. The two local facts the whole question rests on —
2-channel endpoint, 13 silent reverb zones — are the project's own measurements and are cited as
such, not re-derived here.
