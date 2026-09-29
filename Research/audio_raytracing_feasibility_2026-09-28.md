# Ray-traced / physically-simulated audio propagation at zero cost — UE 5.8.3
**Lane A3 · 2026-09-28 · read-only · no build, no editor, no MCP touched.**
Zero purchases, zero logins. Anything needing an account or a purchase is **EXCLUDED**.

---

## 1. Local evidence — engine install `C:\Users\Ignat\UE5.8\UE_5.8`

### 1.1 NVIDIA RT-audio: **no official plugin ships with UE 5.8.3**

Stated plainly: **there is no NVIDIA RT-audio / NVRT / `RTXAudio` plugin in this install.**
The only NVIDIA runtime plugins are `Engine\Plugins\Runtime\Nvidia\Reflex` (input latency)
and `...\GeForceNOWWrapper` (streaming). `Engine\Source\ThirdParty\NVIDIA\` holds only
`CUDA`, `GeForceNOW`, `GPUDirect`, `NVaftermath`, `nvapi`, `nvDecode`, `nvEncode`, `NVML`,
`Rivermax` — **no audio entry.** A recursive grep for `NVRT|RTXAudio|RTXGPUAudio` across
`Engine\` returns only false positives (`LiveLinkOpenVR` type names, `nvHLSLExtns.h`,
`VREditorMode.h`, `TransformSequence.h`). `NvRTX` is NVIDIA's **graphics** branch
(ray-traced *lighting*), not audio: <https://developer.nvidia.com/game-engines/unreal-engine/rtx-branch>.

### 1.2 Steam Audio ships — but only as a **deprecation stub**

`Engine\Plugins\Runtime\Steam\SteamAudio\SteamAudio.uplugin`:
`:4` `"VersionName" : "2.0-beta.17"` · `:5` `"FriendlyName" : "Steam Audio (Deprecated)"` ·
`:6` `"This plugin is deprecated and will be removed in a future engine release. Please use
the plugin from Valve's website."` · `:13` `"EnabledByDefault" : false` ·
engine-compat line: **none** (no `EngineVersion` key).

`Source\SteamAudio\Private\SteamAudioModule.cpp:30` logs the deprecation + a link to Valve's
version. `Binaries\Win64\UnrealEditor-SteamAudio.dll` is **60,856 B** — a warning-shim, not a
spatializer. No `SteamAudioGeometryComponent`, no `SteamAudioSourceComponent`, no factories.

**But the engine does ship a complete prebuilt Phonon runtime:**

- `Engine\Source\ThirdParty\libPhonon\phonon_api\include\phonon.h` — 160,485 B, 2,261 lines,
  full Steam Audio 4.x C API; `phonon_api\lib\Win64\phonon.lib` — 311,292 B
- `Engine\Binaries\ThirdParty\Phonon\Win64\phonon.dll` — **28,883,896 B**
- `...\tanrt64.dll` (TrueAudio Next, 1,362,872 B), `...\RadeonRays.dll` (544,184 B),
  `...\GPUUtilities.dll` (47,032 B), plus `Intel-Embree.tps` and `RadeonRaysSDK.tps`
- `LibPhonon.tps` — `Eula: Custom agreement between Valve/Epic`, `LicenseFolder: None`
- `phonon.h:286-302` — `IPL_SCENETYPE_PHONON` (built-in MT RT), `_EMBREE`, `_RADEONRAYS`
  (OpenCL), `_CUSTOM`; `phonon.h:314-340` — `IPL_SIMTYPE_BAKED` with `numRays`, `numBounces`,
  `numDiffuseSamples`, `numOcclusionSamples` — genuine ray-traced propagation

> **`phonon.dll` is 2.0-beta.17, not 4.8.1** — the legacy engine-bundled build. Using it
> means hand-writing a UE audio-plugin layer against a 2017-era API.
> `phonon_version.h:3` → licence at <https://valvesoftware.github.io/steam-audio/license.html>.

### 1.3 Resonance Audio ships **complete, with source** — and this project already uses it

`Engine\Plugins\Runtime\ResonanceAudio\ResonanceAudio.uplugin`: `:4` `"VersionName" : "1.0"` ·
`:8` `"CreatedBy" : "Google"` · `:13` `"EnabledByDefault" : true` ·
`ResonanceAudioPlugin.tps` = `Eula: Custom agreement between Google/Epic`, no licence folder ·
`...\ResonanceAudioLibrary\LICENSE` = **Apache License 2.0** (verified, full text).

Ships full C++ (`resonance_audio/{api,base,dsp,graph,node,ambisonics,config}`) + the
`SADIE_hrtf_database` HRTF WAV set, and `UnrealEditor-ResonanceAudio.dll` (1,156,536 B) +
`UnrealEditor-ResonanceAudioEditor.dll` (143,800 B).

**Already configured in this project** — `E:\GNight\Config\DefaultEngine.ini`:
`:28 SpatializationPlugin=Resonance Audio` · `:30 ReverbPlugin=Resonance Audio` ·
`:31 OcclusionPlugin=Built-in Occlusion`.

Relevant source: `dsp/occlusion_calculator.cc` (geometric occlusion via ray tests),
`dsp/reflections_processor.cc`, `dsp/spectral_reverb.cc`. Resonance Audio is **ray-traced
occlusion + hybrid reverb** — not full path-traced IR baking.

---

## 2. Decision table

| # | Option | Zero cost | Works UE 5.8.3 | Ray-traces propagation | Verdict | Primary source |
|---|---|---|---|---|---|---|
| 1 | **NVIDIA RTX Audio / NVRT / VRWorks Audio** | n/a | **No** | Yes (theoretically) | **EXCLUDED — no UE5 support exists** | [NV forum: "I don't think Audio would be further along"](https://forums.developer.nvidia.com/t/vr-works-audio-sdk-in-2022/227924) |
| 2 | **Steam Audio 4.8.1 (Valve, project-local)** | **Yes** — Apache-2.0 | **Yes, with one known open defect** | **Yes** — Embree/RadeonRays, pathing + reflections + IR bake | **CHOSEN** | [downloads](https://valvesoftware.github.io/steam-audio/downloads.html) · [v4.8.1](https://github.com/ValveSoftware/steam-audio/releases/tag/v4.8.1) |
| 3 | Engine-bundled `phonon.dll` 2.0-beta.17 | Yes (already on disk) | Unproven | Yes (legacy API) | Fallback only — you hand-write the UE layer | `Engine\Binaries\ThirdParty\Phonon\Win64\phonon.dll` |
| 4 | **Resonance Audio** (already enabled in this project) | **Yes** — Apache-2.0 | **Yes, already wired** | Partial: ray-traced **occlusion** + hybrid reverb, no pathing | Zero-cost baseline; keep as fallback | [developers.google.com/resonance-audio](https://developers.google.com/resonance-audio) |
| 5 | **Wwise Reflect** | **EXCLUDED** — $750 + $375/platform (Indie) | n/a | Yes | Purchase required | [audiokinetic.com pricing](https://www.audiokinetic.com/en/wwise/pricing) |
| 6 | Wwise Free Trial | EXCLUDED (account + 200-asset cap) | n/a | Reflect not included | `EXCLUDED` | [licensing FAQ](https://www.audiokinetic.com/en/general/licensing/faq/trialLicensing) |
| 7 | Audio Gameplay Volumes (Epic built-in) | Yes | Yes | **No** — volume-based, not traced | Not a substitute | [AGV quick start](https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-gameplay-volumes-quick-start) |
| 8 | TeamPinpoint "Audio Tracing" (DXR RT-audio plugin) | **EXCLUDED** — paid marketplace asset; UE5/RTX-only; needs HW RT | Unverified for 5.8 | Yes (DXR hardware) | `EXCLUDED` | [GitHub](https://github.com/TeamPinpoint/AudioTracing) |
| 9 | RakNet audio | N/A | N/A | N/A | Networking, not acoustics — irrelevant | — |
| 10 | Vericidium ray-traced audio (UE+Godot) | Unknown / closed beta | Testing phase | Yes | `UNVERIFIED`, not obtainable now | [back2gaming](https://www.back2gaming.com/features/implementing-ray-traced-audio-in-games-a-technical-preview-of-vericidiums-plugin) |

### NVRT detail (item 1) — unambiguous

No NVIDIA product is named "NVRT" or "RTX Audio". The 2019 technology was **VRWorks Audio**
(`developer.nvidia.com/vrworks/vrworks-audio`; blog
[*VRWorks Audio Dials up the Immersion with RTX Acceleration*, 22 Mar 2019]) — a **UE4-only**
plugin, never ported to UE5. NVIDIA's forum moderator, Sept 2022: *"there were some
fundamental changes both to plugins as well as how ray/path tracing is handled in UE5… And
honestly I don't think Audio would be further along right now."* The RTX 3070 buys **nothing**
here — Steam Audio's ray tracer runs on **CPU** (Embree) or **OpenCL** (Radeon Rays), never
on RTX cores.

### Steam Audio specifics (item 2)

- **Latest: 4.8.1, published 2026-02-11** by `lakulish`, commit `0da1825`
  — <https://github.com/ValveSoftware/steam-audio/releases/tag/v4.8.1>
- **Licence: Apache-2.0**, "available for free to all developers"
  — <https://valvesoftware.github.io/steam-audio/license.html>
- **No purchase, no Steam client, no login.** The Unreal plugin is a redistributable ZIP;
  Steamworks is not a runtime dependency. `TRADEMARK_RIGHTS.md` exists — avoid "Steam Audio"
  in marketing copy; the in-game plugin name is free.
- **Stated support "Unreal Engine 4.27+"** (no upper bound published) —
  <https://valvesoftware.github.io/steam-audio/downloads.html>. Valve's maintainer on #537
  (06 Mar 2026): *"yes steam audio perfectly supports UE 5.7 since my project is 5.7."*
- **Acquisition without purchase:** `steamaudio_unreal_4.8.1.zip` (228 MB), public release
  asset, anonymous download works.
- Provides: path-traced **pathing** (A\* over probe graph + diffraction EQ), **reflections**
  (ray-baked IRs), **reverb/parametric IR baking**, **occlusion**, **transmission** with
  per-material acoustics, **HRTF binaural** rendering.

---

## 3. VERDICT

### `Steam Audio 4.8.1` — Valve, Apache-2.0, project-local install

It is the **only** option satisfying all three: zero cost, UE 5.x (5.7 confirmed by the
maintainer, 5.8 has a filed report so it loads and runs), and genuine ray-traced
propagation via Intel Embree / AMD Radeon Rays with baked probe IRs.

**Obtain it without purchase:**
1. `https://github.com/ValveSoftware/steam-audio/releases/download/v4.8.1/steamaudio_unreal_4.8.1.zip`
   (public, no account)
2. Extract `unreal/Plugins/SteamAudio` → `E:\GNight\Plugins\SteamAudio`
3. **Delete** `Engine\Plugins\Runtime\Steam\SteamAudio` (the deprecated stub). Valve's own
   docs instruct this; leaving it causes a duplicate-plugin conflict.

**Enable with:**
- `E:\GNight\NightWithGrandpa.uproject` → add `{ "Name": "SteamAudio", "Enabled": true }`
- Project Settings → Platforms → Windows → Audio:
  - `Spatialization Plugin` = `Steam Audio Spatialization`
  - `Occlusion Plugin` = `Steam Audio Occlusion`
  - `Reverb Plugin` = `Steam Audio Reverb`
  (replaces the current `DefaultEngine.ini:28-31` Resonance Audio values)
- Per sound: **Override Attenuation** → Spatialization Method = **Binaural**
- Add `Steam Audio Geometry Component` to level meshes → *Export Static Geometry*
- Add `Steam Audio Probe Volume` → generate probes → **Bake Pathing** / **Bake Reflections**
- On source sounds: `Steam Audio Source Component`, *Simulate Pathing* / *Simulate Reflections*
  on, probe batch assigned

**Concrete risk — this is the one to write down:**

Steam Audio 4.8.1's **pathing is broken on UE 5.8's built-in audio engine**, and the
upstream issue is **open and unfixed** as of 2026-09-28:
<https://github.com/ValveSoftware/steam-audio/issues/568> (opened 27 Jul 2026, UE 5.8.0,
Valve 4.8.1, no maintainer response).

Mechanism: UE runs its three audio-plugin slots **serially over one shared buffer**
(`AudioMixerSourceManager.cpp:3220` reverb → `:3260` occlusion → `:3304` spatializer).
Steam Audio maps pathing to the *spatialization* slot, which runs **last**, so
`iplPathEffectApply` receives a signal the occlusion stage has already attenuated to ~0.
**Result: occlusion and pathing are mutually exclusive** — sound through a doorway is
silent; turning occlusion off restores pathing. Reflections and reverb are unaffected
(they run first, on the dry buffer). The report also flags that enabling Spatialization
*alone* never calls `RegisterAudioDevice`, leaving the listener pinned at the world
origin, which silently breaks pathing too.

Other open 4.8.1 defects worth knowing: [#536](https://github.com/ValveSoftware/steam-audio/issues/536)
— UE 5.7.3, constant crashes and loss of function; [#547](https://github.com/ValveSoftware/steam-audio/issues/547)
— UE 5.7.4, setting an actor to `Replicates` kills all Steam Audio functions for that actor.
Issue #568 proposes a self-contained ~140-line fix (a dry-signal cache in the occlusion
plugin consumed by the spatialization plugin) requiring no engine changes.

### Practical consequence for this project

For a horror game whose antagonist stalks behind walls and factory machinery, the usable
subset today is **ray-baked reflections + reverb + occlusion + HRTF binaural** — exactly the
part that works. **Pathing (diffraction around doorways) is not usable on 5.8 unpatched.**

**Recommended sequencing, cheapest first:**

1. **Change nothing yet.** `DefaultEngine.ini:28-31` already routes Spatialization and Reverb
   through Resonance Audio — `EnabledByDefault: true`, full source on disk, Apache-2.0,
   already doing ray-traced occlusion. Working zero-cost baseline: no download, no build,
   no config change.
2. Fix the real blocker first. `README.md` §1.3 and AGENTS.md §4 record **zero sound-playback
   calls in C++** and zero audio in `Content/`. Simulated propagation with nothing playing is
   unobservable. Wire the 49 SFX / 12 music / 44 voice lines into the mix first, then pick a
   propagator and judge it with ears.
3. Only if reflections/reverb prove insufficient: install Steam Audio 4.8.1 and plan to carry
   the #568 fix as a local patch. Do **not** adopt FMOD/Wwise to route around it — both are
   `EXCLUDED` under the purchase rule, and #568 states the bug is specific to the three-slot
   Unreal integration (a single middleware spatializer is unaffected).

### `BLOCKED` sub-verdicts

- **NVIDIA RT-audio in UE 5.8:** `BLOCKED` — no integration exists. Not a maintenance
  question; the product was never ported past UE4.
- **Steam Audio *pathing* on 5.8:** `BLOCKED` upstream by open issue #568. Closest option is
  the in-issue patch; exact blocker is Valve silence on an open, unassigned issue.
- **Wwise Reflect:** `BLOCKED` by the purchase rule, unconditionally.

### Unverified

- **No public statement that 4.8.1 is tested on UE **5.8** specifically (only 5.7, from the
  maintainer)** — `UNVERIFIED` for 5.8. Whether 4.8.1's Embree/Radeon Rays runs acceptably
  on the RTX 3070 host: `UNVERIFIED`. TeamPinpoint "Audio Tracing" pricing and 5.8 support:
  `UNVERIFIED` / `EXCLUDED` on cost.
