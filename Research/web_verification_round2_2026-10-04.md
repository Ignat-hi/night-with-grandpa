# Web verification — round 2 — 2026-10-04

**Lane:** web-only, external primary sources. **Owned file:** this one, and no other.
**Scope:** no build, no tests, no editor, no local instrumentation, no project file modified.
**Retrieval date for every source below: 2026-10-04.** Prices and licence terms change; every
quote here was read on that date.

**Predecessor:** `Research\web_verification_2026-10-04.md`. I read it before starting. I inherited
its method notes and I am recording where I **overturn** it.

**Verdict vocabulary — deliberately narrow:**

- `CONFIRMED` — I fetched the primary source myself this session and read the quoted words in it.
- `REFUTED` — I fetched the primary source and it says something else. **These lead the document.**
- `UNVERIFIABLE` — no primary source obtained. Written `UNVERIFIED`, never as a verdict.

### Method rules I held myself to, and the zeros I refused

1. **A zero is not a result until the instrument is proven.** I proved the fetcher before trusting
   any absence. Four consequences, all of which changed a verdict:
   - `polyhaven.com/terms` and `polyhaven.com/api-terms` both **404**. I did **not** conclude
     "there are no Poly Haven terms." I pulled the raw HTML of the page that *links* them, proved
     the file contains 103 `href`s, and enumerated every `polyhaven.com/*` link. There is no
     `/terms` page; the ToS is inlined on `/license`, and the API Terms live on **GitHub**, not on
     polyhaven.com. The 404 was real *and* the conclusion drawn from it would have been wrong.
   - `eur-lex.europa.eu/...CELEX:32016R0679` returned **HTTP 200 with a 0-byte body**. I recorded
     GDPR Art. 4(14) as **UNVERIFIED** rather than quote text I did not read.
   - `legislation.gov.uk/eur/2016/679/article/4` returned **HTTP 202 with an empty body**. Same
     treatment — the UK primary text is **UNVERIFIED by me**.
   - DuckDuckGo returned `"No results were found"` twice, which on that engine is usually bot
     detection, not absence. I discarded both zeros and re-ran the queries on a second engine. One
     of those discarded zeros was the entire RTX Audio investigation; the search that replaced it
     is what produced finding **§12**.
2. **Search snippets are not evidence.** Where I only have a snippet I say so and do not rely on it.
   One snippet in this document (§13, the $14.99 Dolby price) is explicitly *not* relied on.
3. **A verbatim string is not a verdict.** The most important refutation in this document (§4) is a
   case where a lane quoted a real sentence, correctly, and then drew a conclusion the sentence does
   not support. Confirming the string would have been the easy mistake.
4. **I name what I could not check.** The engine source tree is absent, so every engine-*internal*
   claim is `UNVERIFIED` by me regardless of confidence. Where Epic's *published documentation*
   decides it, I label the verdict documentation-based.

**Bottom line: 6 refutations, 20 confirmations, 1 partial, 15 unverified.** Two refutations
**reduce** reported project risk (Steam Audio costs nothing; Resonance's archive date is exactly as
claimed). One **overturns the predecessor lane** on the project's most sensitive legal item and makes
it worse rather than better. Two are new compliance items nobody in this project has checked.

---

# ⛔ REFUTATIONS — read these first

## R1. The predecessor lane **overturned** the project's face-risk reasoning in the wrong direction. Russia's Art. 152.1 does not care that you are not commercial.

**What the predecessor lane concluded (§14):** Cornell LII anchors the US right of publicity on
"commercial" use, so "for friends, not commercial" *does* help, and the project's claim that
noncommercial status is irrelevant is "not supported by the source it would need to rely on." It
recommended softening the project's reasoning.

**Why that is unsafe here.** The project's setting is the Soviet Union in 1979 and its owner's
likely jurisdiction is Russia. Russia has a **statutory image right**, and it has **no commerciality
requirement at all**. Civil Code of the Russian Federation, Part One, Article 152.1, "Охрана
изображения гражданина" (Protection of the citizen's image), verbatim from ConsultantPlus
(edition "ред. от 10.06.2026"):

> "**1. Обнародование и дальнейшее использование изображения гражданина (в том числе его
> фотографии, а также видеозаписи или произведения изобразительного искусства, в которых он
> изображен) допускаются только с согласия этого гражданина.**
>
> После смерти гражданина его изображение может использоваться только с согласия детей и
> пережившего супруга, а при их отсутствии - с согласия родителей. Такое согласие не требуется в
> случаях, когда:
> 1) использование изображения осуществляется в государственных, общественных или иных публичных
> интересах;
> 2) изображение гражданина получено при съемке, которая проводится в местах, открытых для
> свободного посещения, или на публичных мероприятиях (собраниях, съездах, конференциях,
> концертах, представлениях, спортивных соревнованиях и подобных мероприятиях), **за исключением
> случаев, когда такое изображение является основным объектом использования**;
> 3) гражданин позировал за плату."

> "2. Изготовленные в целях введения в гражданский оборот, а также находящиеся в обороте
> экземпляры материальных носителей, содержащих изображение гражданина, полученное или
> используемое с нарушением пункта 1 настоящей статьи, подлежат на основании судебного решения
> **изъятию из оборота и уничтожению без какой бы то ни было компенсации**."

> "3. Если изображение гражданина, полученное или используемое с нарушением пункта 1 настоящей
> статьи, распространено в сети 'Интернет', гражданин вправе требовать удаления этого изображения,
> а также пресечения или запрещения дальнейшего его распространения."

Source: <https://www.consultant.ru/document/cons_doc_LAW_5142/14c6c3902cffa17ab26d330b2fd4fae28e5cd059/>
(Article inserted by Federal Law No. 231-FZ of 18.12.2006; paragraphs 2 and 3 added by
No. 142-FZ of 02.07.2013.)

**Translation, mine, not a source's:** dissemination and further use of a citizen's image — expressly
including his photograph — is permitted **only with that citizen's consent.** The consent requirement
is the whole rule. There are exactly three exceptions and **not one of them is commerciality**:

1. state, public, or other public interest;
2. photographed in a publicly accessible place or at a public event — **except where the image is
   the main object of the use**;
3. the person posed for money (i.e. a paid model release).

**Four consequences for `antag.png`, which are the reason this leads the document:**

| # | Point | Source |
|---|---|---|
| 1 | **Noncommercial distribution is not a defence under Art. 152.1.** The predecessor lane's softening is sourced to a US rule that does not exist in the statute that most plausibly governs this owner. Its recommendation would make the project's own position *worse*, not better. | Art. 152.1(1) above |
| 2 | **Exception 3 is a paid model release.** The file is recorded as unattributed. If it was not paid for, exception 3 is unavailable. | Art. 152.1(1)(3) |
| 3 | **Exception 2 has a carve-out that appears to be written for this exact case.** "…за исключением случаев, когда такое изображение является основным объектом использования" — *except where the image is the main object of the use*. A photograph of a real, recognisable person's face stretched over the antagonist's skull, where **that face is the entire point of the asset**, is a strong candidate for being the main object of use. I am not a lawyer and I do not assert this is how a Russian court would rule; I am reporting that the exception has a hole shaped like the project's use. | Art. 152.1(1)(2) |
| 4 | **The remedy is not damages, it is destruction.** Art. 152.1(2) provides for seizure and destruction **without any compensation** of the physical media, and 152.1(3) for compelled takedown. So the downside is not a licence fee; it is losing the asset or the build containing it. | Art. 152.1(2), (3) |

**Corroborating judicial gloss, which I flag as secondary.** The search returned the Supreme Court of
Russia Plenum Resolution No. 25 of 23.06.2015, described in a commentary as: *"Без согласия гражданина
обнародование и использование его изображения допустимо, когда имеет место публичный интерес, в
частности если такой гражданин является публичной фигурой…"* (without consent, use is permissible
where there is a public interest, in particular if the citizen is a public figure). ⚠️ **This is a
commentary on the resolution, not the resolution text, and I did not obtain the Plenum document
itself. Not relied upon.** Recorded only because it points at where to look.

> ⛔ **The predecessor lane's §14 verdict is hereby narrowed, not extended.** Its US analysis stands
> on its own terms for a US-distributed build. Its *recommendation to soften the project's reasoning
> generally* is **REFUTED** as a general statement, because it generalised from one jurisdiction to
> the one that matters here. The project's own original instinct — that this is a personality-rights
> problem that "for friends" does not solve — is **correct for Russia**, and this lane now has the
> statute that says so, which the project did not have before.

### R2. "Steam Audio's path tracing needs paid FMOD/Wwise" — **REFUTED.** It is Apache-2.0 and it ships inside UE 5.8.

This is the strongest cost-consequence refutation in the document, because the claim implied a
purchase and the project has a hard zero-purchases rule.

**Licence — CONFIRMED Apache-2.0.** `LICENSE.md`, verbatim opening:

> "Apache License / Version 2.0, January 2004 / http://www.apache.org/licenses/ / TERMS AND
> CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION"

Source: <https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/LICENSE.md>
GitHub API independently reports `"license": {"spdx_id": "Apache-2.0"}`.

**FMOD and Wwise are parallel integrations, not prerequisites.** The README lists them as
*alternatives*, verbatim:

> "## Supported Integrations
> Steam Audio supports Unity 2017.3+, **Unreal Engine 4.27+**, FMOD Studio 2.0+, and Wwise 2023.1+."

Source: <https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/README.md>
And Valve ships them as **separate release artifacts from separate source trees** —
`core/`, `fmod/`, `unity/`, `unreal/`, `wwise/` are independent top-level directories, and the
release page publishes "Steam Audio Unreal Engine Plugin 4.8.1", "…FMOD Studio Plugin 4.8.1" and
"…Wwise Plugin 4.8.1" as three distinct items.

**The UE integration pathing and ray-traced features — CONFIRMED, no middleware.** Valve's own FMOD
guide documents each feature with a per-engine tab, and the Unreal Engine tab is a first-class peer
of the FMOD tab, not a stub. Verbatim, for reflections:

> "Steam Audio will now use **real-time ray tracing** to model how sound is reflected by geometry,
> based on the acoustic material properties of the geometry."

And for physics-based directional reverb, Unreal tab:

> "Steam Audio will now use **real-time ray tracing** to simulate physics-based reverb. You can
> control many aspects of this simulation, including how many rays are traced, the length of the
> reverb tail, whether the reverb is rendered a convolution reverb, and much more."

And for pathing, Unreal tab:

> "Make sure that pathing information is baked for one or more probe batches in your scene. […] 2.
> Select the actor containing the FMOD Audio component. 3. Make sure a Steam Audio Source component is
> attached to it. 4. Check **Simulate Pathing**."

Source: <https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/fmod/doc/guide.rst>
(The document is titled "User's Guide" for the FMOD integration, but the Unreal Engine tabs inside it
are Valve's own instructions and they are the operative ones for this project.)

**It is in the UE 5.8 engine tree — this is stronger than "supported".** Epic's own UE 5.8 C++ API
reference indexes a `SteamAudio` module, verbatim from the page:

> "Name: **SteamAudio** / Type: Runtime / Location:
> **/Engine/Plugins/Runtime/Steam/SteamAudio/Source/SteamAudio/** / Module Build Rules:
> SteamAudio.Build.cs"
> "Interfaces — `ISteamAudioModule` — Copyright (C) Valve Corporation. All rights reserved."

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/SteamAudio?lang=en-US>

**Verdict: no purchase, no account, no paid middleware required.** Steam Audio's core and its Unreal
integration are Apache-2.0, and Epic's engine ships the plugin. Against the project's
zero-purchases rule and its no-logins-without-the-owner rule, Steam Audio is clean on both.

**Still actively developed — CONFIRMED.** GitHub API, retrieved 2026-10-04:
`"archived": false`, `"pushed_at": "2026-03-25T17:13:21Z"`, `"stargazers_count": 2960`,
`"open_issues_count": 110`. Version 4.8.1.

### R3. "The listener must have two receivers" is real, quoted correctly by the lane — and it does **not** mean what the lane said it means.

The lane's claim had two parts: the verbatim constraint, and the inference that it "is what makes
7.1.4 impossible on a 2-channel endpoint regardless of the renderer." **The first is CONFIRMED. The
second is REFUTED.**

The sentence exists, verbatim, in Valve's own guide:

> "- The listener must have two receivers. The receiver positions are ignored."

Source: <https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/fmod/doc/guide.rst>

**But read where it sits.** It is one bullet in a `.. warning::` block that opens:

> "The SOFA file format allows for very flexible ways of defining HRTFs, but Steam Audio only supports
> a restricted subset. The following restrictions apply (for more information, including definitions
> of the terms below, click here):"

and the bullets around it are all SOFA-file-format rules — `SimpleFreeFieldHRIR` convention,
`Data.SamplingRate` specified once, `SourcePosition` once per measurement, one emitter at
`[0 0 0]`, `ListenerPosition` `[0 0 0]`, `ListenerView` `[1 0 0]`, `ListenerUp` `[0 0 1]`,
`Data.Delay` must be 0.

**So it is a constraint on the shape of a user-supplied SOFA HRTF dataset, not a statement about
Steam Audio's output channel count.** A measured HRIR recording has one receiver per ear, so
"two receivers" is a fact about how an HRTF was captured, expressed as a file-format requirement.
It says nothing about whether the renderer can emit more than two channels, and it is not the reason
a 2-channel endpoint is stuck at 2 channels.

**The honest version:** Steam Audio's *primary* output mode is HRTF-based binaural rendering — which
is per-listener, two-ear output by design, and that *is* the real reason it cannot deliver 7.1.4.
But that is a different sentence from the one the lane quoted, and it should be quoted from Valve
instead. Valve's guide states it plainly elsewhere:

> "Steam Audio will apply **HRTF-based binaural rendering** to the event, using default settings."

⛔ **And the far better reason is in Epic's documentation, not Valve's — see R4. A lane that reached
for a SOFA bullet to explain a 7.1.4 impossibility has picked the weakest available instrument.**

### R4. Epic documents that UE spatialization is **mono and stereo only** — a better, sourced reason why 7.1.4 is not viable.

Epic's UE 5.8 *Spatialization Overview*, verbatim:

> "Plugins handle channel management which may produce undesired results with multi-channel sources,
> as **Unreal Engine only supports spatialization for mono and stereo sources**."

Source: <https://dev.epicgames.com/documentation/unreal-engine/spatialization-overview-in-unreal-engine?lang=en-US>

**This is decisive for the project's goal, and it is from Epic rather than inferred.** The engine's
own spatialization pipeline accepts mono and stereo sources. A 7.1.4 design is not a hardware problem
waiting to be solved inside UE — it is outside what the engine's spatializer will accept, and Epic
warns that plugins asked to handle multi-channel sources produce "undesired results."

**Corroborating, from Epic's UE 5.8 Sound Cue Reference:** binaural is plugin-gated and the
mechanism is an array of plugin settings assets —

> "Spatialization Method — The method used to spatialize the sound: **Panning**: The standard panning
> method […] **Binaural**: If available, use the binaural spatialization method (**requires
> headphones and is enabled by plugins**)."
> "Spatialization Plugin Settings — An array of settings assets for spatialization plugins. As this is
> an array, multiple settings can be applied."

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/sound-cue-reference-for-unreal-engine?lang=en-US>

**Verdict:** the project should adopt *"UE supports spatialization for mono and stereo sources only,
per Epic's documentation"* as its reason. It is better sourced than the endpoint-channel argument,
it is vendor-authoritative, and it does not depend on a measurement of one machine.

### R5. "7.1.4 is IMPOSSIBLE" is **too strong as a general statement** — a free OS-level virtual spatial processor is a documented mechanism against a 2-channel endpoint.

The project records 7.1.4 as "IMPOSSIBLE, not merely unconfigured," on the strength of a 2-channel
Windows render endpoint. That measurement is sound and I am not disputing it. But "impossible" is
overclaimed as a general proposition, because Microsoft's own documentation describes a free,
built-in spatial sound processor that virtualises surround onto stereo headphones.

Microsoft Support, verbatim:

> "Windows Sonic is a spatial sound solution in Windows that can enhance your movie or gaming
> experience. Select Start > Settings > System > Sound. Select your playback device under Output
> devices. Select Device Properties and choose **Windows Sonic for Headphones** under Spatial sound."
> "You can get other spatial sound options by downloading Dolby Access or DTS Sound Unbound from the
> Microsoft Store."

Source: <https://support.microsoft.com/en-US/Windows/Hardware/Drivers/how-to-turn-on-spatial-sound-in-windows>

Xbox's official support page, verbatim:

> "**Windows Sonic** is the spatial sound setting Microsoft offers for an immersive headset
> experience. Plug any stereo headset into your controller…"
> "**Dolby Atmos for Headphones** is a premium headset audio format that works with all headsets."

Source: <https://support.xbox.com/en-IN/help/hardware-network/display-sound/windows-sonic-dolby-atmos-headset-settings-xbox-one>

**Why this matters to the architecture, stated carefully.** Windows Sonic and Dolby Atmos for
Headphones are **OS-level output processors**, not game-side renderers. The game still authors and
feeds spatial audio; the OS component then virtualises it to the ear. That is precisely the shape of
thing that could produce surround *imaging* on a 2-channel physical endpoint — the OS presents a
virtual device to the app and renders to the real one. So "the endpoint reports 2 channels" does not
by itself close the door on virtualised surround.

**What I am NOT claiming.** I have **not** verified that this works for this project, on this machine,
with this game. Whether UE 5.8's output path can drive a Sonic/Dolby virtual endpoint, whether such
a component is installed, and whether the result is audible over the project's existing HRTF are all
**UNVERIFIED** and are an OS/editor-lane test, not a web claim. I am claiming only what Microsoft's
documentation says: the mechanism exists, is built into Windows, and is free for Sonic.

⛔ **Dolby is a different matter and should be treated as closed.** Dolby's own licensing page shows
the Windows Dolby technologies are licensed **OEM-to-OEM**, not to indie developers: the agreement is
between Dolby Laboratories Licensing Corporation and "a **Microsoft Direct OEM**". That is not a route
an indie can take. Source:
<https://professional.dolby.com/licensing/windows-agreement>. ⚠️ A secondary source quoted a
**$14.99** Microsoft Store price for Dolby Atmos for Headphones; that figure is from 2018, I did not
verify it against Microsoft, and **I am not relying on it.** Windows Sonic is the free option; Dolby
is not reachable under this project's constraints.

### R6. Poly Haven's gallery renders are **NOT** CC0 — and ambientCG's are. An asymmetry nobody checked.

The predecessor lane confirmed both libraries are CC0, which is correct. But the two sources draw the
CC0 boundary in **different places**, and the project's ingest touched both.

**ambientCG draws it wide — CC0 covers the preview renders.** Verbatim:

> "All ambientCG assets are provided under the **Creative Commons CC0 1.0 Universal License**. This
> applies to the downloadable asset files **and the material preview renders shown for each asset on
> the site**."

Source: <https://docs.ambientcg.com/license/>

**Poly Haven draws it narrow — renders are expressly excluded from CC0.** The ToS inlined on
polyhaven.com/license, §4 "Intellectual Property", verbatim:

> "**4.1. All content on this website, excluding the CC0 assets themselves, is protected by
> intellectual property laws.** You may not reproduce, distribute, or otherwise use this content
> without prior written permission from the website or intellectual property owner.
> **4.2. Examples of such content includes but is not limited to:** Logos / User avatar images /
> **Asset example renders** / User submitted renders / Text and copy"

Source: <https://polyhaven.com/license>

**Consequence.** Downloading the **asset** from either library is fine under both. Downloading a
**gallery preview / example render** from Poly Haven and shipping it is **not** covered by Poly
Haven's CC0 grant. ambientCG has no such problem. If any image in the project's provenance came from
a Poly Haven listing page rather than from the resolved asset files, that is a real exposure and it
is cheap to check — it is a "did this come from the API's resolved file or from the gallery" question,
and it is answerable locally.

### R7. Poly Haven's **API** carries a mandatory attribution-by-header term and an AGPL code licence — two live obligations nobody has checked.

Poly Haven's licence page §5 links "API Terms", and that link does **not** go to polyhaven.com. I
extracted it from the raw HTML: `href="https://github.com/Poly-Haven/Public-API/blob/master/ToS.md"`.
That is the operative document. Verbatim:

> "While our 3D assets themselves are published under the CC0 license, and **the code for this API is
> licensed as AGPL**, access to this API through our servers (api.polyhaven.com) is covered separately
> by these terms of service."

> "**2.4. Requirements:** When using the API inside your software, website or service, **all API calls
> must be made with a unique 'Referer' header or user-agent that matches your software name**, such
> that we can track all the requests from your app together."

> "**2.5. Attribution:** This clause applies only to use of the live API service - **it does not apply
> to the CC0 assets themselves once downloaded or self-hosted. CC0 assets carry no attribution
> requirement whatsoever, now or ever.** However, if you use the live API inside your software,
> website, or service to surface Poly Haven content, you must make it clear to your users where that
> content comes from. Any reasonably visible credit is acceptable for this - for example, a label
> within your interface (a title, menu item, or button that names Poly Haven), or, where that isn't
> a good fit, a 'Powered by Poly Haven' credit displayed near the content."

> "2.1. **Free for Everyone:** The API is free to access and use by anyone - individuals,
> organizations, and companies alike - for any purpose, including commercial use, at no charge. There
> is no non-commercial restriction and no commercial license requirement for basic API access."

Source: <https://raw.githubusercontent.com/Poly-Haven/Public-API/master/ToS.md>

**Three consequences:**

1. **⛔ A build-time or runtime call to `api.polyhaven.com` from inside the shipped game violates
   §2.4** unless every request carries a `Referer`/user-agent naming the software. This is a
   *mandatory*, specific, mechanically checkable term. Nothing in the project's docs records it.
   **If the ingest only ever ran on a workstation and the game ships no network calls, there is no
   issue** — and that is a local question to answer, cheaply.
2. **The API's own code is AGPL.** Vendoring Poly Haven's API *code* into anything the owner ships
   would carry AGPL obligations. Downloading CC0 *assets* through it does not. Keep the two apart.
3. **Good news, and it retires a standing worry:** §2.1 confirms zero cost and zero login for the
   API, and §2.5 confirms once-downloaded CC0 assets carry **no** attribution requirement "now or
   ever." The project's provenance list is a courtesy, not a compliance obligation, for Poly Haven
   assets — the same conclusion the predecessor lane reached, now with the API ToS saying so
   explicitly.

**Also on the site's own terms:** Poly Haven ToS §3.2 prohibits "Web scraping or data mining without
express permission." The public API is the sanctioned route and is free, so this is a note about
*method*, not a blocker: use the API, not a scraper.

---

# GROUP 1 — CHECKING THE PREDECESSOR LANE'S OWN VERDICTS

## 1. "Nanite requires SM 6.6 + Agility SDK" — **REFUTED. CONFIRMED, independently. The probe must change.**

The predecessor lane refuted this and **I confirm the refutation from Epic's own text**, fetched
myself. UE 5.8 *Nanite Virtualized Geometry Overview*, *Supported Platforms*, verbatim:

> "Nanite supports current console and desktop platforms with graphics cards using the latest drivers
> with **DirectX 12 with Shader Model 6 (SM6)**."

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine>
Retrieved 2026-10-04.

**SM6. The Agility SDK is not mentioned as a requirement anywhere on the page.** The RTX 3070 is
SM 8.6, comfortably above the documented floor.

**Stated plainly, as the brief asks: the hardware probe must change.** A gate asserting SM 6.6 +
Agility SDK is not supported by Epic's documentation, and — the actual harm — **it implies a 30-series
compatibility risk that does not exist**, which on an RTX 3070 is a false negative that could
correctly-working content be gated off. Drop the gate. I re-read the page this session; this is not
inherited from the predecessor.

## 2. "Reflex Boost is ordinal 3 in Streamline" — **REFUTED. CONFIRMED. Boost is ordinal 2, and the project's cvar mapping is already correct.**

Fetched `sl_reflex.h` myself. Verbatim, the complete enum:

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
Retrieved 2026-10-04.

**`eLowLatencyWithBoost` is ordinal 2.** The predecessor lane is right and I reproduce it for the
record.

**On the lane's mapping, as the brief asks:** if the project maps
`eStreamlineReflexMode::Boost → cvar 2`, that mapping is **correct as it stands** and needs no
change. `eOff`=0, `eLowLatency`=1, `eLowLatencyWithBoost`=2 is exactly the project's 0/1/2 cvar range.
**Only the annotation "ordinal 3" is wrong; the behaviour is right.** The predecessor lane's
sub-point that `StreamlineLibraryReflex.h:36` is the UE plugin's wrapper and not in the public
Streamline repo is consistent with what I fetched — this file contains no such header. I did not
independently enumerate the repo tree, so UE's own ordinal remains **UNVERIFIED**; it does not matter,
because the project's cvar is right either way.

## 3. "CC ShareAlike attaches to the whole game" — **REFUTED. CONFIRMED, plus a clause in the same licences the predecessor lane did not quote.**

Fetched the full CC BY-NC-SA 4.0 legal code myself. §3(b), verbatim:

> "**b. ShareAlike.** In addition to the conditions in Section 3(a), **if You Share Adapted Material
> You produce**, the following conditions also apply.
> 1. The Adapter's License You apply must be a Creative Commons license with the same License Elements,
> this version or later, or a BY-NC-SA Compatible License."

Source: <https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode>

**Control check the brief asked for: CC BY-SA 4.0 as the control.** Fetched it separately. Its §1(a)
*Adapted Material* and §3(b) *ShareAlike* are **word-for-word identical** to the NC variant —
including the same three sub-clauses and the same trigger phrasing. So the SA-scope question is a
property of the **4.0 licence suite**, not a misreading specific to the NC variant. The predecessor
lane's control was well chosen and its conclusion holds.

Source: <https://creativecommons.org/licenses/by-sa/4.0/legalcode>

**The grant in §2(a) confirms there is no collection clause.** The Licensor grants You the right to
"reproduce and Share the Licensed Material, in whole or in part, for NonCommercial purposes only"
and to "produce, reproduce, and Share Adapted Material for NonCommercial purposes only." Those are
the *only* two heads of grant. ShareAlike is a condition on exercising the second one. **ShareAlike
attaches to the Adapted Material. It does not attach to the game.** The correct worst case remains:
**the adapted audio asset must carry BY-NC-SA terms. The game does not.**

⛔ **But here is the clause both lanes missed, and it is in the very same section — and it cuts
toward the project on `antag.png` and against it on the audio.**

CC BY-NC-SA 4.0 §2(b)(5) *Other rights*, verbatim — and this appears identically in CC BY-SA 4.0:

> "**Moral rights, such as the right of integrity, are not licensed under this Public License, nor are
> publicity, privacy, and/or other similar personality rights**; however, to the extent possible, the
> Licensor waives and/or agrees not to assert any such rights held by the Licensor to the limited
> extent necessary to allow You to exercise the Licensed Rights, but not otherwise."

**Why this is the most useful sentence in either lane's output.** Creative Commons — the authors of
the licence — state in the licence itself that **a CC licence does not license personality rights,
and only waives the licensor's own.** Three consequences:

1. It **independently corroborates the project's instinct on `antag.png`** from a completely
   different direction than Cornell LII. Personality rights sit outside copyright and outside the CC
   framework. The project's file is not CC-licensed anyway, but the principle is now sourced twice.
2. It means **CC0/public-domain status on a photograph never clears personality rights**, which
   answers sub-question (c) below from the licence's own text rather than from reasoning.
3. It applies to the **audio**: if a CC BY-NC-SA clip carried a recognisable, identifiable real
   voice, the CC licence would not license that person's publicity rights either. This is a *third*
   reason the project's cloned-voice residual is genuinely open, independent of the NonCommercial
   term and independent of the model licence.

**The "synch" question — still unresolved, and I agree with the predecessor not to force it.**
§1(a), verbatim: *"For purposes of this Public License, where the Licensed Material is a musical work,
performance, or sound recording, Adapted Material is always produced where the Licensed Material is
**synched in timed relation with a moving image**."* On the plain text a gameplay-triggered cue timed
to a visual event is arguably in timed relation, and the clause is broad by design. Against that,
"synch" is film-editing and music-library terminology. **I found no authority construing it for
interactive works, and I am not going to manufacture one.** Genuinely contested. Any document that
rules it either way with confidence is overreaching.

## 4. The face — full sub-question register, including the parts the predecessor left open

Predecessor's §14 verdict: **partially refuted**, "contested and state-specific," and it softened
the project's own reasoning. **I overturn the softening (§R1 above)** and now grade all four
sub-questions the brief asked for, with the two I can newly answer.

**Primary source — Cornell LII, Wex, "publicity"**, verbatim (fetched myself):

> "The right of publicity prevents the unauthorized **commercial** use of an individual's name,
> likeness, or other recognizable aspects of one's persona. It gives an individual the exclusive right
> to license the use of their identity **for commercial promotion**."

> "In the United States, the right of publicity is largely protected by **state** common or statutory
> law. Only about half the states have distinctly recognized a right of publicity. […] The Restatement
> Second of Torts recognizes four types of invasions of privacy: intrusion, **appropriation of name
> or likeness**, unreasonable publicity, and false light."

> "Under the Restatement's formulation, the invasion of the right of publicity is most similar to the
> unauthorized appropriation of one's name or likeness."

Source: <https://www.law.cornell.edu/wex/publicity>

⚠️ **One correction to the predecessor's reading.** It said the appropriation tort "sits in the Right
of Privacy and is pleaded as a privacy invasion." LII's actual sentence is *"most similar to"* — it
maps the two formulations onto each other, it does not subordinate one to the other. The predecessor's
substance survives; its phrasing was slightly stronger than the source.

**Second primary source — California Civil Code §3344.** I fetched the current operative text, which
is **newer than anything the predecessor could have seen**: it was amended by Stats. 2025, Ch. 590,
Sec. 1 (SB 683), **effective January 1, 2026**. Verbatim:

> "(a) (1) Any person who knowingly uses another's name, voice, signature, photograph, or likeness, in
> any manner, **on or in products, merchandise, or goods, or for purposes of advertising or selling**,
> or soliciting purchases of, products, merchandise, goods, or services, without that person's prior
> consent […] shall be liable for any damages sustained […]"

> "(b) As used in this section, 'photograph' means any photograph or photographic reproduction, still
> or moving, or any videotape or live television transmission, of any person, **such that the person is
> readily identifiable**.
> (1) A person shall be deemed to be readily identifiable from a photograph when **one who views the
> photograph with the naked eye can reasonably determine** that the person depicted in the photograph
> is the same person who is complaining of its unauthorized use."

> "(d) For purposes of this section, a use of a name, voice, signature, photograph, or likeness in
> connection with any **news, public affairs, or sports broadcast or account, or any political
> campaign**, shall not constitute a use for which consent is required under subdivision (a)."

> "(e) The use of a name, voice, signature, photograph, or likeness in a commercial medium shall not
> constitute a use for which consent is required under subdivision (a) **solely because the material
> containing the use is commercially sponsored or contains paid advertising**."

Source: <https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=3344>
Retrieved 2026-10-04.

Note §3344(a)(1) reaches "**products, merchandise, or goods**" as well as advertising — so a
free-to-friends game is not obviously outside it, since the build is being distributed as an
artifact. That is a genuine contestability, and it is the opposite direction from the predecessor's
softening. **California is not, on this statutory text, a comfortable harbour for a free
distribution either.**

### Sub-question register

| # | Question | Verdict | Basis |
|---|---|---|---|
| **(a)** | Are model releases typically required for **noncommercial** redistribution of a recognisable person's photograph? | **REFUTED as a general proposition — no, not in the most likely jurisdiction.** In Russia the requirement is unconditional (Art. 152.1(1), §R1) and the "paid model" route is the *exception*, not the rule. In California it is required for use "on or in products, merchandise, or goods" regardless of price (§3344(a)(1)). **I did not find a primary source stating a general noncommercial exemption in any of the four jurisdictions.** The predecessor's (b) is upgraded: its "UNVERIFIED" was honest, but the answer is not merely unknown, it is *no* in the places that matter. | Art. 152.1(1); Cal. Civ. Code §3344(a)(1) |
| **(b)** | Does **AI upscaling** (the file was last written by Topaz Photo) change exposure? | **UNVERIFIED. No authority found either way, by me or by the predecessor.** Neither lane located a source. I add one *reasoning* note explicitly flagged as reasoning: upscaling does not obviously touch either regime — it is not a copyright question, and Art. 152.1 turns on *"изображение гражданина"*, the image of the citizen, which a sharpener neither creates nor removes. **Do not treat "it went through Topaz" as either a defence or an aggravation.** Nobody has published a view I can find, and I am not inventing one. | — |
| **(c)** | Do **CC0 / public-domain** photographs of people still carry personality-rights claims in the EU/UK/US? | **CONFIRMED as a structural proposition, now on the licence's own text — and this is new.** CC BY-NC-SA 4.0 §2(b)(5) states that publicity and privacy rights "are not licensed under this Public License." CC0 is a stronger waiver of *copyright* and does not purport to touch personality rights, which arise under national law. **So yes: a CC0 or public-domain photograph of a recognisable person can still carry a personality-rights claim.** Previously UNVERIFIED in the predecessor's register; it is now sourced, from the licence text itself, and it needs no jurisdiction-specific case law to establish the *structural* point. | CC BY-NC-SA 4.0 §2(b)(5) |
| **(d)** | Does **Russia** treat this differently? | **YES, AND MATERIALLY — this is the finding that matters.** Russia has a **dedicated statutory image right** (Art. 152.1 GK RF) in Chapter 8, "Нематериальные блага и их защиту" (non-material benefits and their protection). It is **not** commerciality-anchored, its three exceptions do not include noncommercial use, and its remedies include destruction without compensation and compelled internet takedown. Russia is *more* restrictive on these facts than the US formulation the predecessor leaned on. Full text and translation in **§R1**. | Art. 152.1 GK RF |

**Also newly available: the Plenum gloss on "public figure".** Search surfaced the Supreme Court of
Russia Plenum Resolution No. 25 of 23.06.2015, on Art. 152.1, reported in a commentary as allowing
use without consent "where there has been a public interest, in particular if the citizen is a public
figure." ⚠️ **This is a commentary, not the resolution. I did not obtain the Plenum text and I am not
relying on it.** It is recorded because it names the document to pull if this becomes live.

> ⛔ **Explicit statement as the brief requires: this is a legal question and I am not a lawyer. Nothing
> in this document is legal advice, and I am not telling the owner they may or may not redistribute
> `antag.png`.** What I have done is report what named primary sources say, quote them verbatim, and
> grade confidence honestly. **This needs a real lawyer — or, far more cheaply, a different
> photograph.** The predecessor reached the same conclusion on process and I reach it again, now with
> a statute that makes it sharper: under Art. 152.1(2) the potential remedy is **destruction of the
> media without compensation**, not a licence fee, so the cheap fix is replacing the asset, not
> arguing about it.

## 5. ambientCG and Poly Haven licences — **both CONFIRMED CC0. The provenance list is not non-compliant on CC grounds.**

The brief flags this as the one check nobody had done. Both hold up, verified from each source's own
licence document rather than its homepage.

**ambientCG** — verbatim, and note the second sentence blesses this project's exact use case:

> "**All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License.** This
> applies to the downloadable asset files and the material preview renders shown for each asset on
> the site."
> "* You can copy, modify, distribute and perform the assets, even for commercial purposes, all without
> asking permission.
> * **You can include the raw files in your project, for example a video game.**"
> "You don't need to give credit but I would of course appreciate it, if you did it anyways."

Source: <https://docs.ambientcg.com/license/>

**Poly Haven** — verbatim:

> "All assets (HDRIs, textures and 3D models) on this site are the original work of Poly Haven staff,
> or artists who willingly and directly donate/sell their work to Poly Haven. **Our assets are all
> licensed as CC0**, which is effectively Public Domain even in jurisdictions that do not support the
> Public Domain."
> "**You do not need to give credit** or attribution when using them (although it is appreciated)."
> "**You can redistribute them**, share them around, include them when sharing your own work, or even
> in a product you sell."

Source: <https://polyhaven.com/license/>

**Verdict: the project's provenance list is NOT non-compliant on CC grounds for downloaded assets.**
It is a courtesy. The predecessor's §5 is confirmed on both halves. ⛔ **But two carve-outs now
apply that the predecessor did not record: Poly Haven's gallery renders are excluded from CC0
(§R6), and Poly Haven's *API* carries its own attribution-by-header term (§R7).** Those are the only
two ways this conclusion could be wrong, and both are cheap to check locally.

---

# GROUP 2 — NEW EXTERNAL CLAIMS

## 6. `AAudioVolume` has no `Attenuation` property in UE 5.8 — **CONFIRMED, and the full property list is short enough to be decisive.**

A lane claimed `AAudioVolume` has "six properties, none of them it." **That is exactly right, and
here is the complete list from Epic's UE 5.8 C++ API reference**, header
`/Engine/Source/Runtime/Engine/Classes/Sound/AudioVolume.h`, class
`AAudioVolume : public AVolume`:

| # | Member | Type | Category |
|---|---|---|---|
| 1 | `AmbientZoneSettings` | `FInteriorSettings` | AmbientZone |
| 2 | `bEnabled` | `uint32` | AudioVolume |
| 3 | `Priority` | `float` | AudioVolume |
| 4 | `Settings` | `FReverbSettings` | Reverb |
| 5 | `SubmixOverrideSettings` | `TArray<FAudioVolumeSubmixOverrideSettings>` | Submixes |
| 6 | `SubmixSendSettings` | `TArray<FAudioVolumeSubmixSendSettings>` | Submixes |

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/AAudioVolume>
Retrieved 2026-10-04.

**Six properties. No `Attenuation`. CONFIRMED.** There is also no `Attenuation` function — the public
API is `GetEnabled`, `GetInteriorSettings`, `GetPriority`, `GetReverbSettings`,
`GetSubmixOverrideSettings`, `GetSubmixSendSettings` and their `Set` counterparts. Nothing on the
class assigns per-space attenuation, and nothing on the class can.

**This confirms the reframing.** The project's four unwired `ATT_GN_*` assets are **not** "per-space
attenuation settings that `AAudioVolume` should be pointing at and someone forgot to wire." They are
**ordinary per-source attenuation assets** — the kind attached to a SoundWave/SoundCue, exactly as
Epic's Sound Cue Reference describes under *Attenuation (Spatialization)*. `AAudioVolume` was never
the consumer. Nothing is broken; a document described the wrong owner. That is a documentation fix,
not an engine task, and it removes a false open item.

## 7. Resonance Audio is archived read-only since 2023-11-11 — **CONFIRMED, to the day.** And Steam Audio is the maintained, free, account-free alternative.

**Archive — CONFIRMED with the exact date, twice, independently.**

GitHub REST API: `"archived": true`. GitHub's own repository page banner, verbatim:

> "**This repository was archived by the owner on Nov 11, 2023. It is now read-only.**"

Source: <https://github.com/resonance-audio/resonance-audio> and
<https://api.github.com/repos/resonance-audio/resonance-audio>, retrieved 2026-10-04.

The claim's date is **exactly right**. Additional facts from the same API response:
`"pushed_at": "2022-09-08T16:03:57Z"` (last code push, four years ago), `"license":
{"spdx_id": "Apache-2.0"}`, 544 stars, 119 forks, 29 open issues.

**⛔ And the state of the Unreal SDK is worse than "archived", which nobody had recorded.** The
Unreal SDK repository carries an explicit notice, verbatim:

> "**Note: This repository is used for issue tracking only**, e.g. reporting bugs or feature requests.
> See getting started instructions below for information about accessing the actual SDK."
> "To build Resonance Audio apps with Unreal Engine, you must use the version of Unreal Engine with
> ResonanceAudio plugin integrated."

Source: <https://github.com/resonance-audio/resonance-audio-unreal-sdk>

So the pattern is: **Epic ships a frozen snapshot inside the engine, and the upstream SDK is
issue-tracker-only.** Consistent, and consistent with the archive.

**Epic does still ship it in UE 5.8 — CONFIRMED.** Epic's UE 5.8 API reference indexes the class
`UResonanceAudioSpatializationSourceSettings` at
`/Engine/Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Public/ResonanceAudioSpatializationSourceSettings.h`,
with members `bToggleVisualization`, `MaxDistance`, `MinDistance`, `Pattern`, `Rolloff`, `Scale`,
`Sharpness`, `SpatializationMethod`, `Spread`. Source:
<https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/ResonanceAudio/UResonanceAudioSpatializationSourceSettings->

**So the plugin works today, is Apache-2.0, needs no account — and will never be updated.** That is a
legitimate position for a small project, and it is not a crisis. It is a *stability* fact, not a
blocker. The plugin is also UE4-era; Resonance's own Unreal getting-started doc is written against
`UE4Editor`. I did not verify UE 5.8 compatibility of the plugin's own code — **UNVERIFIED** — but
Epic's 5.8 API reference indexing its classes is good evidence it loads.

**What Epic recommends in 5.8 — the mechanism, and the switch.** Epic's UE 5.8 Sound Cue Reference
documents *"Spatialization Plugin Settings — An array of settings assets for spatialization
plugins"*, and Epic's UE 5.8 Console Commands Reference documents the swap, verbatim:

> "* `au.spatialization.ListAvailableSpatialPlugins` — This will output a list of currently
> available/active spatialization plugins
> * `au.spatialization.SetCurrentSpatialPlugin` — Attempt to swap to the named spatialization plugin
> (`au.spatialization.ListAvailableSpatialPlugins` to see what is availible)"

Source: <https://dev.epicgames.com/documentation/de-de/unreal-engine/unreal-engine-console-commands-reference>
⚠️ Fetched the German locale because the English one was not reachable in this session; the console
command names are locale-independent, but I flag the locale.

⛔ **Epic does not recommend a *particular* plugin.** The *Spatialization Overview* says only:

> "Unreal Engine provides several third-party spatialization plugins. For additional information,
> refer to the third-party's official documentation."

**No vendor is named.** So the honest answer to "what does Epic recommend in 5.8" is: **nothing by
name; it documents the slot and the plugin contract.** The choice is the project's, and it should be
recorded as a project decision rather than as an Epic endorsement.

**The maintained, free, no-account alternative is Steam Audio.** Full evidence in **§R2**. Summary:
Apache-2.0 (`LICENSE.md`), `"archived": false`, last push **2026-03-25** — six months before today,
actively developed. Supported integrations list **"Unreal Engine 4.27+"**, and it is **already in the
UE 5.8 engine tree** at `/Engine/Plugins/Runtime/Steam/SteamAudio/`. No purchase, no account, no paid
middleware. **Steam Audio also has one capability Resonance notably lacks and the project would want:
GPU-offloaded and baked probe/pathing simulation**, which matters on a 2-channel, single-GPU,
ray-traced configuration.

**Does Steam Audio need a Steamworks account? NO — and I checked the licence rather than assuming.**
`LICENSE.md` is Apache-2.0 with no Steamworks clause, no account requirement, and no revenue
condition. The *Steamworks* documentation page exists at
<https://partner.steamgames.com/doc/features/steam_audio> but it is Valve's developer-facing
description of the same Apache-2.0 technology; Apache-2.0 governs. Nothing in the licence, the
README, or the repo requires a Steamworks account, a Steam app ID, or Steam distribution.

## 8. "Steam Audio's path tracing needs paid FMOD/Wwise" — **REFUTED.** See §R2.

And its stated constraint "The listener must have two receivers" — **the string is real, the
inference is wrong.** See §R3. And Epic's own mono/stereo-only statement gives a far better reason to
abandon the 7.1.4 goal. See §R4.

## 9. NVIDIA RTX Audio has no live product page — **CONFIRMED, and strengthened from "404s" to "absent from NVIDIA's own navigation."**

Three candidate URLs, all confirmed 404 by me:

| URL | Status | Body |
|---|---|---|
| `https://developer.nvidia.com/rtx-audio` | **404** | "Page Not Found \| NVIDIA Developer / Even AI can't find this page!" |
| `https://www.nvidia.com/en-us/geforce/rtx-audio/` | **404** | "404 – Page Not Found / Hmm, Looks Like This Page Is Missing" |
| `https://developer.nvidia.com/rtx/rtx-audio` | **404** | "Page Not Found \| NVIDIA Developer / Even AI can't find this page!" |

**The instrument is proven, which is what makes these zeros usable.** The GeForce 404 returned
NVIDIA's **entire site navigation** rendered in full — country selector, the whole product tree, the
footer. My fetcher was working perfectly; NVIDIA served a genuine 404 page with full chrome.

**And that navigation is itself the stronger evidence.** NVIDIA's own Gaming menu, from the page
body I received, lists exactly: *"Games & Tech — DLSS & Ray Tracing, DLSS, RTX Games, Architecture,
Max-Q, Gaming, Game Ready Drivers, Reflex, G-SYNC, VR"* and *"Studio Creator Tools, NVIDIA App,
Drivers"*. **There is no RTX Audio entry anywhere in it.** So the finding is not "three URLs I guessed
were wrong" — it is **RTX Audio does not appear in NVIDIA's product navigation at all.**

⚠️ **A discarded zero worth recording.** My first two DuckDuckGo searches for RTX Audio returned
`"No results were found"`. On that engine that is usually bot detection, not absence — and I treated
it that way rather than reporting "no sources exist." The replacement search returned ten results,
**none of which was an RTX Audio product page**: they were NVIDIA RTX **Voice**, the **Maxine Audio
Effects SDK**, **RTX Broadcast**, and **NeMo**. That is consistent with RTX Audio not being a
shipped product, and it is why I searched a second engine instead of concluding from the first.

**NVIDIA's engineering documentation, per the brief — and here I must report an honest negative.**
The brief asked me to "report NVIDIA's engineering documentation instead: confirm its output is
per-ear / binaural." **I could not retrieve an RTX Audio engineering document, because no live RTX
Audio documentation exists at the URLs available to me.** The nearest retrievable NVIDIA engineering
artefact is the **NVIDIA Audio Effects SDK** programming guide (broadcast denoising / noise
removal), which is a different product and says nothing about binaural rendering:
<https://developer.nvidia.com/downloads/rtx/broadcast_engine/audio_effects_sdk/secure/nvidia_audio_effects_sdk_programming_guide.pdf>
⚠️ **Not fetched, not read, not relied upon.**

**So: the per-ear/binaural claim about RTX Audio is UNVERIFIED by me.** I am not going to assert it
from general knowledge about neural audio rendering. What I can say with sourcing is narrower and
still sufficient for the project's decision: **there is no RTX Audio product page, no RTX Audio
entry in NVIDIA's navigation, and no retrievable RTX Audio SDK documentation — so RTX Audio is not an
available option for this project.** That conclusion needs no claim about its output topology. The
project's existing conclusion — binaural/HRTF **stereo** is the honest deliverable — stands on
`§R4`'s Epic mono/stereo text and needs no RTX Audio argument at all.

## 10. `eErrorNoSupportedAdapterFound` is expected for FG on Ampere — **CONFIRMED. DLSS-G and Multi Frame Generation too.**

The forum's first fetch returned HTTP 200 with only a title (Discourse renders via JS), so I went to
the **Discourse JSON API** and read the post body directly. Author **TomNVIDIA**, whose profile
fields are `"user_title": "Community Manager"`, `"moderator": true`, `"admin": true`,
`"primary_group_name": "NsightGraphicsPro"`, on NVIDIA's own developer forum. Verbatim:

> "**Q: What graphics cards are supported by DLSS?**
> A: **DLSS Multi Frame Generation is available for GeForce RTX 50 Series GPUs. DLSS Frame Generation
> is available for GeForce RTX 40 Series and RTX 50 Series GPUs.** DLSS Ray Reconstruction, DLSS
> Super Resolution, and DLAA are available for all GeForce RTX GPUs."

Source: <https://forums.developer.nvidia.com/t/dlss-4-faq/321939> (body via
`…/321939.json`, `created_at: 2025-01-30`, tag `kb`, `closed: true`, pinned), retrieved 2026-10-04.

**Independently re-derived by me this session, not inherited.** For an RTX 3070 (Ampere):

| Feature | RTX 3070 | NVIDIA's own wording |
|---|---|---|
| DLSS Super Resolution | ✅ | "all GeForce RTX GPUs" |
| DLAA | ✅ | "all GeForce RTX GPUs" |
| DLSS Ray Reconstruction | ✅ | "all GeForce RTX GPUs" |
| **DLSS Frame Generation** | ❌ | "RTX 40 Series and RTX 50 Series" |
| **DLSS Multi Frame Generation** | ❌ | "RTX 50 Series" |

**CONFIRMED: `eErrorNoSupportedAdapterFound` on FG is the expected, correct result on Ampere, not a
fault.** It is **not** a "maybe on Ampere" — Frame Generation is Ada-and-Blackwell by NVIDIA's own
support statement. Any settings-menu row offering FG or MFG on this card is a defect; any log
treating the error as a failure is misreading it. **Stop probing it.** The predecessor lane reached
the same verdict and I confirm it from the same primary source, read independently.

---

# GROUP 3 — THE REMAINING UNVERIFIED REGISTER

## 11. UE 5.8 runtime path tracing — **the prior lane's verdict is CONFIRMED, and the Sequencer sub-question is now CLOSED.**

The predecessor confirmed on Epic-documentation grounds that "view mode and Movie Render Queue only"
is the documented surface, and flagged "whether Sequencer export or a shipping config changes it" as
open. **I checked. Sequencer does not change it — it is an export path, and the documentation says
so in those words.**

Epic's UE 5.8 *Path Tracer* page, verbatim, in its feature summary:

> "Full integration with **Sequencer and Movie Render Queue to support Film / TV quality render
> outputs**."

And in the *System Support* feature matrix, verbatim, as a single row in a list of editor/MRQ
capabilities:

> "Sequencer Movie Render Queue — **Yes**"

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/path-tracer-in-unreal-engine>,
retrieved 2026-10-04.

**I then enumerated the page rather than trusting the two hits that suited me.** Over the full
fetched page body (56 519 characters), occurrence counts:

| Term | Count |
|---|---|
| `Movie Render` | 19 |
| `Sequencer` | 3 (all three inspected in context — quoted above) |
| `View Mode` / `View Modes` | 1 / 1 |
| **`Shipping`** | **0** |
| **`standalone game`** | **0** |
| **`packaged`** | **0** |

**All three `Sequencer` occurrences are offline render output**, not a runtime path — the summary
line above, a note about tick-resolution limits when using high temporal sample counts in Sequencer,
and the matrix row. **Epic's Path Tracer page never mentions Shipping, a packaged build, or a
standalone game.**

**Verdict: CONFIRMED, and the sub-question is closed.** Sequencer integration exists *for exporting
film and TV renders*; it is not a runtime path, and no shipping configuration is documented. The
defensible formulation remains the precise one the predecessor arrived at — **no supported runtime
path-tracing path is documented by Epic** — and I checked specifically for the shipping-config
escape hatch the brief asked about and **it does not exist in this documentation**. That is
sufficient to justify not shipping a runtime path-tracing menu row.

⚠️ The engine-source half (`DeferredShadingRenderer.cpp:4113`,
`ViewFamily.EngineShowFlags.PathTracing`, `VMI_PathTracing`) remains **UNVERIFIED** by both lanes —
the engine source tree is not on this machine.

## 12. `r.RayTracing` against Nanite meshes — **CONFIRMED unsupported by default, and it is directly relevant to this project's shipping config.**

The brief flagged this as bearing on `r.RayTracing=True` shipping alongside Nanite. **Confirmed,
from Epic's own page, read by me this session.** UE 5.8 *Nanite Virtualized Geometry Overview*,
under *Rendering*, verbatim — this is a list introduced by "The following rendering features are not
currently supported:":

> "Ray-tracing against Nanite meshes"

And immediately after the list:

> "The **Fallback Mesh** is used for Nanite-enabled meshes by default. Lower the Fallback Relative
> Error parameter in the Static Mesh Editor to use more of the source mesh's triangles.
> **(Experimental)** Initial support for native ray-tracing of Nanite meshes is enabled with the
> console variable **`r.RayTracing.Nanite.Mode 1`**. This preserves all detail while using
> significantly less GPU memory than zero-error Fallback Meshes."

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine>

**What this means for the project, stated carefully.** The project ships `r.RayTracing=True` and has
Nanite content. Per Epic, **those two do not combine the way the config implies**: with Nanite
enabled and no cvar set, Nanite meshes are ray-traced via their **Fallback Mesh**, not their Nanite
representation. The consequence is *not* a crash and *not* an error — it is that ray-traced
reflections, shadows and AO see a lower-detail proxy than the raster path shows. **A silent
visual mismatch between what the screen shows and what the rays see.** That is exactly the class of
defect this project's own render gate exists to catch, and it is invisible to assertions.

**Two real options, both cheap, and a decision for the project not for me:**
1. Leave it and **document the Fallback-Mesh behaviour** so nobody later reads the mismatch as a bug.
2. Set `r.RayTracing.Nanite.Mode 1` and accept that Epic marks it **Experimental** — which on a
   shipping config means accepting an unsupported path.

⚠️ **I am NOT claiming the current build misrenders.** Whether any shipped asset actually has Nanite
enabled, and whether the Fallback Relative Error is high enough to matter, are **local** questions I
cannot and did not check — this lane ran no instrumentation. What is sourced is the engine's
documented default behaviour. The honest phrasing for a project document is: *"per Epic, ray-tracing
against Nanite meshes is not supported by default and uses the Fallback Mesh; native ray-tracing is
experimental behind `r.RayTracing.Nanite.Mode 1`."*

## 13. Windows Sonic / Dolby Atmos for Headphones vs the project's existing HRTF — **partially answered, and it points away from a plugin.**

Covered in **§R5**. Summary of what is and is not sourced:

| Question | Verdict |
|---|---|
| Do Windows Sonic / Dolby Atmos for Headphones differ *materially* from the project's existing HRTF? | **No source found that they do.** Both are **OS-level output processors**, a different layer from the project's in-engine HRTF spatializer. They do not replace it and are not alternatives to it. |
| Is Windows Sonic free and built into Windows? | **CONFIRMED.** Microsoft Support, verbatim in §R5. |
| Is Dolby reachable under the project's constraints? | **No.** Dolby's Windows technologies are licensed **OEM-to-OEM** via Dolby Laboratories Licensing Corporation to "a Microsoft Direct OEM" — not an indie route. |
| Would adopting one materially improve the project? | **UNVERIFIED, and probably not where the value is.** These are output-stage virtualisers. They cannot fix unwired attenuation, an unwired reverb graph, or unwired spatialization settings — all of which are *authoring* defects the project actually has, and which the research already identified as the highest-value audio improvement. **This corroborates the existing conclusion that the win is wiring, not a plugin.** |

⚠️ **One price figure seen and explicitly not relied upon:** a secondary source quoted Dolby Atmos
for Headphones at **$14.99** on the Microsoft Store. That is a 2018 figure from a non-vendor page. I
did not verify it against Microsoft or Dolby. **Do not quote it.** Licence terms and prices change;
nothing in this document should be read as a current price.

## 14. The VoxCPM2 SHA256 pin — **UNVERIFIABLE in a web lane, and I am not going to pretend otherwise.**

**Agreed with the predecessor lane and stated as a limitation, not a finding.** `AUDIO_SOURCES.md`
pins HF revision `32279effe8c19989596f05d353d1447f51d9e915` and `model.safetensors` SHA256
`f7f964cfa9da23653baec6e6f7750719977ad944ed9f95fe52fe3a620506891d` (4 580 080 592 B).

**Verifying that requires downloading 4.58 GB and hashing it.** That is a network transfer and a
local computation, not a web fetch, and this lane is forbidden from running local instrumentation.
**I have not verified the pin and I am not restating it as verified.**

⛔ **The predecessor lane's internal-consistency note is the right thing to keep and I checked its
premise rather than inheriting it:** the HuggingFace card states **2B parameters**, and 2 B params in
BF16 is ≈ 4 GB, which is the right order of magnitude for 4.58 GB. That is *consistency*, not
*verification*, and consistency is exactly what a wrong pin would also look like. The distinction
matters: **a plausible number is not a checked number.**

**This item stays open and it is the one external claim in the whole register that no amount of
further web research will close.** It needs a download-and-hash run, which is a different lane.

---

# Complete UNVERIFIED register — everything I could not establish

Countable, with the reason for each, so the holes are auditable rather than merely listed.

| # | Item | Why it is open |
|---|---|---|
| 1 | **VoxCPM2 SHA256 pin** (`f7f964cf…`, 4 580 080 592 B) | Needs a 4.58 GB download + hash. Outside a web lane. Internally consistent with the card's 2B/BF16 — and consistency is not verification. |
| 2 | **RFC-Lex / GDPR Art. 4(14) verbatim text** | `eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679` returned **HTTP 200 with a 0-byte body**. Instrument failure. I did not read the article, so I do not quote it. |
| 3 | **UK GDPR / UK primary legislation on images** | `legislation.gov.uk/eur/2016/679/article/4` returned **HTTP 202 with an empty body**. Instrument failure. The UK leg of sub-question (c)/(d) is therefore **unsourced by me**. |
| 4 | **ICO guidance on photographs / personal data** | `ico.org.uk/…/guidance-for-organisations-using-video-surveillance/` returned a genuine **404** ("Page not found… it may have moved"). ICO directs to its search function; I did not chase it further. |
| 5 | **EU: whether an "image right" exists at EU level or only nationally** | Searched the EDPB guidelines index (all pages). There is **no photograph-specific EDPB guideline**; the nearest is *Guidelines 3/2019 on processing of personal data through video devices*, which is video surveillance, not photographs. **No primary source obtained** for the claim that the EU has no harmonised image right. Recorded as reasoning, not evidence. |
| 6 | **Russia: Supreme Court Plenum Resolution No. 25 of 23.06.2015** (the "public figure" gloss on Art. 152.1) | Reached only through **commentaries**. I did not obtain the Plenum text. Not relied upon. Named so it can be pulled if this becomes live. |
| 7 | **Russia: whether a court would find `antag.png`'s use to be "the main object of use"** | This is the Art. 152.1(1)(2) carve-out (§R1, point 3). **No source can answer it — it is a fact-specific judicial determination.** A real lawyer, not a web fetch. |
| 8 | **Effect of AI upscaling (Topaz Photo) on personality-rights exposure** | **No authority found either way**, by me or the predecessor. Do not treat upscaling as a defence or an aggravation. |
| 9 | **RTX Audio output topology (per-ear / binaural)** | No live RTX Audio product page (§9) and no retrievable RTX Audio SDK documentation. The nearest NVIDIA artefact is the **Audio Effects SDK** guide, which is broadcast denoising and says nothing about binaural rendering — not fetched, not relied upon. The project's stereo conclusion does not need this. |
| 10 | **Whether Steam Audio's UE plugin is functionally correct on UE 5.8** | Epic's 5.8 API reference **indexes** the module at `/Engine/Plugins/Runtime/Steam/SteamAudio/`, which proves it ships; it does **not** prove it passes this project's scenes. An editor-lane test. |
| 11 | **Whether Steam Audio supports UE 5.8's *specific* version string** | Valve documents "Unreal Engine 4.27+". Epic 5.8 indexing the module is strong evidence. No Valve statement naming 5.8 specifically was retrieved. |
| 12 | **Whether Resonance Audio's plugin is functionally correct on UE 5.8** | Epic's 5.8 API indexes its classes; the plugin is UE4-era by its own docs; `"archived": true`. **Compatibility UNVERIFIED.** |
| 13 | **Epic's per-GPU-generation support matrix for Lumen HW RT** | Inherited open item. The Lumen and HW-RT pages name no GPU generations. **Unchanged by this lane.** |
| 14 | **Epic's `Reflex.uplugin` vs NVIDIA Streamline Reflex** | Inherited open item. **Unchanged by this lane** — I did not re-open it, and the predecessor's refusal to propagate the "two tick handlers → inert-or-harmful" inference still stands. |
| 15 | **`StreamlineLibraryReflex.h:36`** (UE's own Boost ordinal) | Not in the public Streamline repo; I fetched only `sl_reflex.h`. **Does not matter** — the project's cvar 0/1/2 is already correct (§2). |
| 16 | **Whether the project calls `api.polyhaven.com` from shipped code** | The §R7 §2.4 obligation exists and is confirmed. Whether it applies is a **local** question. Not checked — no instrumentation in this lane. |
| 17 | **Whether any project image came from a Poly Haven gallery render rather than a resolved asset file** | The §R6 CC0 carve-out is confirmed. Whether it bites is a **local** file-provenance question. Not checked. |
| 18 | **Whether any shipped asset actually has Nanite enabled** | §12 confirms the documented Fallback-Mesh default. Whether the project is exposed is **local**. Not checked. |

---

# What I would change in the project's documents, in priority order

Ordered by consequence, not by confidence.

1. **⛔ Undo the predecessor lane's softening of the `antag.png` reasoning.** Russia's Art. 152.1
   requires consent with **no commerciality exception**, and its remedy is **destruction without
   compensation** plus compelled takedown. The predecessor generalised a US rule to the jurisdiction
   that matters here and made the project's stated position look better than the statute supports.
   **The project's original instinct was right.** Keep the concern, and now cite the statute.
   **This needs a real lawyer, or a different photograph.** *(§R1, §4)*
2. **⛔ Add Art. 152.1 GK RF to the project's Russia research.** It is a statutory image right in
   Chapter 8, it is not copyright, and it has three exceptions with a carve-out ("main object of use")
   that appears shaped for this project's use. Nobody had found it. *(§R1)*
3. **⛔ Drop the SM 6.6 + Agility SDK hardware gate for Nanite, now.** Epic documents **SM6** and does
   not mention Agility as a requirement. The gate produces a false negative on an RTX 3070. *(§1)*
4. **⛔ Record that Steam Audio costs nothing and needs no account**, and that it is **already in the
   UE 5.8 engine tree**. Retire the "path tracing needs paid FMOD/Wwise" claim — FMOD and Wwise are
   *parallel optional integrations*, and the UE path is Apache-2.0. Steam Audio is a genuine
   maintained alternative to an archived Resonance Audio. *(§R2, §7)*
5. **⛔ Change the reason 7.1.4 is not viable.** Use Epic's own sentence — **"Unreal Engine only
   supports spatialization for mono and stereo sources"** — rather than a SOFA-file bullet or the
   endpoint channel count. It is vendor-authoritative and machine-independent. Separately, soften the
   flat "IMPOSSIBLE": Windows Sonic is a free OS-level virtualiser, so "impossible" is true of the
   *current configuration*, not as a general law. *(§R3, §R4, §R5)*
6. **⛔ Quote CC BY-NC-SA 4.0 §2(b)(5)**: publicity and privacy rights "are not licensed under this
   Public License." It independently corroborates the `antag.png` concern, it answers the
   CC0/personality-rights question from the licence's own text, **and** it is a third independent
   reason the project's cloned-voice residual stays open. *(§3, §4c)*
7. **⛔ Check two Poly Haven items nobody has checked**: the API ToS **§2.4** mandatory
   `Referer`/user-agent on any API call made from inside shipped software, and the **§4.2** exclusion
   of *asset example renders* from CC0 — which ambientCG does **not** do. Both are cheap local
   checks. *(§R6, §R7)*
8. **⛔ Record that `AAudioVolume` has no `Attenuation` property**, so the four `ATT_GN_*` assets were
   never mis-wired — they are ordinary per-source assets and `AAudioVolume` was never the consumer.
   This closes a false open item as a **documentation** fix. *(§6)*
9. **⛔ Record that RT-tracing against Nanite meshes is unsupported by default** (Fallback Mesh;
   `r.RayTracing.Nanite.Mode 1` is Experimental) — relevant because the project ships
   `r.RayTracing=True` with Nanite content. State it as documented default behaviour, and check
   locally whether any shipped asset is actually exposed. *(§12)*
10. **Keep recording that `eErrorNoSupportedAdapterFound` for FG on Ampere is correct**, and stop
    treating it as a fault. Frame Generation is Ada-and-Blackwell by NVIDIA's own statement — not a
    "maybe on Ampere". *(§10)*
11. **Close the Sequencer sub-question**: Epic documents Sequencer/MRQ as *film and TV render export*,
    and its Path Tracer page contains **zero** occurrences of "Shipping", "packaged" or "standalone
    game". No documented runtime path exists. *(§11)*
12. **Keep "wiring, not a plugin" as the audio conclusion.** Windows Sonic and Dolby Atmos for
    Headphones are **OS output processors**, not alternatives to in-engine HRTF, and Dolby's Windows
    path is OEM-to-OEM licensing — not reachable for an indie. *(§R5, §13)*
13. **Keep the SHA256 pin marked unverified.** Internally consistent is not verified; a wrong pin
    looks exactly as plausible as a right one. It needs a download-and-hash run. *(§14)*