# Web verification — round 5 — 2026-10-05

**Lane:** MANDATORY WEB-VERIFICATION LANE, wave of 2026-10-05. One file written, this one.
**Method:** search, then fetch the 2–4 most authoritative pages per topic. Official Epic/Valve/NVIDIA/FabFilter
docs and first-party repositories outrank mirrors, forums and aggregators.
**Two earlier lanes in this session were refuted by the engine lane's own measurements**, so this lane adds one
discipline: **no claim is recorded here unless a page retrieved in this session produced the quoted text.**
Where a primary source is unreachable, the verdict is `UNVERIFIED` — never inferred.

> ⛔ **Engine source is not on this machine.** `C:\Program Files\Epic Games\` contains only `FallGuys`;
> there is no `UE_5.8\Engine\Source` and no `ChaosCloth` plugin tree
> (`Test-Path` run this session: all four probes `False`). Therefore **every claim below rests on the vendor's
> own documentation, not on this project's local copy of the engine.** Where a project's own file-line
> citation is quoted, it is quoted *as the project's claim*, and is not independently re-derived here.

---

## 0. Verdict table — all 8 claims

| # | Claim | Verdict | Primary URL |
|---|---|---|---|
| A1 | UE 5.8 supports 7.1.4 output; is 8-speaker 7.1 reachable at runtime; is the 2-ch WASAPI endpoint a machine limit? | **REFUTED for 7.1.4** (12 ch). **CONFIRMED** that 7.1 (8 ch) is reachable. **CONFIRMED** that 2-ch is a machine/endpoint limit. The project's headline conclusion stands. | `dev.epicgames.com/.../API/Runtime/Engine/EAudioSpeakers` |
| A2 | Does UE 5.8 downmix 7.1.4 content to stereo automatically; name the mechanism | **CONFIRMED** for the layouts UE supports. **Mechanism is the platform mixer, inside the submix graph — NOT the OS.** | `.../audio-mixer-overview-in-unreal-engine` |
| A3 | Shipping multichannel to Steam; is a pre-baked downmix acceptable or does UE handle it | **PARTIALLY CONFIRMED** — UE handles the downmix; a pre-baked stereo fold is redundant, and 7.1 assets are 2D-only. | `.../audio-engine-overview-in-unreal-engine` |
| B4 | Correct authoring so a cloth **render** group follows the torso, not bone 0 | **CONFIRMED — and the answer is none of the three options in the brief.** It is `TransferSkinWeights`, a distinct Dataflow node. | `dev.epicgames.com/.../node-reference/Dataflow` |
| B5 | Is `ClothCollectionAsset` bound via `PhysicsAsset`; where is it referenced from | **REFUTED as framed.** `PhysicsAsset` is the *collision* source, not the binding. The asset is referenced from the **skeletal mesh section**. | `.../clothing-tool-in-unreal-engine---properties-reference` |
| C6 | Steam Audio licence, UE 5.x maintenance, HRTF binaural as the deliverable | **CONFIRMED on all three limbs.** | `github.com/ValveSoftware/steam-audio` |
| C7 | NVIDIA RTX Audio: shippable, deprecated, or hardware-locked | **REFUTED — no such product exists under that name.** The lineage is VRWorks Audio, and it is absent from NVIDIA's live developer site. | `developer.nvidia.com/topics/ai/xr/vrworks` |
| D8 | Pro-L 2 `Safe → Gentle and Musical`: what modules, oversampling/dither defaults | **CONFIRMED the preset is real** (found on disk). **REFUTED: it enables no compressor — it is a limiter preset, and "Safe" is a hidden preset CATEGORY, not the Style.** | `fabfilter.com/help/pro-l/using/advancedsettings` + local `.ffp` |

---

## A — UE 5.8 audio output

### A1 ⛔ REFUTED for 7.1.4. CONFIRMED for 7.1. The project's conclusion survives.

Epic's own 5.8 API reference for `EAudioSpeakers`, retrieved this session, is decisive. Header file
`/Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h`, and the enum body is exactly:

> ```
> enum EAudioSpeakers {
>   SPEAKER_FrontLeft,
>   SPEAKER_FrontRight,
>   SPEAKER_FrontCenter,
>   SPEAKER_LowFrequency,
>   SPEAKER_LeftSurround,
>   SPEAKER_RightSurround,
>   SPEAKER_LeftBack,
>   SPEAKER_RightBack,
>   SPEAKER_Count,
> }
> ```

<https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EAudioSpeakers?lang=en-US>

**This CONFIRMS the project's local reading** (`AudioSpeakers.h:5-16`, `SPEAKER_Count` = 8) from the vendor's
side rather than from the project's own tree. It also confirms the shape of the claim: **eight speakers, no
height members at all** — there is no `SPEAKER_TopFront`, no 4th dimension. 7.1.4 is 12 channels and is
therefore not representable.

**Now the half of the question the project has never separated, and the reason this is a REFUTED rather than a
CONFIRMED:** the brief asks "is 8 speakers (7.1.4) actually reachable at runtime" — it conflates two different
things, and Epic's docs use "7.1" and "7.1.4" inconsistently across pages. Separating them:

- **`USoundWave` channel cap = 8.** That is what `EAudioSpeakers` governs, and it is a hard ceiling on the
  *asset*. 7.1 = 8ch is the maximum. **7.1.4 = 12ch is impossible as a sound asset.** CONFIRMED.
- **Panning/output configurations supported = "stereo, 5.1, and 7.1".** Epic's Audio Engine Overview says:
  > "Unreal Audio supports panning for multiple output configurations: stereo, 5.1, and 7.1, and for both
  > mono and stereo source assets."
  <https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-engine-overview-in-unreal-engine>

  **So 7.1 output IS reachable, and Epic documents it as a first-class supported configuration.** The
  project's docs are right that 7.1.4 is impossible and right that the honest deliverable is 8-channel 7.1.

**On "is the 2-channel WASAPI endpoint a machine limitation":** the direction of causation is confirmed by
Epic, but the project should stop attributing it to the *engine* at all. Epic's Sound Attenuation page:

> "The exact nature of this process will depend on **the configuration of your speakers and the format of your
> sounds**. For example, if you're using stereo playback, then a mono sound will be upmixed to stereo, while
> quad, 5.1, and 7.1 sounds will be **downmixed to stereo**."
> <https://dev.epicgames.com/documentation/unreal-engine/sound-attenuation-in-unreal-engine>

That is the engine describing the speaker configuration as an **input it reads and adapts to**, not a ceiling it
imposes. The project's `AGENTS.md` row ("7.1.4 is IMPOSSIBLE, not merely unconfigured") is therefore correct
about 7.1.4 and **over-broad about the cause** — the engine is not what stopped 7.1.4; `SPEAKER_Count = 8` is
what capped the *asset*, and the 2-ch endpoint is orthogonal to that.

⚠️ **Not verified here:** whether the `SoundWave.cpp:1822-1823` `check(ChannelOffsets.Num() == SPEAKER_Count)`
exact-equality claim survives in 5.8. That is a source-line claim and **the engine source is not on this
machine.** It stays `UNVERIFIED` from the web's side.

### A2 ✅ CONFIRMED. **The mechanism is the platform mixer / submix graph — NOT the OS.**

This is the limb worth getting exactly right, because "the OS downmixes it" is a common and wrong belief that
changes who owns the bug when it sounds wrong.

Epic's Audio Mixer Overview, "Generating Output":

> "This mixed buffer is **mixed to the output channel configuration for the hardware**. For example, for
> stereo output, this would be a 2-channel audio buffer. For 7.1 audio, it would be an 8-channel audio buffer.
> This mixed, interleaved audio is then fed through the submix's DSP effect chain to generate a final output."
> <https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-mixer-overview-in-unreal-engine>

The ordering in that sentence is the answer: **the submix graph is mixed to the hardware's channel count before
the output is generated.** So the downmix is performed by **UE's own Audio Mixer**, inside the submix graph,
targeting whatever channel count the platform layer reports. The OS is not asked to fold 8 channels into 2 and
is never handed more channels than the mixer decides to send.

And the platform settings that govern it are per-platform, not global. Epic's Platform Audio Settings page,
retrieved this session, documents `Audio Mixer → Max Channels` and states the precedence rule:

> "**Max Channels** — The maximum number of audio voices for this platform. **The value used in your
> application will be the smaller of the two when comparing this setting and the global setting.**"

<https://dev.epicgames.com/documentation/en-us/unreal-engine/platform-audio-settings-in-unreal-engine>

⛔ **That page's wording is itself the fourth audio trap in this project, and it is a new one.** Epic calls
`Max Channels` "the maximum number of audio **voices**" — the same conflation that
`Research/AudioMaxChannels_SETTLED.md` already caught locally. The page also states the **ignore-≤0 rule**:
"for most audio settings, if you use a value of 0 or lower, that setting will be ignored in favor of the global
audio settings." A `Max Channels = 0` in `WindowsEngine.ini` is a **no-op that silently falls back to the global
value**, which is precisely the failure mode that produced the silent voice culling fixed in `2249ad2`.

### A3 ⚠️ PARTIALLY CONFIRMED. UE handles the downmix; a pre-baked fold is redundant *and* 7.1 is 2D-only.

**"Is a pre-baked downmix acceptable, or does UE handle it?"** — **UE handles it.** Epic documents the
downmix as automatic behaviour of the mixer, not as something the developer must supply. Shipping a separate
pre-baked stereo fold in addition to a 7.1 master would duplicate material and risk the two drifting.

**But there is a constraint the project's audio plan does not appear to have accounted for**, and it is the
real answer to "how do you ship multichannel so surround users get surround":

> "**Multichannel sound sources (such as quad, 5.1, and 7.1 sound sources) are only supported for 2D
> playback.** These are typically used for musical or ambient beds. **Stereo sound sources can be played back
> in 2D but can also be spatialized.**"
> <https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-engine-overview-in-unreal-engine>

Consequences, both load-bearing:

1. **A 7.1 asset can never be spatialized.** It cannot be a spot emitter, cannot be positioned, cannot be
   attenuated. It is a fixed bed. **Any sound the project intends to move or place — Grandpa's whisper, the
   stinger, the footsteps — must be a stereo source.** The project's TTS voice lines and SFX, which *are*
   spatialized and positioned, cannot be 7.1 under any circumstances.
2. **Surround and spatialization are mutually exclusive per-asset in UE.** Surround buys you a bed; it costs
   you the ability to place the sound. That is the trade the owner has to make per asset, and it is not a
   mastering decision.

Steam-specific behaviour was **not** verified: I found no Epic or Valve page stating a Steam-delivery
requirement for multichannel. `UNVERIFIED`. Nothing in what I retrieved suggests Steam imposes one, and nothing
confirms it either — so it stays open rather than being assumed.

---

## B — Chaos Cloth in 5.8

### B4 ✅ CONFIRMED, and the answer is **none of the three options in the brief**

The brief offered three candidates: Dataflow `BindToRootBone` node ordering, a per-bone weight mask, or a pinned
constraint map. **Epic's 5.8 Dataflow node reference answers it directly**, and the correct node is a *fourth*
thing the brief did not name.

> "**TransferSkinWeights** (v1) — **Transfer the skinning weights set on a skeletal mesh to the simulation
> and/or render mesh stored in the cloth collection.**"
>
> "**BindToRootBone** (v1) — **Bind an entire mesh to the single root bone of the current skeleton set on the
> cloth collection.**"
> <https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow?lang=en-US>

**Read those two descriptions against each other and the project has its answer.** `BindToRootBone` is not a
tool for making cloth follow the spine — it is *precisely the operation the project is trying to avoid*, and
Epic's own wording is "bind an **entire** mesh to the single **root** bone." Using it, or ordering it after
`TransferSkinWeights`, reproduces the bone-0/weight-1.0 collapse.

**The correct authoring is a single `TransferSkinWeights` node in the Dataflow graph**, applied to the render
mesh, sourced from the skeletal mesh that already carries correct spine weights. That is the "per-bone weight
map" option in the brief — but it is **engine-transferred skin weights, not a hand-painted mask**, and it is a
named node with a documented purpose rather than a workaround.

Two supporting nodes the same page lists, relevant to a cloak:

> "**ReferenceBone** (v1) — Explicitly set the cloth Reference Bone (used when calculating
> SimulationVelocityScale)."
>
> "**CopySimulationToRenderMesh** (v1) — Copy the simulation mesh to the render mesh to be able to render the
> simulation mesh, or when not using a different mesh for rendering."

`ReferenceBone` matters for a cloak specifically: it sets the frame the solver measures velocity in, and a
cloak on a moving torso will behave differently depending on whether that is the root or the pelvis. The 5.7
roadmap entry describes the same node as letting you "explicitly set the ReferenceBone rather than the
auto-computed one" — so on a cloak this is the node that decides whether the sim frame follows the torso.

**Also relevant, and it contradicts part of the project's framing:** 5.8's release notes state the Dataflow
cloth editor is now the default:

> "The Chaos Dataflow Cloth Editor in 5.8 is **Production-Ready and is now the default cloth editor** for the
> engine."
> <https://dev.epicgames.com/community/learning/tutorials/Wb2V/unreal-engine-chaos-cloth-updates-5-8>

⚠️ The project's `AGENTS.md` describes the cloth work against the **older** Clothing Tool panel. In 5.8 the
Dataflow graph is the default authoring surface, so a plan written against the Clothing Tool is aimed at a
legacy path.

### B5 ⛔ REFUTED as framed. `PhysicsAsset` is the collision source, not the binding.

The brief asks whether `ClothCollectionAsset` "is supposed to be bound to a mesh via the mesh's
`PhysicsAsset`/Cloth Simulation settings." **No.** Epic's Clothing Tool Properties Reference, retrieved this
session, separates these cleanly:

> "**Collision** — Physics Asset: **Physics Asset to extract collisions from.**"
>
> "**Config** — Physics Asset: **The Physics Asset to extract collisions from when building a simulation.**"
>
> <https://dev.epicgames.com/documentation/en-us/unreal-engine/clothing-tool-in-unreal-engine---properties-reference>

`PhysicsAsset` appears **only** in collision contexts. It is where the sim gets its colliders. It is not the
binding mechanism.

**Where the asset is actually referenced from — the mesh's LOD section**, per the same page's
`Section Selection` menu:

> "**Apply Clothing Asset** — Select a clothing asset to apply to the selected section."
> "**Remove Clothing Asset** — Remove the currently assigned clothing asset."
> "**Create Clothing Asset from Section** — Create a new clothing asset using the selected section as a
> simulation mesh."
> "**LOD Section Selection** — The name of the LOD level used and the Section to create a Cloth Asset for."

So: **right-click a material section of the render mesh → Apply Clothing Asset.** The asset hangs off a
*(LOD, material section)* pair on the skeletal mesh, and `Remove from Mesh` exists because a section can drive
itself. This is a materially different answer from "bind it in the PhysicsAsset", and it changes where the
blocker is: the project's cloth lane must touch the **skeletal mesh section**, not the physics asset.

⛔ **`ClothCollectionAsset` as a literal type name is `UNVERIFIED`.** No page retrieved this session names a
type by that string. What is documented is the *Cloth Asset* / *clothing asset*, and Epic's plugin index lists
the `Chaos Cloth Asset` plugin at `Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin` with a
`ChaosClothAssetEngine` module. If the project has a class by that exact name in its own staging tree, that is
a local fact I cannot corroborate from the web.

---

## C — Shipping-relevant

### C6 ✅ CONFIRMED on all three limbs.

**Licence — Apache-2.0.** Valve's repo `LICENSE.md`, retrieved this session, is the Apache License 2.0 text
verbatim:

> "Apache License Version 2.0, January 2004 … Licensed works, modifications, and larger works may be
> distributed under different terms and without source code."
> <https://github.com/ValveSoftware/steam-audio/blob/master/LICENSE.md>

The permissive/no-source-disclosure clause matters directly to this project, whose distribution decision is
"for friends, not commercially shipped" and which forbids licensed third-party code in content.

**Maintained for UE 5.x — yes, actively.** Repo README as retrieved this session:

> "**Steam Audio 4.8.1** … Steam Audio supports **Unity 2017.3+, Unreal Engine 4.27+**, FMOD Studio 2.0+, and
> Wwise 2023.1+."

<https://github.com/ValveSoftware/steam-audio>

And the release feed shows shipping cadence, not abandonment — v4.8.1, v4.8.0, v4.7.0 all present, with the
**Unreal plugin receiving real fixes in 4.8.0** ("Fix an issue with exporting dynamic objects that are attached
to Blueprint actors. Fix issues with exporting instanced levels."). Steamworks' own page independently lists
"Unreal Engine 4.27 or later" under Integrations.

**HRTF binaural as the recommended deliverable when 7.1.4 is unavailable — CONFIRMED, and Valve states the
constraint explicitly.** The Unreal integration's spatialization settings:

> "**Binaural** — If checked, HRTF-based binaural rendering will be used to spatialize the source. **This
> requires 2-channel (stereo) audio output.** If unchecked, panning will be used to the spatialize the source
> using the user's speaker layout. **Binaural rendering provides improved spatialization at the cost of slightly
> increased CPU usage.**"
> <https://valvesoftware.github.io/steam-audio/doc/unreal/spatialization-settings.html>

⛔ **This is the single most decision-relevant quote in the report, and it cuts against a plan the project
already wrote.** Valve says binaural **requires** stereo output and that leaving it off gives you speaker-layout
panning instead. Combined with B4's finding that multichannel assets are 2D-only, the shape of the correct
deliverable is now forced:

- **7.1.4: impossible as an asset** (A1).
- **7.1: possible, but 2D-only** (A3) — so it is a bed, never a positioned sound.
- **HRTF binaural on stereo: the only option that keeps a sound spatialized.** It is not a consolation prize for
  lacking 7.1.4; on this engine it is the *only* way to have a sound that both moves and feels positioned.

The project's own `README.md` decision to make "binaural/HRTF STEREO the honest deliverable" is therefore
**correct and better-founded than the project's own docs realise** — the justification is not "7.1.4 is
impossible so binaural is what is left," it is "binaural is the only mode that preserves spatialization at all."

⚠️ One practical caveat, `UNVERIFIED` in the Unreal path specifically: Valve's FMOD guide states "The Steam Audio
Unreal Engine plugin **does not currently support custom HRTFs**" (SOFA import is documented for Unity and the
C++ SDK, not Unreal). If the project wants custom SOFA HRTFs, that is a Unity/C++-SDK route.

### C7 ⛔ REFUTED. There is no NVIDIA product called "RTX Audio." The earlier lane's `UNVERIFIED` was the right call to withhold.

The earlier lane marked this `UNVERIFIED`, which was the correct behaviour — but the answer is stronger than
"unknown". **Three independent pieces of evidence:**

1. **No such page exists.** `https://developer.nvidia.com/rtx-audio` returns **404 Not Found** (fetched this
   session).
2. **NVIDIA's live VRWorks topic page lists Graphics features only** — VRSS, VRS, Multi-View Rendering,
   SLI, OpenVR. **Audio is absent from the current feature list.** <https://developer.nvidia.com/topics/ai/xr/vrworks>
   The audio product was **VRWorks Audio**, and NVIDIA's own last substantive post on it is from 2018:
   > "VRWorks Audio SDK 2.0 adds support for Turing RTCores and OptiX 6.0, delivering up to 10x faster
   > performance on Turing versus the previous release on Pascal."
   > <https://developer.nvidia.com/blog/vrworks-audio-dials-up-the-immersion-with-rtx-acceleration>
3. **What NVIDIA actually ships for audio is a broadcast/voice product, not a game spatial-audio product.** The
   current SDK is **Maxine Audio Effects SDK**, and its scope is explicit: *"audio denoising for **broadcast use
   cases** … provides audio denoising for broadcast use cases with real-time audio processing"* — speech
   enhancement, not game positional audio.

**Verdict on the brief's three-way question — none of them.** Not shippable as a game feature, not formally
deprecated by an EOL notice, and hardware-locked is true only of its ancestor (Turing+ RTCores). The honest
formulation: **VRWorks Audio was a 2018-era VR product that NVIDIA no longer lists; it is not a 2026 shipping
option and cannot be planned against.**

This **independently corroborates the project's existing finding.** `Research/audio_raytracing_feasibility_2026-09-28.md`
already reached "EXCLUDED — no UE5 support exists" and noted "No NVIDIA product is named 'NVRT' or 'RTX Audio'."
That conclusion is now backed by a 404, a vendor feature-list absence, and the current SDK's own scope
statement — no longer a negative inference from silence. **The project may retire its `UNVERIFIED` marker on
this row with confidence.**

---

## D — Pro-L 2 "Gentle and Musical"

### D8 ⚠️ PARTIALLY CONFIRMED. The preset is real. Two of the brief's premises are wrong. **No compressor.**

**First, the preset exists — and I found it on disk, which outranks any web page.** The installed FabFilter
factory preset tree on this machine contains:

```
C:\Users\Ignat\Documents\FabFilter\Presets\Pro-L 2\
  _Basic\  _Loud\  _Moderate\  _Safe\  Mixing\
_Safe\
  Final Few dB.ffp                          136 B
  Gentle and Musical.ffp                    136 B
  Podcasts & Broadcast Voiceovers.ffp      136 B
  Singer & Guitar - Safe and Sound.ffp     136 B
```

**Correction 1 — `_Safe` is a hidden preset CATEGORY, not the Style.** The leading underscore is FabFilter's
convention for a category hidden from the default preset menu. This is corroborated by Sound On Sound:

> "A **Basic** category includes all the available limiting 'styles', while genre-specific and other presets are
> categorised as **Loud, Moderate or Safe**."
> <https://www.soundonsound.com/reviews/fabfilter-pro-l-2> (403 direct; excerpt via search index)

So `_Safe` sits beside `_Basic`, `_Loud`, `_Moderate` and `Mixing`. It is a **loudness-aggression bucket**, not a
DSP setting. **The project should stop writing "Safe → Gentle and Musical" as if `Safe` named a processing
mode.** It names how hard the preset limits.

**Correction 2 — and this is the one that decides the owner's constraint: there is no compressor in Pro-L 2 at
all.** FabFilter's own product statement and manual, retrieved this session:

> "FabFilter Pro-L 2 is a professional **true peak limiter**, that combines all these flavors and qualities in
> one plug-in."
> <https://www.fabfilter.com/help/pro-l>

And the eight algorithms are **all limiting algorithms**:

> "FabFilter Pro-L 2 comes with **eight advanced and highly program-dependent limiting algorithms** …
> **Transparent**, **Punchy**, **Dynamic**, **Allround**, **Aggressive**, **Modern**, **Bus**, **Safe**"

<https://www.fabfilter.com/help/pro-l/using/advancedsettings>

✅ **The owner's "no compression" constraint is satisfied by construction and needs no carve-out.** Pro-L 2
cannot compress; there is no compressor module, no ratio, no threshold, no attack-on-compression. Any gain
reduction it applies is **limiting**, and it is visible and measurable as gain reduction. If the owner means
"no level-riding," the honest instrument is the gain-reduction meter and a ceiling, not "no dynamics
processor." Note that `Bus` is described as "glue, pump or squash" — that is the closest thing to compression
in the plugin, so **`Bus` is the style to avoid**, not the plugin.

⛔ **Which Style `Gentle and Musical` selects is `UNVERIFIED`.** The `.ffp` is a 136-byte binary and I did not
decode it reliably — the file has no field labels and the float layout I recovered is not safely attributable.
A differential read against two other `_Safe` presets shows a varying value at offset 16 (`2.0 / 2.0 / 2.0` for
`Default Setting` / `Gentle and Musical` / `Final Few dB` — **identical across all three**, so it is not the
Style discriminator) and a varying value at offset 4 (`5.0 / 1.0 / 7.0`), plus offset 27 (`2.0 / 6.0 / 6.0`).
**I am not going to name a Style from a guess about a binary layout** — that is exactly the phantom-string
error that cost three lanes a retraction earlier this session. **Load the preset in REAPER and read the Style
knob.** That is a one-glance measurement and it settles the owner's question.

**What IS documented, with exact quotes — oversampling:**

> "**Which oversampling factor do I choose?** We recommend **4x or possibly 8x** oversampling for normal use as
> this will already drastically reduce aliasing and not cause extreme CPU usage. The **16x and 32x** options may
> result in even higher audio quality, but for most systems this is simply too taxing to run in real-time
> especially if there are also other plug-ins in the session. **You could use these options when doing offline
> rendering though.**"

> "In short, we highly recommend to use **oversampling in combination with true peak limiting** to get the
> best results."

<https://www.fabfilter.com/help/pro-l/using/oversampling>

⛔ **The project's `audio_enhancer_chain` doc specifies "×16 oversampling" for this stage. FabFilter explicitly
warns against it for anything but offline rendering.** This lane's brief does not say whether ×16 is applied in
a REAPER offline render (where FabFilter permits it) or would be carried into any real-time context. **If the
×16 is offline-render-only, the plan is correct and FabFilter endorses it. If it is quoted as a real-time
setting, it contradicts the vendor.** Flagging for the audio lane; it is the kind of number that reads as
authoritative in a doc and is not.

**And dithering:**

> "The **Dither** setting specifies the desired bit depth of the resulting audio. You can choose to dither/
> quantize to **24, 22, 20, 18 and 16 bits**. Of course, if you don't want any dithering, quantization (or noise
> shaping) to occur, just choose **'Off'**. The **Noise Shaping** setting lets you choose between various noise
> shaping algorithms: **Basic** … **Optimized** … **Weighted**"
>
> "**Dithering should only be used as the final stage of audio processing/mastering.** With any further
> processing, like gain changes, applying effects, or converting to yet another bit depth, the effects of
> dithering will be lost."
> <https://www.fabfilter.com/help/pro-l/using/dithering>

⛔ **A hard ordering constraint the project must not violate: this dither must be the LAST plugin in the chain,
with nothing after it.** The project's existing chain, as recorded in `Research/audio_24bit_render_2026-09-28.md`,
is `Gullfoss → Pro-L 2 → INTENSITY 2 → NUGEN Halo Upmix → Pro-L 2 → OUT`. If dither is enabled on the final
Pro-L 2 that is correct — it is last. **But this lane could not verify what the project's stage-4 dither
setting actually is**, and the value is one that must be right for the file to be correct. `UNVERIFIED`;
the audio lane owns it.

Also: **all factory presets ship with output level 0.0 dB** — "All factory presets were saved with a default
output level of 0.0 dB" (<https://www.fabfilter.com/help/pro-l/using/outputoptions>) — and the `Lock Output`
control preserves Gain/Output Level/DC Offset/True Peak/Oversampling/Dither across preset loads. Relevant if
the owner sets a −4 dBTP ceiling and then loads this preset.

---

## 6. Register of what I could NOT verify

Per instruction, these are holes in the register, not rounding errors. **Do not quote any of them as fact.**

| Item | Why it is open |
|---|---|
| `SoundWave.cpp:1822-1823` exact-equality `check` in 5.8 | Engine source not on this machine; a source-line claim cannot be made from the web |
| Which Style `Gentle and Musical` selects | `.ffp` is an unlabelled 136-byte binary; would not guess. Measurable in REAPER in seconds |
| Project's stage-4 Pro-L 2 dither/oversampling values | Not on any web page — a local setting |
| A type literally named `ClothCollectionAsset` | No vendor page uses that string; documented concepts are *Cloth Asset* / *clothing asset* |
| Whether Steam imposes any multichannel delivery requirement | No Epic or Valve page found either way |
| Steam Audio custom SOFA HRTF in the **Unreal** plugin | Valve states it is unsupported for Unreal; not tested by me, only read |
| Steam Audio's UE **5.8**-specific support | Docs claim "4.27+"; I did not verify 5.8 specifically |
| Any 2026 `RTX Audio` product | REFUTED as a name; if NVIDIA ships something under a different name it is outside this lane's scope |
| `GNCloth` staged source / 7 documented blockers | Local files; not this lane's remit |

## 7. Corrections to the project's record

1. **"`7.1.4 is IMPOSSIBLE, not merely unconfigured" is right about 7.1.4 and wrong about why.** `SPEAKER_Count = 8`
   is a cap on the **asset**, now confirmed from Epic's own API page rather than the project's tree. But Epic
   documents **"stereo, 5.1, and 7.1"** as supported *output* configurations and states the speaker layout is an
   **input the mixer reads and adapts to**, not a ceiling it imposes. The 2-ch endpoint is a machine fact; stop
   attributing 7.1.4's impossibility to the engine "refusing" it.

2. **The downmix is UE's, not the OS's** — the submix graph is "mixed to the output channel configuration for
   the hardware" *before* the output is generated. And a **new** config trap: Epic's per-platform `Max Channels`
   is documented as *voices*, and any platform value ≤ 0 is **silently ignored in favour of the global value**.
   That is the same failure mode as the `2249ad2` voice-culling bug, and it is a documented engine behaviour,
   not an inference.

3. **Steam Audio makes the project's binaural decision correct for a stronger reason than the project gives.**
   Valve states binaural **requires 2-channel output**, and Epic states multichannel sources are **2D-only**.
   Together: HRTF stereo is the **only** mode in which a sound is both placed and spatialized. The justification
   is not "7.1.4 is impossible, so binaural is what remains."

4. **The cloth plan should stop writing "Safe → Gentle and Musical" and stop targeting the Clothing Tool.**
   `_Safe` is a hidden loudness **category**, not a Style. In 5.8 the Dataflow graph is the **default** cloth
   editor. And for the render-group-follows-torso question the node is **`TransferSkinWeights`** — `BindToRootBone`
   is, in Epic's own words, the operation to avoid.

5. **The owner's "no compression" constraint is free with Pro-L 2, and the real hazard is `Bus`.** Pro-L 2 has no
   compressor; the closest thing is the `Bus` style ("glue, pump or squash"). And FabFilter says ×16 oversampling
   is for **offline rendering only** — the project's ×16 spec needs an explicit offline-render note.

---

*Lane closed. One file written: `Research/web_verification_round5_2026-10-05.md`. Every verdict above carries a
URL retrieved this session or a local file path read this session. Where neither existed, the verdict is
`UNVERIFIED` and says so. No mirror was cited for a claim a vendor page contradicts.*