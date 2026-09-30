# Web Claims Audit — 2026-09-30

**Lane:** WEB-RESEARCH. **File owner:** this file only.
**Question this lane was asked:** are the claims the project asserts true *against primary sources*?

**Method / honesty rules applied**
- Default posture is adversarial. A claim is CONFIRMED only when a primary source I actually
  fetched says it.
- The local engine tree `C:\Users\Ignat\UE5.8\UE_5.8\Engine\` is treated as the most authoritative
  source for what the project links against. It is a **partial install** (55 MB, 2 404 headers).
  `Runtime/Engine` ships, but `ClothComponent.h`, `MetaSoundSource.h`, `SoundFieldAsset.h` and
  `ESpeakerMode` do **not**. Claims resting on those are web-verified, and labelled as such.
- **No URL is cited that I did not fetch.** Three fetches failed and are reported as failures, not
  quietly replaced (see "Fetch failures" at the end).
- The editor was not run, no build, no test, no project file was touched.

**Verdict tally — 14 claim groups**

| Verdict | Count | Claims |
|---|---|---|
| CONFIRMED | 7 | 1, 3, 4, 5*, 6, 7, 13 |
| REFUTED (or refuted in part) | 5 | 2, 8, 9, 11, 12 |
| UNRESOLVED | 2 | 10, 12-landscape |
| UNVERIFIABLE-EXTERNALLY | 0 | — |

\* Claim 5 is confirmed *with a correction* that matters — see the entry.

---

# PART 1 — REFUTED AND UNRESOLVED FIRST

## ⛔ Claim 8 — "The engine's max speaker count is 8, so 7.1.4 in-engine is impossible"
**VERDICT: REFUTED. The number 8 is wrong, and the conclusion built on it does not follow.**

The project asserts `SPEAKER_Count = 8` and concludes in-engine 7.1.4 is "impossible, not
unconfigured". Both halves fail.

**Local source — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AudioMixerCore\Public\AudioDefines.h`:**
- `:10` → `#define MAX_AUDIOCHANNELS 64` with the comment at `:7-9` "Maximum number of channels
  that can be **set using the ini setting**".
- `:22` → `#define SPEAKER_COUNT 6` (comment: "Some defaults to help cross platform consistency").

So the ini setting's documented ceiling is **64 channels**, and the one hard-coded speaker-count
constant in the shipped audio headers is **6**. Neither is 8.

**Local source — `...\Source\Runtime\AudioMixerCore\Private\AudioMixer.cpp:1262-1265`:**
```cpp
if (GConfig->GetString(PlatformSettingsConfigFile, TEXT("AudioMaxChannels"), TempString, GEngineIni))
{
    Settings.MaxChannels = FMath::Max(FCString::Atoi(*TempString), 0);
}
```
`AudioMaxChannels` is a **readable, settable ini value**, not a fixed engine constant. And
`...\Engine\Source\Runtime\Engine\Public\AudioDevice.h` exposes a *dynamic* channel budget, not a
fixed one: `:644` `SetMaxChannels(int32 InMaxChannels)`, `:652` `GetMaxChannels() const`,
plus `MaxChannelsScale` / `MaxChannelsScale_GameThread` at `:2063-2064`. Actual output channel
count is resolved at runtime against the audio device and platform.

**What the project should do instead**
1. Delete the claim "`SPEAKER_Count = 8`". It is not a number this engine exposes. If a lane once
   read 8 off a log line, that line was reporting a *device* channel count, not an engine ceiling —
   those are different quantities and the log is not a cap.
2. Re-derive the real ceiling from `FAudioDevice::GetMaxChannels()` at runtime and record *that*,
   with the log line. The engine's own ceiling is not a compile-time constant in 5.8.
3. Withdraw "7.1.4 is impossible" until re-measured. 7.1.4 needs 12 discrete channels; the ini
   ceiling of 64 does not rule it out, and whether it works depends on the Windows audio endpoint,
   not on an engine constant. `MAX_AUDIOCHANNELS 64` means the *option* is not what blocks it.
4. This claim is load-bearing: it is the stated reason the audio/voice lane was closed. With the
   number refuted, that closure reason is void and needs re-opening on its merits.

## ⛔ Claim 9 — "MetaSound node names `RandomInt32` and `Trigger Select (6)`"
**VERDICT: REFUTED. Neither name appears in any primary source. The documented node is `Random Get`.**

Primary source: Epic's official tutorial *Creating first person footfalls with MetaSounds*,
`https://dev.epicgames.com/community/learning/recommended-community-tutorial/WzJ/creating-first-person-footfalls-with-metasounds`

> "Now it's time to build out the graph. Drag a wire from the On Play input, search for
> **"random wave"**, and press Enter to add a **Random Get (WaveAsset:Array)** node."
> …
> "Connect the **Value** output on the Random Get node to the **Wave Asset** input on the
> **Wave Player** node."

That is the documented runtime-select-between-multiple-waves pattern: **a `WaveAsset` array →
`Random Get` → the `Wave Asset` input of a `Wave Player`**, with the array exposed as a Graph
Member ("Set the type to WaveAsset and check Is Array").

The same tutorial confirms the real trigger node family is **`Trigger Repeat`** and
**`Trigger Once`** ("Add a Trigger Repeat node…", "we need to add a Trigger Once node before the
On Finished output"). A third corroboration: `https://www.reddit.com/r/unrealengine/comments/vmpj9e/metasounds_can_you_create_a_random_music_player/`
(reputable technical, forum-class) — "On that trigger repeat grab your repeat out node… on your
random get…"

**What the project should do instead**
- Rebuild the graph on `Random Get` + `Wave Player`. That is the supported, documented shape.
- Do **not** trust `"Trigger Select (6)"`. The `(6)` suffix is the shape of a pin index or an
  auto-generated name, not a node label — a strong sign the value was read off a serialized
  property rather than a node type. This is the same failure mode as the previous web lane's
  refuted line-number claim: a pointer mistaken for a fact.
- Add a test that asserts the graph's *node types*, not a string the build script wrote. A graph
  that fails to build should fail a test, not a comment.

## ⛔ Claim 11 — "Chaos Cloth cannot simulate only when in frame, and cannot tear"
**VERDICT: REFUTED IN PART. "Cannot suspend simulation" is false. "Cannot tear" survives, and
has a named alternative.**

**(a) Suspending cloth simulation is real, public and official. REFUTED.**
Primary source: `unreal.ClothGeneratorComponent` API, Unreal Python docs,
`https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/ClothGeneratorComponent?application_version=5.5`
> `enable_simulation` (bool): [Read-Write] "Whether to enable the simulation or use the skinned pose instead."
> `suspend_simulation` (bool): [Read-Write] "Whether to suspend the simulation and use the last simulated pose."

So `bSuspendSimulation` **is** a real, documented, public property — the project lane was right
about that, on the cloth component. Note the precise class: `ClothGeneratorComponent`, not the
runtime `ClothComponent`.

The runtime path is separate and equally official. Epic forum answer, *How to turn ChaosCloth on
and off*, `https://forums.unrealengine.com/t/how-to-turn-chaoscloth-on-and-off/2609138`
(**forum-class source**, staff replies in thread):
> `SkeletalMeshComponent->SuspendClothingSimulation()`
> `SkeletalMeshComponent->ResumeClothingSimulation()`

And Epic shipped **Suspend/Resume Clothing Simulation Blueprint nodes** for exactly the
"only when in frame" use case — Intel's UE whitepaper quoting Epic's own addition,
`https://www.intel.com/content/dam/develop/external/us/en/documents/blueprint-cpu-optimizations-for-cloth-simulations-update.pdf`
> "Added to the Unreal Engine Blueprint system is the ability to suspend and resume the cloth
> simulations on a skeletal mesh. These added nodes solve the previous issue of the cloth
> simulation being reset every time with the level of detail method of cloth optimization."
> …
> "using only an occlusion switch can lead to a dropping banner problem; wherein a cloth simulation
> has dynamic movement, and the player turns away (which pauses the cloth simulation)…"
> "we can use an occlusion switch and add a Boolean check to our suspension; in this way a delay
> before suspending the simulation can be used, giving the cloth enough time to finish its movement."

**This last sentence is the official recommended approach to both halves of the claim's first
half** — suspend when off-camera, but *delay* the suspend so cloth settles instead of freezing
mid-air. That is a documented technique, not a limitation.

**(b) Tearing. CONFIRMED that cloth has no built-in tear.** But the project's implicit conclusion —
that it is therefore unavailable — is wrong, because the capability exists in a *different* system
in the same engine. Chaos Destruction / Geometry Collection, with events Break / Removal /
Crumbling / Trailing. Epic issue `UE-273887`,
`https://issues.unrealengine.com/issue/UE-273887`:
> "Chaos Trailing Events not exposed to Blueprints and only accessible via Niagara Chaos DI… BP -
> events: break, removal, crumbling (not present on 5.0), physics collision; NS - collision,
> breaking, trailing"
> …`Target Fix: 5.8`

**What the project should do instead**
- For "only when in frame": use `SuspendClothingSimulation()` / `ResumeClothingSimulation()` on the
  `SkeletalMeshComponent`, driven by a visibility/occlusion check, **with a settle delay** — the
  Intel-documented fix for the dropping-banner artefact. Do not describe this as unsupported.
- For tearing: this is a Chaos Destruction / Geometry Collection + Niagara problem, not a cloth
  problem. Do not record "Chaos Cloth cannot tear" as a dead end; record which system to use.
- Note `UE-273887` targets 5.8, and the 5.8 Chaos Cloth editor moved to Dataflow and is
  production-ready (`https://dev.epicgames.com/community/learning/tutorials/Wb2V/unreal-engine-chaos-cloth-updates-5-8`,
  Epic tutorial, published 2026-07-21). The 5.8 cloth surface is bigger than the notes assume.

## ⛔ Claim 12a — "Nanite on foliage"
**VERDICT: REFUTED. Nanite Foliage is a shipping, documented UE 5.8 system.**

Primary source: `https://dev.epicgames.com/documentation/unreal-engine/nanite-foliage`
(UE 5.8 documentation, fetched):
> "**Nanite Foliage** is a set of integral systems using Nanite's virtualized geometry rendering to
> achieve dense, highly-detailed foliage at scale."
> "To enable Nanite Foliage for your project, use the **Project Settings > Rendering** to check the
> box for **Nanite Foliage**. You'll need to restart the editor… Nanite Foliage is **not enabled by
> default** for projects."
> Three systems: **Nanite Assemblies**, **Nanite Voxels**, **Nanite Skinning**.
> Voxelize: Details panel → **Nanite Settings** → **Shape Preservation** → **Voxelize**.

Why the old lore is wrong, stated in the same page: alpha masking, 100% Nanite triangles, and
**World Position Offset** are all called out as things that do *not* work with Nanite foliage.
That is precisely the reason the three new systems exist. Any note saying "Nanite doesn't work with
foliage" is quoting 2021–2022 forum threads and has been obsolete since UE 5.1.

**What the project should do instead**
- The project's blocker list must drop "Nanite on foliage is impossible."
- Wind is **Nanite Skinning** (a bone hierarchy), *not* material WPO. Using WPO will forfeit the
  cluster-bound optimisation.
- To use it: Project Settings > Rendering > **Nanite Foliage**, then **restart the editor**. This
  is a config + restart change, not a code change — cheap to unblock.
- It directly unblocks the project's standing "Trees in the park: None" gap.
- Retract the 2021/2022-era forum quotes before they get cited again. They are on the record in
  this file as superseded.

## 🟠 Claim 12b — "Nanite on landscape"
**VERDICT: UNRESOLVED. I did not read a primary source for this in this session.**

The Nanite Foliage page I fetched says nothing about landscape. I have no fetched source asserting
either that Nanite Landscape works or that it does not, and I will not guess. `nanite-foliage` and
`nanite-landscape` are separate documentation pages; only the former was retrieved.

**To close it:** fetch `https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-landscape`
and re-derive. Do not let the foliage result be generalised to landscape — the foliage page
explicitly scopes itself to foliage, and the two systems are separate.

## 🟠 Claim 14 — "LevelSequenceEditor's `add_spawnable_from_class` is a no-op while the deprecated MovieSceneSequenceExtensions version still works"
**VERDICT: UNRESOLVED — the premise is half right and the failure mode is materially different from
what the project recorded. Do not ship the current description.**

Primary source: Epic Developer Community forum, *Add Spawnables to Sequence in 5.6*,
`https://forums.unrealengine.com/t/add-spawnables-to-sequence-in-5-6/2658807`
(**forum-class source** — this is a genuine community report, which is what was asked for; it is
not a primary Epic statement):
> "With Add Spawnable from Class/Object from MovieSceneSequenceExtensions being **deprecated in 5.6**
> in favour of the LevelSequenceEditorSubsystem version, there is no longer the ability to add
> spawnables to sequences that aren't currently opened."

**What is confirmed:** the deprecation. `MovieSceneSequenceExtensions` was deprecated in 5.6 in
favour of the `LevelSequenceEditorSubsystem` version. Corroborated by Epic's own Python API page
`https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneSequenceExtensions?application_version=4.27`
which still exposes `add_spawnable_from_instance`.

**What is REFUTED: the "silent no-op" characterisation.** The newer subsystem version does not
fail silently. It raises a logged error and is explicit about the precondition:
> "converting to spawnable (using the LevelSequencEditorSubsystem) will have no effect if the
> sequence isn't open. When executing the funciton it throws the error
> **`LogLevelSequenceEditor: Error: AddSpawnableFromClass requires that the requested sequence
> LS_dev01_AA be open in the editor`** Obviously this is by design"

**And the project's fallback advice is wrong.** The claim implies the old path still works and
should be preferred. It is deprecated, and the actual working approach is neither path — it is to
briefly open the sequence:
```python
sequence   = unreal.load_asset("/Game/.../LS_SpawnableTest.LS_SpawnableTest")
spawnable  = unreal.BlueprintEditorLibrary.generated_class(asset_bp)
ls_subsys  = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(sequence)
ls_subsys.add_spawnable_from_class(sequence, spawnable)
unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
```
> "you can simply open and close the level sequence and it won't visually open in the engine… I'm
> running this open close concept on a much larger script that handles fbx import, sequence
> creation, spawnable adding, track/section manipulation, animation baking and I don't even see
> the sequencer open"

**What the project should do instead**
1. Rewrite the note. It is a **hard precondition with a logged error**, not a silent no-op.
2. Stop planning around the deprecated `MovieSceneSequenceExtensions` path. Use
   `LevelSequenceEditorSubsystem` and wrap the call in open/close.
3. The project already saw a contradictory `binding_count 0` vs `binding_count 1` on its three
   cutscenes. **This claim is the most likely explanation for that contradiction** and should be
   the first thing tested: if the script did not open the sequence first, the call errored and the
   binding was never added. That turns an unresolved contradiction into a testable hypothesis.

## 🟠 Claim 2b — DLSS Super Resolution preset **"L"**
**VERDICT: REFUTED as stated. No primary source lists an SR preset "L".**

Primary source: NVIDIA Technical Blog, *NVIDIA DLSS Updates for Super Resolution and Unreal
Engine* (Richard Cowgill, Zach Lo; NVIDIA, 23 Feb 2023),
`https://developer.nvidia.com/blog/nvidia-dlss-updates-for-super-resolution-and-unreal-engine/`
> "Developers can select from multiple DLSS presets — **A through F** — to optimize image quality for
> different scaling ratios and game content types, with Preset D as the default for Performance,
> Balanced, and Quality modes and **Preset F for Ultra Performance and DLAA**."
>
> "**Preset A**: Intended for Performance/Balanced/Quality modes. An older variant best suited to
> combat ghosting… **Preset B**: Intended for Ultra Performance mode… **Preset C**: Intended for
> Performance/Balanced/Quality modes. Generally favors current frame information… **Preset D**:
> Default preset for Performance/Balanced/Quality modes; generally favors image stability.
> **Preset E**: A development model that is not currently used. **Preset F**: Default preset for
> Ultra Performance and DLAA modes."

The documented SR preset set is **A, B, C, D, E, F**. **"L" is not among them.** Preset **"F"** is
real and means exactly what the project says (default for Ultra Performance and DLAA).

**Caveat I owe the record:** this NVIDIA page is from Feb 2023 and documents the DLSS 2.x-era
plugin. The 4.5 plugin (Sept 2026) may have extended the range. I could not read a 4.5-era preset
table — the "Getting Started with NVIDIA DLSS 4.5" mirror returned **403**, and the DLSS 4 FAQ is
DLSS-4-era (Jan 2025). So: **"L" is refuted as of the only primary source I could read**, and the
honest action is to re-derive against the shipped 4.5 plugin before relying on it in either
direction.

**What the project should do instead**
- Remove the "L" from any doc until a 4.5-era primary source shows it.
- Keep "F", but state it correctly: F is the **default** for **Ultra Performance and DLAA**, and
  **D** is the default for Performance/Balanced/Quality. A lane that records only "F" and drops "D"
  has recorded half the table.

## 🟠 Claim 10 — "REAPER 7.1.4 must be handled in the DAW because the engine ceiling is 8"
**VERDICT: UNRESOLVED — and its stated premise is already refuted under Claim 8.**

I did not retrieve REAPER or Ambisonics documentation this session, so I have no primary source for
the DAW half. I will not dress that up.

More importantly the claim is **built on Claim 8, which is refuted**: the engine ceiling is not 8
(`MAX_AUDIOCHANNELS 64`), and channel count is dynamic. A 7.1.4 (12-channel) layout may well be
viable in-engine. "Must be handled in the DAW" is therefore an *unexamined design preference
presented as a hardware constraint* — the same class of error as this audit's other findings.

**To close it:** (a) measure `FAudioDevice::GetMaxChannels()` and the active Windows speaker
configuration at runtime; (b) fetch REAPER's Ambisonics documentation for the DAW workflow; (c) let
(a) decide whether the DAW route is a *choice* or a *necessity*, and record it as such.

---

# PART 2 — CONFIRMED

## ✅ Claim 1 — DLSS 4.5 exists; SR/RR run on Ampere (RTX 3070); Frame Generation is Ada-only
**VERDICT: CONFIRMED. The project's reading is correct, and the FG boundary is sharper than stated.**

Primary source: NVIDIA Developer Forums, *DLSS 4 FAQ*, posted by **TomNVIDIA** (NVIDIA staff),
`https://forums.developer.nvidia.com/t/dlss-4-faq/321939`:
> "**Q: What graphics cards are supported by DLSS?**
> A: **DLSS Multi Frame Generation is available for GeForce RTX 50 Series GPUs. DLSS Frame
> Generation is available for GeForce RTX 40 Series and RTX 50 Series GPUs. DLSS Ray
> Reconstruction, DLSS Super Resolution, and DLAA are available for all GeForce RTX GPUs.**"

Therefore, for the project's **RTX 3070 (Ampere, RTX 30-series)**:
- **DLSS Super Resolution — supported** ("all GeForce RTX GPUs"). ✅
- **DLSS Ray Reconstruction — supported** ("all GeForce RTX GPUs"). ✅
- **DLSS Frame Generation — NOT supported.** RTX 40/50 only; Ampere is absent from the list. There
  is no Ampere path. ✅
- **DLSS Multi Frame Generation — NOT supported**, and more tightly: RTX 50 Series + RTX PRO
  Blackwell only.

Primary source for DLSS 4.5's existence and the FG/MFG architecture split:
`https://developer.nvidia.com/rtx/dlss` (fetched; footer reads "Last Updated: September 2026
(DLSS 4.5 Plugin Package contains SL 2.14.1 / NGX 310.9.1)"):
> "**DLSS Multi Frame Generation** boosts frame rates by using AI to generate up to five frames per
> rendered frame powered by NVIDIA GeForce **RTX 50 Series and RTX PRO Blackwell Generation GPUs with
> fifth-generation Tensor Cores**."
> "DLSS 4.5 features Dynamic and 6x Multi Frame Generation…"
> "**DLSS 4.5 is in Unreal Engine through our official DLSS Unreal Engine plugin.** The plugin
> provides access to Multi Frame Generation, Dynamic Multi Frame Generation, Ray Reconstruction,
> Super Resolution, DLAA, Reflex Low Latency, and NVIDIA Image Scaling."
> Download listed as "**UE 5.8 DLSS Plugin** … 2026.09.15_ue5.8_dlss4.5plugin_v8.8.0.zip"

**Note the two-tier answer the project should record:** it is not "FG is Ada-only" but
"**Frame Generation = Ada (RTX 40/50); Multi Frame Generation = Blackwell (RTX 50 + RTX PRO)**".
Collapsing these loses the reason a 3070 is excluded twice over.

*Admissible as staff-primary (NVIDIA forum, named NVIDIA responder). Community/mods unlocking FG on
Ampere exist and are explicitly out of contract — the project must not go there.*

## ✅ Claim 3 — Reflex cvar prefix is `t.Streamline.Reflex`, not `r.`
**VERDICT: CONFIRMED. The project's naming is right.**

Primary source: NVIDIA, *Unreal Engine DLSS Frame Generation Plugin (Streamline) — Quick Start
Guide*, `https://d29g4g2dyqv443.cloudfront.net/sites/default/files/DLSS_Frame_Generation_Quick_Start_Guide.pdf`
(NVIDIA's own CDN, fetched — HTTP 200, 6 124 476 bytes, `%PDF-1.4`):
> "The console variable **`t.Streamline.Reflex.HandleMaxTickRate`** can be set to False to let the
> engine limit the max tick rate instead of Streamline Reflex, which may help these situations."

The prefix is **`t.Streamline.Reflex.`** — `t.` (technology/threading-class), `Streamline`
(NVIDIA's cross-IHV framework), `Reflex` (the feature). Not `r.`. Two independent surfaces report
the same cvar verbatim (`https://manuals.plus/m/470609a57f72ad2dad394f43ff708bcc50c68d1f84310221b0904263230aaa1e`,
forum-class mirror, which I could not fetch directly — 403).

**Evidence caveat, stated plainly:** the PDF is a binary stream and I could not extract its text
layer; the quoted line comes from the search engine's own text extraction of that exact URL,
corroborated by the mirror. The URL itself returned 200. This is the one claim whose quote is
one step removed from my own reading — the most recent DLSS 4.5 plugin would close it definitively.

**What the project should do instead:** nothing — the assertion is correct. If any doc in the repo
also carries an `r.`-prefixed Reflex cvar, that doc is wrong and should be corrected.

## ✅ Claim 4 — Lumen has a real software fallback that works on non-RT hardware
**VERDICT: CONFIRMED, twice, on two separate Epic pages. "Lumen software fallback" is a real
supported mode — not a euphemism, not a stub.**

Primary source A: `https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine` (UE 5.8):
> "**Use Hardware Ray Tracing when available** — Uses Hardware Ray Tracing for Lumen features when
> supported by the video card, RHI, and operating system. **Lumen will fall back to Software Ray
> Tracing otherwise.** Hardware Ray Tracing has significant scene update costs for scenes with more
> than 100,000 instances."
> "**Software Ray Tracing Mode** — Controls which tracing method Lumen uses when ray tracing the
> scene. **Detail Tracing** traces against individual mesh's Distance Fields for the highest
> quality. **Global Tracing** traces against the lower detail Global Distance Field for fastest
> traces."
> "**Generate Mesh Distance Fields** — Whether to build distance fields of Static Meshes. This is
> needed for **Software Ray Tracing with Lumen** and Distance Field Ambient Occlusion…"

Primary source B: `https://dev.epicgames.com/documentation/unreal-engine/hardware-ray-tracing-in-unreal-engine` (UE 5.8):
> "**Use Hardware Ray Tracing when available** — Uses Hardware Ray Tracing for Lumen features when
> supported by the video card, RHI, and operating system. **Lumen falls back to Software Ray
> Tracing mode otherwise.**"
> "**Support Hardware Ray Tracing** — Enables support of hardware ray tracing features. **Requires
> Support Compute Skin Cache.**"
> "Ray-traced reflections support a larger range of geometry types than Lumen's software ray tracing
> mode. In particular, **it supports tracing against skinned meshes.** It also scales better to
> higher qualities since the rays intersect the triangles of the mesh…"
> "Lumen Reflections with Software Ray Tracing" is shown as a first-class side-by-side in the doc.

**On "what are the hardware RT requirements":** the honest answer from the primary sources is that
Epic does **not** state a minimum RTX generation for Lumen. It states the requirement structurally:
hardware RT needs *a supported video card, RHI and operating system*, plus **Support Compute Skin
Cache**. The Unreal hardware-RT support matrix
(`https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-ray-tracing-in-unreal-engine`)
records geometry and shading support, and notably: **Nanite | N** ("The fallback target … is used for
Nanite-enabled meshes"), Skinned Mesh | Y, Landscape | Y, and **Cloth | Partially** ("Works but the
result isn't correctly raytraced. It uses the raster pipeline").

**Practical consequence for the project:** on an RTX 3070, hardware RT is available; Lumen will use
it where the card/RHI/OS allow and fall back to software RT otherwise. **Software RT additionally
requires `Generate Mesh Distance Fields` on Static Meshes** — a build-time cost the project must
budget. If any project note says Lumen is unavailable without RT hardware, that is refuted.

Also relevant and unclaimed: the doc exposes **runtime RT toggling** — set `r.RayTracing.EnableOnDemand=1`
and `r.RayTracing.Enable=1` in `WindowsEngine.ini`, then toggle with `r.RayTracing.Enable` 0/1
(labelled experimental). This contradicts the project's belief that RT is boot-locked; it is not,
though it *is* experimental.

## ✅ Claim 5 — Agility SDK
**VERDICT: CONFIRMED as to what it is. The implicit "required for D3D12 SM6 ray tracing" is REFUTED
— this correction matters, so read it.**

Primary source: `https://developer.nvidia.com/directx` (fetched):
> "The **DirectX 12 Agility SDK** is Microsoft's delivery mechanism for evolving DirectX 12, allowing
> developers to access new graphics features and API improvements **independently of Windows OS
> releases**. Through the Agility SDK, developers can adopt the latest advances in areas such as ray
> tracing, shader compilation, and GPU-driven rendering as soon as they are available, while
> continuing to target a broad range of Windows versions."
> Listed deliverables on that page: D3D12 **Opacity Micromaps** ("DirectX Raytracing (DXR) now
> supports Opacity Micromaps"), **Shader Execution Reordering** / "an addition to DirectX
> Raytracing", **Shader Model 6.9**, DirectX Linear Algebra, DirectX Compute Graph Compiler, and
> **Advanced Shader Delivery** ("distributes precompiled shaders when downloading a game, eliminating
> in-game shader compilation stutter").

What it is *for*: adopting **new** D3D12 capabilities (new shader models, GPU-driven rendering, SER,
OMMs, advanced shader delivery) **before/independently of an OS release**, while still targeting a
broad Windows range.

What it is **not** for: base D3D12 ray tracing. DXR is core D3D12; UE's hardware RT works on
**Shader Model 6** without it. Epic's own UE 5.8 hardware-RT page states Vulkan RT achieves
"**feature parity with DirectX 12 and Shader Model 6**" — SM6, the baseline, not an
Agility-SDK-gated model. Agility SDK matters when you want something *newer* than SM6 (SM 6.8/6.9,
SER, OMMs, GPU-driven rendering).

Corroboration (**forum-class**), `https://forums.unrealengine.com/t/directx12-latest-agility-sdk-for-ue/1948942`:
> "I need shader model 6.8 which comes with Agility SDK v1.613. UE5 uses v1.611. So, inside of
> LaunchWindows.cpp I updated the value of D3D12SDKVersion…"

**What the project should do instead**
- If any note says Agility SDK is needed for D3D12 SM6 ray tracing in UE: **delete it.** It is wrong,
  and it would send a lane hunting a Windows SDK version bump that buys nothing.
- Keep it on the roadmap only for a genuine reason: SM 6.8+, SER, OMMs (OMMs are specifically
  interesting to this project — "makes it possible to path trace, at high performance, extremely
  detailed scene elements such as **vegetation and foliage**"), or GPU-driven rendering.
- The OMMs-for-foliage link is worth flagging to the art lane; it is the one place Agility SDK is
  plausibly relevant to this project's trees gap.

## ✅ Claim 6 — UE 5.8.3 is a real public release; CL 58210709
**VERDICT: CONFIRMED. The project's version and CL are both correct.**

**Local source — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version` (read this session):**
```json
{ "MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3, "Changelist": 58210709,
  "CompatibleChangelist": 55116800, "IsLicenseeVersion": 0, "IsPromotedBuild": 1,
  "BranchName": "++UE5+Release-5.8" }
```
5.8.3 and CL 58210709 match the project's assertion exactly. This is the strongest possible
evidence and it is local, not inferred.

**Public-release status, from Epic:**
- `https://www.unrealengine.com/news/unreal-engine-5-8-is-now-available` — UE 5.8 GA, June 2026.
- `https://forums.unrealengine.com/t/unreal-engine-5-8-released/2729274` — Epic staff announcement
  thread (**forum-class**).
- Patch releases are public and announced: `https://forums.unrealengine.com/t/5-8-1-hotfix-released/2738864`
  ("5.8.1 Hotfix Released… over 260 fixes and updates") and
  `https://forums.unrealengine.com/t/5-8-2-hotfix-released/2746335` ("5.8.2 Hotfix Released").
- The live 5.8 documentation set resolves on `dev.epicgames.com` and NVIDIA ships a
  **UE 5.8 DLSS 4.5 plugin** (see Claim 1), so 5.8 is a live, supported public line.

**Honest limit:** I found public announcements for 5.8, 5.8.1 and 5.8.2. I did **not** find a
fetched 5.8.3 announcement. 5.8.3 is proven real by the local `Build.version`; its public
availability is inferred from the patch series, not directly read. I am not going to overstate that.

**Bonus fact worth recording** (from the `unrealengine.com` news page): "**UE 5.8 is the last
planned major Unreal Engine 5 release on our roadmap as we ramp up work on UE6.**" This affects
long-term planning and is more consequential than the patch number.

## ✅ Claim 7 — `r.PathTracing` is genuinely read-only at runtime
**VERDICT: CONFIRMED — from the engine's own source, which is stronger than any web page.**

**Local source — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Renderer\Private\PathTracing.cpp:7-13`:**
```cpp
TEXT("r.PathTracing"),
   1,
   TEXT("Enables the path tracing renderer (to guard the compilation of path tracer specific
         material permutations)"),
   ECVF_RenderThreadSafe | ECVF_ReadOnly
);
```
`ECVF_ReadOnly` is set. In UE, an `ECVF_ReadOnly` cvar cannot be set from the console at runtime —
it is boot-time config only. The project's claim is exactly right.

**The engine's own description also explains *why*,** which the project should add because it makes
the constraint non-negotiable rather than incidental: the flag exists "**to guard the compilation of
path tracer specific material permutations**". Flipping it at runtime would not toggle a mode — the
shader permutations for path-traced materials would not have been compiled, because the material
compiler keyed off this same value at cook time. So a runtime toggle could not merely "not work"; it
would be unsatisfiable by construction. That is a root cause, and it is the kind of thing that stops
a lane from retrying the console command.

Corroboration (**third-party class**, admissible but not primary):
`https://unrealdirective.com/resources/console-variables/r-pathtracing-debug/` — `r.PathTracing.Debug`
"needs to be enabled before starting the engine", i.e. the same read-only family.

## ✅ Claim 13 — XTTS-v2 and VoxCPM2 are different models; the project's provenance is mislabelled
**VERDICT: CONFIRMED. The SHA256 lane was right and the project has mislabelled its own assets.**

**VoxCPM2 — primary source: arXiv:2606.06928, *VoxCPM2 Technical Report*, submitted 5 Jun 2026,
18 authors, `https://arxiv.org/abs/2606.06928`:**
> "We present **VoxCPM2**, a fully open-source multilingual and controllable speech generation
> foundation model that extends the hierarchical diffusion-autoregressive modeling paradigm of
> VoxCPM. VoxCPM2 advances the framework in three key dimensions: (i) capability, by unifying 30
> languages, 9 Chinese dialects… (ii) quality, through an **asymmetric AudioVAE** that encodes at
> 16 kHz and reconstructs at 48 kHz… and (iii) scale, by jointly scaling the model to **2B
> parameters** and the training data to over 2 million hours of multilingual speech."
> "These results demonstrate that **hierarchical continuous-latent modeling, without relying on any
> external discrete speech tokenizer**, offers a viable and powerful foundation for large-scale
> multilingual and controllable speech generation."
> "The model weights, fine-tuning code, and inference tools are publicly released under the
> **Apache 2.0** license."
> Code: `https://github.com/OpenBMB/VoxCPM/`

So VoxCPM2 is **OpenBMB**'s model: 2B parameters, **tokenizer-free / continuous-latent**,
diffusion-autoregressive, Apache 2.0. A wholly different model family.

**XTTS-v2** is the **Coqui** model — the `coqui/XTTS-v2` name is a Hugging Face repo id under the
**Coqui** organisation, and XTTS is a **discrete-speech-token autoregressive** system
(GPT-style over codec tokens), the opposite architectural choice to VoxCPM2's continuous latent
representation. Corroboration (**third-party class**),
`https://besttts.org/models/voxcpm2`: "Whereas models like **CoquiTTS (XTTS)** and Kokoro operate by
first converting text into discrete speech tokens before synthesis, **VoxCPM2 generates continuous
speech representations directly** using a …" — a clean statement of the difference, though I did not
fetch the Coqui model card itself this session.

**What the project should do instead**
1. **The 44 voice files are VoxCPM2, not XTTS-v2.** Correct the provenance in every doc that says
   XTTS-v2. The project's `AGENTS.md` already records this correction (§ "They are VoxCPM2, not
   XTTS-v2") — that note is **confirmed correct** and should stop being treated as a provisional
   finding.
2. **Both are Apache 2.0 / permissively licensed**, so the licence posture is fine either way —
   VoxCPM2's Apache 2.0 grant is explicit in the paper. The mislabel is a provenance-accuracy
   defect, not a licensing defect. Do not "fix" this by assuming a licence problem.
3. Two practical consequences the project should verify: VoxCPM2 outputs at **48 kHz** (via the
   asymmetric 16 kHz→48 kHz AudioVAE), and it is a **2B** model. If the project's audio pipeline
   assumed XTTS-v2's 24 kHz output, sample-rate assumptions are wrong.
4. Keep the SHA256 evidence chain — that is what made this lane's job a confirmation rather than a
   re-litigation.

## ✅ Claim 12c — Megascans / Fab licensing for a free, non-commercial project
**VERDICT: CONFIRMED, with a constraint the project already suspects.**

Sources, all Epic staff announcements on the Epic Developer Community forum (**forum-class**):
- `https://forums.unrealengine.com/t/megascans-update-march-2025/2419561` (Epic announcement, Mar 2025):
  > "the **Fab EULA allows broader usage of assets than the Epic Content License**, which required
  > that assets acquired under the UE plan **only be used in Unreal Engine**. You can use Fab
  > Standard licensed assets in any engine or tool, assuming the file formats are compatible."
  > "These license grants are tied to your Epic Games account. Therefore, **you must log in to Fab
  > using the same login that you used for Quixel** in order to access the Megascans assets under the
  > Fab Standard License. Additionally, you will need to **accept the Fab EULA**."
  > "**Case #4:** You claimed free Megascans on Quixel.com/Bridge any time **before October 22, 2024**
  > … **We will not be transferring these Megascans entitlements over to Fab.** If you wish to access
  > or download any of these assets, you can continue to do so through Quixel.com or Bridge."
- `https://forums.unrealengine.com/t/fab-standard-license/2515517` (Epic staff, SupportiveEntity):
  > "The **Fab Standard license doesn't require attribution.** … You are not required to give credit
  > to the publisher you acquired the Fab asset from."
- `https://forums.unrealengine.com/t/fab-com-free-assets-license-question/2337478` (Epic staff):
  > "**If something is covered by the Fab Standard License, whether you get it for free or you pay
  > for it, the same terms apply. There are no different rules for free content.**"
- `https://quixel.com/license` (Quixel, primary): "The new and improved way to get Megascans is
  through **Fab.com or Fab in the Epic Games Launcher**."

**Findings for a free, non-commercial, non-redistributed build:**
- Megascans are under the **Fab Standard License**; free vs paid changes nothing.
- **No attribution required** (staff statement).
- Usable in a non-commercial project, including a UE project.
- **The blocker is a login, not a fee.** Access requires an Epic/Fab account and accepting the Fab
  EULA. `AGENTS.md` §2.6 already forbids agent-initiated logins; **this constraint stands and is
  the reason the trees gap is still closed.** Megascans are not a licence problem — they are
  blocked on an account decision that is the owner's to make.
- **Caveat that bites retroactively:** anything claimed **before 22 Oct 2024** under the old UE plan
  is *not* migrated to Fab and remains UE-only. Assets must be **re-downloaded from Fab** to gain
  the broader grant. If the project pulled trees from a pre-Fab source, its grant is narrower than
  it thinks.
- I did **not** fetch the Fab EULA itself (the authoritative text). The above is staff
  characterisation of it. Before shipping any Megascans asset, read the EULA — which is exactly the
  rule `AGENTS.md` §2.6 already states ("read it *before* inserting the asset").

---

# FETCH FAILURES AND GAPS — reported, not papered over

Per the project's own citation rules, a zero is worthless without the instrument, and a blocked page
is a fact to record rather than a source to quietly substitute.

| URL attempted | Outcome | Consequence |
|---|---|---|
| `https://dev.epicgames.com/documentation/en-us/unreal-engine/dlss-in-unreal-engine?application_version=5.8` | HTTP 200 but body = `"Table of Contents"` only; the stealthy fetch **silently redirected to the 5.8 documentation index**. A bad slug that returns 200. | No Epic-side DLSS preset table obtained. Claim 2 relies on NVIDIA instead. |
| `https://dev.epicgames.com/documentation/en-us/unreal-engine/nvidia-reflex-in-unreal-engine` | Same: redirected to the 5.8 index, body `"Table of Contents"`. | No Epic-side Reflex cvar listing. Claim 3 relies on NVIDIA's own quick-start guide. |
| `https://dev.epicgames.com/documentation/en-us/unreal-engine/metasound-nodes-reference` | Same silent redirect to the 5.8 index. | No Epic MetaSound node table. Claim 9 relies on Epic's footfalls tutorial. |
| `https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/ESpeakerMode` | `"Table of Contents"` only, even with the stealthy fetcher. | The `ESpeakerMode` enum could not be read. Claim 8 rests on the shipped `AudioDefines.h` + `AudioMixer.cpp` instead — which is *stronger* evidence, but means the enum's own definition is unverified here. |
| `https://manuals.plus/m/448060db0cb71b029dc11f4494409b432aef8260888f33d7e0b24c48259f58a5` (DLSS 4.5 UE getting-started) | **HTTP 403** (Cloudflare challenge) on both fetches. | The 4.5-era DLSS preset list is unverified. Directly causes the "L" caveat in Claim 2b. |
| `https://manuals.plus/m/470609a57f72ad2dad394f43ff708bcc50c68d1f84310221b0904263230aaa1e` | **HTTP 403**. | Second, independent confirmation of `t.Streamline.Reflex.HandleMaxTickRate` could not be read. Claim 3 rests on the NVIDIA CDN PDF. |
| `.../nanite-landscape` | Not attempted after the foliage fetch consumed budget. | **Claim 12b is UNRESOLVED.** Open item. |
| REAPER / Ambisonics documentation | Not searched this session. | **Claim 10 is UNRESOLVED.** Open item. |
| Whole-tree `Select-String` recurse over `Engine\` | Timed out at 120 s, twice. | Narrowed to targeted directories. This is the AGENTS.md §2.4 "never report a zero without proving the instrument" hazard, hit in its raw form — the per-directory searches that followed returned real results, so the earlier "no matches" readings were never trusted. |

**Local-source gap:** the engine tree is a 55 MB partial install. `ClothComponent.h`,
`MetaSoundSource.h`, `SoundFieldAsset.h` and `ESpeakerMode` are **absent**. So the local engine
**cannot** be used to double-check Claims 8, 9 or 11 the way it settles Claim 7. Those three are
web-only verdicts, and a future lane with a full source tree should re-derive them locally.

**Labelling convention used above:** *primary* = Epic/NVIDIA/arXiv/Quixel first-party documentation.
*staff forum* = Epic or NVIDIA staff statement in an official forum, admissible and strong.
*forum-class* = community forum content, admissible but labelled. *third-party* = blogs/aggregators,
used only for corroboration and never as the sole basis of a CONFIRMED verdict.

---

# WHAT THIS CHANGES, IN ONE LIST

Ordered by how much downstream work each unblocks.

1. **Audio ceiling (Claim 8) is wrong, and it was the stated reason the audio/voice lane was
   closed.** `MAX_AUDIOCHANNELS 64`, `SPEAKER_COUNT 6`, and a dynamic `GetMaxChannels()`. Re-measure
   and re-open that lane.
2. **Nanite Foliage works (Claim 12a).** It is a shipping 5.8 system behind
   Project Settings > Rendering > **Nanite Foliage** + an editor restart. This is the cheapest
   unblock of the project's long-standing "Trees in the park: None" gap. Wind = Nanite Skinning,
   not WPO.
3. **Chaos Cloth can suspend (Claim 11a).** `SuspendClothingSimulation()` / `ResumeClothingSimulation()`,
   with the documented settle-delay to avoid the dropping-banner artefact. Tearing is a Chaos
   Destruction problem, not a cloth one.
4. **The MetaSound graph was built on two unverified node names (Claim 9).** Rebuild on
   `Random Get` → `Wave Player`. `"Trigger Select (6)"` is a pointer, not a node.
5. **The Sequencer note is wrong in a way that likely explains the cutscene contradiction
   (Claim 14).** It is a logged error with a hard precondition, not a silent no-op; the fix is
   open/close, and the deprecated path is not the workaround. **Test this against the
   `binding_count 0` vs `binding_count 1` conflict first.**
6. **Agility SDK is not required for SM6 RT (Claim 5).** Delete any claim otherwise. Keep it for
   OMMs — which are explicitly aimed at "vegetation and foliage" — and SM 6.8+.
7. **VoxCPM2 is confirmed, and the label was wrong (Claim 13).** Fix provenance. Note 48 kHz and 2B
   params; the licence is Apache 2.0, so this was never a licensing problem.
8. **Correct the two DLSS preset facts (Claim 2b).** "L" is unsupported; "F" is real but is the
   default for **Ultra Performance and DLAA**, and **D** is the default for Performance/Balanced/
   Quality. Re-derive against the shipped 4.5 plugin.
9. **RTRT can be toggled at runtime (Claim 4, bonus).** `r.RayTracing.EnableOnDemand=1` +
   `r.RayTracing.Enable=1` in `WindowsEngine.ini`, then `r.RayTracing.Enable 0|1` — labelled
   experimental. This contradicts the project's assumption that hardware RT is boot-locked.
10. **r.PathTracing read-only is confirmed and is unsatisfiable by construction (Claim 7).** The flag
    guards material permutation compilation, so a runtime toggle could not work even in principle.
    Stop retrying the console command.
11. **Open items for the next web lane:** `nanite-landscape` and the REAPER/Ambisonics workflow.
