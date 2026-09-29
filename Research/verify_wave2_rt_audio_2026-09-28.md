# Wave 2 — RT-Audio Verification (Lane W3)

**Date:** 2026-09-28 · **Engine:** `C:\Users\Ignat\UE5.8\UE_5.8` · **GPU:** RTX 3070 (Ampere) · **OS:** Win11 25H2
**Constraint:** zero purchase, zero login. No editor, no UBT, no MCP used in this lane.
Method: local engine source read + vendor/primary web sources. Snippets never counted.

---

## C11 — NVIDIA RT-audio does not exist for UE 5 → **CONFIRMED** (stronger than claimed)

Local evidence, all three sub-claims verified on disk:

| Check | Result |
|---|---|
| `Engine\Plugins\Runtime\Nvidia\` | `GeForceNOWWrapper`, `Reflex` only ✓ |
| `Engine\Source\ThirdParty\NVIDIA\` | CUDA, GeForceNOW, GPUDirect, NVaftermath, nvapi, nvDecode, nvEncode, NVML, Rivermax — **no audio entry** ✓ |
| `grep NVRT\|RTXAudio` over `Engine\` | only `LiveLinkOpenVRTypes.generated.h` (OpenVR type names) — a false positive ✓ |

**Current 2026 state — worse than "never ported":** the canonical VRWorks Audio product URL
`https://developer.nvidia.com/vrworks/vrworks-audio` **redirects to `https://developer.nvidia.com/topics/ai/xr/vrworks`,
a graphics-only page** listing VRS, VRSS, VR-SLI, Vulkan XR Multi-GPU, MVR, Direct Mode, DSC. There is
**no Audio section at all**. NVIDIA has de-listed audio from VRWorks. The 2019 blog post survives as an
archive artifact only (`https://developer.nvidia.com/blog/vrworks-audio-dials-up-the-immersion-with-rtx-acceleration/`,
dated Mar 22 2019, still serving, describing SDK 2.0 / OptiX 6.0 / "Professional Compute" preset).

No NVIDIA audio SDK, plugin, or announcement from 2019→2026 was found. No successor to VRWorks Audio exists.
The claim is **not stale** — there is nothing to be stale about.

- `UNVERIFIABLE`: the "2022 NVIDIA forum moderator said *I don't think Audio would be further along right now*"
  quote. Reddit returned HTTP 403 and two DuckDuckGo queries hit bot detection. I could not retrieve a
  primary source. Do not cite it. (A corroborating r/unrealengine thread,
  `https://www.reddit.com/r/unrealengine/comments/12z21vi/does_anyone_know_the_status_of_the_raytraced/`,
  exists and asks the same question, but I could not read it.)

---

## C12 — RTX 3070 buys nothing for Steam Audio → **CONFIRMED**, but the stated reason is wrong

The claim's framing ("Embree or OpenCL, never RTX") is *directionally* right and *mechanistically* wrong.
The primary source is decisive: Steam Audio 4.x has exactly **four** ray-tracing backends, enumerated in
`enum IPLSceneType` (`https://valvesoftware.github.io/steam-audio/doc/capi/scene.html`):

| `IPLSceneType` | Verbatim description | Hardware |
|---|---|---|
| `DEFAULT` | "Steam Audio's built-in ray tracer. Supports multi-threading. Runs on all platforms…" | CPU |
| `EMBREE` | "The Intel Embree ray tracer… requires Windows, Linux, or macOS, and a 32-bit x86 or 64-bit x86_64 CPU." | CPU (x86) |
| `RADEONRAYS` | "The AMD Radeon Rays ray tracer. This is an OpenCL implementation, and can use either the CPU or **any GPU that supports OpenCL 1.2 or later**." | CPU or OpenCL GPU |
| `CUSTOM` | "Allows you to specify callbacks to your own ray tracer." | caller-defined |

**There is no OptiX, DXR, Vulkan-RT, or NVAPI backend.** The accurate statement is not "RTX is bypassed in
favour of OpenCL" — there is no hardware-ray-tracing path in Steam Audio at all. OpenCL on NVIDIA dispatches
to CUDA compute, not RT cores, and the vendor names the backend after AMD.

Conclusion holds and is stronger: the RTX 3070's ray-tracing cores are **entirely idle** for Steam Audio.
The 3070's only possible contribution is as an OpenCL compute device under `RADEONRAYS`, which is a
CUDA-core path, not an RT-core path.

---

## C13 — Steam Audio 4.8.1 is the only zero-cost RT propagation path → **CONFIRMED**, with 3 corrections

Verified against the GitHub API (authoritative, not the rendered page):

| Sub-claim | Verdict | Evidence |
|---|---|---|
| Latest UE plugin version is 4.8.1 | ✓ | `releases/latest` → `tag_name: v4.8.1` |
| Release date 2026-02-11 | ✓ | `published_at: 2026-02-11T18:43:55Z` |
| Apache-2.0 | ✓ | repo `license.spdx_id: "Apache-2.0"` |
| Open download, no login/Steam | ✓ | `browser_download_url` is a public GitHub asset; `download_count: 1290` |
| `steamaudio_unreal_4.8.1.zip` 228 MB | ✓ w/ unit note | size `239,476,630` bytes = **228.4 MiB** (239.5 MB decimal). "228 MB" is correct in MiB. |
| Supports UE 5.x | ✓ nominally | README: "Steam Audio supports Unity 2017.3+, **Unreal Engine 4.27+**, FMOD Studio 2.0+, and Wwise 2023.1+." |
| Maintainer states project is on 5.7 | **`UNVERIFIABLE`** | No such statement found in README or the UE doc tree. The official statement is the open-ended `4.27+`. Do not repeat the 5.7 figure. |

**Correction 1 — the 4.8.1 UE plugin is a no-op release.** The release body reads, verbatim:
`### Steam Audio Unreal Engine Plugin 4.8.1` → `No changes.` Every change in 4.8.1 is SDK, Unity, FMOD or Wwise.
UE 5.8 receives **zero** targeted work.

**Correction 2 — the project is in maintenance limbo.** `pushed_at: 2026-03-25T17:13:21Z`; the most recent
commit on `master` is `480dd64` "Fix ambisonic conversion; (#544)", dated 2026-03-25. As of 2026-09-28 that is
**one commit in six months**, `open_issues_count: 111`, and the last three commits are by community accounts
(`bjornbytes`, `IRSMsoso`), not Valve staff. The maintainer who shipped 4.8.1 (`lakulish`) has not committed
since February.

**Correction 3 — "only path" is true today and fragile by design.** The only genuine ray-traced propagation
available at zero cost, but it is carried by a repo with a 6-month cadence, an unanswered UE 5.8 blocker, and
a 4.8.1 UE plugin that shipped no changes.

---

## C14 — Issue #568 open; pathing and occlusion mutually exclusive → **CONFIRMED** (mechanism independently re-derived)

### 14a. Issue state — GitHub API, current

`https://api.github.com/repos/ValveSoftware/steam-audio/issues/568`

```
"state": "open"          "comments": 0        "labels": []
"assignees": []          "closed_at": null    "milestone": null
"created_at": "2026-07-27T18:26:40Z"          "reactions": { "total_count": 0 }
"author_association": "NONE"                  "user": "chefsvgames-star"
```

**Zero comments. Zero reactions. No assignee, no labels, no milestone, no linked branch or PR.** The claim
("OPEN, unassigned, with no maintainer reply") is exactly right. It is **not** refuted, and **not** fixed.

### 14b. The serial-processing claim — verified from local 5.8.3 source, not from the issue

`Engine\Source\Runtime\AudioMixer\Private\AudioMixerSourceManager.cpp` (4696 lines). Every cited line is
exact. What each site is:

| Line | Code | What it is |
|---|---|---|
| **3210** | `float* PostDistanceAttenBufferPtr = SourceInfo.SourceBuffer.GetData();` | **The crux.** This pointer *aliases* `SourceBuffer` — it is not a separate allocation. |
| 3220 | `AudioPluginInputData.AudioBuffer = &SourceInfo.SourceBuffer;` | reverb slot binds the shared buffer |
| 3227 | `MixerDevice->ReverbPluginInterface->ProcessSourceAudio(...)` | `IAudioReverb` — runs **1st**, on dry audio |
| 3252 | `AudioPluginInputData.AudioBuffer = &SourceInfo.SourceBuffer;` | occlusion slot binds the same buffer |
| **3260** | `MixerDevice->OcclusionInterface->ProcessAudio(...)` | `IAudioOcclusion` — runs **2nd**, still dry |
| 3266/3268 | `Audio::ArraySum(ReverbPluginOutputBufferView, AudioPluginOutputDataView, PostDistanceAttenBufferView)` | reverb output summed in |
| 3270/3272 | `FMemory::Memcpy(PostDistanceAttenBufferPtr, ...)` | else-branch: occlusion output **written back into `SourceBuffer`** via the aliasing pointer |
| 3290 | `AudioPluginInputData.AudioBuffer = &SourceInfo.SourceBuffer;` | spatializer binds the same buffer |
| **3304** | `SpatialInterfaceInfo.SpatializationPlugin->ProcessAudio(...)` | `IAudioSpatialization` — runs **3rd**, on **post-occlusion** audio |

**Verdict: one shared buffer, mutated in place, three times, strictly serially.** The engine-side
precondition of the issue is confirmed by my own reading of 5.8.3 — I did not take it on trust. Because
line 3210 aliases, and 3272 memcpy's through the alias, there is exactly one `float*` of audio by the time
3304 runs. A plugin in slot 3 structurally cannot see pre-occlusion audio.

### 14c. Adversarial caveats — read before planning

1. **The issue body is AI-generated and its author says so.** First line: *"NOTE: This was written with
   Claude Opus 5. I'm not an audio guy by any means…"* `author_association: "NONE"`, 0 reactions, 0 comments.
   The *engine* analysis is sound and I have independently reproduced it. The *Steam Audio* half — that
   `FSteamAudioSpatializationPlugin::ProcessAudio` builds its pathing send from that already-occluded
   `InBuffer` — I have **not** verified; the plugin is not installed on this machine. Treat the
   `SteamAudioSpatialization.cpp` snippet as **unverified reasoning**, not fact.
2. **"Mutually exclusive" is imprecise and understates the fix.** This is not a designed constraint; it is an
   ordering accident. The issue's own "tell" proves it: *turn Apply Occlusion off and pathing becomes clearly
   audible*. Pathing and occlusion are not mutually exclusive features — **occlusion silently destroys
   pathing when both are on**, and occlusion-off is a working, zero-cost workaround. That reframes the risk
   from "feature unavailable" to "feature available but self-defeating by default."
3. The claim's own note that reflections/reverb are unaffected is **correct**, and the reason is structural:
   reverb runs first (3227) on dry audio. Steam Audio's split is direct→occlusion, reflections→reverb,
   pathing→spatialization, so only the third slot is poisoned.

---

## C15 — Wwise Reflect costs $750 + $375/platform → **CONFIRMED to the dollar**

`https://www.audiokinetic.com/en/wwise/pricing/for-games/` → "Audiokinetic Premium Plug-ins", **Reflect** row:

| Tier | First platform | Extra platforms (each) |
|---|---|---|
| **Indie (Level A)** | **$750** | **$375** |
| Pro (Level B) | $2,500 | $1,250 |
| Premium (Level C) | $6,000 | $3,000 |
| Platinum | Included | Included |

The claim's figures are exact for the Indie tier. Exclusion stands.

**Context the claim omits, and it matters:** the **Wwise core Indie license is now `Free`** (first platform
Free, extra platforms Free, budget ceiling $250K) — see the Wwise Core License table on the same page. So the
barrier is **not** Wwise; it is specifically the paid **Reflect** add-on. Any plan that routes around
Reflect but keeps Wwise is not automatically excluded on licence grounds — which makes Reflect the single
narrowest gate, and the most expensive thing to give up.

**Also found (adversarial, not in the claim):** the same page lists 3rd-party plug-in **REV 2 (NVIDIA) as
`Free` at every tier, first platform and extra platforms** — while `REV Content Authoring Tool` is $1,500+.
A genuinely ray-traced solution therefore exists at zero *plug-in* cost, but it is gated behind the Wwise
host and a paid authoring tool, and REV is a closed, early-access NVIDIA product. Not viable under the
zero-login constraint.

---

## C16 — Resonance is "ray-traced occlusion" → **PARTIALLY REFUTED. "Ray-traced" is an overstatement.**

Zero-cost baseline sub-claims all verified locally in
`Engine\Plugins\Runtime\ResonanceAudio\ResonanceAudio.uplugin`: `"CreatedBy": "Google"`,
`"EnabledByDefault": true`, `"MarketplaceURL": ""`, `"IsBetaVersion": true`, Apache-2.0 headers on the
sources. It is bundled, free, and enabled. That part is true.

**But it does not ray-trace anything.** The two files that prove it:

**Proof 1 — `resonance_audio/dsp/occlusion_calculator.cc` is 52 lines, and this is the entire
"occlusion":**
```cpp
float CalculateOcclusionFilterCoefficient(float directivity, float occlusion_intensity) {
  DCHECK_GE(occlusion_intensity, 0.0f);
  const float occlusion_factor = 1.0f / IntegerPow(occlusion_intensity + 1.0f, 4);
  return std::max(0.0f, 1.0f - directivity * occlusion_factor);
}
```
A scalar power-curve gain applied to a scalar `occlusion_intensity` derived from partial-volume overlap
elsewhere. **No ray, no ray cast, no intersection query, no scene traversal.** The word "calculator" in the
filename is doing all the work; the claim read the filename and stopped.

**Proof 2 — `resonance_audio/dsp/shoe_box_room.cc` → `ComputeReflections()` is a 6-wall AABB, first-order,
listener-centric, coefficient-driven**, and its own comment admits the geometry is not physically derived:
```cpp
// Since all the sources are 'attached' to the listener in the computation
// of reflections, the distance travelled is arbitrary.
```
Reflections are computed from a **shoebox the game declares**, per-wall coefficients supplied from
`reflection_properties.coefficients`, and are not traced against real scene geometry. `reflections_processor.cc`
then convolves that fixed 6-channel first-order ambisonic set.

**Negative control:** the entire `resonance_audio/dsp/` directory contains **no** `scatter*`, `diffract*`, or
`*path*` source file. Resonance Audio implements **no diffraction and no path tracing** at all.

**What is true:** `spectral_reverb.cc` exists — the hybrid reverb claim is correct.

**Honest characterisation:** *geometric, game-supplied shoebox early reflections + hybrid spectral reverb +
parametric scalar occlusion filter.* Calling it "ray-traced occlusion" is an **overstatement and should be
struck from any plan document.** It remains a legitimate zero-cost baseline for reverb and coarse occlusion —
just not for propagation physics.

*Note: the vendor's own doc site `developers.google.com/resonance-audio` is now a GitHub Pages stub (404), and
`resonance-audio.github.io` serves an empty site — corroborating that the project is unmaintained. Local
engine source is the strongest available evidence here, and it is unambiguous.*

---

## Decision table — zero-cost propagation, ranked

| # | Path | Cost | Real fidelity | Blocking risk | Rank |
|---|---|---|---|---|---|
| **1** | **Steam Audio 4.8.1, reflections + reverb only** (occlusion/pathing OFF) | Free, no login, Apache-2.0 | **Genuine ray-traced** reflections, diffraction, path tracing, hybrid reverb | Baked, static-geometry workflow; no per-source pathing on 5.8 | **ADOPT NOW** |
| **2** | Steam Audio 4.8.1 **+ occlusion ON, pathing OFF** | same | RT reflections + **working** direct occlusion | The ordering bug: enabling occlusion is safe *only* while pathing is off | Adopt with a hard rule |
| **3** | **Resonance Audio** (already bundled) | Free, in-engine | Shoebox early reflections + hybrid reverb + scalar occlusion. **Not ray-traced** | Baked room data, 6-wall model, no diffraction, unmaintained, `IsBetaVersion: true` | Fallback / layer only |
| **4** | Steam Audio 4.8.1 **+ pathing** | same | Would be best-in-class | **REFUSE** — broken by design on 5.8 (§C14). Workaround exists but is itself the defect. | **AVOID** |
| — | NVIDIA VRWorks Audio | — | Would be RT-core | **Does not exist.** De-listed from NVIDIA's VRWorks page; no UE5 port ever | **DEAD** |
| — | Wwise + Reflect | $750 + $375/platform | Excellent | Zero-purchase constraint; Reflect is a paid add-on while Wwise core is now free | **EXCLUDED** |
| — | Wwise + REV 2 | REV free, authoring tool $1,500+ | Ray-traced | Needs Wwise host + paid tool + closed early-access product | **EXCLUDED** |

**Recommended plan: rows 1 + 2 together, with row 3 as a no-cost safety net.**
Take Steam Audio 4.8.1 for ray-traced reflections, reverb and occlusion, and treat *pathing* as a
non-goal on 5.8 rather than a bug to wait out. The upstream fix is not coming: zero comments after two
months, and one commit in six. Engineering the `DrySignalCache` patch in §C14 yourself is ~140 lines of
render-thread code in a repo you do not control — the wrong trade for a for-friends build.
Do not write "ray-traced occlusion" or "RT audio" into the GDD for the occlusion layer; write
"ray-traced reflections + hybrid reverb + parametric occlusion."

**Highest-value mitigation available at zero cost:** the bug is an *ordering* artifact, not a missing
feature, and reflections already run first on the dry buffer. That means occlusion and reflection already
cooperate correctly today. The one non-negotiable rule: **never enable Steam Audio pathing.**

---

**Is "ray-traced audio" achievable in UE 5.8.3 at zero cost on this machine?**
Yes for propagation physics — Steam Audio 4.8.1 traces real rays through real geometry for reflections,
diffraction and reverb, from a public Apache-2.0 download with no account; but no, for the RT-core version of
the phrase — the RTX 3070's ray-tracing cores contribute nothing to any zero-cost option, and
diffraction-around-corners via pathing specifically is broken on 5.8 by an unanswered upstream issue.
