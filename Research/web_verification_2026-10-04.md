# Web verification — 2026-10-04

**Lane:** web-only, external sources. **Owned file:** this one.
**Scope:** no build, no tests, no editor, no local instrumentation, no project file modified.

## How this document is written

Every row is `claim → verdict → primary source URL → verbatim quote`.

**Verdict vocabulary, and it is deliberately narrow:**

- `CONFIRMED` — I fetched the primary source myself this session and read the quoted words in it.
- `REFUTED` — I fetched the primary source and it says something different. **These lead the document.**
- `UNVERIFIABLE` — I could not obtain a primary source. Written as `UNVERIFIED`, never as a verdict.

**Method rules I held myself to:**

1. **A zero is not a result until the instrument is proven.** This caught a real error. My first
   Poly Haven query (`?t=models&c=birch`) returned `{}`. So did the control query with the known-good
   tag `c=tree`. Both empty meant **my query syntax was wrong**, not that birch was absent. I discarded
   the zero, fetched `/categories/models`, found the `trees` category, and enumerated the whole set.
   A lane reporting "HF returned 401" is in the same position: an access failure is not an absent
   licence.
2. **Search snippets are not evidence.** Every DDG snippet in this document that I did not follow
   with a fetch is marked as such. Three of my own early fetches 404'd or redirected into a
   documentation index; I treated those as failures and re-derived the URL rather than reading
   anything into them.
3. **I name what I could not check.** The engine source tree is not on this machine, so every
   engine-internal claim (a `DeferredShadingRenderer.cpp:4113` gate, a `Reflex.uplugin` tick handler)
   is `UNVERIFIED` by me regardless of how confidently a lane asserted it. Where Epic's *published
   documentation* independently supports or contradicts such a claim, I say so and label it as
   documentation-based, not source-based.

**Bottom line:** 3 claims REFUTED, 11 CONFIRMED, 1 partially refuted, 4 UNVERIFIED. Two of the three
refutations **reduce** reported project risk (ambientCG, CC ShareAlike scope) and one **corrects a
technical claim** (Reflex ordinal). One refutation removes a false alarm about a lane's own
assertion (Nanite SM6.6).

---

## ⛔ REFUTATIONS — read these first

### R1. Claim 12, second half — "Nanite requires SM 6.6 + Agility SDK" — **REFUTED**

Epic's UE 5.8 Nanite documentation, *Supported Platforms* section, verbatim:

> "Nanite supports current console and desktop platforms with graphics cards using the latest drivers
> with DirectX 12 with Shader Model 6 (SM6)."

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine>

**SM6, not SM6.6, and the Agility SDK is not mentioned as a requirement at all.** A lane asserted
SM6.6 + Agility as a runtime gate. If that gate were real it would have made Nanite unavailable on
some 30-series cards. It is not in Epic's documentation. The RTX 3070 is SM 8.6, comfortably above
the documented SM6 floor. **Drop the SM6.6/Agility claim** — it is not supported and it implies a
compatibility risk that does not exist.

⚠️ **A related finding nobody had, in the same page**, under *Rendering*:

> "The following rendering features are not currently supported: … Ray-tracing against Nanite meshes"

with "(Experimental) Initial support for native ray-tracing of Nanite meshes is enabled with the
console variable `r.RayTracing.Nanite.Mode 1`."

This project ships `r.RayTracing=True` alongside Nanite content. Per Epic, **ray-tracing against
Nanite meshes is not supported by default**; Nanite meshes use the Fallback Mesh unless you set that
cvar. That is a real, sourced rendering-behaviour item for the project, and it is a different thing
from the SM6.6 claim.

### R2. Claim 9 — "NVIDIA Reflex Boost mode is ordinal 3 in Streamline" — **REFUTED**

Upstream NVIDIA Streamline, `include/sl_reflex.h`, verbatim:

```c
enum ReflexMode
{
    eOff,
    eLowLatency,
    eLowLatencyWithBoost,

    // ReflexMode is a C-enum (rather than enum class) so we can't add an eCount value
    // without polluting the global namespace (and conflicts with SMSCGMode::eCount in sl.dlss_g/defines.h)
    ReflexMode_eCount
};
```

Source: <https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/include/sl_reflex.h>

**`eLowLatencyWithBoost` is ordinal 2, not 3.** The project cites `StreamlineLibraryReflex.h:36` —
that is a **different file**, the Unreal Engine plugin's wrapper, which is not in the public
Streamline repository (I enumerated the repo tree: 521 entries; no such file). So the honest
statement is: *in Streamline, Boost is 2.* If UE's wrapper numbers it 3, that is UE's own enum and
the phrasing "ordinal 3 in Streamline" is wrong. Correct the sentence, and keep the wrapper file
citation only as a UE-side observation.

**Boost on Ampere — CONFIRMED working.** Streamline's official Reflex guide
(`docs/ProgrammingGuideReflex.md`, v2.14.1) carries a support table, verbatim:

> | Feature | GPU Vendor | GPU HW | Driver Version | Support Check |
> | **Reflex Low Latency** | NVDA only | **GeForce 900 Series and newer** | 456.38+ | `sl::ReflexState::lowLatencyAvailable` |
> | **Frame Rate Limiter** | NVDA only | All | All | Always |

Source: <https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/docs/ProgrammingGuideReflex.md>

Boost is a *mode* of Reflex Low Latency, not a separately gated feature, so it inherits the same
hardware floor: GeForce 900 and newer, driver 456.38+. A 3070 clears it. The cvar range of 0/1/2 in
the project matches `eOff`/`eLowLatency`/`eLowLatencyWithBoost` exactly — so the cvar is right and the
"ordinal 3" annotation is the error.

### R3. Claim 4, conclusion — "ShareAlike attaches to the whole game" — **REFUTED as stated**

The *premise* is confirmed verbatim; the *conclusion* the project drew from it does not follow.

CC BY-NC-SA 4.0 §1(a), verbatim (fetched from creativecommons.org, and independently present in the
`silero-models` LICENSE copy):

> "**Adapted Material** means material subject to Copyright and Similar Rights that is derived from
> or based upon the Licensed Material and in which the Licensed Material is translated, altered,
> arranged, transformed, or otherwise modified in a manner requiring permission under the Copyright
> and Similar Rights held by the Licensor. For purposes of this Public License, where the Licensed
> Material is a musical work, performance, or sound recording, Adapted Material is always produced
> where the Licensed Material is **synched in timed relation with a moving image**."

§3(b) ShareAlike, verbatim:

> "**b. ShareAlike.** In addition to the conditions in Section 3(a), **if You Share Adapted Material
> You produce**, the following conditions also apply.
> 1. The Adapter's License You apply must be a Creative Commons license with the same License Elements,
> this version or later, or a BY-NC-SA Compatible License."

Sources: <https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode> and
<https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE>

**ShareAlike attaches to "Adapted Material You produce" — the adapted audio. It does not attach to
the game.** There is no collection/aggregation clause anywhere in CC BY-NC-SA 4.0 §3(b) that reaches
across to separately-licensed works in the same distribution. I checked CC BY-SA 4.0 as the control
and its §1(a)/§3(b) are word-for-word the same, confirming the SA scope question is a property of
the 4.0 licence suite and not something this project is reading wrongly.

**The project over-read its own risk.** The correct worst case is: the adapted audio asset must carry
BY-NC-SA terms. The game does not.

⛔ **What I could NOT resolve, and will not pretend to:** whether gameplay-triggered audio is
"synched in timed relation with a moving image" at all. On the plain text, a cue deliberately timed
to a visual event is arguably in timed relation — the clause is broad and was written to catch
exactly that. Against that, "synch" is film-editing/music-library terminology and I found **no
authoritative source** construing it for interactive works. **This one is genuinely contested.** Any
document that rules it either way with confidence is overreaching.

---

## GROUP 1 — LICENCE CLAIMS

### 1. VoxCPM2 is Apache-2.0 — **CONFIRMED**

Fetched the model card. Verbatim, in both places it appears:

> "License: apache-2.0"

> "**Released under the [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) license, free for
> commercial use.** For production deployments, we recommend thorough testing and safety evaluation
> tailored to your use case."

Source: <https://huggingface.co/openbmb/VoxCPM2> (HTTP 200, full card body)

**Does Apache-2.0 permit noncommercial redistribution? YES.** Apache-2.0 is permissive and imposes
no noncommercial condition. Its grant covers reproducing, preparing derivative works, and
distributing; noncommercial distribution is a permitted subset, not a carve-out you need. So the
friends-only distribution is fine *on Apache-2.0 grounds*.

**Is Apache-2.0 attribution compatible with a CC BY-NC-SA 4.0 pack in the same distribution? YES,
plainly — and I will say it rather than leave it implied.** The two licences impose obligations on
*different works*:

- Apache-2.0 §4 attaches its attribution/NOTICE obligations to the Apache-licensed material.
- CC BY-NC-SA 4.0 §3(a) attaches its attribution obligations to the CC-licensed material.

They are separate works under separate terms, shipped side by side. Nothing in CC BY-NC-SA 4.0
propagates to an unrelated Apache-2.0 work — as R3 establishes, ShareAlike reaches only the Adapted
Material, not the distribution. **A mixed distribution is compliant as long as each asset keeps its
own attribution and the BY-NC-SA audio keeps its own terms.**

⚠️ **Two things the Apache-2.0 grant does not cover, which the project should stop conflating:**

1. **A model-card restriction that is not a licence term.** Verbatim from the same card, under
   *Limitations*: "**Strictly forbidden** to use for impersonation, fraud, or disinformation. AI-
   generated content should be clearly labelled." That is a use restriction stated by the publisher.
   It does not make the licence non-Apache, and it is not aimed at this use — but "Apache-2.0,
   commercially clean" is not the whole sentence.
2. **The cloned-voice residual is untouched by any of this.** Apache-2.0 covering the *model and its
   outputs* does not obviously relicense a voice *identity* cloned from a CC BY-NC-SA source. That
   residual is real, is correctly flagged as open in `AUDIO_SOURCES.md`, and nothing I read closes it.
   It is the one audio licence question that remains genuinely open, and it is open for a reason no
   amount of web verification can close.

⛔ **UNVERIFIED:** the SHA256 pin. `AUDIO_SOURCES.md` pins HF revision `32279effe8c19989596f05d353d1447f51d9e915`
and `model.safetensors` SHA256 `f7f964cfa9da23653baec6e6f7750719977ad944ed9f95fe52fe3a620506891d`
(4 580 080 592 B). Verifying that means fetching 4.58 GB and hashing it — outside a web lane. **The
pin is unverified by me.** It is at least internally consistent: the card states 2B params / BF16,
which is the right order of magnitude for 4.58 GB.

### 2. "silero is CC BY-NC-SA 4.0" — **CONFIRMED** (and the endpoint failure was misdiagnosed)

I fetched the operative primary source myself. First line, verbatim:

> "Attribution-NonCommercial-ShareAlike 4.0 International"

Source: <https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE> (HTTP 200, full
licence body — the entire BY-NC-SA 4.0 legal code follows)

**Three corrections to the project's record, in the lane's favour:**

1. **It is `snakers4/silero-models`, not `snakers4/silero-vad`.** The project means the TTS model repo.
   I checked the wrong one first and it is **MIT**, verbatim from
   `raw.githubusercontent.com/snakers4/silero-vad/master/LICENSE`: "MIT License / Copyright (c)
   2020-present Silero Team". If anyone ever verifies "silero" without naming the repo they will get
   the wrong answer, and the two differ in exactly the way that matters (MIT vs NC).
2. **The failure was not an HTTP 401.** `huggingface.co/snakers4/silero-vad` returned **404** with a
   "Sorry, we can't find the page you are looking for" body. So the recorded justification
   "the HF model card returned HTTP 401" is wrong in kind. The correct statement is that the *HF
   endpoint was wrong or gated*, and the **licence was always publicly readable on GitHub** — which
   is precisely the correction `AUDIO_SOURCES.md` row 9 already made. Row 9 is vindicated; the 401
   detail should go.
3. **`silero_backup\` is therefore usable, not "must be treated as unusable."** The NonCommercial
   term is unambiguous and is what actually constrains this project. NC + friends-only distribution
   is compatible. ShareAlike attaches to the adapted audio, per R3.

⛔ **UNVERIFIED:** the sub-claim that the silero repo *contradicts itself* on ShareAlike (badge
"CC BY-NC 4.0", prose "CC-NC-BY", LICENSE "SA"). I fetched the LICENSE file only. I did not fetch
that repo's README this session, so I am not restating a contradiction I did not read. The LICENSE
file is the operative instrument and it is unambiguous.

### 3. VoxCPM2 exists and is not XTTS-v2 — **CONFIRMED**

`openbmb/VoxCPM2` is live and distinct. Verbatim from the card:

> "**VoxCPM2** is a tokenizer-free, diffusion autoregressive Text-to-Speech model — **2B parameters**,
> **30 languages**, **48kHz** audio output, trained on over **2 million hours** of multilingual speech
> data."

> "| Backbone | Based on MiniCPM-4, totally 2B parameters |"

> "| Audio VAE | AudioVAE V2 (asymmetric encode/decode, 16kHz in → 48kHz out) |"

Source: <https://huggingface.co/openbmb/VoxCPM2>

No element links it to Coqui XTTS-v2: different organisation (OpenBMB vs Coqui), different
architecture (tokenizer-free diffusion autoregressive vs autoregressive codec/predictor), different
backbone (MiniCPM-4), different sample rate path (48 kHz native via AudioVAE V2). The linked paper is
arXiv 2509.24650, titled "VoxCPM: Tokenizer-Free TTS for Context-Aware Speech Generation and
True-to-Life Voice Cloning."

⚠️ **One naming nuance worth recording so it is not re-litigated:** the *checkpoint* is VoxCPM2; the
*paper* is titled VoxCPM, and the card cites both a `voxcpm2025` (arXiv 2509.24650) and a
`voxcpm2_2026` GitHub citation. "Is VoxCPM2 the same as XTTS-v2" is settled — **no**. "Is VoxCPM2 the
same document as arXiv 2509.24650" is a different question with answer "no, the card treats them as
two entries." Neither is XTTS.

### 4. CC BY-NC-SA 4.0 §1(a) / §3(b) — see **R3** above. Premise CONFIRMED, ShareAlike-on-the-whole-game
conclusion REFUTED, and the "synch" application to interactive audio is **CONTESTED / UNRESOLVED**.

### 5. Poly Haven CC0 — **CONFIRMED**; ambientCG — **CC0, not CC-BY. The worry is REFUTED.**

Poly Haven, verbatim:

> "All assets (HDRIs, textures and 3D models) on this site are the original work of Poly Haven staff,
> or artists who willingly and directly donate/sell their work to Poly Haven.
> Our assets are all licensed as [CC0](https://creativecommons.org/publicdomain/zero/1.0/), which is
> effectively Public Domain even in jurisdictions that do not support the Public Domain."

> "**You do not need to give credit** or attribution when using them (although it is appreciated)."

Source: <https://polyhaven.com/license>

ambientCG — I deliberately went past the homepage to the licence document, because the homepage is
marketing copy. Verbatim from the licence page:

> "**All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License.** This
> applies to the downloadable asset files and the material preview renders shown for each asset on
> the site."

> "* You can copy, modify, distribute and perform the assets, even for commercial purposes, all
> without asking permission.
> * You can include the raw files in your project, for example a video game."

> "You don't need to give credit but I would of course appreciate it, if you did it anyways."

Source: <https://docs.ambientcg.com/license/>

**⛔ REFUTED: "if ambientCG is CC-BY, then attribution is required and the project's provenance list
is non-compliant." ambientCG is CC0 1.0. Attribution is not required.** The project's provenance list
is therefore **not** non-compliant on CC grounds — it is a courtesy, which is a different and much
cheaper thing to fix than a compliance failure. Note the licence explicitly blesses the exact use
case: "include the raw files in your project, for example a video game."

### 6. Is there a birch in Poly Haven? — **CONFIRMED: no. There is not.**

Enumerated, not sampled. `/categories/models` reports `trees` = 20 and `plants` = 57; I fetched both
category sets and counted the assets actually returned — **20 and 57**, matching the API's own totals,
which is what makes the enumeration provably complete rather than a page-1 impression.

- `trees` (20/20): Dead Quiver Trunk, Dead Tree Trunk 02, Fir Sapling, Fir Sapling Medium, Fir Tree
  01, Island Tree 01/02/03, Jacaranda Tree, Othonna Cerarioides, Pine Sapling Medium, Pine Sapling
  Small, Pine Tree 01, Quiver Tree 01/02, Searsia Burchellii, Searsia Lucida, Tree Small 02, Tree Stump
  01/02.
- `plants` (57/57): enumerated and listed in the working notes; the closest broadleaf analogues are
  Jacaranda Tree, Island Tree 01–03, Tree Small 02 (tagged *burkea africana / wild syringa*), and
  Pachira Aquatica 01.

Case-insensitive search for `birch` and `Betula` across both sets: **0 hits each.**

Sources: <https://api.polyhaven.com/categories/models>,
<https://api.polyhaven.com/assets?t=models&c=trees>, <https://api.polyhaven.com/assets?t=models&c=plants>

**Consequence: the Sketchfab login blocker is genuinely moot.** Nothing in the park's vegetation
needs an account, because nothing in it is a birch. That claim survives this check — and it now has a
receipt instead of an absence of evidence. (The project separately measured no birch asset and no
birch actor locally; I am confirming the *external* half — that the library does not supply one.)

---

## GROUP 2 — HARDWARE AND DLSS

### 7. Frame Generation / Multi Frame Generation on RTX 3070 — **CONFIRMED unavailable. This is correct behaviour, not a bug.**

The definitive statement, from **TomNVIDIA, Community Manager**, on NVIDIA's official developer
forum, verbatim:

> "**Q: What graphics cards are supported by DLSS?**
> A: DLSS Multi Frame Generation is available for GeForce RTX 50 Series GPUs. **DLSS Frame Generation
> is available for GeForce RTX 40 Series and RTX 50 Series GPUs.** DLSS Ray Reconstruction, DLSS Super
> Resolution, and DLAA are available for all GeForce RTX GPUs."

Source: <https://forums.developer.nvidia.com/t/dlss-4-faq/321939>

Corroborated on NVIDIA's developer DLSS page, verbatim:

> "**DLSS Multi Frame Generation** boosts frame rates by using AI to generate up to five frames per
> rendered frame powered by **NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with
> fifth-generation Tensor Cores**."

Source: <https://developer.nvidia.com/rtx/dlss>

So, for an RTX 3070 (Ampere, RTX 30 series):

| Feature | RTX 3070 | Authority |
|---|---|---|
| DLSS Super Resolution | ✅ supported | NVIDIA FAQ — "all GeForce RTX GPUs" |
| DLAA | ✅ supported | NVIDIA FAQ — "all GeForce RTX GPUs" |
| DLSS Ray Reconstruction | ✅ supported | NVIDIA FAQ — "all GeForce RTX GPUs" |
| **DLSS Frame Generation** | ❌ **not supported** | NVIDIA FAQ — "RTX 40 Series and RTX 50 Series" |
| **DLSS Multi Frame Generation** | ❌ **not supported** | NVIDIA FAQ — "RTX 50 Series"; DLSS page — "RTX 50 … Blackwell … fifth-generation Tensor Cores" |

**`eErrorNoSupportedAdapterFound` and `versionNGX=0.0.0` on a 3070 are the expected, correct result.**
Any menu row offering FG/MFG on this card is a defect; any log treating the error as a fault is
misreading it. Also note the corollary the project should record: DLSS **Frame Generation is not a
"maybe on Ampere" — it is Ada-only by NVIDIA's own support statement**, so do not spend more time
probing it.

### 8. Preset L(12) and Preset F(6) — **CONFIRMED, with a nuance that cuts the other way**

The letter→index mapping is not folklore; it is in NVIDIA's headers, and the index is the letter's
position (A=1 … L=12).

`include/sl_dlss.h` — **Super Resolution** presets, verbatim:

> ```c
> enum class DLSSPreset : uint32_t
> {
>     //! Default behavior, may or may not change after an OTA
>     eDefault,
>                     // ePresetA removed, use presets J or K
>                     // ePresetB removed, use presets J or K
>                     // ePresetC removed, use presets J or K
>                     // ePresetD removed, use presets J or K
>     ePresetE = 5,   // Deprecated
>     ePresetF = 6,   // Deprecated
>     ePresetG = 7,   // Reverts to default, not recommended to use
>     ...
>     ePresetJ = 10,  // Similar to preset K. Preset J might exhibit slightly less ghosting at the cost of extra flickering. Preset K is generally recommended over preset J
>     ePresetK = 11,  // Default preset for DLAA/Balanced/Quality modes that is transformer based. Best image quality preset at a higher performance cost
>     ePresetL = 12,  // Default preset for UltraPerformance mode. Delivers a sharper, more stable image with less ghosting than Preset J, K but are more expensive performance wise
>     ePresetM = 13,  // Default preset for Performance mode. Delivers similar image quality improvements as Preset L but closer in speed to Presets J, K
> ```

`include/sl_dlss_d.h` — **Ray Reconstruction** presets, verbatim:

> ```c
> enum class DLSSDPreset : uint32_t
> {
>     eDefault,
>                     // ePresetA removed, use preset D, E or F
>     ePresetD = 4,   // Transformer model
>     ePresetE = 5,   // Transformer model
>     ePresetF = 6,   // Latest and default transformer model
>     ePresetG = 7,   // Reverts to default
> ```

Sources: <https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/include/sl_dlss.h> and
<https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/include/sl_dlss_d.h>

**Verdicts:**

- **`NGXDLSSPreset=Preset L(12)` — CONFIRMED correct.** `ePresetL = 12`, and NVIDIA describes it as
  the "Default preset for UltraPerformance mode."
- **`NGXDLSSRRPreset=Preset F(6)` — CONFIRMED correct, and better than it looks.** `NGXDLSSRR` is the
  **Ray Reconstruction** preset, so it maps to `DLSSDPreset`, where `ePresetF = 6` is
  **"Latest and default transformer model"** — the current best choice.
- ⚠️ **The nuance that would have bitten someone reading only the SR header:** in the **Super
  Resolution** enum, `ePresetF = 6` is marked `// Deprecated`. Same letter, same number, opposite
  verdict, depending on which header. A reader who checked `sl_dlss.h` and saw "Deprecated" would
  wrongly conclude the project's RR preset is stale. It is not.
- **Is the receipt plausible on Ampere? YES.** SR and RR are both supported on "all GeForce RTX GPUs"
  per NVIDIA's FAQ (claim 7), so SR preset L and RR preset F are exactly the right features to be
  running with those presets on a 3070. The receipt is coherent, not a contradiction.

### 9. Reflex Boost — ordinal **REFUTED (R2)**; Ampere support **CONFIRMED**. Full detail in R2.

Summary: Boost is `eLowLatencyWithBoost` = ordinal **2** in Streamline, not 3. Reflex requires
"GeForce 900 Series and newer", driver 456.38+, checked via `sl::ReflexState::lowLatencyAvailable`.
Boost is a mode of that feature, so **Boost works on a 3070.** The project's cvar range 0/1/2 matches
the enum exactly.

### 10. Is Epic's `Reflex.uplugin` the same technology as Streamline Reflex? — **UNVERIFIED**

**I could not verify this, and I am not propagating the lane's conclusion.**

The lane's position was that mounting Epic's `Reflex.uplugin` alongside Streamline "registers two
tick-rate handlers and is therefore inert-or-harmful." I found **no source — NVIDIA or Epic —
that supports, contradicts, or even discusses this.** My DDG query for it returned zero results
(bot detection), and I did not obtain the plugin's source or either vendor's statement on
co-existence.

⛔ **Do not act on "inert-or-harmful" as though it were established.** It is one agent's inference
from reading two codebases, it was never checked against vendor documentation, and it is exactly the
kind of plausible-sounding mechanism story that this project has been bitten by before. The honest
register entry is: *unknown whether the two are alternatives or layers; mounting both is unverified
as harmful.* If it matters, the cheap decisive test is empirical — enable one, read
`sl::ReflexState::lowLatencyAvailable`, then the other — and that is an editor-lane job, not mine.

I am also **not** treating "CreatedBy Epic Games, Inc." in the `.uplugin` as evidence either way. It
identifies the plugin descriptor's author field; it says nothing about the underlying implementation,
and I did not read the descriptor.

---

## GROUP 3 — UE RENDERING CLAIMS

### 11. Path tracing is not available at runtime in UE5; it is a view mode only — **CONFIRMED by Epic's documentation**

I could not re-derive the engine-source argument (`DeferredShadingRenderer.cpp:4113`,
`ViewFamily.EngineShowFlags.PathTracing`, `VMI_PathTracing`) — the engine source tree is not on this
machine, so that half stays `UNVERIFIED` by me. **But Epic's own published documentation independently
supports the conclusion**, and that is the half that decides whether a shipped menu row is valid.

Epic, *Ray Tracing and Path Tracing Features in Unreal Engine*, verbatim:

> "Unreal Engine uses its own ray tracing code base that is shared with both its real-time and offline
> rendering paths. **Real-Time Ray Tracing is an optimized path to work in real-time** to render
> scenes, such as interactive experiences or in games. **The offline path uses the built-in Path
> Tracer to generate uncompromised renderings of scenes.** It works seamlessly with the Movie Render
> Queue"

Epic, *Path Tracer in Unreal Engine*, verbatim:

> "**Using the Path Tracer in the Level Editor** — Enable the Path Tracer view in the Level Viewport
> by using the **View Modes** dropdown menu to select **Path Tracing**."

> "Full integration with Sequencer and Movie Render Queue to support Film / TV quality render outputs."

> "The Path Tracer is a progressive, hardware-accelerated rendering mode that mitigates the
> disadvantages of real-time features with physically correct and compromise-free global
> illumination, reflection and refraction of materials, and more."

Sources: <https://dev.epicgames.com/documentation/en-us/unreal-engine/ray-tracing-and-path-tracing-features-in-unreal-engine>
and <https://dev.epicgames.com/documentation/en-us/unreal-engine/path-tracer-in-unreal-engine>

**Every surface Epic documents is the editor viewport view mode or Movie Render Queue / Sequencer.**
Epic frames the Path Tracer as *the offline path* and explicitly contrasts it with the real-time path.
I found **no documented runtime path, no `-ExecuteConsoleCommands` route, and no shipping
configuration** that enables it. Searches for "Shipping" in the Path Tracer page: 0 hits.

⚠️ **Precise form of the verdict, because it matters legally-as-documentation:** Epic never writes
"path tracing is not available at runtime" in so many words. The defensible claim is **"no supported
runtime path-tracing path is documented by Epic."** That is the stronger and safer sentence to put in
a design doc, because it is exactly what the evidence supports — and it is sufficient to justify not
shipping a runtime path-tracing menu row.

**The four lanes' conclusion stands.** No refutation.

### 12. Nanite on RTX 3070 — **CONFIRMED supported.** The SM6.6/Agility gate is **REFUTED (R1)**.

Supporting: Epic's *Supported Platforms* requires "DirectX 12 with Shader Model 6 (SM6)" — the 3070
is SM 8.6. See R1 for the verbatim and for the separate, genuinely-supported finding that
**ray-tracing against Nanite meshes is not supported by default** (`r.RayTracing.Nanite.Mode 1` is
experimental), which matters for this project's `r.RayTracing=True` + Nanite combination.

### 13. Ray tracing on RTX 3070, and Lumen HW RT — **RT CONFIRMED; Lumen HW RT CONFIRMED as the documented primary path; the "fallback tier" sub-question UNVERIFIED**

Ray tracing on a 3070: confirmed as present, and confirmed as a first-class DLSS consumer by NVIDIA's
own FAQ, which puts "DLSS Ray Reconstruction, DLSS Super Resolution, and DLAA" on "all GeForce RTX
GPUs" (claim 7). RR is a ray-traced feature; a card that supports RR has working RT.

Lumen Hardware Ray Tracing — Epic's documented contract, verbatim, from *Lumen Global Illumination and
Reflections in Unreal Engine*:

> "**Use Hardware Ray Tracing when available** — Uses Hardware Ray Tracing for Lumen features when
> supported by the video card, RHI, and operating system. **Lumen will fall back to Software Ray
> Tracing otherwise.** Hardware Ray Tracing has significant scene update costs for scenes with more
> than 100,000 instances."

> "**Support Hardware Ray Tracing** — Enables ray tracing from supported operating systems, RHI, and
> video cards for higher quality results."

> "**Generate Mesh Distance Fields** — Whether to build distance fields of Static Meshes. **This is
> needed for Software Ray Tracing with Lumen**…"

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine>

**What this settles:** Epic's design is *HW RT when the card supports it, Software RT as the
documented fallback*. Lumen HW RT on a 3070 is therefore the **intended primary path** for a card
Epic classes as supporting ray tracing — not a degraded tier. The SW RT fallback exists for cards
that *don't* support it, and it needs `Generate Mesh Distance Fields`.

⛔ **UNVERIFIED — and I want to be exact about what I could not get:** Epic publishes **no
per-GPU-generation support matrix** for Lumen HW RT in these pages. I searched the Lumen page and the
hardware-ray-tracing page for `RTX 20/30/40/50`, `Ampere`, `Ada`, `Blackwell` — **no GPU-generation
list appears in either.** So the sub-question as posed — "is HW RT on a 3070 a *supported shipping
configuration* or a *fallback-tier configuration*?" — I can answer only in the form Epic words it:
HW RT is the primary path and SW RT is the fallback. **Any document that names 30-series as a specific
supported-or-not tier for Lumen is going beyond Epic's documentation.**

---

## GROUP 4 — LEGAL

### ⛔ 14. `antag.png`, personality rights — **the project's framing is TOO STRONG. Partially refuted.**

**I am not a lawyer and this is not legal advice.** I cannot tell the owner whether they may
redistribute this file. What follows is what the sources say, named and quoted, so the owner can take
it to one.

**Primary source — Cornell Legal Information Institute, Wex, "publicity":**
<https://www.law.cornell.edu/wex/publicity>

> "The right of publicity prevents the unauthorized **commercial** use of an individual's name,
> likeness, or other recognizable aspects of one's persona. It gives an individual the exclusive right
> to license the use of their identity **for commercial promotion**."

> "In the United States, the right of publicity is largely protected by **state** common or statutory
> law. Only about half the states have distinctly recognized a right of publicity. Of these, many do
> not recognize a right by that name but protect it as part of the Right of Privacy. The Restatement
> Second of Torts recognizes four types of invasions of privacy: intrusion, **appropriation of name
> or likeness**, unreasonable publicity, and false light."

> "If a person can establish an aspect of his or her identity as a trademark, protection may be
> provided by Federal law."

> "The Federal Lanham Act can also provide protection where a person's identity is used to falsely
> advertise a product or designate its origin."

**This partially refutes the project's stated position.** The project asserts that "for friends, not
commercial" does **not** solve it, because it is a personality-rights issue and not a commercial-use
one. Against that, LII's definition of the right of publicity is **expressly anchored on commercial
use** — "unauthorized **commercial** use", "for **commercial promotion**". On the dominant US
formulation, a genuinely noncommercial distribution is meaningfully weaker exposure than a commercial
one. The project's blanket claim that noncommercial status is irrelevant is **not supported by the
source it would need to rely on.**

**But the project is not safe, and here is the honest reason** — LII identifies a **second, parallel
route that is not commercially anchored**: the Restatement (Second) of Torts § 652C, *appropriation
of one's name or likeness*, which sits in the **Right of Privacy** and is pleaded as a privacy
invasion rather than a commercial misappropriation. Plus the Lanham Act route where identity is used
to designate origin or falsely advertise.

So the accurate statement is: **contested, state-specific, and not resolved by "noncommercial" alone —
but also not the clean "commerciality is irrelevant" the project asserted.** Both halves of that
sentence are sourced. The project's own instinct that this is unresolved is defensible; its stated
*reason* is the part that needed checking and does not hold as written.

**Sub-questions, honestly graded:**

| Sub-question | Verdict | Note |
|---|---|---|
| (a) distributing a photo of a recognisable person without consent | **SOURCED, partially** | LII: the right protects "name, likeness, or other recognizable aspects of one's persona" and reaches appropriation of name or likeness. LII does **not** address noncommercial redistribution directly. |
| (b) are model releases typically required for noncommercial use? | **UNVERIFIED** | Cornell does not address it. I saw secondary/commercial sources in search results making claims here and **deliberately did not cite them** — they are vendor content-marketing pages, not authority. |
| (c) does AI upscaling (last written by Topaz Photo) change anything? | **UNVERIFIED** | I found **no** authority either way. Do not assume upscaling is a defence or an aggravation; nobody has published that I can find. Note only that it plainly does not touch copyright — a derivative-work question is separate — and Cornell is silent on it. |
| (d) do CC0 / public-domain photos of people still carry personality-rights claims? | **UNVERIFIED as a sourced statement** | Structurally, yes: CC0 waives *copyright*, while LII's rights are "closely related to copyright" and separately arise under state law, unfair competition, and the Lanham Act. But I did not find a source that says this in so many words, so it is recorded as reasoning, not evidence. |

⛔ **Instrument failure to declare:** I attempted the WIPO discussion paper on the Right of Publicity
(<https://www.wipo.int/edocs/mdocs/mdocs/en/wipo_ip_conv_ge_2_25/wipo_ip_conv_ge_2_25_faber.pdf>). The
fetch returned **HTTP 200 with an empty extracted body** — a PDF my extractor could not read. A search
snippet from that PDF exists and reads "The Right of Publicity generally applies to commercial uses in
which a specific person is identifiable," which *would* have reinforced the partial refutation — but
**a snippet from a document I failed to read is not evidence, so I am not relying on it.** Someone
with a working PDF reader should pull it.

**Recommendation, framed as process not advice:** this item is a genuine open item and it is the one
claim in this document where no amount of further web research will produce a safe answer. If the
owner's distribution is "for friends," the cheap risk-eliminating move is not a legal argument — it is
replacing or removing the photograph.

### 15. Zero purchases is reachable — **CONFIRMED for every asset class actually in use**

Every source I verified this session is reachable with no purchase and no payment:

| Source | Access | Cost |
|---|---|---|
| Poly Haven (HDRIs, textures, models) | open API + web, no account | CC0, free |
| ambientCG (PBR surfaces, HDRIs, 3D) | open API + Nextcloud, no account | CC0, free |
| `snakers4/silero-models` (TTS reference) | public GitHub | CC BY-NC-SA 4.0, free |
| `openbmb/VoxCPM2` (shipped TTS) | public HF, no login | Apache-2.0, free |

**CONFIRMED: no purchase is required for any asset the project actually uses.** Two qualifications
that keep this honest rather than comfortable:

1. **Noncommercial is a licence term, not a purchase.** `silero-models` and the BY-NC-SA residual are
   free but constrain *use*. Zero-purchases is satisfied; "commercially clean" is a separate question
   that claim 1's residual keeps open.
2. **Accounts are not purchases, and they are still gated.** Sketchfab, Fab, Quixel and Megascans are
   reachable without spending money but **do** require an account and carry EULAs. The project's rule
   bans purchases; it does not automatically permit logins, which the project has correctly treated as
   a separate owner decision. Per claim 6, **nothing currently in the park needs one** — so this is a
   rule for the future, not a live blocker.

---

## Complete UNVERIFIED register

Everything I could not establish, in one place, so the holes are countable:

1. **VoxCPM2 SHA256 pin** (`f7f964cf…`, 4 580 080 592 B, HF rev `32279eff…`). Requires a 4.58 GB
   download + hash — outside a web lane. Internally consistent with the card's 2B/BF16, but unproven.
2. **Whether `snakers4/silero-models` contradicts itself on ShareAlike** (badge "CC BY-NC 4.0", prose
   "CC-NC-BY", LICENSE "SA"). Inherited from `AUDIO_SOURCES.md`; I fetched the LICENSE only. The
   operative file is unambiguous — but I did not read the README and will not restate the contradiction.
3. **Epic's `Reflex.uplugin` vs NVIDIA Streamline Reflex** — alternatives or layers? Whether mounting
   both is harmful. **No source found.** The "two tick-rate handlers → inert-or-harmful" claim is
   unverified and should not be acted on.
4. **The engine-source argument for claim 11** (`DeferredShadingRenderer.cpp:4113`,
   `ViewFamily.EngineShowFlags.PathTracing`, `VMI_PathTracing`). Engine source absent. Epic's *docs*
   independently support the conclusion (claim 11 CONFIRMED on documentation grounds).
5. **`StreamlineLibraryReflex.h:36`** — the UE plugin wrapper is not in the public Streamline repo
   (tree enumerated, 521 entries). So UE's own ordinal for Boost is unverified; upstream's is 2 (R2).
6. **Model releases for noncommercial use** — no primary source located. Commercial content-marketing
   pages exist and were deliberately not cited.
7. **Effect of AI upscaling (Topaz Photo) on personality-rights exposure** — no authority found either
   way.
8. **Whether CC0 photos of people still carry personality-rights claims** — reasoned from LII's
   structure, not found stated in a source.
9. **WIPO Right of Publicity discussion paper** — fetch returned an empty body (PDF extraction
   failure). Not relied upon.
10. **Epic's per-GPU-generation support matrix for Lumen HW RT / hardware ray tracing** — no such list
    in the Lumen or HW-RT pages (`RTX 20/30/40/50`, `Ampere`, `Ada`, `Blackwell`: all absent). The
    "supported shipping config vs fallback tier" framing cannot be resolved from Epic's docs.

---

## What I would change in the project's documents, in priority order

1. **Delete the SM6.6 + Agility SDK gate for Nanite.** It is not in Epic's documentation and it
   implies a 30-series compatibility risk that does not exist. *(`§R1`)*
2. **Re-scope the CC ShareAlike risk from "the whole game" to "the adapted audio asset."** The current
   wording overstates the exposure. Then keep the "synch" question open and labelled contested, rather
   than resolving it. *(`§R3`)*
3. **Fix "Boost is ordinal 3 in Streamline" → ordinal 2.** Keep the 0/1/2 cvar range as-is; it is
   correct. *(`§R2`)*
4. **Retire the "ambientCG might be CC-BY" worry.** It is CC0 1.0 and the licence explicitly permits
   including the raw files in a video game. *(`§5`)*
5. **Record that FG/MFG absence on a 3070 is correct per NVIDIA, and stop treating
   `eErrorNoSupportedAdapterFound` as a fault.** *(`§7`)*
6. **Correct the silero endpoint story from "HTTP 401" to a wrong/gated HF endpoint; the licence was
   always public on GitHub.** And always name `silero-**models**` vs `silero-**vad**` — they are
   CC BY-NC-SA 4.0 and MIT respectively. *(`§2`)*
7. **Soften the `antag.png` reasoning, keep the concern.** "Noncommercial does not help *at all*" is
   too strong against LII's commercial-use-anchored definition; the accurate statement is contested
   and state-specific. *(`§14`)*
8. **Adopt the precise form of the path-tracing verdict:** "no supported runtime path is documented by
   Epic" — which is what the evidence supports, and is sufficient to justify the missing menu row.
   *(`§11`)*
9. **New item nobody had: ray-tracing against Nanite meshes is unsupported by default** in UE 5.8
   (`r.RayTracing.Nanite.Mode 1` is experimental). Relevant to `r.RayTracing=True` + Nanite content.
   *(`§R1`)*
10. **Stop looking for a birch.** Poly Haven has none; the Sketchfab login question is closed on the
    external side. *(`§6`)*