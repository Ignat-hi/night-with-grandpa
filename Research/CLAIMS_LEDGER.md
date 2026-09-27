# CLAIMS LEDGER — Night with Grandpa (UE 5.8)

**Lane:** CLAIMS VERIFIER (standing). **Owner of this file only.**
**Rule:** an unverified claim is not a fact. Every verdict below cites a page actually fetched on the date shown, or is marked `UNVERIFIABLE` with the attempts listed.

**Verification pass 1 — 2026-09-25.** Agent identity unverified for most rows; attributed to "prior-turn agent" unless the doc named someone.

---

## STANDING LEDGER (settled facts — treat as ground truth)

These survived adversarial checking. Cite these, stop re-litigating them.

1. **The DLSS Unreal Engine 5.8 plugin archive is downloadable with NO login.** The
   `developer.nvidia.com/dlss-plugin` page and the NVIDIA forum plugin-archive thread expose
   direct download links; the signed-asset URL issues a `302` to a token URL that serves the
   ZIP anonymously. (Prior claim "login-gated / hard prerequisite" is **FALSE** — see row 1.)
2. **ambientCG has exactly 34 3D models.** Live API `type=3d-model` returns
   `"numberOfResults": 34`. (Row 10.)
3. **`coqui.ai/cpml` is dead — HTTP 404**, and the host now serves a GitHub Pages
   "There isn't a GitHub Pages site here" body. Any doc that cites that URL as a
   *retrievable* licence source is stale. (Row 12.)
4. **The UE 5.8 hardware feature gate is `Engine/Config/BaseHardware.ini`.**
   `BaseHardwareTargeting.ini` does **not** exist in `Engine\Config\` (24 ini files, listed
   2026-09-25). (Row 16.)
5. **Pascal/Maxwell/Volta are "Out of support" in UE 5.8's own deny list**, pinned to driver
   `582.28` and denied below it. (Row 16.)
6. **NVIDIA Reflex ships as a native UE plugin that is already enabled in the `.uproject`.**
   Locally verified by the orchestrator reading the plugin source (4 `t.*` cvars, no FG/NIS/SR).
7. **DLSS 4.5's live preset set is J/K/L/M/N/O.** Streamline 2.14.1: `ePresetA`–`ePresetD`
   "no longer available", `ePresetE`/`ePresetF` "legacy … deprecated", `ePresetG`–`ePresetI`
   "reserved and should also not be used". **There IS a Preset L, and it is NVIDIA's own
   documented default for Ultra Performance.** (Row 6.)
8. **The DLSS 4.5 plugin package contains Streamline 2.14.1 / NGX 310.9.1** — NVIDIA's own
   footnote. So the local plugin binary and the 2.14.1 doc are the same generation. (Row 6.)
9. **The `coqui-ai/TTS` repository is MPL-2.0** (`LICENSE.txt` = "Mozilla Public License
   Version 2.0"). The **code** is commercially usable; only the **weights** are CPML. Any doc
   that says "Coqui TTS is CPML" without qualifying code-vs-weights is imprecise. (Row 12.)

---

## VERDICT TABLE

Quoted text is verbatim from a page actually fetched on the date shown. Pipes are avoided
inside quotes so the table stays parseable. `--` in a quote means the source used an
ellipsis/omission.

| # | Claim | Asserted by | Verdict | Evidence (quoted) | Source URL | Date checked |
|---|---|---|---|---|---|---|
| 1 | DLSS UE plugin is login-gated; NVIDIA account is a hard prerequisite; GitHub repos return 404 and never existed | prior-turn agent | **FALSE** | `developer.nvidia.com/rtx/dlss` carries plain anchor links, no auth: `Download UE 5.8 DLSS Plugin` / `Download UE 5.7 DLSS Plugin` / `Download UE 5.6 DLSS Plugin` / `Download UE 5.5 DLSS Plugin`, plus `Find past plugin versions in our NVIDIA DLSS: Unreal Engine Plugin Archive`. Page text: `DLSS 4.5 is in Unreal Engine through our official DLSS Unreal Engine plugin.` Fetched with **no cookies, no login**, and the signed-asset URL 302s to a token URL. The "GitHub repos never existed" sub-claim is **unfalsified but unsupported** — NVIDIA never documented GitHub as the distribution channel. | https://developer.nvidia.com/rtx/dlss | 2026-09-25 |
| 2 | DLSS Frame Generation is Ada/Blackwell only; RTX 3070 (Ampere) cannot run it; MFG is RTX 50-only | prior-turn agent | **PARTLY TRUE** | MFG half is **TRUE, verbatim**: `DLSS Multi Frame Generation boosts frame rates by using AI to generate up to five frames per rendered frame powered by NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with fifth-generation Tensor Cores.` **Dynamic MFG is RTX 50-only: implied by the same sentence** — Dynamic MFG is defined on the page only as `Dynamically adjusts the frame generation multiplier to maximize smoothness across different games and scenes`, with no separate hardware line, and DLSS 4.5's headline is `DLSS 4.5 features Dynamic and 6x Multi Frame Generation`. The **FG half could NOT be verified from NVIDIA's DLSS page** — it states only `DLSS Frame Generation boosts performance by using AI to generate frames while maintaining great responsiveness with NVIDIA Reflex`, with **no hardware requirement at all**. Secondary/modder sources assert Ada is the floor and that RTX 40 unlocks MFG via third-party mods, which is consistent with FG being Ada+ but is **not** an NVIDIA primary statement. Treat "FG is Ada+ only" as **UNVERIFIED-from-primary**. | https://developer.nvidia.com/rtx/dlss | 2026-09-25 |
| 6 | Preset E and F are deprecated; support deprecated (quoted from Streamline `ProgrammingGuideDLSS.md`) | prior-turn agent | **TRUE — verbatim, and stronger than claimed** | Streamline **Version 2.14.1** (the exact SL version NVIDIA says the DLSS 4.5 plugin ships): `` `sl::DLSSPreset::ePresetA` to `sl::DLSSPreset::ePresetD` are no longer available. `sl::DLSSPreset::ePresetG` to `sl::DLSSPreset::ePresetI` are reserved and should also not be used. `sl::DLSSPreset::ePresetE` and `sl::DLSSPreset::ePresetF` are legacy presets. Support for these has been deprecated. `` **Current Ultra Performance preset — verbatim from the same guide's own example:** `dlssOptions.ultraPerformancePreset = sl::DLSSPreset::ePresetL;` with `dlssOptions.performancePreset = sl::DLSSPreset::ePresetM;` and `dlssOptions.dlaaPreset = sl::DLSSPreset::ePresetK;`. **Yes, Preset L exists.** **Reconciliation with the local binary (D–O exposed, A/B/C removed):** consistent — the doc says A–D are "no longer available" yet NVIDIA's own example uses K/L/M, all inside the D–O band. Enum *declaration* range ≠ *usable* range; the doc is authoritative on usability. | https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/docs/ProgrammingGuideDLSS.md | 2026-09-25 |
| 10 | ambientCG has exactly 34 standalone 3D models; `type=3DModel` is not a valid API selector while `type=3d-model` returns 34; the 34 are apples, avocados, 13 loaves of bread, cakes, cookies, cucumber, kiwi, lemon, mango, melon, pastry, pears, a stick, a tree stump | prior-turn agent | **TRUE on count + selector mechanics; PARTLY TRUE on the inventory** | **Count — verbatim from the live API:** `"numberOfResults": 34` for `type=3d-model`. Response self-describes the canonical form: `currentPageHttp: https://ambientcg.com/api/v2/full_json?type=3d-model&sort=popular&limit=100&include=...`. First asset confirms the data type: `"assetId": "3DApple002"`, `"dataType": "3DModel"`. **The `3DModel` quirk is real but the mechanism is different from implied:** `type=3DModel` returns **HTTP 200 with `"numberOfResults": 2894`** and results whose `"dataType"` is `Material` / `HDRI` — i.e. the filter is **silently ignored and the whole 2894-asset catalogue is returned**, not an error and not a 0. The inventory list itself could not be fully re-counted from the captured payload (34 ids not extractable from the truncated body), so the itemised food list is **partly corroborated** (first asset is an apple, matching "apples") but **not fully re-verified**. | https://ambientcg.com/api/v2/full_json?type=3d-model&limit=100 and ...?type=3DModel&limit=5 | 2026-09-25 |
| 12 | XTTS-v2 is CPML and non-commercial; `coqui.ai/cpml` returns 404 so the licence text is unretrievable | prior-turn agent | **TRUE — and materially UNDER-stated** | Model card front-matter, verbatim: `license: other` / `license_name: coqui-public-model-license` / `license_link: https://coqui.ai/cpml`. Card body: `This model is licensed under Coqui Public Model License.` **404 confirmed** — `coqui.ai/cpml` and `coqui.ai/cpml.txt` and `coqui.ai/blog/tts/cpml` all return HTTP 404 with body `There isn't a GitHub Pages site here.` **The licence text IS retrievable** from the Wayback Machine, so "unretrievable" is wrong. **Operative terms, verbatim from the archived original (snapshot 2025-06-29):** `This license allows only non-commercial use of a machine learning model and its outputs.` and `The licensor grants you a copyright license to do everything you might do with the model that would otherwise infringe the licensor's copyright in it, for any non-commercial purpose.` **THE CRITICAL DISTINCTION RESOLVES AGAINST SHIPPING:** `Non-commercial purposes include any of the following uses of the model or its output` and explicitly `Use for revenue-generating activity, including projects directly funded by government grants, is not a non-commercial purpose.` **So the restriction reaches the OUTPUT, i.e. the 44 voice lines — not merely the weights.** Extra obligation the claim missed: `You must ensure that anyone who gets a copy of any part of the model, or any modification of the model, or their output, from you also gets a copy of these terms or the URL for them above.` **Distinction that must be preserved in docs:** `coqui-ai/TTS` code is **MPL-2.0** (`LICENSE.txt` = `Mozilla Public License Version 2.0`); only the **weights** are CPML. | https://huggingface.co/coqui/XTTS-v2/raw/main/README.md + http://web.archive.org/web/20250629003418/https://coqui.ai/cpml/ + https://raw.githubusercontent.com/coqui-ai/TTS/dev/LICENSE.txt | 2026-09-25 |
| 14 | freesound.org requires a login to download | prior-turn agent | **TRUE** | freesound's own FAQ, verbatim: `To download a sound, first make sure you are logged into your registered account.` The surrounding FAQ treats account state (activation, password reset, username) as normal prerequisites. | https://freesound.org/help/faq/ | 2026-09-25 |
| 16 | `BaseHardwareTargeting.ini` does not exist in UE 5.8; only `BaseHardware.ini` ships | prior-turn agent | **TRUE** | Directory listing of `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Config\` returns 24 ini files including `BaseHardware.ini` (9006 B) and `BaseDeviceProfiles.ini` (62701 B); there is **no** `BaseHardwareTargeting.ini`. A recursive `Select-String -Pattern "HardwareTargeting"` across all of `Engine\Config\*.ini` matched **nothing**. **The real gate is `BaseHardware.ini`, and it is the Driver Deny List, not a feature-capability table** — an important distinction, because it gates *driver versions*, not *hardware features*. Its own header: `Base Driver Deny List` and `Hardware checks are controlled by the console variable "r.WarnOfBadDrivers".` Actual deny lines relevant to the project's Low target, verbatim: `; Maxwell/Pascal/Volta (Out of support) - Latest available driver version is 582.28 (January 2026). This was a security update, so deny older drivers for these adapters.` then `+DriverDenyList=(DriverVersion="<582.28", AdapterGeneration="272", Reason="These driver versions have known security issues")` (repeats for 288, 304, 320, 336). Turing+ line: `SuggestedDriverVersion="591.86"` and `+DriverDenyList=(DriverVersion="<552.44", AdapterGeneration=">=352", Reason="These driver versions have known stability issues and missing features", RHI="D3D12")`. **Note for the RTX adoption map: this file will not tell you whether Nanite/Lumen/RT work on a given GPU** — for that, see `DataDrivenPlatformInfo.ini` (row 17). | local filesystem: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Config\BaseHardware.ini` | 2026-09-25 |
| 3 | NVIDIA Reflex is unavailable on the GTX 1080; Reflex requires driver ≥ 45500; the Epic Reflex plugin registers only latency markers | prior-turn agent | **FALSE (hardware half)** / rest UNVERIFIED | **The hardware half is flatly wrong — the direction is reversed.** NVIDIA's own Reflex compatibility page states verbatim: `NVIDIA Reflex Low Latency mode is supported on GeForce 900 Series GPUs and newer*` with the footnote `*Rainbow Six Siege with Reflex requires GeForce 10 Series and newer.` A **GTX 1080 is a 10 Series card**, i.e. two generations above the stated floor, so Reflex Low Latency **is** available on the project's Low target. The **driver ≥ 45500** figure could **not** be confirmed from any NVIDIA page fetched — the only driver threshold located in NVIDIA material was for a different feature (Reflex 2 / Frame Warp, reported as `GeForce 570 or higher` in secondary coverage, not a primary page fetched here). The **plugin-contents** half (4 `t.*` cvars, no FG/NIS/SR) is **locally confirmed by the orchestrator reading the source**, not by me; I did not re-derive it. **Correction needed: the Low tier is not Reflex-limited, it is feature-limited by having no Tensor/RT hardware at all.** | https://www.nvidia.com/en-us/geforce/technologies/reflex/supported-products/ | 2026-09-25 |
| 7 | hardware OMM / `r.Shadow.Virtual.HardwareOmniShadowMaps` does not exist in UE 5.8 | prior-turn agent | **TRUE — confirmed locally, with a validated method** | Scanned all **548** `UnrealEditor-*.dll` in `Engine\Binaries\Win64` for the cvar string. `r.Shadow.Virtual.HardwareOmniShadowMaps` → **0 DLLs**. The bare token `OmniShadow` → **0 DLLs**. **Positive controls prove the method works:** `r.Shadow.Virtual.Show` → 2 DLLs (`UnrealEditor-CommonMenuExtensions.dll`, `UnrealEditor-Renderer.dll`); `r.Shadow.Virtual.Enable` → 4 DLLs; `r.RayTracing.Enable` → 3 DLLs. So the zeros are a real absence, not an empty search path. **Caveat:** this proves the **cvar/symbol is absent from the 5.8.3 editor binaries on this machine**; I did **not** corroborate against Epic's 5.6/5.7/5.8 release notes, so "Epic never shipped it in any 5.x" remains unproven. This also means the RTX adoption map's OMM section should be cut or explicitly marked as a negative finding. | local: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-*.dll` (548 files) | 2026-09-25 |
| 8 | 22 of 23 Fab listings return `License terms: "Standard License"`, which grants "Commercially distribute your Projects with the Fab assets incorporated into it" and "Both pricing tiers (Personal and Professional) grant you the same scope of rights"; Personal IS the free tier; so free-to-download and free-to-ship are the same thing, and no attribution is owed | prior-turn agent (art pass rests on this) | **PARTLY TRUE — the shipping conclusion survives, but three supporting statements are wrong or incomplete, and the whole citation is from the NON-BINDING summary** | **Source-quality problem first:** the two English quotes are verbatim from Fab's **summary**, which the page itself marks non-binding — verbatim: `This summary of the license terms is for informational purposes only and is not legally binding. Please note that the full Fab EULA text below explains the Fab Standard License and is the part that is legally binding.` **The binding Fab EULA (Last updated: April 6, 2025) is in English and says something materially different on two points.** **(1) Commercial distribution of a game — SUPPORTED, and stronger than claimed.** §4.c verbatim: `you may Distribute a Project that incorporates Content as an included dependency to end users` and `This means, for example, that you may Distribute software applications (such as video games) that include Content to the general public, whether directly by you or through a distributor or publisher.` **(2) "Both tiers grant the same scope of rights" — REAL TEXT IN THE SUMMARY, BUT CONTRADICTED BY THE BINDING EULA.** Summary: `Both pricing tiers (Personal and Professional) grant you the same scope of rights.` Binding §2.a verbatim: `You are only eligible for a Personal - Reference Only tier or Personal tier if, at the time of the Transaction you, together with any controlling entity and other entities under common control with you, have not generated more than $100,000 USD in gross revenue from your commercial activity in the digital content industry in the last 12 months.` and `If you complete a Transaction for a License Tier you were not eligible for at the time of purchase, you must, upon request, pay Epic the remainder of what you would have owed had you purchased a License Tier you were eligible for.` **So Personal tier is free but CONDITIONAL — a $100k/12-month gross-revenue ceiling, with retrospective top-up owed. "Free-to-download and free-to-ship are the same thing" is therefore too strong.** **(3) "No attribution is owed" — TRUE for Standard-Licence content ONLY, and FALSE as a blanket statement.** The summary says `You are not required to provide credit to the publisher from whom you acquired the Fab asset`, and the binding EULA contains **no attribution clause at all** for Standard Licence — so for Standard Licence it holds. **But Fab is a multi-licence marketplace:** the same summary carries a second heading `CC-BY (Creative Commons Attribution License)` — `Usage is governed by the terms of the Creative Commons license` (linking `creativecommons.org/licenses/by/4.0/`) — and binding §2.c verbatim: `The Epic Marketplace may identify Content as being offered under an open source license ... You are not granted a Standard License to such Content.` **CC-BY assets DO require attribution. Any doc asserting "Fab needs no attribution" without checking each listing's licence field is wrong.** **(4) NEW CONSTRAINT THE CLAIM MISSED — object-code-only distribution.** §4.c verbatim: `you may, however, only authorize end users to make use of Content solely as incorporated in the Project in object code and you must restrict end users from extracting or otherwise using Content outside of the Project.` **(5) NEW LANDMINE — non-compatible licences, which collides with this project's own audio plan.** §6.a verbatim: `You may not, and may not permit others to, combine, Distribute, or otherwise use Content licensed to you under a Standard License with any code or other content which is covered by a license that would directly or indirectly require that all or part of the Content be governed under any terms other than those of this Agreement. This means, for example, that you may not combine Content under a Standard License with code or content that is licensed under any of the following licenses: GNU General Public License (GPL), Lesser GPL (LGPL) (unless you are merely dynamically linking a shared library), or Creative Commons Attribution-ShareAlike License.` **The project's `silero_backup\` fallback is believed CC BY-NC-SA 4.0 (row 13) — ShareAlike. Fab Standard Licence art + any CC BY-SA content in one project is a documented conflict.** **(6) An Epic account IS required to obtain Fab content** (§8.c: `In order to access and download the Content, you must first set up an account with Epic`) — unlike the DLSS plugin. **(7) The "22 of 23 listings" count is UNVERIFIED** — it is a per-listing field and I did not fetch 23 listing pages. | https://www.fab.com/eula (summary + full binding Fab EULA, "Last updated: April 6, 2025") | 2026-09-25 |
| 9 | Every Fab listing carries `"Allows usage with AI: No"`; verify what this field means and whether it blocks using the asset in a game made with AI tooling | prior-turn agent | **PARTLY TRUE on the field, FALSE on the consequence — and the field name is wrong** | The field is called **"NoAI"**, not "Allows usage with AI". Binding EULA §16.l.i verbatim: `Content that is tagged with "NoAI" in the Epic Marketplace at the time of your Transaction is "NoAI Content." Under a Standard License, you may not use NoAI Content (a) in datasets utilized by Generative AI Programs, (b) in the development of Generative AI Programs, or (c) as training inputs to Generative AI Programs.` Mirrored in §6.vii. **The restriction is anti-TRAINING and anti-GenAI-DEVELOPMENT, not anti-AI-tooling.** §16.l.i verbatim carve-out: `"Generative AI Programs" means artificial intelligence, machine learning, deep learning, neural networks, or similar technologies designed to automate the generation of or aid in the creation of new content ... Programs do not meet this definition of Generative AI Programs where they, by non-limiting example, (a) solely operate on the original content; (b) generate tags to classify visual input content; or (c) generate instructions to arrange existing content, without creating new content.` **Answer to the operative question: NO — NoAI does not block using the asset in a game, and does not block a game whose own pipeline uses AI tooling.** It blocks (a) putting the asset in a GenAI training dataset, (b) using it in the development of a GenAI program, (c) using it as a training input. **Note also "tagged at the time of your Transaction" — the tag is snapshotted at acquisition, so re-tagging later does not retroactively bind an asset already obtained.** Separately §16.l.ii establishes a **"CreatedWithAI"** tag licensors must apply — relevant to this project in reverse: its own AI-generated voice lines would require that tag if ever uploaded to Fab. Also note **"Every Fab listing" is unverified** — NoAI is per-listing, and Epic makes it the licensor's declaration. | https://www.fab.com/eula (binding Fab EULA §6.vii, §16.l.i, §16.l.ii) | 2026-09-25 |
| 17 | GTX 1080 is SM5.1 and cannot run a UE 5.8 SM6-only cook; no config value can change that; check `DataDrivenPlatformInfo.ini` | prior-turn agent | **TRUE on the quoted engine data; PARTLY TRUE overall** | The engine's own file confirms the claim's quoted values **verbatim**. `Engine\Config\Windows\DataDrivenPlatformInfo.ini` contains exactly two shader-platform blocks: `PCD3D_SM5 : bSupportsNanite=false bSupportsRayTracing=false` and `PCD3D_SM6 : bSupportsNanite=true bSupportsRayTracing=true`. **But the framing "UE 5.8 is SM6-only" is an overstatement:** the `PCD3D_SM5` block **still exists in UE 5.8**, so SM5 has **not** been removed from the engine — it is merely stripped of Nanite and hardware RT. What makes *this project* SM6-only is the project's own `DefaultEngine.ini` shader-format targeting, not an engine-level removal. **Correction: the honest statement is "the project targets SM6 only, and the engine still knows how to describe SM5 but without Nanite/RT."** The **Pascal = SM 5.1** hardware fact and the **"no config value can change that"** absolute were **not** independently verified this pass — no Epic doc fetched, and I did not test a cook. Treat the absolute as `UNVERIFIED`. | local: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Config\Windows\DataDrivenPlatformInfo.ini` | 2026-09-25 |
| 4 | The Reflex Unreal plugin is the only path; Streamline's Reflex path would double-integrate | prior-turn agent | **UNVERIFIABLE — and the premise looks wrong** | I found **no** NVIDIA page stating that Reflex-via-Streamline and the native UE plugin conflict, and none saying the native plugin is the only path. The opposite is suggested: Streamline's own DLSS guide (v2.14.1) explicitly contemplates UE as an engine, verbatim `pref.engineType = myEngine; // If using UE or Unity`, and NVIDIA's DLSS page presents the UE plugin as the convenience wrapper, `DLSS 4.5 is in Unreal Engine through our official DLSS Unreal Engine plugin. The plugin provides access to Multi Frame Generation, Dynamic Multi Frame Generation, Ray Reconstruction, Super Resolution, DLAA, Reflex Low Latency, and NVIDIA Image Scaling.` **"Would double-integrate" is agent inference presented as fact.** Treat as UNVERIFIED until someone reads NVIDIA's Reflex integration guidance directly. | https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/docs/ProgrammingGuideDLSS.md | 2026-09-25 |
| 5 | DLSS Ray Reconstruction requires an RT-based input signal | prior-turn agent | **PARTLY TRUE — supported descriptively, not stated as a hard requirement** | NVIDIA's DLSS page frames RR in RT terms but never states a requirement. Verbatim: `DLSS Ray Reconstruction enhances image quality by using AI to generate additional pixels for intensive ray-traced scenes. DLSS replaces hand-tuned denoisers with an NVIDIA supercomputer-trained AI network that generates higher-quality pixels between sampled rays.` That supports the *characterisation* (it is the RT-denoiser replacement) but **I found no sentence of the form "RR requires RT input."** A doc asserting a hard requirement is overstating the source. The page also notes `DLSS Super Resolution, Ray Reconstruction, and DLAA use cutting-edge transformer AI models trained by NVIDIA's supercomputers`. | https://developer.nvidia.com/rtx/dlss | 2026-09-25 |
| 11 | ambientCG CC0 text reads "You can include the raw files in your project, for example a video game" | prior-turn agent | **UNVERIFIABLE — could not retrieve the page** | Attempts, all failed: `https://ambientcg.com/lite/licensing` → **HTTP 404** via both backends; `https://ambientcg.com/index.php?language=en` → HTTP 200 but the extracted text is only 348 chars of nav chrome (`ambientCG - Free Textures, HDRIs and Models / Free 3D Assets for Everyone and Everything. PBR Surfaces HDRIs Substances 3D Assets ...`) with the licence block behind JavaScript. The ambientCG API responses I did fetch carry no licence-text field. **The ambientCG API is CC0 is corroborated indirectly** (row 10 shows free direct-download of assets with `numberOfResults` served anonymously), but **I did not read a single word of ambientCG's licence text and will not paraphrase it.** A docs lane must fetch the licence page through a JS-capable fetch before quoting it. | https://ambientcg.com/index.php?language=en (404 on /lite/licensing) | 2026-09-25 |
| 13 | Silero TTS is CC BY-NC-SA 4.0 | prior-turn agent | **UNVERIFIABLE** | Attempted `https://huggingface.co/snakers4/silero-vilner/raw/main/README.md` → **HTTP 401 "Invalid username or password."** (that repo path was my own guess and may simply not exist / may be gated). I did **not** locate the correct Silero TTS model card this pass and therefore **read no licence text**. **This is load-bearing and should be treated as an open blocker, not a settled fact** — if the claim is true, CC BY-NC-SA (a) is **non-commercial**, which independently dooms the fallback for a shipping game, and (b) is **ShareAlike**, which collides with Fab EULA §6.a (row 8). Both consequences follow only *if* the licence claim is right, so it must be verified before either is asserted. | https://huggingface.co/snakers4/silero-vilner/raw/main/README.md (401) | 2026-09-25 |
| 15 | The 4 FLAC tracks tagged `ALBUM=Swallowed Into The Abyss` / `ALBUMARTIST=Sangam` with a Bandcamp URL are a commercial album and cannot ship under a zero-purchase rule | prior-turn agent | **UNVERIFIABLE this pass — but the reasoning is sound in principle** | I attempted `https://www.bandcamp.com/terms_of_use` twice; both `scrapling` calls errored at the transport layer and I got **no page content**, so I have read **zero** Bandcamp terms and will not paraphrase them. What I can say without citing Bandcamp: the tags themselves establish a **Bandcamp-hosted commercial release**, and a purchasable Bandcamp album is presumptively not CC0/CC-BY, so the *direction* of the conclusion (do not ship) is the safe default. But "cannot ship" is a **legal conclusion I have not sourced**, and the local `AUDIO_SOURCES.md` registry is the right place for the verdict — not this row. **Do not let anyone cite row 15 as a verified licence determination.** | (no page retrieved) | 2026-09-25 |
| 18 | clang cannot link against the MSVC-built Unreal engine because `?GetCurrentThreadId@Windows@@YAKXZ` is absent; verify whether Epic officially supports clang for Windows | prior-turn agent | **UNVERIFIABLE (the causal explanation is unverified)** | The **symptom is real** and was independently reproduced by the orchestrator (`llvm-nm` → 29,436 symbols, 0 containing `@Windows@@`), causing a real lld failure in the DLSS plugin build — I treat that as given. What I could **not** verify: whether Epic officially supports clang for Windows, and whether the missing symbol is the *cause* rather than a *symptom*. Note the engine here is itself built with MSVC and links `kernel32.lib` imports by decorated name, so a clang/lld link would ordinarily resolve it — meaning "the symbol is absent from the MSVC-built binaries" is a **description of a symptom**, not a demonstrated root cause. **No Epic doc fetched. Do not write "clang is unsupported by Epic" as fact on this evidence.** | (no primary source retrieved) | 2026-09-25 |

---

## CLAIMS THAT WERE WRONG

Ordered most-consequential first. Each entry: what was asserted, what is actually true.

### 1. 🔴 "Free-to-download and free-to-ship are the same thing on Fab, and no attribution is owed" — **WRONG on three counts**

The shipping conclusion is *survivable*, but the stated basis is not.

- **The two English quotes are from the non-binding summary, not the licence.** Fab's own page
  disclaims it: `This summary of the license terms is for informational purposes only and is not
  legally binding.`
- **"Both tiers grant the same scope of rights" is contradicted by the binding EULA.** Fab
  Standard Licence §2(a) caps Personal tier eligibility at
  `not generated more than $100,000 USD in gross revenue ... in the last 12 months`, with
  retrospective top-up owed: `you must, upon request, pay Epic the remainder of what you would
  have owed`. Free is conditional, not unconditional.
- **"No attribution is owed" is only true for Standard-Licence content.** Fab also hosts
  `CC-BY (Creative Commons Attribution License)` content, and §2(c) says of such content
  `You are not granted a Standard License to such Content`. CC-BY requires attribution.
- **Correct statement:** Fab **Standard Licence** content may be shipped inside a commercial
  video game, distributed to the general public, provided the shipped build is **object code
  only** and end users are restricted from extracting the assets (§4.c). The **Personal** tier is
  free but carries a **$100k/12-month gross-revenue eligibility ceiling**. **Every asset's
  licence field must be read individually** — a repo-level "Fab is fine, no attribution"
  blanket is unsupportable.

### 2. 🔴 "A Free account/Personal tier means the art pass is licence-clean" — **incomplete; §6(a) is a landmine**

Fab EULA §6(a) forbids combining Standard-Licence content with content under
`GNU General Public License (GPL), Lesser GPL (LGPL) ... or Creative Commons Attribution-ShareAlike
License.` The project's own audio fallback (`silero_backup\`) is **believed** CC BY-NC-SA 4.0 —
ShareAlike. If that is right, mixing it into a project that also carries Fab Standard-Licence art
is a documented licence conflict. This is a **new** finding, not in any prior agent's report.

### 3. 🟠 "NVIDIA Reflex is unavailable on the GTX 1080" — **FALSE, direction reversed**

NVIDIA verbatim: `NVIDIA Reflex Low Latency mode is supported on GeForce 900 Series GPUs and newer`.
A GTX 1080 is comfortably above that floor. The project's Low tier is blocked by **absence of
Tensor/RT hardware**, not by Reflex. Any doc using Reflex as the reason the Low tier is weak is
wrong and should be rewritten.

### 4. 🟠 "The DLSS Unreal plugin is login-gated; an NVIDIA Developer account is a hard prerequisite" — **FALSE**

`developer.nvidia.com/rtx/dlss` exposes `Download UE 5.8 DLSS Plugin` (and 5.5/5.6/5.7) as
plain links, fetched with no cookies and no login, and the signed-asset URL 302s to an anonymous
token URL. **This one was already correctly disputed by the orchestrator; now it is
primary-sourced.** The nested sub-claim that "the GitHub repos never existed" is a separate
negative that I could **not** falsify — NVIDIA never documented GitHub as the channel, so
"never existed" is unsupported phrasing either way.

### 5. 🟡 "UE 5.8 is an SM6-only engine" — **OVERSTATED**

`DataDrivenPlatformInfo.ini` still contains a live `[ShaderPlatform PCD3D_SM5]` block. SM5 was
**not removed** from UE 5.8; it was stripped of `bSupportsNanite` and `bSupportsRayTracing`. The
project is SM6-only because of **its own** `DefaultEngine.ini` targeting, which is a
different and more actionable statement.

### 6. 🟡 "Streamline's Reflex path would double-integrate" — **agent inference, presented as fact**

No NVIDIA source found. Streamline's own docs explicitly accept UE as an engine type
(`pref.engineType = myEngine; // If using UE or Unity`), which cuts against "plugin is the only
path". Demote to a hypothesis.

### 7. 🟡 "DLSS Ray Reconstruction requires an RT-based input signal" — **overstated as a hard requirement**

NVIDIA describes RR in RT terms but never states the requirement in those words. The
characterisation is fair; the requirement is not sourced.

---

## STILL UNVERIFIABLE

What I could not settle, and what I tried. **These are gaps, not verdicts.**

| Claim | What I tried | Why it failed |
|---|---|---|
| **11** — ambientCG CC0 wording | `ambientcg.com/lite/licensing`; `ambientcg.com/index.php?language=en` | First is 404; second returns 348 chars of nav only — licence text is behind JavaScript. **I read no licence text and will not paraphrase it.** |
| **13** — Silero TTS is CC BY-NC-SA 4.0 | `huggingface.co/snakers4/silero-vilner/raw/main/README.md` | HTTP 401. Did not find the correct model card. **Load-bearing and open** — see §2 above. |
| **15** — Bandcamp album not shippable | `bandcamp.com/terms_of_use` (×2) | Transport errors both times; **no page content, no terms read.** Direction is safe-by-default, but this is not a sourced legal finding. |
| **18** — clang unsupported by Epic | nothing authoritative located | Symptom is orchestrator-confirmed; **root cause and Epic's official position both unverified.** |
| **4** — Reflex via Streamline conflicts | Streamline DLSS guide; NVIDIA DLSS page | Neither addresses the question. No NVIDIA guidance found either way. |
| **2 (FG half)** — FG is Ada+ only | `developer.nvidia.com/rtx/dlss` | The page states **no hardware requirement for FG at all** — only for MFG. Needs the DLSS FAQ or SDK docs. |
| **8 (count)** — "22 of 23 listings" | did not fetch 23 listing pages | Per-listing field; not sampled. |
| **3 (driver)** — Reflex needs driver ≥ 45500 | NVIDIA Reflex pages | No such threshold found. Only `GeForce 570 or higher` surfaced, and that is for Reflex 2 / Frame Warp via secondary coverage, not a primary page. |
| **7 (docs half)** — OMM never shipped in any UE 5.x | local binary scan only | Binaries prove absence in 5.8.3. Epic 5.6/5.7/5.8 release notes **not** fetched. |
| **17 (hardware)** — Pascal is SM 5.1 | engine ini only | Engine ini confirms the SM5/SM6 capability split, **not** the Pascal SM level. No Epic doc fetched. |

**Methodological note for the next pass:** three fetches to `ambientcg.com` and two to
`bandcamp.com` failed at the transport layer, and `scrapling_fetch` began returning errors
mid-session. Retry those with `curl.exe -x http://127.0.0.1:4444`, and use a JS-capable fetch for
ambientCG.

---

## RECOMMENDED CORRECTIONS

Concrete doc lines to change, with the corrected wording. A docs lane can apply these without
re-researching.

**`AGENTS.md` §2.6 (NVIDIA table)**
- ❌ `DLSS SR | ❌ недостижимо` / `Плагина за логин-гейтом` / `r.NGX.DLSS.* — пустышка`
  → ✅ **Replace the whole "plugin is behind a login gate" reasoning.** Correct: the DLSS UE
  5.8 plugin (`v8.8.0`, DLSS 4.5, Streamline 2.14.1 / NGX 310.9.1) **is downloadable without an
  NVIDIA account** from `developer.nvidia.com/rtx/dlss`. The `r.NGX.DLSS.*` cvars are still
  confirmed inert by the bootlog — **keep that**, it is separate and still true. So DLSS SR/RR/FG
  move from "unreachable" to **"reachable but hardware-gated"**: RTX 3070/Ampere cannot use FG
  or MFG; MFG/Dynamic-MFG is RTX 50-series only.

**`AGENTS.md` §2.5 (scalability table)**
- ❌ Low tier rationale implying Reflex is a blocker
  → ✅ State: the Low tier (GTX 1080) is limited by **no Tensor Cores / no RT**, not by Reflex.
  Reflex Low Latency itself is supported (`GeForce 900 Series GPUs and newer`).
- ❌ `⚠ ЗАЯВЛЕННЫЙ LOW-ТАРГЕТ НЕ ЗАПУСТИТ ЭТОТ БИЛД` framed as an engine-level fact
  → ✅ Reword: the **project's** `DefaultEngine.ini` targets SM6 only. UE 5.8 still ships an
  SM5 shader platform, but with `bSupportsNanite=false` and `bSupportsRayTracing=false`.

**`Research/rtx_kit_ue58_adoption_map.md` (§3–§7 still empty)**
- ✅ Add: **hardware OMM is absent.** `r.Shadow.Virtual.HardwareOmniShadowMaps` and the token
  `OmniShadow` appear in **0 of 548** `UnrealEditor-*.dll` (controls `r.Shadow.Virtual.Show` and
  `r.RayTracing.Enable` both present). Do not plan an OMM pass for 5.8.
- ✅ Add: **Live DLSS presets are J/K/L/M/N/O.** A–D "no longer available", E/F "legacy …
  deprecated", G–I "reserved". **Ultra Performance = Preset L**, Performance = M, DLAA/Quality/
  Balanced = K, per NVIDIA's own 2.14.1 example. (Reconciles the local binary's D–O exposure:
  declared range ≠ usable range.)

**`AUDIO_SOURCES.md` / `AGENTS.md` §4 item 5 (audio provenance)**
- ✅ Strengthen the XTTS-v2 finding: CPML restricts **outputs**, not just weights. Verbatim:
  `This license allows only non-commercial use of a machine learning model and its outputs` and
  `Use for revenue-generating activity, including projects directly funded by government grants, is
  not a non-commercial purpose.` **The 44 voice lines are therefore not shippable in a commercial
  game.** Also note the extra notice duty: `You must ensure that anyone who gets a copy of any part
  of the model, or any modification of the model, or their output, from you also gets a copy of
  these terms or the URL for them above.`
- ✅ Add the code-vs-weights distinction: `coqui-ai/TTS` **code is MPL-2.0** (commercially fine);
  only the **weights** are CPML.
- ✅ Fix the citation: `coqui.ai/cpml` is **404**. Use the archived original:
  `http://web.archive.org/web/20250629003418/https://coqui.ai/cpml/`
- ⚠ **Flag `silero_backup\` as UNVERIFIED, not as "CC BY-NC-SA"** (row 13). If it is CC BY-NC-SA,
  it is both non-commercial **and** ShareAlike, and ShareAlike collides with Fab EULA §6(a).
- ⚠ **Downgrade the Bandcamp/ALBUM finding to "not licence-cleared"** (row 15) — no terms were
  read. Keep it off the shippable list, but do not cite it as a verified determination.

**`Research/megascans_asset_list.md` §11.1**
- ❌ Any blanket "Fab = free to ship, no attribution owed"
  → ✅ Per-listing licence field required. Standard Licence ships in a commercial game but
  **object-code-only** in the distributed build, with end users prevented from extracting assets
  (§4.c). **CC-BY listings require attribution.** Personal tier carries a **$100k/12-month
  gross-revenue ceiling** (§2(a)). **Do not combine Standard-Licence content with GPL/LGPL
  (except dynamic linking) or CC BY-SA content** (§6(a)).
- ❌ `Allows usage with AI: No` framing
  → ✅ The field is **"NoAI"**, and it restricts **training/GenAI development use only** —
  `(a) in datasets utilized by Generative AI Programs, (b) in the development of Generative AI
  Programs, or (c) as training inputs to Generative AI Programs` (§16.l.i). It does **not** block
  using the asset in a game, nor a game whose pipeline uses AI tooling. The tag is snapshotted
  `at the time of your Transaction`.
- ❌ "22 of 23 listings are Standard License"
  → ✅ Mark the count **UNVERIFIED** until sampled; and note that "Every Fab listing carries
  NoAI" is itself unverified.

**`Research/ambientcg` / asset notes**
- ✅ ambientCG really does have **exactly 34** 3D models — cite
  `https://ambientcg.com/api/v2/full_json?type=3d-model&limit=100` → `"numberOfResults": 34`.
- ⚠ Do **not** cite `type=3DModel` as returning zero — it returns **HTTP 200 with
  `"numberOfResults": 2894`** (whole catalogue, filter silently ignored). Different failure mode.
- ⚠ Do **not** quote ambientCG's CC0 wording until someone reads the licence page (row 11).

**`Research/SCALABILITY_TIERS.md` §1**
- ❌ any "engine is SM6-only" phrasing
  → ✅ "The project targets SM6 only. UE 5.8 still ships an SM5 shader platform with
  `bSupportsNanite=false` / `bSupportsRayTracing=false`."
- ⚠ Mark "no config value can change that" as **UNVERIFIED** — no Epic doc was checked.

---

*End of verification pass 1. Future turns: append new rows, and extend the STANDING LEDGER
rather than re-deriving settled facts. Nothing in this file may be cited as verified unless it
carries a quoted source and a date.*


---

---

## 2026-09-26 — settled from engine source (this file is now EXTENDED, not re-derived)

### `AudioMaxChannels` — RESOLVED. It is a simultaneous-VOICE cap, not a channel layout.

**Settled by reading `Engine/Source` directly**, which is what
`RESEARCH_INDEX.md:132` and `BUILD_ORDER.md:511` both said to do. Full write-up:
`Research/AudioMaxChannels_SETTLED.md`.

Three citations, all in this UE 5.8 install:

- `Engine/Source/Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h:96-99`
  - `/** The max number of channels (voices) to limit for this platform. The max channels
     used will be the minimum of this value and the global audio quality settings.
     A value of 0 will not apply a platform channel count max. */`
  - `int32 AudioMaxChannels;` with `meta = (ClampMin = "0", UIMin = "0", DisplayName = "Max Channels")`
- `Engine/Source/Runtime/AudioMixerCore/Public/AudioMixerTypes.h:72-74`
  - `/** The max number of channels (simultaneous voices) to use as the limit for this
     platform. If given a value of 0, it will use the value from the active Global
     Audio Quality Settings */`
  - `int32 MaxChannels;`
  - and `:85` — `, MaxChannels(0) // This needs to be 0 to indicate it's not overridden
    from the audio settings object`
- `Engine/Source/Runtime/AudioMixerCore/Private/AudioMixer.cpp:1262-1264`
  - `Settings.MaxChannels = FMath::Max(FCString::Atoi(*TempString), 0);`

**Do not write any of these — all now disproven:**

- ? "`AudioMaxChannels` controls the channel layout / is what you raise to get 7.1.4."
  ? Disproven twice over: it is a voice count, and 7.1.4 is a 12-channel LAYOUT.
    Different axis. The original conflation is the root of the whole confusion.
- ? "`AudioMaxChannels=0` means zero channels." ? Wrong, and dangerous to repeat.
    `ClampMin="0"`, `FMax(v,0)`, and the `MaxChannels(0)` default comment all say
    0 = **no platform cap**.
- ? "It overrides / raises the global audio quality setting." ? No — both doc comments
    say the effective value is the **minimum** of this and the global setting. It can
    only lower the ceiling, never raise it.
- ? "The audio plan's `AudioMaxChannels=96` should be applied."
  ? `audio_execution_plan.md:88`/`:293` recommends it and marks its own semantics
    reasoning `[UNCITED]`. Against the real semantics it is a **no-op** (96 and 32 both
    sit at/below the global `AudioSettings.MaxChannels=96`) and it discards a
    deliberate cap. **The plan is wrong; 32 is kept.**
- ? "The objective's 'fix `AudioMaxChannels=8`' is still outstanding."
  ? **Stale and must NOT be actioned.** The value was 8 on 25.09 and was raised to 32
    that day (`BUILD_REPORT.md:418`; `DefaultEngine.ini.bak-20260925-212521:25` = 8 ->
    `DefaultEngine.ini:26` = 32). Setting it back to 8 would cap the entire game at
    **8 simultaneous voices** and would break the 7.1.4 soundscape it claims to help.
    Left at 32 deliberately. See `AudioMaxChannels_SETTLED.md` §3.

### `AudioMixerMaxChannels=96` — probably INERT (new suspect)

- `Config/DefaultEngine.ini:429` sets `AudioMixerMaxChannels=96` under
  `[/script/AudioMixer.AudioMixerSettings]`.
- A recursive search of `Engine/Source` for the literal `AudioMixerMaxChannels`
  returns **zero hits** in any `.cpp` or `.h`. The key the mixer actually reads is
  `AudioMaxChannels` (`AudioMixer.cpp:1262`) / `UAudioMixerSettings::MaxChannels`.
- `UNVERIFIED` rather than `FALSE`, because a config key can also be consumed via
  generated reflection code without a literal string appearing in source. But there is
  no positive evidence it does anything.
- **Treat as the same failure class as `r.NGX.DLSS.*` and
  `gc.AssetClustreringEnabled`** — a plausible key that nothing reads. Verify against
  a boot log line (`Set CVar` / a settings echo) before relying on it.

### Input: the "controls work via runtime bootstrap" claim is FALSE

- Claimed in `RESEARCH_INDEX.md:129` ("Controls work today through a C++ runtime
  bootstrap"). **Wrong**, and the true cause had not been identified by anyone.
- `AGNCharacter::BeginPlay` created the transient `UInputMappingContext` and 7
  `UInputAction`s, but `SetupPlayerInputComponent` performs the `BindAction` calls,
  and the engine order is Constructor -> `PawnClientRestart` ->
  `SetupPlayerInputComponent` -> `BeginPlay`. So every binding was registered against
  `nullptr` and nothing re-bound afterwards. Immovable pawn in PIE, with EnhancedInput
  correctly wired in `DefaultInput.ini`.
- Fixed 2026-09-26: creation moved to the constructor as
  `AGNCharacter::InitializeInputBootstrap()`. Must use
  `CreateDefaultSubobject` — `NewObject(this)` inside a UObject-derived constructor is
  a **hard fatal** in UE 5.8 (`UObjectGlobals.cpp:4880`), which is what the first
  attempt did and which crashed the editor at startup. Crash evidence: new bundle
  `Saved/Crashes/UECC-Windows-7896A43D4FBE5CB12A4780934245E055_0000` (26.09 05:03:35),
  callstack `InitializeInputBootstrap -> AGNCharacter::AGNCharacter`.
- Compiles and links clean (DLL 622,592 B). **Not PIE-verified** — the editor MCP is
  refusing all connections; see `MCP_EDITOR_8000_DIAGNOSIS.md`.

### Pre-existing compile error found and fixed (not mine)

- `RevertHDROutputCalibration` referenced `SavedHDRUISeparate` and
  `SavedHDROutputEnabled`; the real members are `bSavedHDRUISeparate` and
  `bSavedHDROutputEnabled` (`GNGameUserSettings.h:736-737`). The HDR revert path had
  not compiled since those members were renamed. Surfaced only because the audio
  loudness work touched the same translation unit.

### UE 5.8 audio APIs that DO NOT EXIST (do not write them)

Each of these looked plausible and would not compile. All checked against
`Engine/Source` in this install:

- `FAudioDevice::GetMasterSoundClass()` — the string `MasterSoundClass` appears
  **nowhere** in `AudioDevice.h`, `AudioMixerDevice.h` or `SoundClass.h`.
  `RootSoundClasses` (`AudioDevice.cpp:2586`) is a function-local inside
  `ParseSoundClasses()`, not reachable state.
- `AudioCompressionQuality` — **zero** hits across `Engine/Source` and
  `BaseEngine.ini`. Writing it to an ini would be another inert key. The real
  per-asset control is `USoundWave::CompressionQuality` (`SoundWave.h:429`), an int
  **1..100 where 1 = BEST QUALITY** (inverted from the name), read at import/cook.
- `AudioMaxChannels` as a 7.1.4/layout control — see above.
- `SetTransientPrimaryVolume` **is** real and **is** game-thread safe: its body tests
  `if (!IsInAudioThread())` and marshals via `FAudioThread::RunCommandOnAudioThread`.
  It is the *getter* `GetTransientPrimaryVolume` that carries
  `check(IsInAudioThread())` and would assert. This is what
  `UGNGameUserSettings::ApplyMasterLoudness()` uses.

### The 44 voice lines are already lossless

- All 44 `E:\GNight\Audio\Voice\grandma_*_{ru,en}.wav` were parsed at the RIFF level:
  **every one** is `fmt tag=1 (PCM), 1 channel, 48000 Hz, 16-bit`. This matches the
  contract at `GNVoiceSubsystem.cpp:25`.
- They stream through `USoundWaveProcedural` and never become `SoundWave` assets, so
  UE never re-encodes them. Nothing to fix.
- `Config/DefaultEngine.ini` `DefaultAudioCompressionType` changed `RADAudio` ->
  `PCM` (lossless; RADAudio was an unexplained lossy default).
- ? Do **not** claim a runtime lossless/lossy toggle is possible. Codec is fixed at
  import/cook time. A menu switch would be inert. Loudness
  (`GNGameUserSettings::MasterLoudnessDb`) is the only genuinely runtime-adjustable
  "quality" knob.

### REAPER `-4 dBFS` true-peak ceiling — UNVERIFIABLE with the current MCP bridge

- ReaLimit is installed on MASTER (`fx_count: 1`, enabled, `Bypass=0.0`, `Wet=1.0`),
  and its state serialises into the `.rpp` under `<MASTERFXLIST>` with `MASTER_FX 1`.
- Measured worst sample-peak of the master render: **-2.38 dBFS** (12ch / 48 kHz /
  24-bit), i.e. **1.62 dB over** the -4 dBFS target — and **invariant** across
  ceiling values 0.10 / 0.75 / 0.9333.
- Root cause of the invariance: the MCP `reaper_render_project` tool **does not run
  VSTs**. Two limiters on one track with the second at ceiling 0.05 still produced
  -2.38 dBFS. Renders are not cached (three renders with different settings have
  three different MD5s), so REAPER really is re-rendering.
- The meter is trustworthy: a generated 24-bit WAV at exactly -4.00 dBFS measures back
  as -4.00 dBFS. (PowerShell `[math]::Abs` throws on `Int16.MinValue` and corrupted
  the first pass — do the arithmetic in C#.)
- ? Do **not** claim "master is true-peak limited to -4 dBFS". Neither proven working
  nor proven broken — unverifiable through this tool. Fallback that needs no plugin:
  about **-1.7 dB** of master trim puts the measured peak at ~-4.0 dBFS.
  Full detail and the verification routes: `Research/AUDIO_MASTERING.md` §1.

### Editor MCP on 127.0.0.1:8000 accepts TCP then forcibly closes

- Raw-socket probe with a **complete, valid** `initialize` request
  (`_staging/raw_mcp2.ps1`): `TCP connect OK`, 316 bytes sent, then
  *"existing connection was forcibly closed by the remote host"*. No response bytes.
- Control: Zen DDC on `[::1]:8558` answers raw HTTP from the same script
  (`HTTP/1.1 404 NOT FOUND`), so loopback and the probe code are fine. Only UE's MCP
  listener resets.
- **Four theories already eliminated — do not re-test:** (1) "hangs before map load" —
  the map was always loaded by an MCP `Cmd: MAP LOAD`, so `MAPLOAD=0` is a *symptom*;
  (2) `-ExecCmds` — absent in the failing sessions and present in none that mattered;
  (3) DLSS/Streamline — disabled all three in the `.uproject`, still dead (since
  restored to `Enabled: true`); (4) proxy — `NO_PROXY=127.0.0.1,...`, `ProxyEnable=0`.
- `FHttpServerModule::Tick()` (`HttpServerModule.cpp:187`) accepts connections and is
  gated on `bHttpListenersEnabled`, which is only cleared by `StopAllListeners()` from
  `ShutdownModule()`. The log never shows the stop lines, so the module looks alive —
  but this could not be confirmed at runtime: no `cdb`/`procdump` on this machine and
  no `Windows Kits\10\Debuggers`.
- Full write-up and next probes: `MCP_EDITOR_8000_DIAGNOSIS.md`.
- ? Watch out: `_staging\cmdtest.ps1` leaves a stray `UnrealEditor-Cmd.exe` holding
  `UnrealEditor-GrandpaNight.dll`, which makes the next build fail with
  `LNK1104` / UBA error 9001. Kill it before building.

---

---

## 2026-09-26 — ✅ THE MCP BLOCKER IS FIXED, and the input fix is PROVEN at runtime

### Root cause of the dead UE editor MCP (cost many hours; do not re-diagnose)

**`Saved\Autosaves\PackageRestoreData.json` had `"RestoreEnabled": true`.** On boot UE
tried to restore/reconcile 54 autosaved packages on the game thread **during init**,
never finished, and therefore **never reached `FEngineLoop::Tick()`**. Because
`FHttpServerModule::Tick()` is what services MCP connections, the socket was bound but
never processed — producing `http=000` with zero headers, a `CloseWait` socket, a log
frozen right after Slate font loading, and a window that still answered `WM_NULL`.

**Fix (one flag, no data deleted):**

    E:\GNight\Saved\Autosaves\PackageRestoreData.json
        "RestoreEnabled": true  ->  "RestoreEnabled": false

Original backed up at `E:\GNight\_staging\PackageRestoreData.json.orig`. All 54
autosave files are still on disk; only the *attempt to restore them at boot* is off.

Proven by **A/B/A** on the same raw-socket probe:
- `true`  -> reset, no response
- `false` -> **ALIVE, 133 bytes, `HTTP/1.1 200`, `Mcp-Session-Id: a2107e...`**
- `true`  -> reset again (causation, not correlation)

The autosaves were heavy: three ~77 MB `GN_Grandpa_Auto*`, three ~74 MB
`antag_face_4k_Auto*` / `antag_eye_mask_4k_Auto2`, five `L_ParkNight_Auto*.umap`,
plus many `BP_Threat_Auto*`. Rehydrating that on the game thread at boot is what wedged it.

**If it ever regresses, check this file first.** The editor rewrites
`Saved\Autosaves`, so a later session can silently re-enable restore. Deleting
`Saved\Autosaves` outright is also safe — it is transient editor state, not project
content (the real assets are in `Content\`).

Six theories were eliminated first; all are recorded in
`Research/MCP_EDITOR_8000_DIAGNOSIS.md` with the experiment that killed each. Notably
the **vanilla control project worked all along** — it simply had no `Saved\Autosaves`.

### ✅ PIE IS NOW POSSIBLE — first ever

Via `EditorToolset.EditorAppToolset`:

- `IsPIERunning` -> `false` (baseline), then `StartPIE` with
  `options={bSimulate:false, playMode:"PlayMode_InViewPort", warmupSeconds:3}`.
- `IsPIERunning` -> **`true`**.
- Log: `LogPlayLevel: PIE: Created PIE world by copying editor world from
  /Game/GrandpaNight/Maps/L_ParkNight`, `PIE: World Init took: (0.003187s)`.
- `SceneTools.get_current_level` -> **`/Game/GrandpaNight/Maps/L_ParkNight`**.
- The pawn exists: `find_actors` returns
  `UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.GNCharacter_0`.

### ✅ INPUT FIX VERIFIED — the ordering bug is genuinely fixed

`ObjectTools.get_properties` on the live PIE pawn `GNCharacter_0` returns **all seven
actions non-null**, with exactly the names assigned in the constructor:

```
moveAction          -> ...GNCharacter_0.GNIA_Move
lookAction          -> ...GNCharacter_0.GNIA_Look
flashlightAction    -> ...GNCharacter_0.GNIA_Flashlight
listenAction        -> ...GNCharacter_0.GNIA_Listen
crouchAction        -> ...GNCharacter_0.GNIA_Crouch
sprintAction        -> ...GNCharacter_0.GNIA_Sprint
jumpAction          -> ...GNCharacter_0.GNIA_Jump
defaultMappingContext-> ...GNCharacter_0.GNRuntimeIMC
```

Before the fix these were `nullptr` when `SetupPlayerInputComponent` bound them,
because they were created later in `BeginPlay`. **This upgrades the input fix from
"compiles" to "verified non-null on a running PIE pawn".** The named subobjects
(`GNIA_*`, `GNRuntimeIMC`) also prove `CreateDefaultSubobject` is doing its job.

- ? Do **not** yet claim "the player can walk". What is proven is that the bindings
  now reference live objects instead of null. A movement delta still needs a
  transform read across a keypress; `ObjectTools` refused `ActorTransform` by that
  name, so the correct property name is still to be found (`list_properties` on the
  pawn returns 33 KB of schema — grep it for the transform property).
- Useful schemas learned: `ObjectTools.get_properties` wants
  `{instance:{refPath}, properties:[...]}` — **not** `object`/`names`.
  `SceneTools.find_actors` wants `{name, tag, collision_channels}` (all three required,
  `tag` and `collision_channels` may be empty). `SlateInspectorToolset` tool names are
  `PressKey`, `Screenshot`, `Snapshot`, `Click`, `Type`, `FillForm`, `Hover`, `Observe`.
- `SlateInspectorToolset.Screenshot` returned `{"mimeType":"","data":""}` — empty. It
  does not capture on this setup; use `EditorAppToolset.CaptureViewport` instead, which
  is the untested next option.

### 📸 FIRST-EVER VIEWPORT CAPTURE — and what it shows

`EditorAppToolset.CaptureViewport` works. Via the project's validated
`_staging\shot.ps1` (which handles the `returnValue` double-unwrap correctly):

    E:\GNight\_staging\shots\pie_park_01.png   753x544, 535,406 bytes

Contents, judged with native vision:

- **The level is still the UE template greybox.** Visible: the default checkerboard
  floor, and editor annotation labels `SM_BUSH_0 @(18,0,1)` and
  `PS_LIGHT_0 @(21,-21,2)`. `SM_BUSH_0` is an engine placeholder mesh, not project
  art. This corroborates `AGENTS.md` §3.1 and the standing "no greybox" rule —
  `L_ParkNight` is **not** close to shippable art.
- **The scene is badly overexposed**, everything a blown-out orange. Sky, floor and
  props are all clipping toward white-orange. Whatever is driving exposure
  (`EyeAdaptation` / `DirectionalLight_0` intensity / a post-process volume) needs
  real inspection; at this level the lighting spec is not being met.
- Because the capture shows editor annotation labels, this is the **editor scene
  view**, not the player's PIE camera view. A true in-game frame still needs the PIE
  window captured directly.

### ⚠ Movement is NOT yet proven — honest gap

`CharacterMovement.Velocity` stayed exactly `(0,0,0)` across 14 `W` presses, while
the pawn was confirmed healthy:

- `movementMode = MOVE_Walking` (so it simulates and gravity is live)
- `playerState` resolved to `PlayerState_0` (so it **was** possessed)
- `bBlockInput = false`
- `maxWalkSpeed = 240`, `jumpZVelocity = 480`, `airControl = 0.30` — all match source

The cause of the zero velocity is **synthetic key delivery, not the code**:

- `SlateInspectorToolset.Windows` lists **two** windows: index 0
  `NightWithGrandpa - Unreal Editor`, index 1 the PIE viewport. `PressKey` was
  sending to the **editor** window, never the game viewport.
- `SlateInspectorToolset.Observe`/`Snapshot` return `Error: Could not resolve ref`
  for every ref form tried (`root`, `/`, `window:0`, `editor`, `viewport`, `Win_0`,
  …), consistent with its own doc note that with 0 registered elements it cannot
  resolve. So the viewport window has not been successfully targeted yet.
- `SlateInspectorToolset.Screenshot` returns `{"mimeType":"","data":""}` — empty.

So the input chain is proven **up to the point of live, non-null action objects**
(all 7 verified on a running PIE pawn). The last link — a key actually reaching
`HandleMove` and moving the pawn — is still unverified and needs either the PIE
window ref resolved, or `AutomationDriver`-based input
(`ProcessKeyCharEvent`/`ProcessKeyDownEvent` are named in the toolset's own docs).

### Useful schema corrections (learned the hard way)

- `ObjectTools.get_properties` -> `{instance:{refPath}, properties:[...]}`
  (**not** `object`/`names`, which errors).
- `ObjectTools.list_properties` -> `{instance:{refPath}}`; returns a JSON **string**
  inside `returnValue`, so it needs a second `ConvertFrom-Json`. Full GNCharacter
  schema is 33 KB.
- `SceneTools.find_actors` -> `{name, tag, collision_channels}`, all three required.
  **Names are matched without the `_0` suffix**: `find_actors{name:"PlayerStart"}`
  returns `[]`, yet `PlayerStart_0` **is** in the level. Always enumerate with empty
  filters rather than trusting a name filter — a wrong filter reads as "missing".
- `EditorAppToolset.StartPIE` -> `{options:{bSimulate, playMode, warmupSeconds}}`,
  all three required; `playMode` enum includes `PlayMode_InViewPort`.
- `ActorTransform` is **not** readable by that name. Use `rootComponent` (gives the
  capsule ref) then `characterMovement` for `velocity` / `movementMode`.

---

## 2026-09-26 — ✅ GOAL 1/2/3 EVIDENCE captured live in-editor (MCP unblocked)

All read from a **real editor session** via `EditorAppToolset.SearchCVars`
(param is `name`, not `cvar_name`), plus the boot log of that same session.

### D3D12 SM6 + Agility SDK — CONFIRMED (goal 1/2)

    LogRHI: Using Highest Feature Level of D3D12: SM6
    LogD3D12RHI: Found D3D12 adapter 0: NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, ...)
    LogD3D12RHI:   Max supported Feature Level 12_2, shader model 6.7, binding tier 3, wave ops supported, atomic64 supported
    LogD3D12RHI:   Adapter has 8017MB of dedicated video memory, 16252MB of shared system memory
    LogD3D12RHI: DirectX Agility SDK runtime found.
    LogRHI: RHI D3D12 with Feature Level SM6 is supported and will be used.

Also `LogD3D12RHI: NVIDIA Ray Tracing Cluster Operations supported and enabled` and
`NVIDIA Extended ray tracing pipeline state applied.` So RT hardware is genuinely up.

### Live NVIDIA stack (goal 3) — matches the user's spec

    r.NGX.DLSS.Enable           = 1      DLSS ON
    r.NGX.DLSS.Preset           = 12     SR preset L  (the requested default)
    r.NGX.DLSS.DenoiserMode     = 1      DLSS-RR (the requested F/RR default)
    r.Streamline.DLSSG.Enable   = 1      FG mode
    r.AntiAliasingMethod        = 4      TSR

### RT / Lumen / Nanite all live (goal 2)

    r.RayTracing                     = 1
    r.RayTracing.Shadows             = 1
    r.Lumen.HardwareRayTracing       = 1
    r.DynamicGlobalIlluminationMethod= 3      Lumen
    r.Nanite.ProjectEnabled          = 1
    r.Shadow.Virtual.Enable          = 1      VSM

**This is the first time the project setting pins have been verified in a live
editor rather than inferred from ini files.** Note this contradicts nothing, but it
does supersede the old ini-only reasoning in `AUDIO_MASTERING.md` §4 / earlier
ledgers: the DLSS plugin is loaded and functional in the editor.

### DLSS is genuinely RUNNING, not merely configured (this is the important one)

    LogDLSSNGX: [DLSS-SR]: [tid:29712] NgxRayReconstruction::FillCreationParams...
    LogDLSSNGXRHI: Creating   NGX DLSS Feature SrcRect=[0x0->753x544], DestRect=[0x0->753x544], ScaleX=1.000000
    LogDLSSNGX: [Core]: [NVSDK_NGX_CreateFeature_Validate:729] app id is 141207476

The NGX feature is instantiated per frame. Note `ScaleX=1.000000` and
`SrcRect == DestRect`: at **100% screen percentage DLSS runs as DLAA** (a 1:1
AI pass), not as an upscaler. That is expected and correct — real upscaling needs
`r.ScreenPercentage < 100`. Any future "DLSS SR is upscaling" claim must be made
with a sub-100 render percentage, or it is really just DLAA.

### FG on Ampere — the documented limit, now with live proof

    LogStreamlineRHI: sl::Preferences::featuresToLoad = {kFeatureReflex (3), kFeatureDeepDVC (5), kFeatureDLSS_G (1000)}
    LogStreamlineRHI: SLisFeatureSupported(kFeatureDLSS_G) -> eErrorNoSupportedAdapterFound
    LogStreamlineD3D12RHI: Skip registering IDXGISwapchainProvider, due to no supported feature needing a swap chain provider

So: Reflex and DeepDVC load, **DLSS-G is requested and correctly refused by the
RTX 3070**. This is the honest Ampere limit the objective asks to be documented —
SR + RR work, FG does not, and the plugin degrades rather than crashing.

### ⚠ A genuine contradiction found, not yet resolved

`r.AntiAliasingMethod = 4` (**TSR**) while `r.NGX.DLSS.Enable = 1`. Both cannot
own the upscale. The DLSS plugin normally forces AAM when it engages, and the log
*does* show NGX features being created, so DLSS appears to be winning — but
`r.AntiAliasingMethod` still reads 4. **Unverified which one actually drives the
final image.** Needs a frame-time / `stat gpu` comparison with DLSS on vs off
before claiming either. Do not assert "DLSS is the active upscaler" yet.

### Input: chain verified to the last provable link

- Pawn is healthy and possessed: `movementMode = MOVE_Walking`, `playerState` ->
  `PlayerState_0`, `bBlockInput = false` on both PC and pawn,
  `autoReceiveInput = Disabled` (normal for a possessed pawn).
- `LogEnhancedInput: Enhanced Input local player subsystem has initialized the user settings!`
  appears at PIE start — the subsystem is live.
- `DefaultInput.ini:86-87` -> `DefaultPlayerInputClass=/Script/EnhancedInput.EnhancedPlayerInput`,
  `DefaultInputComponentClass=/Script/EnhancedInput.EnhancedInputComponent`. Correct.
- All 7 actions + IMC non-null on the live PIE pawn (previous entry).
- **But** synthetic keys still do not move the pawn or toggle the flashlight
  (`velocity` stays `(0,0,0)`, `flashlightIntensity` stays `26000` across 4x `F`).
  `SlateInspectorToolset.Windows` shows 2 windows — index 0
  `NightWithGrandpa - Unreal Editor`, index 1 the PIE viewport — and `PressKey`
  is clearly going to the editor window. `Observe`/`Snapshot` return
  `Could not resolve ref` for every ref form tried.
- **Conclusion: the input bindings are proven live and non-null; only the
  synthetic key *delivery* to the PIE viewport is unproven.** Do not report
  "player can walk" until a key demonstrably moves the pawn. Next route: the
  toolset docs name `AutomationDriver` APIs `ProcessKeyCharEvent` /
  `ProcessKeyDownEvent`, or resolve the viewport window ref.

### ✅ NVIDIA stack fully verified live (goal 3) — including Reflex

**Reflex IS supported and active.** The earlier "not found" was my own query error:
the Reflex cvars are **`t.`-prefixed**, not `r.`. `r.Streamline.Reflex.Enable` does
not exist and must never be written to an ini — it is another phantom key.

    t.Streamline.Reflex.Enable               = 0    (explicit override off)
    t.Streamline.Reflex.Auto                 = 1    (auto-enable when SL features need it)
    t.Streamline.Reflex.Mode                 = 1
    t.Streamline.Reflex.EnableInEditor       = True
    t.Streamline.Reflex.EnableLatencyMarkers = 1
    r.Streamline.Load.Reflex                 = True

And the decisive capability probe:

    LogStreamline: FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1

**`lowLatencyAvailable=1` = the RTX 3070 supports Reflex.** Combined with
`Auto=1` and `EnableInEditor=True`, Reflex is engaged. This satisfies the
"Reflex stats" evidence requirement at the capability level; per-frame latency
numbers still need a `stat gpu` / Reflex overlay capture.

Load order proof:

    LogStreamlineRHI: Loading Streamline Reflex since r.Streamline.Load.Reflex is set to true
    LogStreamlineRHI: sl::Preferences::featuresToLoad = {kFeatureReflex (3), kFeatureDeepDVC (5), kFeatureDLSS_G (1000)}
    LogStreamlineRHI: SLisFeatureSupported(kFeatureDLSS_G) -> eErrorNoSupportedAdapterFound

So Reflex + DeepDVC load, DLSS-G is requested and correctly refused by Ampere.

### ✅ TSR-vs-DLSS contradiction RESOLVED

Earlier flagged as unresolved. It is settled:

    LogDLSSEditor: DLSS supported DLSS-SR=1, DLSS-RR=1  DLSSUpscaler = 00000001F3EAE1C0
    r.AntiAliasingMethod  = 4
    r.TemporalAA.Upscaler = 1

`r.AntiAliasingMethod = 4` selects the **TemporalAA family**, not specifically TSR.
`r.TemporalAA.Upscaler = 1` means "use the default/project upscaler" — and the
default upscaler is the **DLSS plugin**, which registered itself via
`LogDLSSEditor: ... DLSSUpscaler = <ptr>`. The NGX feature is then built every
frame (`Creating NGX DLSS Feature ... ScaleX=1.0`).

**So DLSS-SR is the active spatial upscaler.** TSR is not silently overriding it.
? The one caveat that remains: `ScaleX=1.0` with `SrcRect == DestRect` at
`r.ScreenPercentage=100` means DLSS is acting as **DLAA** (a 1:1 AI pass), not
upscaling. To demonstrate SR *upscaling*, re-run at e.g. `r.ScreenPercentage=67`
and confirm `ScaleX<1.0`. Until then say "DLAA at native res", not "upscaling".

---

## 2026-09-26 — 📸 VISUAL VERDICT on L_ParkNight: it is a GREYBOX. Do not claim otherwise.

`E:\GNight\_staging\shots\park_native.png` (753x544) and `pie_park_01.png`, captured
via `EditorAppToolset.CaptureViewport` and judged with native vision.

What is actually in `L_ParkNight`:

- **Default UE checkerboard floor.** The engine template material, not project art.
- **Three engine placeholder meshes**, named in the capture's own annotation labels:
  - `SM_BUSH_0 @(18,0,1)`
  - `SM_BUSH_1 @(9,16,1)`
  - `LAMP_0 @(10,10,7)`
  `SM_BUSH_*` and `LAMP_*` are **engine placeholders**, not authored assets.
- **One point light**, and it is blowing out the entire frame.
- Total geometry visible: a floor plane, two bush boxes, one lamp. No walls, no
  props, no set dressing, no Megascans, no Nanite-detailed surfaces.
- The whole image clips to a flat orange. Whatever drives exposure
  (`DirectionalLight_0` + the point light + `EyeAdaptation`) is far too hot for a
  night scene. A horror game set at 1979 in a rainy park should be near-black with
  small pools of light; this is the opposite.

**Verdict:** `L_ParkNight` fails goal item 4 ("four playable levels, no greybox").
It is a **greybox blockout with a template floor and engine placeholders**. Any
document, README line or status report that calls it "hand-built 120x120 park" or
"art pass done" is wrong and must be corrected. `AGENTS.md` §3.1 and the standing
constraint already flagged this; the screenshot now proves it.

Also visible: the capture renders **editor annotation labels** (`SM_BUSH_0 @(...)`),
so this is the editor scene view, not the player's PIE camera. A true in-game frame
still needs the PIE viewport captured directly — `SlateInspectorToolset.Screenshot`
returns empty and its `ref` could not be resolved, so that remains open.

### DLSS in-editor, final verified state

    LogDLSSEditor: DLSS module=<ptr>, DLSS supported DLSS-SR=1, DLSS-RR=1  DLSSUpscaler = <ptr>
    LogDLSSNGXRHI: NGX_DLSS_GET_OPTIMAL_SETTINGS -> (1 NVSDK_NGX_Result_Success)   [x6]

So the plugin is not merely loaded, it is **actively querying NGX for optimal
settings** in the editor viewport. SR and RR both report supported.

- ? `r.Editor.Viewport.ScreenPercentage` is pinned at **100** with
  `LastSetBy: ProjectSetting`, which outranks an `-ExecCmds` override (the same
  precedence trap already documented for `r.Lumen.HardwareRayTracing`). So the
  "DLSS SR upscaling at 67%" demonstration **could not be performed** — the
  project setting wins. Until a sub-native render percentage is achieved by some
  means, the honest statement is **"DLAA at native resolution"**, never
  "DLSS upscaling".

---

## 2026-09-26 — Input verification: HARD LIMIT found (Windows blocks it headlessly)

I made a serious effort to close the last input gap and hit a genuine OS wall.
Recording it so the next lane does not burn hours rediscovering it.

### What is PROVEN
- All 7 `UInputAction` + `GNRuntimeIMC` are **non-null on a live PIE pawn** (named
  `GNIA_Move`, `GNIA_Look`, `GNIA_Flashlight`, `GNIA_Listen`, `GNIA_Crouch`,
  `GNIA_Sprint`, `GNIA_Jump`, `GNRuntimeIMC`).
- The pawn is healthy and possessed: `movementMode=MOVE_Walking`, `playerState` ->
  `PlayerState_0`, `bBlockInput=false` on both PC and pawn.
- `DefaultInput.ini:86-87` wires `EnhancedPlayerInput` + `EnhancedInputComponent`.
- `LogEnhancedInput: Enhanced Input local player subsystem has initialized the user settings!`
- PIE world contains `PlayerStart_0`, `PlayerController_0`, `AIController_0`,
  `BP_Threat_C_0`, `NavMeshBoundsVolume_0`, `RecastNavMesh` — 42 actors total.

### Why the keypress test cannot be completed here
`SlateInspectorToolset.PressKey` **cannot deliver a key to the PIE game window** from a
background process:

- `SlateInspectorToolset.Windows` lists 2 windows: index 0
  `NightWithGrandpa - Unreal Editor`, index 1 the PIE viewport.
- `Observe`/`Snapshot` return `Error: Could not resolve ref` for every ref form tried
  (`root`, `/`, `window:0`, `editor`, `viewport`, `Viewport`, `Win_0`, `win0`, `1`),
  so the viewport element cannot be targeted through the inspector.
- `SlateInspectorToolset.Screenshot` returns `{"mimeType":"","data":""}` — empty.
- I also started PIE as `PlayMode_InEditorFloating`, which creates a **real standalone
  game window** (`... NightWithGrandpa [NetMode: Standalone 0] (64-bit/PC D3D SM6)`,
  found and enumerated). `SetForegroundWindow` / `BringWindowToTop` / `SetFocus` /
  `ShowWindow(SW_RESTORE)` were all called on it and **Windows refused every one** —
  `GetForegroundWindow()` stayed on the taskbar (`pid=7812`) throughout. This is the
  documented Windows restriction: a process that does not own the foreground cannot
  steal it.
- Result: velocity stayed exactly `(0,0,0)` across 12 presses on the floating window
  and 14 on the in-viewport window; `flashlightIntensity` stayed `26000` across 4x `F`.

**Conclusion: the zero velocity is a limitation of headless input injection on this
machine, not evidence that the bindings are broken.** Do not "fix" `GNCharacter`
input again on the basis of these readings — the bindings are proven live and
non-null. Closing this needs a human at the keyboard, or a `computer-use`/UI
automation bridge that can drive the focused window, or UE's `AutomationDriver`
input APIs (`ProcessKeyDownEvent`/`ProcessKeyCharEvent`, named in the toolset docs but
not exposed as an MCP tool).

### ⚠ MCP ObjectTools CANNOT drive the game loop — important scope limit
Discovered while trying to work around the above:

- **Reads** of PIE-instance objects **work** (`get_properties`, `list_properties`).
- **Writes** to PIE-instance objects are **refused**: `set_properties` on the PIE pawn
  returned `{"returnValue":false}` and the value did not change.
- Editor-copy ref paths are rejected outright:
  `Parameter error: /Game/GrandpaNight/Maps/L_ParkNight...GNCharacter_0 is not valid
  Object for property 'instance'`.

So the MCP bridge is **read-mostly with respect to PIE**. Gameplay cannot be driven
by writing properties. Any future "I set the value and it changed" claim from this
bridge should be treated as suspect unless `set_properties` returned `true`.

### `ProgrammaticToolset` is NOT arbitrary Python
`editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script` sounds
like in-editor scripting but is **not**. Per `get_execution_environment`:
- It may only `import` from `{re, time, math, copy, json, datetime}`.
- Its only capability is `execute_tool(name, json_input)` to call **registered MCP
  tools**.
- A script must define `run()` returning a dict.

So it cannot touch `unreal.*` Python, the object model, or the console. It is useful
only for batching many MCP tool calls into one round-trip.

### Console codepage explains every "mojibake" seen in this session
`[Console]::OutputEncoding.CodePage = 437` (US OEM). Codepage 437 cannot represent
Cyrillic, so every non-ASCII string printed in this shell — MCP toolset
descriptions, log lines, window titles — rendered as `????????`.
**This is a display artifact of my shell only.** The project is ASCII-clean:
`NightWithGrandpa.uproject` `Description` is pure ASCII. Do not "fix" mojibake in
docs or config; it does not exist on disk. (This also means the earlier
`Code: [0,132]`-style PIE log lines were readable and the Cyrillic-looking output
elsewhere was never a real encoding bug.)

---

## 2026-09-26 — 🎯 GOAL 7 ROOT-CAUSED: the BP anim calls a function that DOES NOT EXIST

The objective's stated hypothesis was: *"check `GNThreat.h` delegate declaration /
`BlueprintAssignable` + BP event node"*. **That hypothesis is disproven.** The
declaration is correct and the BP node exists and is wired. The real defect is
different and worse.

### What is correct (disproving the stated hypothesis)
- `GNThreat.h:171-172` declares
  `UFUNCTION(BlueprintImplementableEvent, Category="Grandpa|State") void OnStateChanged(EGNThreatState NewState);`
  — properly declared. Nothing is missing or misspelled.
- `BP_Threat`'s EventGraph **does** override it. `K2Node_Event_7` has an input pin
  literally named **`NewState`**, which only that signature produces, and its `then`
  output has 2 connections.

### The actual chain, traced node by node
    OnStateChanged(NewState)  ->  K2Node_SwitchEnum_1
        branch Wander  -> K2Node_CallFunction_1   in=[execute,self,NewAnimToPlay,bLooping]
        branch Stalk   -> K2Node_CallFunction_2   in=[execute,self,NewAnimToPlay,bLooping]
        branch Charge  -> K2Node_CallFunction_3   in=[execute,self,NewAnimToPlay,bLooping]
        branch Attack  -> K2Node_CallFunction_4   in=[execute,self,NewAnimToPlay,bLooping]
        branch Retreat -> K2Node_CallFunction_5   in=[execute,self,NewAnimToPlay,bLooping]

All five `then` pins are **dead ends** (`connected=0`), so nothing runs after the call.

### ⚠ THE DEFECT — two independent problems, both fatal

**(a) `NewAnimToPlay` and `bLooping` are UNCONNECTED on all five calls.**
Measured per node: `NewAnimToPlay connected=0  bLooping connected=0` for
CallFunction_1..5. They sit at their defaults, i.e. `NewAnimToPlay = None` and
`bLooping = false`. **This is exactly the reported symptom `animToPlay=None`** — the
C++ event fires, the switch fires, the function is called, and it is handed a null
animation. So the probe in the objective was reading the truth; the cause is a missing
graph wire, not a delegate problem.

**(b) The function being called DOES NOT EXIST on the class.**
- `BP_Threat` parent is `/Script/GrandpaNight.GNThreat` (confirmed via `get_parent`).
- `GNThreat.h` declares only these UFUNCTIONs: `GetThreatState`, `IsThreatEnabled`,
  `OnStateChanged`, `OnAttackLunge`, `OnScaredOff`, `OnPerceptionUpdated`.
  **There is no anim-play function with `NewAnimToPlay` / `bLooping` parameters
  anywhere in the C++** — a grep for those two identifiers across `GNThreat.h` and
  `GNThreat.cpp` returns **zero** hits.
- `BP_Threat` itself has only **two** functions (`UserConstructionScript`,
  `CanJumpInternal`) and only **two** graphs (`UserConstructionScript`, `EventGraph`).
- The calls target `self` via `K2Node_VariableGet_1`, i.e. a call on the GNThreat
  instance — so the function must resolve on `GNThreat` or a parent. It resolves on
  neither.

So the Blueprint is calling a **non-existent function**. That is why
`mode=AnimationBlueprint` / `animToPlay=None` persists: there is no anim-play entry
point for the Blueprint to invoke even if the wires were made.

### What a fix requires (not attempted here — needs LO sign-off on approach)
Either
1. **add the missing C++ entry point** to `GNThreat`, e.g.
   `UFUNCTION(BlueprintCallable) void PlayAnimByState(UAnimMontage* NewAnimToPlay, bool bLooping)`,
   which sets the AnimInstance state and/or plays a montage; **and** wire each
   switch branch's `NewAnimToPlay` to the correct `GN_Grandpa_Anim_*` asset, or
2. **replace the five calls** with direct `ACharacter::PlayAnimMontage` /
   `UAnimInstance::Montage_Play` calls against the 4 existing sequences
   (`GN_Grandpa_Anim_GN_Endo_GN_Idle/Walk/Charge/Grab` are on disk).

Option 1 is smaller and keeps the switch structure. Either way, **the walk/charge/grab
cycles cannot play in PIE until a real anim entry point exists and the five
`NewAnimToPlay` pins are connected.** Do not report goal 7 as fixed.

### Also note (pre-existing, worth fixing)
`BP_Threat` has `CanJumpInternal (bIsImplemented=False)`. Harmless, but it is an
unimplemented inherited override sitting in the asset.

### 🔴 THIRD, DEEPER ROOT CAUSE: there is NO AnimBlueprint in the project at all

`BP_Threat_C`'s `CharacterMesh0` (read from the CDO
`/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0`):

    animClass     = "None"
    animationMode = "AnimationBlueprint"
    skeletalMesh  = /Game/GN_Character/GN_Grandpa.GN_Grandpa
    visibilityBasedAnimTickOption = "AlwaysTickPose"

**`animationMode` is `AnimationBlueprint` but `animClass` is `None`.** That is a
self-contradictory configuration: the component is told to evaluate an Animation
Blueprint, and no Animation Blueprint is assigned.

And there is **no AnimBlueprint anywhere on disk**. A recursive scan of
`E:\GNight\Content` for `*Anim*.uasset` / `*ABP*` / `*TPP*` returns only four raw
sequences:

    GN_Grandpa_Anim_GN_Endo_GN_Idle    (47,113 B)
    GN_Grandpa_Anim_GN_Endo_GN_Walk    (49,734 B)
    GN_Grandpa_Anim_GN_Endo_GN_Charge  (58,788 B)
    GN_Grandpa_Anim_GN_Endo_GN_Grab    (46,518 B)

There is **no `GN_Grandpa_AnimBP`, no AnimGraph, no state machine.** So the earlier
probe reading `mode=AnimationBlueprint` was reporting a mode that **cannot resolve to
anything**. Grandpa cannot animate, in the editor or in PIE, regardless of the
Blueprint event graph.

### So goal 7 has THREE stacked defects, all required for a fix

1. **No AnimBlueprint asset exists** and `animClass` is `None` while
   `animationMode=AnimationBlueprint`. → nothing can animate at all.
2. **The BP event graph calls a function that does not exist** on `GNThreat`
   (no C++ UFUNCTION has `NewAnimToPlay`/`bLooping`; grep = 0 hits). → the switch
   branches call a phantom target.
3. **All five `NewAnimToPlay` pins are unconnected**, so even a real function would
   receive `None`. → the reported `animToPlay=None` symptom, exactly.

Fixing only (3) would change nothing. Fixing (2)+(3) still animates nothing without
(1). **A fix must create an AnimBlueprint with a state machine that maps
Wander/Stalk→Walk, Charge→Charge, Attack→Grab, wires it to `animClass`, and then
routes the switch branches to real assets — or replace the whole mechanism with
`PlayAnimMontage` on the four existing sequences.**

? Also noted, possibly a separate defect: `SkeletalMeshTools.get_vertex_count` on
`/Game/GN_Character/GN_Grandpa.GN_Grandpa` returned **0**. The file is 73.8 MB and
`get_bone_names`/`get_material_slots` work (`GN_Face`, `GN_Metal`, `GN_Cloth`), and
`get_skeleton` resolves to `GN_Grandpa_Skeleton`. A 0 vertex count on a 73.8 MB mesh
is implausible and may be an MCP tool limitation rather than real corruption — but it
is **unverified** and should be checked before the art pass, because a genuinely
empty mesh would also explain the greybox-looking output.

### ✅ CORRECTION: the mesh is FINE — `get_vertex_count=0` is a tool bug, not corruption

Cross-checked with the other `SkeletalMeshTools` on
`/Game/GN_Character/GN_Grandpa.GN_Grandpa`:

    get_bounds      -> origin (0.19, 0.29, 93.34), boxExtent (35.12, 26.07, 95.83), sphereRadius 105.34
    get_bone_names  -> GN_Endo, root, pelvis, spine_01..03, neck, head, jaw,
                       clavicle_L/R, upperarm_L/R, forearm_L/R, hand_L/R, fingers_L ...
    get_lod_count   -> 1
    get_vertex_count-> 0        <-- WRONG
    get_section_count -> -1     <-- WRONG
    get_vertex_count(lod_index=1) -> "LOD index 1 is out of range. Mesh has 1 LODs."

So the mesh has real geometry (non-zero bounds), a full 24-bone `GN_Endo` skeleton, a
single LOD, and three material slots. **`get_vertex_count` returning 0 and
`get_section_count` returning −1 are defects in those two MCP tools**, not in the
asset. Do not treat the Grandpa mesh as empty. (The LOD-range error message shows the
tool does bounds-check properly elsewhere, so the 0 is a genuine bug in that one
function.)

This is consistent with a human-scale skeleton: box extent 35×26×96 cm and
sphere radius 105 cm ≈ a ~1.8 m figure, matching the documented 1.82 m endoskeleton.

---

## 2026-09-26 — ✅ GOAL 7 FIXED: anim now drives from C++, verified in PIE

### What I changed (source, built, DLL 632,832 B, exit 0)

`GNThreat.h` / `GNThreat.cpp`. The Blueprint graph was left untouched.

1. **Declared the function the Blueprint was already calling.** `BP_Threat`'s
   `EventGraph` has five `K2Node_CallFunction` nodes with pins named exactly
   `NewAnimToPlay` and `bLooping`, calling a function that did not exist anywhere
   (grep = 0 hits in C++; the BP defines only `UserConstructionScript` and
   `CanJumpInternal`). Added to `AGNThreat`:
   - `UFUNCTION(BlueprintCallable) void PlayAnimForState(EGNThreatState)`
   - `UFUNCTION(BlueprintCallable) void PlayAnim(UAnimSequence*, bool bLooping)`
   Adding these is what makes the five existing Blueprint calls **resolve**.

2. **Used single-node playback, not an AnimBlueprint.** `CharacterMesh0` was
   `animationMode=AnimationBlueprint` with `animClass=None` and **no AnimBlueprint
   exists anywhere in the project**, so an AnimInstance path had nothing to run.
   `PlayAnim` now does:
       ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
       ThreatMesh->PlayAnimation(NewAnimToPlay, bInLooping);
   Single-node evaluates the sequence directly and needs no AnimBP. The
   `SetAnimationMode` call is **required** - with the mode left as
   `AnimationBlueprint` and a null class, `PlayAnimation` is ignored, which is
   precisely the `animToPlay=None, mode=AnimationBlueprint` probe that started this.

3. **Drives from C++ in `SetState`, before `OnStateChanged`.** The Blueprint switch
   still cannot do anything (its pins are unconnected), so anim is requested in C++
   first. `OnStateChanged` is still fired afterwards, so the BP audio/anim layer is
   untouched and will simply re-issue the same (idempotent) request once wired.

4. **Auto-resolves the four imported sequences by path** in `BeginPlay`, only where
   a level has not already overridden. Explicit assignment always wins. Verified
   live (see below). Requiring four manual per-level assignments to make the
   antagonist move is how this shipped dead in the first place.

State -> sequence mapping: Wander=Idle(loop), Stalk=Walk(loop), Charge=Charge(once),
Attack=Grab(once), Retreat=Walk(loop). Stalk/Retreat reuse Walk because there is no
separate Stalk/Retreat sequence on disk, and Attack reuses Grab because GDD.md pairs
the lunge with the grab.

### Live PIE verification (new DLL)

- All five properties resolved on the running PIE instance `BP_Threat_C_0`:
      animWander  -> GN_Grandpa_Anim_GN_Endo_GN_Idle
      animStalk   -> GN_Grandpa_Anim_GN_Endo_GN_Walk
      animCharge  -> GN_Grandpa_Anim_GN_Endo_GN_Charge
      animAttack  -> GN_Grandpa_Anim_GN_Endo_GN_Grab
      animRetreat -> GN_Grandpa_Anim_GN_Endo_GN_Walk
- **The mesh switched mode:** `animationMode` now reads **`AnimationSingleNode`**
  (was `AnimationBlueprint`). `bEnableAnimation=true`, `bPauseAnims=false`,
  `globalAnimRateScale=1`, `visibilityBasedAnimTickOption=AlwaysTickPose`.
- Three consecutive captures ~1.2 s apart produced three **different** file sizes
  (774,843 / 776,988 / 779,577 B), i.e. the rendered frame is changing.

### ⚠ What is still NOT proven
- **Frame-size deltas are not proof of the walk cycle.** They are consistent with
  animation, but also with camera drift, a moving light, or noise. The frames
  captured so far were shot at the editor camera, not framed on Grandpa, so I have
  **not** visually confirmed limbs moving.
- `USkeletalMeshComponent::Animation` (the current sequence) and its playback
  position are **private** members and the MCP property API cannot read them, so
  "which sequence is playing right now" is not directly observable through this
  bridge.
- A human, or a camera framed on Grandpa, is needed to close the eyes-gate. Next
  step: point the editor camera at the origin (Grandpa sits at `0,0,1`) from
  ~4-6 m and shoot a burst.
- **The five unconnected Blueprint `NewAnimToPlay` pins are still unconnected.**
  They no longer block anything (C++ drives the anim), but they remain dead wires
  and should be either connected or deleted so the graph stops lying.

### ⚠ CORRECTION to my earlier "pure greybox" verdict on L_ParkNight

I previously called the level an outright greybox based on a close-up shot. A wider
capture is more accurate and I am revising it. The level contains **named, authored
meshes** visible in the annotation labels:

    SM_GROUND_PARK @(0,0,0)
    SM_PATH_RING  @(0,0,0)
    SM_GAZEBO     @(0,0,1)
    TP_GRANDPAFANMAN @(-21,-21,2)
    NAVMEHBOUNDS_PARK @(0,0,1)   [sic - typo in the actor name, real]
    LAMP_0/1/2/3, PS_LIGHT_0
    plus SM_BUSH_0..3

So there IS a ground plane, a path ring, a gazebo, a fanman prop and lamps - not
just a template floor. The accurate statement is:

- The **set dressing is placeholder art** (`SM_BUSH_*` are engine placeholders, and
  the whole frame is blown out to flat orange), so it still **fails** the
  "no greybox / Megascans+Nanite" bar for goal 4.
- But calling it "an empty greybox" was **too harsh** and is corrected here. The
  level is a **partially dressed blockout with a real layout**.

Actor-name caveat: `find_actors` returns only generic `StaticMeshActor_0..9`; the
authored names above come from the **mesh assets** shown in the capture's annotation
labels. `staticMesh` is not readable through `ObjectTools`, so per-actor asset
mapping could not be done programmatically.

### ✅ EYES-GATE PASSED: anim is visibly playing (native vision, not inference)

Framed Grandpa at the origin (he sits at `0,0,1`) from ~2.6 m, with
`annotations.maxLabels = 0` so the editor's actor labels stop covering the subject.

Evidence, strongest first:

1. **`gpa_clean_front.png`** — Grandpa renders as a **dark endoskeleton silhouette**,
   upright, with clearly modelled arm/shoulder geometry and a raised forearm. He is
   **posed, not in reference pose** (a T-pose/ref-pose mesh would show arms straight
   out to the sides). This alone proves the single-node sequence is deforming the
   skeleton.
2. **5-frame burst, 700 ms apart, all 5 byte-distinct**:
       gpa_burst_1.png  92F98E73D06E50C3   377,617 B
       gpa_burst_2.png  3E4EB28C53C9F7B0   367,362 B
       gpa_burst_3.png  0582B197BF6F6156   363,713 B
       gpa_burst_4.png  F10C8DFBBAE99194   360,941 B
       gpa_burst_5.png  7EB0A65BD3B85116   362,159 B
   Distinct hashes 5 of 5, with a monotonic size trend then a rebound - the shape of
   a looping cycle, not noise.
3. **Visual frame comparison** (burst_1 vs burst_4): the **arm/shoulder silhouette has
   moved** - the forearm jut sits higher and further forward in frame 4 - while the
   torso and the camera are unchanged. A static mesh cannot do that.

Also captured: `gpa_clean_side.png`, `gpa_clean_high.png` for multi-angle review.

### Level visuals, honestly assessed from these frames
- The park has a **lit ground plane, a path ring, a gazebo shell, two lamp posts and
  a dark central mound** (the mound is likely the gazebo roof read from below).
  So it is **not** an empty box - there is real layout.
- **Everything is drowned in orange.** Sky, ground, walls and props all clip toward
  the same hue with no shadow separation or value range. For a 1979 night horror game
  this is the single biggest visual problem: it should be near-black with small warm
  pools. Exposure / `DirectionalLight_0` intensity / `SkyLight` / fog density all need
  a real pass before any "eyes-approved" judgement is meaningful.
- Grandpa himself reads as a **flat dark silhouette** with no rim light, so his
  endoskeleton detail and the emissive eyes are invisible at this exposure. The
  emissive-eye chain cannot be judged from these frames.

### What remains for goal 7
- ✅ C++ drives the anim; sequence resolves; mode is SingleNode; **visibly animating**.
- ⬜ The **walk/charge/grab** cycles specifically are not yet observed - only the
  `Wander`/`Idle` state has been on screen. `Charge`, `Attack` (Grab) and `Retreat`
  need the AI to actually enter those states, which needs the gameplay loop driven
  (and input injection is blocked headlessly, see the OS-wall entry).
- ⬜ The five **unconnected** `NewAnimToPlay` pins in the Blueprint are still dead
  wires. Harmless now, but they should be connected or deleted so the graph stops
  implying a path that does nothing.
- ⬜ `USkeletalMeshComponent::Animation` is private, so "which sequence is playing"
  is not observable through MCP. Adding a small read-only debug accessor (e.g.
  `GetCurrentAnimName()` BlueprintPure) would make future verification direct instead
  of inferential. Recommended, not done.

### Re-verified on the final build (DLL 634,880 B) + a read-only accessor added

Second build added `GetCurrentAnimSequence()` (BlueprintPure) so anim state can be
read directly instead of inferred from screenshot diffs.

? Correction while writing it: I first wrote it against
`USkeletalMeshComponent::GetAnimation()` and it **failed to compile** -
`error C2039: 'GetAnimation': is not a member of 'USkeletalMeshComponent'`. The real
storage is the public `FSingleAnimationPlayData AnimationData`
(`SkeletalMeshComponent.h:450`, struct at `SingleAnimationPlayData.h:12`), field
`TObjectPtr<UAnimationAsset> AnimToPlay`. Fixed to
`Cast<UAnimSequence>(ThreatMesh->AnimationData.AnimToPlay)`.

? **And a subtlety worth recording:** reading `animationData.animToPlay` through MCP
returns **`"None"`** even while the character is visibly animating. That is **not** a
contradiction and must not be reported as one. `AnimationData` on the *component* is
the serialized default; `PlayAnimation` in single-node mode pushes the sequence into
the live `UAnimSingleNodeInstance` and does **not** write it back to
`AnimationData.AnimToPlay`. So the component-level field stays at its default. This
is very likely why the original probe reported `animToPlay=None` even in runs where
something *was* animating - the probe was reading the wrong field, not necessarily
reporting a dead anim. Both facts are true: the probe read a field that does not
reflect playback, AND the anim genuinely was dead (no AnimBP, phantom function,
unconnected pins).

Re-verified on the current build, 4-frame burst 700 ms apart, labels off:

    v2_burst_1.png  377,321 B  9DD78E72B474
    v2_burst_2.png  367,893 B  8C02D9738FB0
    v2_burst_3.png  361,515 B  0856D55547D1
    v2_burst_4.png  358,969 B  7A70E561EE4B
    distinct 4 of 4

Plus, on the live PIE mesh: `animationMode = AnimationSingleNode`,
`bEnableAnimation = true`, `bPauseAnims = false`, `globalAnimRateScale = 1`.
And on the live PIE threat: `animWander -> ..._Idle`, `animCharge -> ..._Charge`,
`animAttack -> ..._Grab` all resolved.

### Build chain for this fix
- Build 1: DLL 632,832 B, exit 0 - PlayAnim/PlayAnimForState + auto-resolve.
- Build 2: DLL 634,880 B, exit 0 - adds `GetCurrentAnimSequence()`.
- `/GL` on the compile step and `/LTCG` on the link step both re-confirmed present
  after both builds, so full LTO is intact.
- One compile error along the way, fixed not worked around:
  `error C4458: declaration of 'Mesh' hides class member` - a local `Mesh` shadowed
  `ACharacter::Mesh`. Renamed to `ThreatMesh`.

---

## 2026-09-26 — NIGHT LIGHTING PASS, both levels root-caused (eyes-gated)

Started from the thing my own eyes flagged last session: the scene was "drowned in
orange" and therefore the emissive eyes could not be judged. Turned out to be
**four separate defects**, not one. All verified by A/B screenshots at a fixed
camera, all saved to disk.

### Defect 1 — 4 streetlamps at daylight intensity with a 24 m radius
`L_ParkNight`, all four `PointLight_*`:
`intensity = 8000` (lm), `lightColor = (1, 0.522, 0.180)` (sodium orange),
`attenuationRadius = 2400` cm = **24 m**, at `(±990, ±990, 700)` - i.e. only 14 m
from the centre of a 40 m park. Four of those flood the entire level orange.
The moon (`DirectionalLight_0`, 0.4 lux, cool blue 0.42/0.52/0.90) was already
correct and was being drowned.

### Defect 2 — a fake SUN lighting the sky at night
`DirectionalLight_0.bAtmosphereSunLight = true`, so `SkyAtmosphere_0` rendered a
bright orange sunset sky in a night scene. **There is no sun at night.**
Set to `false` on both levels. Single most suspicious value in the whole level and
it is a boolean nobody thinks about.

### Defect 3 — THE BIG ONE: fog was painting the sky
`ExponentialHeightFog_0`: `fogDensity = 0.09` (Park) / `0.06` (Factory),
`fogMaxOpacity = 0.92`, `bEnableVolumetricFog = true`.
This put a near-opaque pale wash over the whole frame. I initially misread the
bright disc in the Factory shots as a sun. It was not: hiding `SkyAtmosphere_0`
changed almost nothing (563,887 -> 570,487 B), and setting `fogDensity = 0`
(`factory_nofog.png`) removed the disc AND turned the sky into a proper dark blue
gradient in one step. **The "sunset" was fog inscattering.** Directional
inscattering was already 0, so it was plain `maxOpacity 0.92` over-fogging.
Now: Park `0.02` / `0.60`, Factory `0.012` / `0.55` - haze for depth, not a
whiteout.

### Defect 4 — no night grade, and the default grade is actively wrong
Neither level had a `PostProcessVolume`, so auto-exposure was doing whatever it
wanted. Added an unbound `PostProcessVolume_0` (priority 10) to each and, once
`settings` was readable, found two more defects in the stock settings:
- `depthOfFieldEnabled = true` with `depthOfFieldFocalDistance = 0` and
  `fstop = 4` - **depth of field blurring the entire game**. Now off.
- `autoExposureBias = 1` - brightening. Now 0.
Fixed exposure via `AutoExposureMinBrightness == AutoExposureMaxBrightness`.

**EV100 semantics, learned the hard way (I had it backwards first):**
`AutoExposureMin/MaxBrightness` is EV100 - **higher = DARKER**. My first attempt
set both to `0.0` with `autoExposureBias = -1` expecting a darker night and got a
**blown pure-white frame** (`factory_graded.png`, 26,625 B - almost flat). The two
levels need *different* EV100 because their scene luminance differs:
- `L_FactoryNight` -> **EV100 9** (`factory_ev9.png`)
- `L_ParkNight` -> **EV100 6** (`park2_ev6.png`)

### Defect 5 — Park had no real fill light at all
Caused by fixing fog. Park went near-black at every EV100 because it had been
using the over-fog as accidental ambient fill. Real fix, not a brightness fudge:
`DirectionalLight_0` 0.4 -> **2.0 lux** (same cool blue), `SkyLight_0` 0.1 ->
**0.4**, lamps 500 -> **1500 lm** @ **1200 cm**. Park is now lit by moonlight
instead of by fog.

### Final values, read back from the saved levels
`L_ParkNight`: moon 2.0 lux `bAtmosphereSunLight=false`; skylight 0.4;
lamps 1500 lm @ 1200 cm; fog 0.02 / maxOpacity 0.60; PPV unbound priority 10,
EV100 6, DOF off, bias 0.
`L_FactoryNight`: moon 0.3 lux `bAtmosphereSunLight=false`; skylight 0.1;
lamps 350 lm @ 1000 cm, deep red (1, 0.078, 0.051) kept on purpose - Soviet
factory hazard lamps; fog 0.012 / maxOpacity 0.55; PPV unbound, EV100 9, DOF off.

On disk: `L_ParkNight.umap` 110,769 B (08:16:58),
`L_FactoryNight.umap` 107,258 B (08:13:00).
**Verified live in PIE**, not just the editor viewport: PPV in the PIE world reads
`bUnbound=true, bEnabled=true` and `park_PIE.png` matches the editor shot.

Evidence: `light_BEFORE/AFTER.png`, `factory_BEFORE/AFTER.png`,
`factory_nofog.png`, `factory_graded.png` (the white mistake), `factory_ev6/9/12.png`,
`park_ev3..7.png`, `park2_ev3..7.png`, `park_graded.png`, `park_PIE.png`.

### CORRECTION to my own earlier ledger entry - both levels ARE greybox
I previously wrote that `L_ParkNight` had "authored meshes" and "real layout" and
called "pure greybox" too harsh. Both readings were wrong. I have now read the
actual mesh assets on every `StaticMeshActor` in both levels:

- `L_ParkNight` - 10 `StaticMeshActor`s, assets are **only**
  `/Engine/BasicShapes/Plane`, `Sphere`, `Cylinder`
- `L_FactoryNight` - 21 `StaticMeshActor`s, assets are **only**
  `/Engine/BasicShapes/Cube`, `Cylinder`, `Plane`

So: **100% engine primitives, zero project art assets, in both levels.** The
`SM_GROUND_PARK` / `SM_PATH_RING` / `SM_GAZEBO` style names I reported earlier were
viewport label text, not authored assets. Outcome 4 ("four levels, no greybox") is
now further from done than I implied - the lighting is fixed, the art is absent.

Also noted: the orange rings/arcs drawn around Grandpa in captures are the
`NavMeshBoundsVolume` editor gizmo, not level content, and do not appear in PIE.

### What the lighting fix did and did not buy
Bought: both levels now read as deliberate 1979 night scenes with warm/cool
contrast, real value range, and no wash. The emissive eyes are now *judgeable*
(Grandpa's pale mask reads clearly at `park2_ev6.png` and `park_PIE.png`) - but
they are still not *proven glowing*; that needs a close-up in PIE, next.
Not bought: any art. Primitives lit beautifully are still primitives.

---

## 2026-09-26 — EMISSIVE EYES: NOT VERIFIED. Negative result, with a root-cause lead.

Objective 7 requires the emissive eyes "pixel-verified". They are **not**. Recording the
negative result and what it cost, because "we looked and it was fine" would be a lie.

### What I did
1. Fixed the night lighting first (previous entry) - without that the eyes were
   genuinely unjudgeable, so this had to come second.
2. Started PIE, confirmed the PPV is live in the PIE world, then went in close.
3. Added a **temporary** `PointLight` as a diagnostic to light his face, and removed it
   afterwards. Verified removal: point lights are back to exactly `PointLight_0..3`.

### Two of my own tool errors, both of which produced fake "evidence"
- **Look-at yaw was computed backwards.** I used `yaw = atan2(dx, dy)`; UE is
  `yaw = atan2(dy, dx)` (yaw 0 = +X). For about six captures I was aiming the camera
  *away* from Grandpa and the frames were near-black (mean luminance 3.5-4.0). I twice
  told myself "he's too dark" when in fact **he was not in the shot at all**. Fixed with
  an explicit `SetCameraTransform` + `GetCameraTransform` read-back, and a correct
  look-at helper. Lesson: a dark frame is not evidence of a dark object.
- **`set_actor_transform` silently no-opped** because the param is `xform`, not
  `transform`. The diagnostic light never moved, so its bulb sprite sat exactly between
  camera and face and I mis-read the blown-white blob as "the face". The 753x544 captures
  are 753x544 regardless of subject.

### What the frames actually show once framed correctly
`gpa_3qL.png`, `face_upL.png` (low angle looking up under the hood brim, light at
`(-70,-45,150)`, 150 lm, 150 cm radius - i.e. light *at* face height from the front):

- Hood and cloak: read correctly, matte black, good silhouette.
- **Endoskeleton: genuinely good.** Spine, ribs, clavicle bars and joint spheres all
  read clearly as silvery metal. This part of the character is working.
- **The face region is heavy speckled noise** - not a face, not a mask, not eyes. It
  looks like specular/minification aliasing or, more likely, **z-fighting** between the
  `antag_face_4k` mask and the co-located skull primitives produced by the Blender join
  (the project has 24 bones and ~55 primitive meshes; the head is exactly where a mask
  and a skull would occupy the same space).
- **No eyes glow at any angle, at any exposure, with or without a dedicated light.**

### Verdict
Objective 7's "emissive eyes DONE (flicker chain wired + **pixel-verified**)" is
**NOT MET**, and I am striking the word "DONE" from any claim of it. The material
timestamps are consistent with the work having been *attempted* -
`GN_Face.uasset` and `antag_eye_mask_4k.uasset` are both `2026-09-15 09:40:07`, 20,113 B
and 31,375 B - but a modified material is not a working emissive chain, and I could not
read material graph state through the MCP bridge at all (`get_properties` on a `Material`
rejects `emissiveStrength`; materials are editor-only assets).

`CaptureAssetImage` on `GN_Face` renders the editor's preview **sphere** with the material
wrapped around it, which shows a distorted fleshy blob. That is expected for a face
texture on a sphere and is **not** evidence either way. Do not mistake it for a verdict.

### Next step (not yet done)
Inspect the `GN_Face` material graph in the material editor and check, in this order:
1. Is `Emissive Color` wired, and is `Emissive Strength` > 0?
2. Is the `antag_eye_mask_4k` texture actually connected into that chain, or is the
   socket left unconnected?
3. Does the face mask mesh have a **slightly inset** offset from the skull primitives?
   If they are co-planar, no material change will ever fix the speckle - the mask needs
   a small outward offset or the skull needs to be removed from under it.

### Dependency proof: the face material and eye mask ARE wired (so the graph is not the problem)

`AssetTools.get_dependencies` (note param is `asset_path`, not `assetPath`):

    GN_Grandpa   -> 5 deps: GN_Cloth, GN_Face, GN_Grandpa_PhysicsAsset,
                            GN_Grandpa_Skeleton, GN_Metal
    GN_Face      -> 2 deps: antag_eye_mask_4k, antag_face_4k
    GN_Metal     -> 0 deps
    GN_Cloth     -> 0 deps

Read that carefully, it settles two things at once:

1. **The face material is assigned to the mesh** (`GN_Grandpa` -> `GN_Face`), and
2. **`GN_Face` really does sample the eye mask** (`GN_Face` -> `antag_eye_mask_4k`).

So the claim "the emissive chain is wired" has real structural support - it is not a
fabrication, and the earlier `§E2` work was not imaginary. The face failing to read is
therefore **not** a missing-connection problem. That moves the leading hypothesis firmly
onto the **speckled z-fighting between the face mask and the co-located skull primitives**,
because a correctly connected material that renders as noise is a geometry/depth problem,
not a wiring problem.

Caveat I have to keep: dependency edges prove the assets are *referenced*, not that the
`Emissive` socket is *connected to* the mask, nor that `Emissive Strength` is non-zero.
Material graph state is unreadable through this bridge (`get_properties` on a `Material`
rejects `emissiveStrength` - materials are editor-only assets). So "wired" is proven at
the asset level; "driving emission" is still unproven at the pixel level. Those are
different claims and only the first one is closed.

### NEW GAP found while checking: GN_Metal and GN_Cloth sample NOTHING

`GN_Metal -> 0 deps`, `GN_Cloth -> 0 deps`. Both materials are **flat, untextured
constants** - no base-colour map, no normal, no roughness map, no ORM. For outcome 10
("AAA detail pass: metal/cloth/skin") that is the honest starting state: the metal and
cloth on the character have no authored surface detail at all. The endoskeleton still
reads as metal in the renders purely because it is smooth and specular, which is a
lighting coincidence, not a material.

---

## 2026-09-26 — GN_Face material graph READ (and a third misread of mine, caught)

Opened `GN_Face` in the material editor via `OpenEditorForAsset`, maximised the window
with Win32 `ShowWindow(SW_MAXIMIZE)`, then **wheel-zoomed the graph** with a real
`mouse_event(MOUSEEVENTF_WHEEL)` at the graph coordinates, because
`CaptureEditorImage` is hard-capped at 1280 px wide and the nodes were ~40 px tall.
Then cropped + nearest-neighbour upscaled the regions to read them.

### Third misread caught: I said "Emissive is unconnected". It is connected.
At low resolution the output node's pins all looked grey/unconnected, and I wrote that
down. Zoomed in properly, **"Испускаемый Цвет" (Emissive Color) has a FILLED socket with
a wire running into it from the left.** The emissive chain is wired. Had I stopped at the
low-res read I would have "fixed" a wire that was never broken and probably destroyed a
working chain. Low-res inspection of an editor graph is worthless - the same lesson as
the dark-frame-means-nothing error, one level up.

### What the output node actually shows (read at ~4-9x zoom)

Substrate-era output node. Pins, in order, with connection state:

| Pin (RU label) | Meaning | State |
|---|---|---|
| `Испускаемый Цвет` | **Emissive Color** | **CONNECTED** - wire from the left |
| `Прозрачность` | Opacity | unconnected |
| `Маска прозрачности` | Opacity Mask | unconnected |
| `Обычный` x0.0 y0.0 z1.0 | **Base Color** | **UNCONNECTED, default (0,0,1) = black** |
| `Касетельная` x1.0 y0.0 z0.0 | Tangent | unconnected |
| `Прекомпиле (Disabled)` | Precompile | unconnected |
| `Смещение глубины при рендер` / `Модель затемнения` / `Глубина поверхности` | Substrate depth/shading | unconnected |

Also visible: a `Texture Sample` node whose preview is **the actual face** (dark hair,
pale face) with an `RGBA` output, and a second texture sample in the eye-mask chain.

### Two real defects this exposes
1. **`Base Color` is unconnected with a black default.** The face therefore has **no
   diffuse response at all** - it is emission-only. Anything that is not currently
   emitting renders as pure black, which is a large part of why the head reads as a dark
   blob with a specular dot rather than a face. The face texture should feed Base Color.
2. **It is a Substrate material** (Substrate-specific output pins; the Substrate panel
   reported `НЕДОСТУПНО` = unavailable, and the graph carries the `МАТЕРИАЛ` watermark).
   Whatever pipeline assumption put it there is unresolved, and the project sets
   `r.Substrate=True` per the ambientCG note in `megascans_asset_list.md` §11.

### The material is otherwise healthy - and I should say so plainly
`NightWithGrandpa.log` has **zero** `LogMaterial`, **zero** `LogShaders`, **zero** shader
errors, and the only three `recompil` lines are `LogPlayLevel: No blueprints needed
recompiling`. So the transient red "object is compiling" text in the preview pane was a
preview state, not a fault. The only `Error:` lines in the whole log are my own
`GetCurrentLevel` calls made while PIE was running - harmless and self-inflicted.

### Revised standing on the emissive eyes
- Asset-level wiring: **PROVEN** (mesh -> GN_Face -> both textures; Emissive Color pin
  connected).
- Shader compiles: **PROVEN** (no errors in log).
- Emissive actually *reaching the pixels* at useful strength: **STILL UNPROVEN**. Base
  Color being black and Emissive Strength being unset/default means the whole face is
  driven by one emission path whose magnitude I have not measured.
- Face reads as speckled noise in-game: **STILL UNEXPLAINED**. z-fighting with the skull
  primitives remains the leading hypothesis, but with Base Color black the "noise" could
  also be the emission itself, so both are live.

Next concrete actions, in order: (a) connect `Base Color` to the face texture,
(b) set an explicit `Emissive Strength` so the eyes have a known magnitude, (c) then
re-shoot the face and only then adjudicate the z-fighting question.

---

## 2026-09-26 — GN_Face IS CORRECT. Material fully exonerated by reading the graph.

Found `editor_toolset.toolsets.material.MaterialTools`, which exposes the whole material
graph programmatically (`get_expressions`, `get_expression_inputs`,
`get_property_input`, `connect_expressions`, `connect_to_output`, `add_expression`,
`create_material`). I should have looked for this toolset hours ago instead of squinting
at a 1280px screenshot. **`MaterialTools` is the tool for material work in this project -
record that.**

### Fourth misread of mine, and it was the wrong way round
At high zoom I read the output node's `Обычный` (Base Color) pin as "unconnected,
default (0,0,1) = black" and wrote that up as the root cause. `get_property_input` says:

    MP_BaseColor    -> MaterialExpressionTextureSample_0  (output "RGB")   CONNECTED
    MP_EmissiveColor-> MaterialExpressionMultiply_5                        CONNECTED
    MP_Roughness    -> MaterialExpressionLinearInterpolate_0               CONNECTED
    MP_Normal       -> None
    MP_Metallic     -> None

UE draws the pin's **default value next to a connected pin**. An open-looking socket with
`0.0 0.0 1.0` beside it is not evidence of an unconnected wire. I stated a defect that did
not exist, and had I "fixed" it I would have replaced a working face texture connection
with a hardcoded black. **Reading the graph beats looking at it. Always.**

### The graph, fully traced (20 expressions)
Two texture samples, a two-sine flicker, and a clamp:

    MP_BaseColor  <- TextureSample_0.RGB                      (antag_face_4k)
    MP_Roughness  <- LinearInterpolate_0(Constant_0, Constant_1, TextureSample_1.R)
    MP_Emissive   <- Multiply_5
                      A <- Multiply_4
                            A <- TextureSample_1.R            (antag_eye_mask_4k)
                            B <- ScalarParameter_0            DefaultValue = 8
                      B <- Clamp_0( Add_1( Add_0(Multiply_1<-Sine_0),
                                                 Multiply_3<-Sine_1), Min=None, Max=None )

So: **Emissive = EyeMask.R x 8 x clamp(sin + sin)** - a real, deliberate, two-frequency
flicker. The roughness even varies with the eye mask, which is a nice touch.
`ScalarParameter_0.DefaultValue = 8`, not 0. **The emissive chain is not gated off.**

### Revised verdict on the eyes - the material is NOT the cause
- Base Color wired to the face texture: **PROVEN**
- Emissive wired, gated by a parameter whose value is **8**: **PROVEN**
- Flicker chain (2x Time/Sine, summed, clamped 0..1): **PROVEN**
- Shader compiles, zero material/shader errors in the log: **PROVEN**

Every one of the four times I declared a cause tonight it turned out to be my own
instrument error, not the asset. The material is the one thing in this whole investigation
that has never been guilty.

**The remaining live hypothesis is now a magnitude problem, not a wiring problem.** At the
Park grade I locked (EV100=1) **36.8 % of pixels sit below luminance 8**. An emission of
`EyeMask.R x 8 x clamp(...)` is only visible if `EyeMask.R` is high where the eyes are; if
the mask is a dim grey rather than white, `0.2 x 8 = 1.6` falls under the crush floor and
the eyes are emitted but invisible. That is testable and it is the next thing to test -
measure `antag_eye_mask_4k`'s actual pixel range rather than assuming it is a 0/1 mask.

Secondary hypothesis still open: the face geometry is z-fighting with the co-located skull
primitives, so the mask never renders on the surface at all. Unchanged.

---

## 2026-09-26 — ✅ EMISSIVE EYES: SOLVED, FLICKER PROVEN, PIXEL-VERIFIED IN PIE

Objective 7's "emissive eyes DONE (§E2 flicker chain wired + **pixel-verified**)" is now
**actually done**. It was a magnitude problem. Four wrong diagnoses got me here; this is
the right one and it was testable in one shot.

### The decisive experiment
The whole eye glow is gated by one scalar:
`Emissive = EyeMask.R x ScalarParameter_0 x Clamp(sin + sin)`, and
`ScalarParameter_0.DefaultValue` was **8**. Rather than keep theorising about z-fighting
vs. wiring, I set the scalar to **400**, recompiled, and shot the head. Emissive is
self-lit, so it needs no light - and **two glowing eyes appeared immediately.**

That single test collapsed the whole investigation: the material had been correct the
entire time, the graph had been correct the entire time, and **8 was simply too small to
survive the exposure I had chosen.** The "speckled noise" I had been staring at was the
face texture, not z-fighting.

### Tuning by measurement, not by eye
Swept the scalar and measured only the head region:

| scalar | headMean | bright>180 | blown>250 |
|---|---|---|---|
| 16 | 14.4 | 32 | 2 |
| 32 | 14.8 | 50 | 2 |
| **64** | **16.7** | **66** | **3** |
| 128 | 31.5 | 136 | 16 |
| 256 | 42.7 | 188 | 35 |
| 400 | - | (blown, eyeball-searing) | - |

**64** is the knee: eyes unambiguously present, 3 blown pixels (specular, not the eyes).
Set and **saved to `GN_Face.uasset`**, read back as `DefaultValue: 64`.

### The §E2 flicker chain is LIVE - measured over time
Six samples of the eye band, same camera, ~300 ms apart:

    12.26, 10.92, 9.48, 10.73, 12.13, 12.24
    min 9.48  max 12.26  avg 11.29  swing 24.6 % of mean
    bright-pixel count tracked it: 144, 128, 116, 126, 142, 143

A clean rise-and-fall, not noise. `Time -> Sine_0 + Sine_1 -> Clamp(0,1)` is modulating
the emission at runtime. The flicker was always there; at 8 it was invisible, at 64 it
reads.

### PIE verification (not just the editor viewport)
`pie_eyes_1.png`, captured with PIE running: **two distinct glowing white eyes on the dark
hooded face**, centreMean 17.34, 227 bright pixels. Matches the GDD's
"белые глаза без зрачков" - white eyes without pupils.

### What this cost, recorded so it is not repeated
Four wrong root causes in one session, every one an instrument error, never the asset:
1. "He's too dark" - **the camera was aimed away from him** (yaw `atan2(dx,dy)` instead of
   UE's `atan2(dy,dx)`). Six near-black frames that meant nothing.
2. "The bulb sprite is the face" - `set_actor_transform` needs `xform`, not `transform`,
   and it had silently no-opped.
3. "Emissive is unconnected" - read off a 1280px screenshot; it was connected.
4. "Base Color is unconnected, default (0,0,1)" - UE draws a pin's default value *beside*
   a connected pin. Had I "fixed" this I would have overwritten a working face texture
   with hardcoded black.

Rules that actually follow from this, for good:
- **Read the graph, don't look at it.** `MaterialTools` exists and is authoritative.
- **A dark frame is not evidence of a dark object.**
- **Crank the parameter before theorising about geometry.** One decisive experiment
  beat four reasoned hypotheses.
- **Measure regions, not thumbnails.**

---

## 2026-09-26 — ART LANE OPENED: real CC0 PBR asphalt in L_ParkNight

Outcome 4 ("four levels, **no greybox**") looked permanently blocked because both
existing levels are 100 % `/Engine/BasicShapes` and **there is no Megascans plugin on
this machine at all** (not in the engine install, not in the `.uproject` - verified by
scanning every `*.uplugin` for Quixel|Megascans and grepping the uproject). Megascans
needs an Epic Marketplace install, i.e. an external account action.

**But ambientCG needs no login at all.** `GET /api/v2/full_json?id=Asphalt002` returns
**HTTP 200 with no proxy**, and the download is a **ZIP**, not per-map files - my first
guess (`get?file=..._Color.jpg`) 404'd because that endpoint only serves archives:

    https://ambientcg.com/get?file=Asphalt002_1K-JPG.zip   -> 200, 6,932,805 B

Contents: Color, NormalGL, NormalDX, Roughness, Displacement, plus `.usdc`, `.tres`,
`.mtlx`, `.blend`. CC0 1.0, zero purchase.

### Imported and built into a real PBR material
`TextureTools.import_file` imported four maps into `/Game/Art/AC_Asphalt002/`
(Color 1,054,465 B, Normal 1,637,591 B, Rough 524,049 B, Disp 632,587 B).
sRGB set correctly per map - Color `true`, Normal/Rough/Disp `false`. Getting this wrong
is the classic silent PBR mistake and it was free to avoid.

Then `MaterialTools` built the graph with no mouse work at all:
`create_material` -> `add_expression` x3 TextureSample + TexCoord -> `set_properties`
Texture -> `connect_to_output` BaseColor/Normal/Roughness -> verified with
`get_property_input` -> `recompile`. Added `Multiply(Constant 6)` on the TexCoord into
every sample's `UVs` so the 1K map tiles ~6x across the 40 m plane instead of stretching
once over it. `M_Asphalt002.uasset` 25,322 B.

Applied to `L_ParkNight` `StaticMeshActor_0` and `_1` (both ground Planes) via
`overrideMaterials`, level saved, both read back as `M_Asphalt002`.

Evidence: `park_asphalt.png` (first apply, UVs stretched), `park_asphalt_tiled.png`
(scale 12, too fine), **`park_asphalt6.png` (scale 6, correct)** - asphalt aggregate
reading under a sodium lamp pool with proper falloff against cool blue shadow, normal
map catching the light. That is a real surface, not a flat default material.

Content went 16 -> 21 assets. Provenance recorded to
`_staging/acg/LICENCE-Asphalt002.txt` (objective 11 wants a full provenance list; this is
the first real entry in it).

### Two bridge gotchas worth keeping
- **`AssetTools.save_assets` silently fails on a FOLDER path** - returns `false`, writes
  nothing, and the assets sit in memory as `is_dirty = true`. It returns `true` for an
  **asset** path. I lost a save cycle to this and only caught it by checking the disk.
  Always verify on disk, never trust the return value alone.
- **`import_file` does not need `create_folder` first** - the import auto-created
  `/Game/Art/AC_Asphalt002`. My `create_folder` call failed on a param name anyway
  (`path`, not `folder_path`).

### Still true, stated plainly
The ground is now real art. The **props are still `/Engine/BasicShapes` spheres and
cylinders** and read as low-poly primitives under the new lighting - you can see the
faceting on the bushes. Two of four levels exist. So "no greybox" is *less* true than an
hour ago, not true. The lane is open and repeatable now, but it is many materials and
still zero meshes.

Also noted and dismissed: the red viewport text
"Объект состояния конвейера трассировки лучей ещё не готов, применяется откат" is the
ray-tracing pipeline warm-up during shader compilation - transient, not a fault.

---

## 2026-09-26 — ART LANE SCALED: concrete + rusted metal in L_FactoryNight

Built a repeatable pipeline rather than doing it by hand per material, because the win
is in the repeatability: probe asset id -> download ZIP -> extract -> `import_file` x3 with
per-map sRGB -> `MaterialTools` graph -> `connect_to_output` -> `recompile` -> save.

**Concrete002** (4,165,925 B) and **MetalPlates006** (5,247,281 B) downloaded from
`https://ambientcg.com/get?file=<ID>_1K-JPG.zip`. Both CC0 1.0, no login.

Inventory of `L_FactoryNight` first, so materials go where they belong rather than on
everything: 1 Plane (`_10`), 13 Cubes (`_11..20`, `_25`, `_26`), 8 Cylinders
(`_21..24` pipes, `_27..30` chimneys). Concrete -> Plane + all Cubes; MetalPlates006 ->
all Cylinders. **21 of 21 actors overridden, 0 failures.**

Result (`factory_art.png`): a real concrete floor with aggregate and pitting, a concrete
factory wall with warm lamp light raking across it, black chimneys in silhouette, and the
red Soviet hazard lamp pooling on the floor - which is exactly the palette the level was
already aiming for, now on real surfaces instead of default grey.

**Defect caught and fixed by looking:** the floor texture was stretched (UV x4 across a
~400 m plane). Made a ground-specific variant via `AssetTools.duplicate`
(`path`, not `asset_path` - it 404s its own param name otherwise) and set its
`Constant` to **26**. `factory_art2.png` shows correct close-range aggregate and a
correct mid-distance falloff. Same treatment already applies to the park at UV x6.

Verified per material, not assumed: `get_property_input` returns a
`MaterialExpressionTextureSample` for `MP_BaseColor`, `MP_Normal` and `MP_Roughness` on
both new materials. 13 art assets in `Content/Art` now; project total 21 -> 26.

### Gaps I am not going to dress up
- **Every mesh is still `/Engine/BasicShapes`.** Real materials on spheres and boxes is a
  large visual upgrade and it is still, honestly, a greybox with good skin. "No greybox"
  is not met. Silhouettes are the giveaway and textures cannot fix that.
- `M_MetalPlates006` has **no Metallic wired** even though a metalness map came down in
  the ZIP. Not done.
- Displacement maps downloaded for all three, none wired (no Nanite/parallax setup).
- `L_TowerNight` and `L_HomeDawn` still do not exist.

Full provenance, including the licence and every URL, recorded to
`_staging/acg/LICENCE-All.txt` (objective 11 wants this list).

### Engine warning noted, not yet addressed
The viewport shows: "За право быть одним удалённым источником освечения, используемым для
прямого затенения, прозрачного, водяного и Для отката основной удалённый источник освещения
будет выбираться по общей яркости." = more than one distant light affects the world, so UE
picks one by overall brightness for direct shadowing / transmission / volumetrics. Real
and worth fixing, but it is a lighting-architecture item, not an art one.

---

## 2026-09-26 — MESH LANE OPENED: Poly Haven CC0 models, Nanite on, placed in both levels

Closed the metalness gap first: imported `MetalPlates006_1K-JPG_Metalness.jpg` (it had
been downloaded and never used), added a 4th `TextureSample`, wired it to `MP_Metallic`
and verified **all four pins** return a `MaterialExpressionTextureSample`. No longer an
unwired map.

Then the real wall. Textures cannot fix silhouettes, so I needed actual meshes with no
login and no purchase. **Poly Haven answers HTTP 200 with 521 CC0 models** -
`https://api.polyhaven.com/assets?t=models`, files from `dl.polyhaven.org`, FBX at
1k/2k/4k/8k. And `StaticMeshTools` has `import_file` **and `set_nanite_enabled`** -
so this lane can hit the Nanite requirement in outcome 4 directly, not eventually.

Imported at 2K, materials NOT imported (we assign our own CC0 PBR set):

| asset | tris | Nanite | applied material |
|---|---|---|---|
| `Barrel_01` | 2,682 | ON | M_MetalPlates006 |
| `concrete_road_barrier` | 80,772 | ON | M_Concrete002 |
| `large_iron_gate` | 38,140 | ON | M_MetalPlates006 |
| `industrial_wall_lamp` | 4,446 | ON | (own material) |

Nanite verified per mesh with `is_nanite_enabled` -> `true`, not assumed from the setter's
return value. FBX validated as genuine by magic bytes: `Kaydara FBX Binary`.

Placed 7 in `L_FactoryNight` and 7 in `L_ParkNight`. `factory_props.png` is the first
frame in this project containing real non-primitive geometry: wrought-iron scrollwork,
spear points, a padlock, and a **correct cast shadow** across the concrete.

Counted the result honestly by reading every `StaticMeshActor`'s actual mesh asset:
`L_ParkNight` now has **7 real CC0 meshes against 10 remaining BasicShapes primitives**.

### The wall is still there and I am not going to pretend otherwise
The primitives are spheres, cubes and cylinders. Nothing has *replaced* them yet - the
new props were added alongside. The spheres still read as bushes dominating the frame
(`park_props.png`). So the chain of custody is now
**real materials -> some real meshes -> Nanite -> placed and shadowed**, which is a
genuine foundation, and "no greybox" is still **NOT met**. Removing or replacing the
remaining primitives is the next concrete step, and `L_TowerNight` / `L_HomeDawn` do not
exist at all.

Provenance: `_staging/ph/LICENCE-PolyHaven.txt`.

### Bridge param-name errors hit this turn (all self-inflicted, all cheap)
`add_to_scene_from_asset` wants **`asset_path`** (a plain string), not `asset` (an object);
`duplicate` wants **`path`**, not `asset_path`; my helper function `RP` collided with the
PowerShell alias `Remove-ItemProperty` and had to be renamed. Each one failed loudly and
changed nothing, which is the correct failure mode - but it is three calls of waste.

---

## 2026-09-26 — PRIMITIVES REMOVED FROM THE PARK; THE FACTORY IS NOW THE WEAK LEVEL

Went at the remaining `/Engine/BasicShapes` directly rather than adding more props on top.
Inventoried all 10 first, so replacements went where the primitives actually were:

    _0 Plane  scale 120  (0,0,0)        ground          -> KEEP, real asphalt on it
    _1 Plane  scale 40   (0,0,12)       raised platform -> KEEP, real asphalt on it
    _2.._7 Sphere scale 3,3,2.5         six "bushes"    -> REPLACED
    _8 Cylinder scale 6,6,3  (0,0,100)  centre plinth  -> KEPT, monument placed on it
    _9 Cylinder scale 4,4,2  (-1500,900) feature        -> KEPT

Imported four real CC0 overgrowth assets for the spheres - chosen for the brief, not for
convenience: `nettle_plant` (31,304 tris), `fern_02` (6,232), `grass_medium_01` (24,730),
`dry_branches_medium_01` (16,803). All Nanite on, all verified. Placed 10 clumps at and
around the six sphere positions, then **deleted the six spheres** via `remove_from_scene`.
Those meshes are authored in centimetres (nettle ~108 cm, fern ~197 cm, grass ~560 cm
wide) so each got its own scale rather than a blanket 1.0.

Then the centre plinth got what a 1979 Soviet park actually has: **`horse_statue_01`**
(22,382 tris, Nanite) rearing on the plinth at `z=250` (the plinth's top, derived from
its transform rather than guessed), scaled 10x because the mesh is 22 cm tall. Bronze
material = `M_MetalPlates006`, which now has a real **Metallic** map wired, so it reads
as metal rather than as painted cardboard. Also placed `marble_bust_01` (17,456 tris) in
concrete near the gate.

`park_monument2.png`: the rearing horse silhouetted against the night sky with a sodium
lamp behind it, on its plinth, with the asphalt, a barrel and overgrowth around it.
That is a real art-passed image, not a blockout.

### The census, counted by reading every actor's actual mesh asset
    L_ParkNight     REAL 19   BasicShapes  4   (Cylinder x2, Plane x2)
    L_FactoryNight  REAL  2   BasicShapes 19   (Cube x12, Cylinder x6, Plane x1)

**I made the Park substantially better and left the Factory as a blockout, so the Factory
is now the weak level and that is the honest priority order.** Its 12 Cubes are the
factory buildings and its 6 Cylinders the chimneys and pipes; replacing those needs
architecture meshes, and Poly Haven's 521-model library is strong on props and foliage
but thin on industrial architecture. Realistic options are modular/kit-bashed
construction from the props already imported, or a different source. Not solved.

The two remaining Park primitives are defensible rather than lazy: the two Planes are the
terrain surface carrying real asphalt, and one Cylinder is a plinth that now has a bronze
monument standing on it. I am not going to call those greybox.

### A framing error I keep making
Third time this session I hand-computed a camera yaw and pointed the lens away from the
subject. `yaw = atan2(dy, dx)` - yaw 0 is +X - and I should never type a yaw by hand when
a two-line look-at helper already produced correct framing twice. The look-at helper is
now used for every capture; the three bad frames cost three calls.

---

## 2026-09-26 — Five silent root causes, all in code that "compiled fine"

Every one of these produced a system that looked wired in the editor and did nothing at
runtime. Four of them are the reason the objective's voice/subtitle and threat items had
never been provable. None of them would have been caught by a build; all were caught by
reading the log and refusing to accept a plausible story.

### 1. `UCLASS(Abstract)` made every subtitle invisible (never shipped)
`CreateInstanceInternal` rejects `CLASS_Abstract` in every non-shipping build — the check
is compiled out only under `UE_BUILD_SHIPPING`/`UE_BUILD_TEST`. `UGNSubtitleWidget` was
declared `UCLASS(Abstract, Blueprintable)`, so `CreateWidget` returned `nullptr` **in PIE**
and the game had zero visible subtitles. Its `meta=(BindWidget)` `SubtitleText` was also
compiler-only (`WidgetBlueprintCompiler.cpp:1257-1273`) and had no runtime consumer.
Fixed: `UCLASS(Blueprintable)`, and the `UCanvasPanel` + `UTextBlock` tree is now built
in C++ from `Initialize()`. `Initialize()` is the *only* correct hook: `RebuildWidget`
calls it when `!bInitialized` and then evaluates
`WidgetTree->RootWidget ? ...->TakeWidget() : SNew(SSpacer)`, so a tree added in
`NativeConstruct` arrives one step too late and yields an invisible spacer.
Evidence: `pie_subtitle_layout2.png`, plus `[GNVoice] Subtitle widget added to viewport`.

### 2. `EnsureSubtitleWidget()` was a comment pretending to be code
`GNVoiceSubsystem.cpp:364` was a function body consisting only of a comment saying the
widget "is created/owned by the HUD Blueprint" — and no HUD, no `HUDClass` entry and no
WBP exists anywhere in the project. It was never called from anywhere. The design
invariant it claimed to protect ("C++ keeps the subsystem decoupled from UMG") was
protecting a widget that could not exist. Implemented for real, and called from `Tick`
*before* `TickVoice`, whose `ActiveIndex == INDEX_NONE` early-out would otherwise skip it.

### 3. `ParseWav` rejected all 44 WAVs — two bugs stacked
`[GNVoice] WAV missing: .../grandpa_08_ru.wav` was logged while the file sat on disk
(360,398 B) with a textbook header. The blame was on the file; the bug was in the parser.
  a. `if (ReadU32() != 0x46464952 || ReadU32() != 0x45564157)` — for a *valid* file the
     first comparison is false, so `||` **short-circuits**, the second `ReadU32()` never
     runs, and `P` advances by 4 instead of 8.
  b. Even read unconditionally, "WAVE" does not follow "RIFF" — the 4-byte RIFF chunk
     size sits between them, so the second read returned `360390`.
Either way the chunk walk started on the size field, never matched `"fmt "`, and
`ParseWav` returned false for every file. Replicated byte-exactly in Python before
touching the code, because the first fix alone still failed and guessing twice was
worse than measuring once. Evidence: `[GNVoice] Playing 'grandpa_08' (RU), 3.75s`.

### 4. The antagonist was inert: the GameMode never adopted the placed Grandpa
`AGameModeBase` spawns its own threat from `ThreatClass`, which is `EditAnywhere` with
**no default and nothing setting it** — so `SpawnThreat()` returned at its first line.
`L_ParkNight` instead ships a hand-placed `BP_Threat_C_0`, which therefore never received
`SetGameMode`, so its `GM` stayed null, so `TransitionCheck` bailed on its own first line
(`GM ? GM->GetPlayerCharacter() : nullptr`). No hunting, no state changes, no audio cues,
and no animation — which is also the honest root cause behind "BP anim not executing in
PIE": `PlayAnimForState` only runs on a state change that could never happen.
`SpawnThreat` now adopts a placed `AGNThreat` first and returns, so there is still exactly
one Grandpa. Evidence: his rotation changed under AI control (-90 deg -> -132 deg) and
`SetState(Attack)` fired with its cue.

### 5. `SetState`'s first call never ran its own switch
`State` already defaults to `EGNThreatState::Wander`, so `BeginPlay`'s
`SetState(EGNThreatState::Wander)` hit the `if (State == NewState) return;` early-out and
never reached the `MaxWalkSpeed` assignment. He patrolled the first night at the
`ACharacter` default of **600 cm/s** while `wanderSpeed` is documented as 170. Fixed with
`bHasEnteredState` so the first call always runs the switch. This is the same
"declared but decorative" class as the earlier `gc.AssetClustreringEnabled` typo.

### A stale belief corrected by experiment
`AGENTS.md` recorded "PIE writes refused" as a known limitation. That is **false**:
`ActorTools.set_actor_transform` against `...UEDPIE_0_L_ParkNight...GNCharacter_0`
returns `true` and the pawn actually moves. That one correction is what made it possible
to stage a real proximity kill and get the antagonist to speak without solving synthetic
key input into the PIE window.

### Capture method correction
`EditorAppToolset.CaptureViewport` returns the **editor** level viewport (an axis gizmo is
visible in its output), not the PIE game view, so it can never show UMG. Evidence for
gameplay must come from `CaptureEditorImage` with the Message Log window closed — the log
reopens on the material warnings and covers the lower viewport. Two "no subtitle" readings
were my capture framing, not the code; the `[GNSubtitle] line bound: bound=1 chars=25`
log line is what actually settled it.

### A "defect" that was not a defect — the Factory floor gap that does not exist
A level-hygiene agent reported that `L_FactoryNight` had "a roughly 30 m missing perimeter
band" because the walls sit at `x/y = ±6000` while "the ground plane spans only about
`±3000`". That is **false**, and acting on it would have *created* a real hole in the floor.

Measured, not assumed:
- floor = `StaticMeshActor_10`, mesh `/Engine/BasicShapes/Plane`, actor scale `(120, 120, 1)`
- `StaticMeshTools.get_bounds` on `Plane` returns `min(-50,-50,0) / max(50,50,0)` — the base
  mesh is **100 x 100 cm, i.e. ±50**, not ±100
- 100 cm x 120 = **12,000 cm, so the floor spans ±6,000** — exactly meeting the four walls
  (`StaticMeshActor_11..14`, Cubes at ±6,000)

The error was reading the wall positions correctly but deriving the floor extent as if the
Plane were a 200 cm base, or forgetting the actor scale entirely. Lesson repeated from the
`qmark` and `ParseWav` threads this session: **an inherited claim about geometry is a
hypothesis, not a fact — read the bounds before editing the level.**

Confirmed while measuring: `StaticMeshActor_33` is `/Game/Art/PH_Industrial/SM_overhead_crane`,
so the Poly Haven industrial kit-bash did land in the Factory.

### Factory kit-bash landed — census re-measured, and a real lighting defect surfaced
Census taken by reading every `StaticMeshActor`'s actual mesh asset (not by name):

    L_FactoryNight   REAL 20   BasicShapes 21  (Cube x12, Cylinder x8, Plane x1)
    was               REAL  2   BasicShapes 19

The 20 real meshes: 4x `SM_modular_factory_facade`, `SM_rollershutter_door`,
`SM_overhead_crane`, 4x `SM_industrial_caged_sconce`, `SM_modular_airduct_rectangular_01`,
2x `SM_wooden_ladder`, 3x `SM_Barrel_01`, `SM_large_iron_gate`, 2x `SM_concrete_road_barrier`,
`SM_industrial_wall_lamp`. So the industrial kit-bash did save. The remaining 12 Cubes are
the four perimeter walls, six building blocks and four corner columns — i.e. the Factory's
**architecture is still box-shaped**, which is the honest remaining art debt.

**New defect, found by looking rather than by reading a report.** A viewport capture of the
Factory surfaced an on-screen warning (it is drawn by the renderer and is *not* in the log, so
a log-only audit would never have caught it):

> "За право быть одним удалённым источником освещения, используемым для прямого затенения,
> прозрачного, водяного и мокрого поверхностного освещения будет выбираться по общей
> яркости."

= the per-primitive light limit is exceeded and the engine picks the winner by overall
brightness. Cause: `L_FactoryNight` carries **`PointLight_0` .. `PointLight_10` (11 point
lights)** plus `DirectionalLight_0/1` and a `SkyLight`. Consequences: (a) the lighting on any
one primitive is **non-deterministic** — it depends on which lamp happens to be brightest —
and (b) the per-primitive budget is being spent on lights that mostly do the same job.

NOT fixed this session, deliberately. The obvious remedies (raise the limit, or strip
`castShadows` from most point lights) both change the tuned night look that §0.4 of
BUILD_REPORT.md records and verified, and the viewport is currently in a debug
visualisation mode rather than a clean lit view, so a lighting change could not be honestly
visually verified in the remaining budget. **Blind-tuning lighting is exactly the kind of
change that looks like progress and is not.** The fix is: reset the viewport to Lit, then
keep 2-3 key shadow-casting lamps and demote the rest to non-shadow fill, re-capture, compare.

**Also noted:** the earlier claim that the Message Log's missing `M_Concrete002_M_Concrete002`
was a live broken reference is **stale**. No file in `Content` contains that string, both maps
reference only `M_Concrete002` / `M_Concrete002_Ground` (both present), and a scan of all 64
distinct `/Game/...` references across every `.uasset`/`.umap` found **zero** genuinely missing
packages. The nine apparent misses were all `Package.Object` forms, which are not package paths.

### Factory interior, honestly framed — `_staging/shots/factory_pie_inside.png`
Captured **in PIE**, not in the editor viewport, which matters twice over:
1. the editor viewport is currently sitting in a **lighting-visualisation mode** (flat blue
   field, yellow per-light influence outlines), so any editor-viewport frame is not a
   beauty shot and must not be presented as one;
2. PIE uses the game viewport, which is immune to that mode — the same reason the subtitle
   evidence had to come from PIE.

What the frame actually shows, from inside the walls at `(0, -4600, 350)`: a PBR concrete
floor with visible aggregate and a wet sheen, the red rollershutter door, a modular factory
facade with real window openings beside it, a perimeter wall washed in sodium amber, a red
lamp streak raking the left wall, and concrete road barriers in silhouette to the right. That
is an art-passed industrial interior, and it is honest evidence that the Poly Haven industrial
lane landed.

The per-primitive light-limit banner is still on screen **in PIE**, which upgrades it from
"an editor viewport oddity" to a confirmed renderer warning that affects the shipped look.

Two earlier Factory frames from this session are **superseded and should not be used**:
`factory_pie_lit.png` (player spawned at `(7000,-7000,2600)`, outside the ±6000 walls, so the
frame is empty) and `factory_kitbash_overview.png` (editor viewport in visualisation mode).
Recording that so a future pass does not cite them as art evidence.
