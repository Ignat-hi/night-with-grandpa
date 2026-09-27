# FOR_RESEARCHER.md — standing handoff + verification ledger

**Lane:** STANDING WEB RESEARCHER (recurring). **Owner of this file only.**
**Prior output:** `Research/CLAIMS_LEDGER.md` (pass 1, 2026-09-25). This file **extends** it; it does not duplicate it. Read that file first, then this one.
**Rule, inherited and non-negotiable:** an unverified claim is not a fact. Every verdict below carries a quote + a source + the date it was checked, or it is explicitly marked `UNVERIFIED` with the attempts listed.

**Verification pass 2 — 2026-09-26.**

---

## STANDING METHOD

### The one big methodological discovery of pass 2

**Local engine source is a primary source, and this lane barely used it in pass 1.** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\` is the complete 5.8.3 source tree for the exact build this project compiles. It settles cvar semantics, AI maths and renderer features **without a single web fetch**, and it cannot be stale, cannot be a blog's paraphrase, and cannot be misquoted. Pass 1 shipped four `UNVERIFIABLE` rows that are in fact closed by reading ten lines of local source.

**Rank of evidence used in this ledger:**

1. **Local engine source / config, at the exact CL this project builds** (`Engine/Source/...`, `Engine/Config/...`). Path + line number + verbatim comment. Cited as `local: <path>:<line>`.
2. **Primary vendor text** — Epic EULA, NVIDIA docs, Streamline markdown in NVIDIA's own GitHub, licence files. Cited with URL.
3. **Secondary** — forums, blogs, modder sites. Labelled `SECONDARY` and never used to establish a requirement.

### Traps confirmed or added this pass

- **`local` beats `web` when both exist.** Two pass-1 `UNVERIFIABLE` rows (cvar deferral, set-by precedence) were closed locally in minutes. Do not spend a fetch on something `Select-String` can answer.
- **A log line's meaning is not its plain reading.** `deferred - dummy variable created` was read by this project for weeks as "dead cvar". It means the opposite. Read the *code that emits it*, not the string.
- **Negative log evidence is unreliable in both directions.** Absence of a `Set CVar` line proves nothing (see REFUTED-1). A `strings` scan for cvars is unreliable (see REFUTED-4). Never conclude a cvar's state from a log.
- **ToolTip text inside a source file is not necessarily stale — check whether the escape hatch exists in the same file.** The MegaLights "does not support Directional Lights" ToolTip sits ~200 lines from a live `r.MegaLights.DirectionalLights` cvar. Both are correct; one describes the default, the other is the opt-in. A previous lane read the ToolTip, then read the cvar, and concluded the ToolTip was stale. It is not.
- **Fetches still fail.** Prior pass lost time to transport errors. Fallback order: `scrapling_bulk_stealthy_fetch` → `scrapling_bulk_get` → `curl.exe -x http://127.0.0.1:4444`. Never log in. Never accept a cookie wall. A 200 with an empty/JS-stub body is **not** a verified page.
- **Fabric pages render Russian when the request language is Russian** — pass `Accept-Language: en-US`, or the `License terms` field reads `"Стандартная лицензия"` instead of `"Standard License"`.
- **Do not download archives, do not install, do not launch the editor, do not run UBT.** Reading engine source and engine config is allowed and encouraged.

---

## VERIFIED FACTS

Append-only. To retract a fact, move it to `REFUTED` and record what superseded it and why. Never silently delete.

### F1. ⭐ `deferred - dummy variable created` does **NOT** mean a cvar is dead — the value is stored and later transferred to the real cvar. **The project's "dead cvar" audit method is unsound.**

- **Status:** VERIFIED from local 5.8.3 source. 2026-09-26.
- **Source of the log line:** `local: Engine/Source/Runtime/Core/Private/Misc/ConfigUtilities.cpp:424`
- **What the code does when the cvar is not yet registered** — `ConfigUtilities.cpp:412-426`, Epic's own comments verbatim:
  - `:419-420` — `// Create a dummy that is used when someone registers the variable later on.` / `// this is important for variables created in external modules, such as the game module`
  - `:421-422` — `IConsoleManager::Get().RegisterConsoleVariable(Key, Value, TEXT("IAmNoRealVariable"), (uint32)ECVF_Unregistered | (uint32)ECVF_CreatedFromIni | SetBy);`
  - Note the **`Value` is passed straight in** and so is the **`SetBy` priority**.
- **The handoff, at real registration time** — `local: Engine/Source/Runtime/Core/Private/HAL/ConsoleManager.cpp:3326-3346`:
  - `:3328` — `if(ExistingVar->TestFlags(ECVF_CreatedFromIni))`
  - `:3337-3338` — `// The existing one came from the ini, get the value` then `Var->Set(*ExistingVar->GetString(), (EConsoleVariableFlags)((uint32)ExistingVar->GetFlags() & ECVF_SetByMask));`
  - `:3341-3344` — the dummy is released and the real var takes the slot: `// destroy the existing one (no need to call sink because that will happen after all ini setting have been loaded)`
- **Also required:** `ConsoleManager.cpp:2570` — `FindConsoleObject` returns `nullptr` for an `ECVF_CreatedFromIni` entry, which is *why* the second ini pass still reports "deferred". It is a filter, not a failure.
- **Conclusion:** the log line means exactly *"this cvar had not been registered at the moment the ini was parsed"*. The value and its priority survive and are applied when it registers. **This is the normal, expected path for any cvar defined in a plugin or game module that loads after config.**
- **Two honest exceptions** (do not overclaim):
  - `:3335` — `if(!Var->TestFlags(ECVF_Cheat) && !bScalabilityUpdate)`. A cvar registered with `ECVF_Cheat` deliberately does **not** receive the ini value; Epic's comment at `:3333` is `// This is to prevent cheaters to set a value from an ini of a cvar that is created later`. Scalability-set cvars are also skipped.
  - The transfer happens **only if the real registration happens**. A cvar that is genuinely never registered stays a dummy forever.
- **What this kills:** the AGENTS.md §6 audit idiom "a cvar is proven live only if the log says `Set CVar` rather than `deferred - dummy variable created`" is **invalid in both directions**. See REFUTED-1 and REFUTED-2.
- **What replaces it:** query the cvar's *effective value and its `SetBy`* at runtime (editor console `SearchCVars <name>`, or `IConsoleManager::Get().FindConsoleVariable(Name)->GetFlags() & ECVF_SetByMask` and `->GetString()`). The prior lane's live `SearchCVars` result on `r.Streamline.DLSSG.Enable` was the correct kind of evidence, and it was right to contradict the log.

### F2. ⭐ The cvar set-by precedence order, as declared by Epic (weak → strong)

- **Status:** VERIFIED. 2026-09-26.
- **Source:** `local: Engine/Source/Runtime/Core/Public/HAL/IConsoleManager.h:150-187`
- **Epic's own comment at `:152`, verbatim:** `// The ECVF_SetBy flags are sorted in override order (weak to strong), the value is not serialized. It only affects the override behavior when calling Set()`
- **Full order, weakest first (a later/higher row overrides an earlier one):**

| Enum | Value | |
|---|---|---|
| `ECVF_SetByConstructor` | `0x00000000` | weakest (CDO/constructor) |
| `ECVF_SetByScalability` | `0x02000000` | |
| `ECVF_SetByGameSetting` | `0x03000000` | |
| `ECVF_SetByProjectSetting` | `0x04000000` | |
| `ECVF_SetBySystemSettingsIni` | `0x05000000` | |
| `ECVF_SetByPluginLowPriority` | `0x06000000` | |
| `ECVF_SetByDeviceProfile` | `0x07000000` | |
| `ECVF_SetByPluginHighPriority` | `0x08000000` | |
| `ECVF_SetByGameOverride` | `0x09000000` | |
| `ECVF_SetByConsoleVariablesIni` | `0x0A000000` | |
| `ECVF_SetByHotfix` | `0x0B000000` | |
| `ECVF_SetByPreview` | `0x0C000000` | |
| `ECVF_SetByCommandline` | `0x0D00000` | |
| `ECVF_SetByCode` | `0x0E000000` | |
| `ECVF_SetByTemp` | `0x0F000000` | |
| `ECVF_SetByConsole` | `0x10000000` | **strongest** |

- **Two answers this project needed:**
  - **Can a device profile override `[SystemSettings]`? YES.** `ECVF_SetByDeviceProfile` (`0x07`) > `ECVF_SetBySystemSettingsIni` (`0x05`). This was an open question in the brief and it is now settled from source.
  - **Can a device profile override a console-set value? NO.** `0x07` < `ECVF_SetByConsole` (`0x10`).
- **Scalability interlock (not in the brief, and it bites this project directly):** `ConfigUtilities.cpp:337-346` — if `SetBy == ECVF_SetByScalability` and the cvar has neither `ECVF_Scalability` nor `ECVF_ScalabilityGroup`, the value is **dropped**, with `ensureMsgf(false, ...)` and the message `Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)`. Any `sg.*` key written in `DefaultScalability.ini` against a cvar that is not flagged `ECVF_Scalability` is a **silent no-op plus an ensure**. Given `Config/DefaultScalability.ini` was authored on 2026-09-25 with 650 keys, this is the single highest-value new audit target in the project.

### F3. ⭐ UE 5.8 is **not** SM6-only. The engine still ships a live `PCD3D_SM5` shader platform.

- **Status:** VERIFIED, re-confirmed independently of pass 1. 2026-09-26.
- **Source:** `local: Engine/Config/Windows/DataDrivenPlatformInfo.ini`
- **Verbatim, in file order:** `:36 [ShaderPlatform PCD3D_SM5]` → `:42 bSupportsRayTracing=false` → `:44 bSupportsNanite=false`. Then `:78 [ShaderPlatform PCD3D_SM6]` → `:86 bSupportsRayTracing=true` → `:98 bSupportsNanite=true`. Also present: `:147 [ShaderPlatform PCD3D_ES3_1]` and `:190 [ShaderPlatform OPENGL_PCES3_1]`.
- **Correct statement:** the engine knows how to *describe* SM5, but with Nanite and hardware RT stripped. This project's SM6-only status comes from **its own `Config/DefaultEngine.ini` shader-format targeting**, which is a different and far more actionable claim.

### F4. ⭐ MegaLights + Directional Lights: the ToolTip is **not** stale. Directional lights are an opt-in that is **off by default**.

- **Status:** VERIFIED from local 5.8.3 source. 2026-09-26. (Settles a claim two agents disagreed on.)
- **Source:** `local: Engine/Source/Runtime/Renderer/Private/MegaLights/MegaLights.cpp`
- **The ToolTip, verbatim, `:27-31`:** `r.MegaLights.EnableForProject` … `MegaLights requires Hardware Ray Tracing, and does not support Directional Lights. Experimental feature.` Default `0`, flags `ECVF_RenderThreadSafe`.
- **The opt-in, verbatim, `:239-241`:** `r.MegaLights.DirectionalLights` … `0,` … `TEXT("Whether to support directional lights."),` … `ECVF_Scalability | ECVF_RenderThreadSafe`.
- **The extra condition nobody had found, `:2658`:** `static const FText MainMessage = NSLOCTEXT("Renderer", "MegaLightsCantDisplayDirectionalLights", "MegaLights requires r.Forward.LightBuffer.Mode > 0 when using r.MegaLights.DirectionalLights=1.");`
- **Verdict:** the ToolTip describes the **default** state; `r.MegaLights.DirectionalLights` is the documented escape hatch, it is **not** `ECVF_ReadOnly`, and it is `ECVF_Scalability` so a scalability group or device profile may flip it. **A previous lane's claim that the ToolTip is "stale in 5.8.3" is FALSE** (see REFUTED-3).
- **Consequence for `L_HomeDawn`'s dawn sun:** the sun is **not** the shipped default and **is** a genuine mixed-path risk — it needs `r.MegaLights.DirectionalLights=1` **and** `r.Forward.LightBuffer.Mode > 0` simultaneously, and the failure mode is an on-screen error message rather than a crash. A dawn key light is the single most likely light in the project to want to be a MegaLights path; budget for it as a risk, not as the default.

### F5. ⭐ UE's AI hearing model is linear in loudness: `audible distance = HearingRange × Loudness`. VERIFIED verbatim, and the project's `7273` is arithmetically correct.

- **Status:** model VERIFIED. Arithmetic VERIFIED conditional on three source facts (below).
- **Source:** `local: Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp:140-154`
- **Verbatim:** `:142` `const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);` · `:143` `const FVector::FReal DistToSoundSquared = FVector::DistSquared(Event.NoiseLocation, Listener.CachedLocation);` · `:145` `// Limit by loudness modified squared range (this is the old behavior)` · `:146` `if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))` → `:149` `continue;`
- **Which is exactly** `Distance ≤ HearingRange × Loudness`. **Linear.** Not inverse-square, not a falloff curve. Epic's own comment calls the loudness multiplication "the old behavior" and it is still the shipped path in 5.8.3.
- **A second, independent clamp the earlier analysis missed** — `:150-154`: `// Limit by max range` / `else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))`. So a per-event `MaxRange` is a **second ceiling, also scaled by loudness**. If `GNCharacter` reports noise with a non-zero `MaxRange`, the `HearingRange` figure is not the whole story. **This is the one assumption that can silently break 7273** and it is not yet checked against the project's code.
- **Unit confirmed:** `local: Engine/Source/Runtime/AIModule/Classes/Perception/AISenseConfig_Hearing.h` — `float HearingRange;` with `meta = (UIMin = 0.0, ClampMin = 0.0, Units="Centimeters")`. So `HearingRange` is **cm**, and 40 m = 4000 cm. The GDD's "40 m / 120 m" are therefore `4000` and `12000`.
- **The 7273 derivation, re-checked:** `4000 / 0.55 = 7272.727…` → rounds to `7273`. Sprint: `7272.727 × 1.65 = 12000.0` exactly, where `1.65 = 0.55 × 3.0`. So **`HearingRange = 7273` delivers walk 40 m and sprint 120 m simultaneously and exactly**, and it is the *only* value that does both — because the two constraints are not independent, the sprint figure is `3×` the walk figure **by construction** from the loudness multiplier, not by a second free parameter.
- **The three load-bearing conditions, all of which must hold** (derived from `AI_TUNING.md`, which cites real line numbers; the numbers themselves were not independently re-read from `E:\GNight\Source` this pass — see OPEN):
  1. emitted walk loudness is exactly `0.55` and is **not** distance-decayed between emit and sense;
  2. `MaxRange` on the reported event is `0` (else the second clamp bites — F5);
  3. sprint multiplies loudness by `3.0`, not the range.
- **One design consequence worth flagging:** because `HearingRange` is a hard ceiling and loudness only ever **shrinks** it (`:146` tests `HearingRangeSq` first, `:151` `MaxRange` never widens), **no per-stimulus mechanism can make a sound carry further than `HearingRange`.** Extending a sound's reach must be done by raising `HearingRange` — the point `AI_TUNING.md:83-85` already reached, independently and correctly.

### F6. `TEXT()` is UTF-16 on Windows, so a binary ASCII `strings` scan is invalid for finding cvars

- **Status:** VERIFIED. 2026-09-26.
- **Source:** `local: Engine/Source/Runtime/Core/Public/HAL/Platform.h:1317-1332`
- **Verbatim:** `:1317` `#define UTF8TEXT_PASTE(x)  u8 ## x` · `:1318` `#define UTF16TEXT_PASTE(x) u ## x` · `:1320-1322` `#if PLATFORM_WIDECHAR_IS_CHAR16` / `#define WIDETEXT_PASTE(x)  UTF16TEXT_PASTE(x)` / `#else` / `#define WIDETEXT_PASTE(x)  L ## x` / `#endif` · `:1327-1332` `#if PLATFORM_TCHAR_IS_UTF8CHAR` / `#define TEXT_PASTE(x) UTF8TEXT(x)` / `#else` / `#define TEXT_PASTE(x) WIDETEXT(x)` / `#endif` / `#define TEXT(x) TEXT_PASTE(x)`
- Corroborated by `:317` — `#define PLATFORM_TCHAR_IS_4_BYTES UE_DEPRECATED_MACRO(5.8, ...) 0` and `:1200` `typedef FPlatformTypes::TCHAR TCHAR;`. On Windows `TCHAR` is `WCHAR` (2 bytes) and `PLATFORM_TCHAR_IS_UTF8CHAR` is 0, so **`TEXT("r.Foo")` compiles to `L"r.Foo"` = UTF-16LE**.
- **Consequence:** in the binary, a `TEXT()` cvar name is stored as `r\0.\0F\0o\0o\0\0\0`. A single-byte `strings` scan cannot see it. Any cvar-presence count produced that way is a **floor, not a measurement**, and a low hit count is an artefact of the encoding, not evidence of absence.
- **This validates the "47 DLLs / 5 of 76 tokens" observation as a *symptom* while refuting its use as evidence** — the method was broken, so the 5/76 ratio says nothing about which cvars exist. (See REFUTED-2.)

### F7. ⭐ Silero TTS is CC BY-NC-SA 4.0 — **VERIFIED, and the prior lane's `UNVERIFIED` is closed**

- **Status:** VERIFIED, full licence text read. 2026-09-26.
- **Source:** `https://api.github.com/repos/snakers4/silero-models/license` → `LICENSE`, SPDX `NOASSERTION`, default branch `master`. The file is the complete, verbatim **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International** public licence.
- **Locating it took four misses, all logged in the FETCH LOG.** The prior lane guessed `huggingface.co/snakers4/silero-vilner`; that repo does not exist. `snakers4/silero-vilner`, `snakers4/silero` on HF all return **401**, and `github.com/snakers4/silero` returns **404**. The weights live in **`snakers4/silero-models`** (found by enumerating `api.github.com/users/snakers4/repos`, which is the move that worked).
- **Operative clauses, verbatim:**
  - `Section 1 -- Definitions` · `g.` — `The License Elements of this Public License are Attribution, NonCommercial, and ShareAlike.`
  - `Section 2 -- Scope` · `a. License grant.` · `1.` — `the Licensor hereby grants You a worldwide, royalty-free, non-sublicensable, non-exclusive, irrevocable license to exercise the Licensed Rights in the Licensed Material to: a. reproduce and Share the Licensed Material, in whole or in part, for NonCommercial purposes only; and b. produce, reproduce, and Share Adapted Material for NonCommercial purposes only.`
  - `Section 1` · `a. Adapted Material means material subject to Copyright and Similar Rights that is derived from or based upon the Licensed Material…`
  - `Section 3 -- License Conditions` · `b. ShareAlike.` · `1.` — `The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later, or a BY-NC-SA Compatible License.`
- **Three consequences, now properly sourced rather than conditional:**
  1. **Non-commercial reaches the output.** §2(a)(1)(b) bans *Adapted Material* for NonCommercial use only — that is the generated audio, not merely the weights. Same structure as CPML (F10).
  2. **ShareAlike is worse than the prior lane said.** §3(b)(1) requires the Adapter's License to carry **the same License Elements** — Attribution, NonCommercial *and* ShareAlike. Applied to audio in a game, the adapted material **is the game**, so ShareAlike would propagate onto the shipped game itself. That is not merely a conflict with Fab art; it is incompatible with commercial distribution at all, and it independently dooms the fallback.
  3. **The code/weights split exists here too.** `snakers4/silero-vad` (the VAD *code*) is **MIT** per the GitHub API (`license=MIT / MIT License`, 10 305 stars). Only the *models* repo is CC BY-NC-SA. Same pattern as `coqui-ai/TTS` (MPL-2.0 code / CPML weights). **State it this way in `AUDIO_SOURCES.md`.**

### F8. ⭐ Bandcamp purchases are personal, non-commercial, non-sublicensable, non-transferable — the 4 quarantined tracks are **affirmatively prohibited** in a shipped game

- **Status:** VERIFIED. This closes the prior lane's `UNVERIFIABLE` and the verdict is **stronger and worse** than "not licence-cleared". 2026-09-26.
- **Source:** `https://bandcamp.com/terms_of_use`, `Terms of Use | Bandcamp`, 104 146 bytes, full text read. **See REFUTED-6 for the URL trap that made this unreadable for two passes.**
- **The decisive clause, verbatim:** `Company grants each user of the Site and/or Service a worldwide, non-exclusive, non-sublicensable and non-transferable license to use, modify and reproduce the Content, solely for personal, non-commercial use. Use, reproduction, modification, distribution or storage of any Content for other than personal, non-commercial use is expressly prohibited without prior written permission from Company, or from the copyright holder identified in such Content's copyright notice. You shall not sell, license, rent, or otherwise use or exploit any Content for commercial use or in any way that violates any third party right.`
- **Corroborating, verbatim:** `The Service (including, without limitation, any Content) is provided only for your own personal, non-commercial use…`
- **Verdict:** the 4 FLACs tagged `ALBUM=Swallowed Into The Abyss` / `ALBUMARTIST=Sangam` **cannot ship.** Buying the download grants a personal, non-commercial, non-sublicensable, non-transferable licence. Shipping them in a commercially-distributed game is the exact prohibited conduct, and non-sublicensability means the licence cannot even be passed to end users.
- **The only lawful path** is the one the clause names: `prior written permission from … the copyright holder identified in such Content's copyright notice` — i.e. a direct licence from Sangam. Until that exists, `AUDIO_SOURCES.md` should record these four as **prohibited**, not merely unverified.
- **Bonus risk, verbatim:** `Content you purchase in a Transaction cannot be guaranteed to be available to you perpetually.` Takedown risk is real even for permitted uses.

### F9. ⭐ ambientCG is CC0 — read first-party, and the 34-model inventory is now itemised and exact

- **Status:** VERIFIED. Closes the prior lane's row 11 `UNVERIFIABLE` in substance. 2026-09-26.
- **Source:** `https://ambientcg.com/index.php?language=en` via a **JS-capable fetch** (the prior lane's plain fetch returned 348 chars of nav). Body text, verbatim:
  - `Are the assets really free for any purpose?`
  - `Yes. All assets are released under the Creative Commons CC0 license, making them free to use without attribution - even in commercial circumstances.`
  - `See the License page.`
  - Also: `ambientCG is one of the largest sources for free PBR materials, HDRIs, and models for 3D art, architectural visualization, game development, VFX and more.`
- **The exact sentence the earlier lane claimed — `You can include the raw files in your project, for example a video game` — was NOT found and is NOT confirmed.** Do not quote it. Quote the line above instead, which is stronger and genuinely read.
- **The 3D-model inventory is now fully extracted** from `https://ambientcg.com/api/v2/full_json?type=3d-model&limit=100`: `"numberOfResults": 34`, and all 34 `assetId`s recovered — `3DApple001/002/003`, `3DAvocado001`, `3DBread001`–`3DBread013` (**13 loaves**), `3DCake001`, `3DCookie001/002`, `3DCucumber001`, `3DKiwi001`, `3DLemon001`, `3DMango001`, `3DMelon001`, `3DPastry001/002/003`, `3DPear001`–`3DPear004`, `3DStick001`, `3DTreeStump001`. Total 34. **The prior lane's food list was correct in every particular, including "13 loaves of bread."**
- **Why ambientCG is the safest asset source in the project:** CC0 has no NonCommercial element and no ShareAlike element, so it triggers **neither** of the two constraints that Fab content does (personal-tier revenue ceiling, §6(a) licence incompatibility). For a project with an audio-licence problem, that is not a small advantage.

### F10. ⭐ CPML restricts the model **and its output** — and a human re-recording is outside its scope entirely

- **Status:** VERIFIED, full licence text recovered. 2026-09-26.
- **Source:** `http://web.archive.org/web/20250629003418/https://coqui.ai/cpml/` — `Coqui Public Model License 1.0.0`, canonical `https://coqui.ai/cpml.txt`. (Direct `coqui.ai/cpml` is 404; pass 1 was right about that.)
- **Verbatim, the two load-bearing lines:** `This license allows only non-commercial use of a machine learning model and its outputs.` and `Use for revenue-generating activity, including projects directly funded by government grants, is not a non-commercial purpose.`
- **Also verbatim, and stronger than pass 1 recorded:** `Use of the model to train other models for commercial use is not a non-commercial purpose.` and the scope limiter on the whole list of permitted uses: `Non-commercial purposes include any of the following uses of the model or its output, but only so far as you do not receive any direct or indirect payment arising from the use of the model or its output.`
- **⭐ The answer to "would re-recording with a human voice clear it?" — YES, and the licence text says so structurally, not by inference.** The operative definitional clause, verbatim from `Definitions`:
  - `Use` — `means anything you do with the model or its output requiring one of your licenses.`
  - `the model` — `is the model the licensor makes available under these terms, including any documentation or similar information about the model.`
  - **The entire licence is scoped to "the model or its output".** A human being re-performing a script is neither. It does not use the model and does not reproduce its output, so it falls outside the licence's scope altogether rather than sitting inside an exception. *This is a reading of the licence text, not legal advice — but it rests on an explicit definition, not on an argument.*
  - **Practical consequence: the 44 XTTS-v2 lines are a re-record script, not a shippable asset set.** Re-recording them with a human voice is a legitimate, licence-clean path — and it is very likely the cheapest one available, because the scripts already exist and the subtitle timings are already synchronised (`AGENTS.md` §3.1).
- **Notice duty if the model is ever redistributed, verbatim:** `You must ensure that anyone who gets a copy of any part of the model, or any modification of the model, or their output, from you also gets a copy of these terms or the URL for them above.`
- **And:** `These terms do not allow you to sublicense or transfer any of your licenses to anyone else.` There is a 30-day cure clause before licences terminate.

### F11. Reflex hardware floor re-confirmed; **no NVIDIA primary source states a Frame Generation hardware floor**

- **Status:** hardware VERIFIED. FG floor **still UNVERIFIABLE from primary** — third pass, still open. 2026-09-26.
- **Source:** `https://www.nvidia.com/en-us/geforce/technologies/reflex/supported-products/`, verbatim: `NVIDIA Reflex Low Latency mode is supported on GeForce 900 Series GPUs and newer*.` with footnote `*Rainbow Six Siege with Reflex requires GeForce 10 Series and newer.`
- **Pass 1 was right to reverse the "GTX 1080 has no Reflex" claim** and that stands. **No driver-version threshold appears on this page or on `nvidia.com/en-us/geforce/technologies/reflex/`.** The `45500` figure in circulation could not be sourced to NVIDIA on this pass either. Stop writing it down as fact.
- **FG: after three passes this is still not primary-sourced.** `developer.nvidia.com/rtx/dlss` lists DLSS Frame Generation as `boosts performance by using AI to generate frames while maintaining great responsiveness with NVIDIA Reflex.` — **no hardware requirement whatsoever.** Compare MFG, which *does* carry one: `boosts frame rates by using AI to generate up to five frames per rendered frame powered by NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with fifth-generation Tensor Cores.` `nvidia.com/en-us/geforce/technologies/dlss/` lists supported hardware only per *GPU generation* (`GeForce RTX 50 Series / 40 / 30 / 20`), not per DLSS feature.
- **So: `SECONDARY` consensus (nerdschalk, gadgetsfeed, massedcompute — all blogs/aggregators, all agreeing) is "RTX 40-series / Ada and newer, because Ada has the Optical Flow Accelerator".** That is technically credible and consistent, but it is **not** an NVIDIA statement. **The honest project position:** DLSS FG requires Ada-or-newer *per secondary sources*; RTX 3070/Ampere cannot use FG or MFG. MFG/Dynamic-MFG being RTX 50-only **is** primary-sourced. Do not let a docs lane upgrade the FG claim to "NVIDIA says".

### F12. Fab EULA §2(a), §2(c), §4.c, §6(a) — all four re-confirmed **verbatim**, independently of pass 1

- **Status:** VERIFIED (re-confirmation). 2026-09-26. Source: `https://www.fab.com/eula`, binding Fab EULA.
- **§2(a)** — `You are only eligible for a Personal - Reference Only tier or Personal tier if, at the time of the Transaction you, together with any controlling entity and other entities under common control with you, have not generated more than $100,000 USD in gross revenue from your commercial activity in the digital content industry in the last 12 months.` **New detail pass 1 missed, verbatim:** `For purposes of this calculation, revenue includes any advances received or other funds raised.` — the ceiling test is wider than "revenue".
- **§2(c)** — `The Epic Marketplace may identify Content as being offered under an open source license. When you complete a Transaction for such Content, the Content Licensor grants you a license for the Content under the open source license identified (" Alternative License "). You are not granted a Standard License to such Content.`
- **§4.c** — `you may, however, only authorize end users to make use of Content solely as incorporated in the Project in object code and you must restrict end users from extracting or otherwise using Content outside of the Project.` … `This means, for example, that you may Distribute software applications (such as video games) that include Content to the general public, whether directly by you or through a distributor or publisher.`
- **§6(a)** — `you may not combine Content under a Standard License with code or content that is licensed under any of the following licenses: GNU General Public License (GPL), Lesser GPL (LGPL) (unless you are merely dynamically linking a shared library), or Creative Commons Attribution-ShareAlike License.`
- **All pass 1 quotes are exact.** The only correction: the earlier lane's framing of §6(a) as making CC-BY-SA audio "a potential licence conflict" **understates it** — see F7 consequence 2, where ShareAlike propagates to the adapted material, i.e. to the game.

### F13. ⭐ Epic **does** officially support Clang on Windows — the claim to the contrary is FALSE

- **Status:** VERIFIED. 2026-09-26.
- **Source:** `https://dev.epicgames.com/documentation/en-us/unreal-engine/use-clang-to-build-microsoft-platforms-in-unreal-engine`
- **Page title, verbatim:** `Use Clang to Build Microsoft Platforms in Unreal Engine | Unreal Engine 5.8 Documentation | Epic Developer Community`
- **Body, verbatim:** `Clang is a front-end compiler that compiles C, C++, Objective-C, and Objective-C++ into machine code. Clang is an alternative to the MSVC (Microsoft Visual C++) compiler.` · `Once you have installed Clang, follow any one of the methods below to enable Clang in your Unreal project.` · `Specify Clang options through build configuration, command-line arguments, or engine configuration.`
- **The documented knobs, verbatim:** under `[/Script/WindowsTargetPlatform.WindowsTargetSettings]`: `The Clang Linker is a boolean option that determines whether the Clang Linker is used when compiling with Clang.` · `The Clang compiler version is a string option that determines which version of the specified compiler is used.` · `The MSVC Toolchain is a string option that determines which toolchain is used.` · `The Toolchain version is a string option that determines which version of the MSVC toolchain is used.` Also: `As of UE 5.3, the latest supported version of Clang is Clang 16`.
- **Why this matters concretely:** the DLSS plugin build failed under `lld` with missing `Windows::FlsGetValue`. That failure is now best read as a **toolchain configuration problem, not an unsupported compiler** — and Epic ships an `MSVC Toolchain` option plus a separate `Clang Linker` toggle precisely to let you compile with Clang while keeping MSVC's libraries/ABI. **Try `bUseClangLinker=false` and an explicit MSVC toolchain before concluding clang cannot build this project.** Do not write "Epic does not support clang on Windows" in any doc.

### F14. DLSS presets re-confirmed: E/F deprecated, **Preset L is Ultra Performance**

- **Status:** VERIFIED (re-confirmation). 2026-09-26. Source: `https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/docs/ProgrammingGuideDLSS.md`, `Version 2.14.1`.
- **Verbatim:** `` `sl::DLSSPreset::ePresetA` to `sl::DLSSPreset::ePresetD` are no longer available. `sl::DLSSPreset::ePresetG` to `sl::DLSSPreset::ePresetI` are reserved and should also not be used. `sl::DLSSPreset::ePresetE` and `sl::DLSSPreset::ePresetF` are legacy presets. Support for these has been deprecated. ``
- **Verbatim from NVIDIA's own worked example in the same file:** `dlssOptions.dlaaPreset = sl::DLSSPreset::ePresetK;` / `dlssOptions.qualityPreset = sl::DLSSPreset::ePresetK;` / `dlssOptions.balancedPreset = sl::DLSSPreset::ePresetK;` / `dlssOptions.performancePreset = sl::DLSSPreset::ePresetM;` / `dlssOptions.ultraPerformancePreset = sl::DLSSPreset::ePresetL;`
- **So:** DLAA/Quality/Balanced = K, Performance = M, **Ultra Performance = L**. Live usable band is **J–O**. Enum *declaration* range ≠ *usable* range, which is why a plugin binary exposing D–O is not in conflict with the doc.
- **Streamline version match, verbatim from NVIDIA:** `*Last Updated: September 2026 (DLSS 4.5 Plugin Package contains SL 2.14.1 / NGX 310.9.1)` — so the 2.14.1 guide and the DLSS 4.5 plugin are the same generation. Pass 1's finding stands.
- **Negative worth recording:** this guide has **no Frame Generation section, no Reflex section, and no RR-requirement statement**. It cannot answer F11 or the RR question. Do not re-read it hoping for those.

### F15. ⭐ The device-profile selector does **not** use the RHI module name — the claimed mechanism is fabricated

- **Status:** VERIFIED (as a refutation). 2026-09-26.
- **Source:** `local: Engine/Source/Runtime/Core/Private/GenericPlatform/GenericPlatformMisc.cpp:1824-1827`, body verbatim:
  ```cpp
  const TCHAR* FGenericPlatformMisc::GetDefaultDeviceProfileName()
  {
  	return TEXT("Default");
  }
  ```
- **Windows does not override it.** A whole-source search for `GetDefaultDeviceProfileName` returns implementations only in `GenericPlatformMisc.cpp:1824`, `AndroidPlatformMisc.cpp:1664` and `IOSPlatformMisc.cpp:565`. **There is no Windows override.** So on Windows the base profile name is the literal `"Default"`, and real selection happens later by matching `[DeviceProfiles]` entries.
- **`GetSelectedDynamicRHIModuleName` has ZERO call sites in the engine.** A whole-source search finds exactly two hits: the definition `WindowsDynamicRHI.cpp:1442` `const TCHAR* GetSelectedDynamicRHIModuleName(bool bCleanup)` and the declaration `DynamicRHI.h:1487`. **Nothing calls it.**
- **Therefore:** the claim *"the profile selector builds its name from `GetSelectedDynamicRHIModuleName()` (the RHI module, never the GPU)"* is **false in both halves** — the function is never called, and the selector returns `"Default"`. It was a plausible-sounding invented mechanism. See REFUTED-5.

### F16. Config-rules / `-dpcvars` outrank device profiles — an independent corroboration of F2

- **Status:** VERIFIED. 2026-09-26.
- **Source:** `local: Engine/Source/Runtime/Core/Private/Windows/WindowsPlatformMisc.cpp:~4544`
- **Verbatim, Epic's own comment:** `// set with HF priority` / `// configrules are therefore higher priority than deviceprofiles. (e.g. -dpcvars)` then `CVar->Set(*Value, ECVF_SetByHotfix);` and `UE_LOGF(LogConfigRules, Log, "Compat Setting %ls = %ls", *CVarName, *Value);`
- This is a **second, independent confirmation** of the F2 ordering: `ECVF_SetByHotfix` (`0x0B000000`) > `ECVF_SetByDeviceProfile` (`0x07000000`), stated by Epic in prose, matching the enum values exactly. Two sources, same answer.
- **Practical note:** `-dpcvars` / config-rules are a *supported, documented* way to set cvars per-hardware with a priority above device profiles — useful if `DefaultDeviceProfiles.ini` ever needs to be overridden from the command line. The log line is `Compat Setting <name> = <value>`.

---

## REFUTED

The most valuable section. Each entry: what was asserted, what is actually true, with the source.

### 1. 🔴 "A cvar is proven live only if the log says `Set CVar` rather than `deferred - dummy variable created`" — **UNSOUND IN BOTH DIRECTIONS**

This is the project's long-standing audit doctrine (`AGENTS.md` §2.6 and §6). Both of its halves fail.

- **Half 1 fails:** `deferred - dummy variable created` means *not yet registered at parse time*, and the value **plus its SetBy priority** are held by a dummy and transferred when the real cvar registers. Epic's own comment is `// The existing one came from the ini, get the value` (`ConsoleManager.cpp:3337`). See F1.
- **Half 2 fails, and this one is new:** `Set CVar` is logged **only on a change** — `ConfigUtilities.cpp:388`: `UE_CLOGF(!bNoLogging && bChanged, LogConfig, Log, "Set CVar [[%ls:%ls]]", Key, Value);`, where `bChanged` is computed at `:368-387` by comparing before/after values and defaults to `bFirstSet`. **A cvar set to the value it already holds logs nothing at all.** So *absence* of `Set CVar` is not evidence of failure either.
- **Correct method:** query the live cvar's effective value and `GetFlags() & ECVF_SetByMask`. `SearchCVars <name>` in the editor console does this. **A boot log cannot establish a cvar's state, in either direction.**
- **The real risk this project actually has** is not "dead cvars" at all — it is the **scalability interlock** in F2: a `sg.*` key targeting a cvar without `ECVF_Scalability` is dropped with an `ensureMsgf`. That is a genuine silent-no-op class, and it is a much better thing to audit than the log lines the project has been reading.

### 2. 🔴 "Cvar set-by precedence is `Console > ProjectSetting > SystemSettingsIni > DeviceProfile > …`" — **WRONG, the middle is inverted**

- Actual order (F2): `Console (0x10) > Temp (0x0F) > Code (0x0E) > Commandline (0x0D) > … > Hotfix (0x0B) > ConsoleVariablesIni (0x0A) > … > DeviceProfile (0x07) > PluginLowPriority (0x06) > SystemSettingsIni (0x05) > ProjectSetting (0x04) > … > Constructor (0x00)`.
- The claim put **SystemSettingsIni and DeviceProfile above ProjectSetting**. The truth is the reverse: `ProjectSetting (0x04) < SystemSettingsIni (0x05) < DeviceProfile (0x07)`.
- **Consequences:** a device profile **can** override `[SystemSettings]` (it is stronger), and a device profile **cannot** override a console-set value (it is weaker). Corroborated independently by F16.
- **Authority:** `IConsoleManager.h:152` — `// The ECVF_SetBy flags are sorted in override order (weak to strong), the value is not serialized. It only affects the override behavior when calling Set()`

### 3. 🟠 "The `r.MegaLights.EnableForProject` ToolTip is stale in 5.8.3" — **FALSE. The ToolTip is correct.**

- The ToolTip says MegaLights `does not support Directional Lights`. That is a true statement about the **default**: `r.MegaLights.DirectionalLights` is registered with **default `0`** (F4).
- The cvar's existence is the documented **opt-in**, not evidence that the ToolTip is stale. It is `ECVF_Scalability | ECVF_RenderThreadSafe` — deliberately not `ECVF_ReadOnly`.
- **The claim also missed a hard second condition:** `r.MegaLights.DirectionalLights=1` additionally requires `r.Forward.LightBuffer.Mode > 0`, or the engine shows `MegaLights requires r.Forward.LightBuffer.Mode > 0 when using r.MegaLights.DirectionalLights=1.` (`MegaLights.cpp:2658`).
- **Correct statement:** a directional (sun) light is a **mixed path requiring two coordinated settings** and is not the shipped default. See F4.

### 4. 🟠 "Epic does not officially support clang for Windows builds of UE" — **FALSE**

Epic ships a **UE 5.8 documentation page dedicated to it**, with config keys for a Clang linker toggle, a Clang version, an MSVC toolchain choice and an MSVC toolchain version. See F13 for the title and verbatim body. The prior lane marked this `UNVERIFIABLE` and explicitly warned *"Do not write 'clang is unsupported by Epic' as fact on this evidence"* — that warning was right, and the answer is the opposite of the claim anyway.

### 5. 🟠 "The device-profile selector builds its name from `GetSelectedDynamicRHIModuleName()`" — **FALSE; the function has no call sites**

See F15. `GetDefaultDeviceProfileName()` returns `TEXT("Default")` on Windows (Windows has no override), and `GetSelectedDynamicRHIModuleName` is defined once and **never called** anywhere in engine source. The claim's *conclusion* (a device profile cannot select on GPU model) may still be true, but the stated **mechanism was invented**, so it cannot be used as evidence for anything.

### 6. 🟡 "`bandcamp.com/terms` is Bandcamp's terms of use" — **FALSE, and it is why two passes read nothing**

- `https://bandcamp.com/terms` returns **HTTP 200** and a page whose `<title>` is **`terms' collection | Bandcamp`** — it is a **user's collection page named "terms"**, 1 574 bytes. A JS-capable fetch renders it as a Bandcamp *profile* page (`Follow / Unfollow / edit profile / followers / djamu`).
- **This is the textbook "200 with the wrong body" trap.** A less careful pass would have logged "read the terms, personal use only" — which happens to be the right answer — from a page that does not contain it. **The correct URL is `https://bandcamp.com/terms_of_use`** (104 146 bytes, title `Terms of Use | Bandcamp`), and it needs **curl**, because both `scrapling` attempts at it failed at the transport layer across two passes.
- **Lesson for the next instance:** verify the `<title>` matches what you asked for before quoting anything.

### 7. 🟡 "ambientCG's 34-model inventory could not be re-verified" — **now fully verified, and the original claim was exactly right**

All 34 `assetId`s were extracted and itemised (F9). `"numberOfResults": 34` re-confirmed. The prior lane's food list — including "13 loaves of bread" — matched perfectly. **A confirmed claim, recorded here because the previous pass had it marked as only partly corroborated and that hedge is no longer needed.**

---

## OPEN / PARTIALLY VERIFIED

Gaps, not verdicts. What was tried, and what would settle it.

| # | Claim | What I tried | What would settle it |
|---|---|---|---|
| O1 | **DLSS Frame Generation requires Ada+ (RTX 3070/Ampere cannot)** | `developer.nvidia.com/rtx/dlss` (no FG hardware line, twice), `nvidia.com/en-us/geforce/technologies/dlss/` (per-generation only), `developer.nvidia.com/rtx/dlss/faq` → **404**, Streamline DLSS guide (no FG section). Only SECONDARY blogs agree. | The **NGX / DLSS SDK release notes or the DLSS plugin's own README** inside the plugin ZIP, or `developer.nvidia.com/rtx/dlss/get-started`. Requires fetching the plugin archive, which this lane is forbidden to download. **Ask the orchestrator to extract `README.md` from the already-downloaded plugin ZIP if one exists on disk.** |
| O2 | **DLSS Ray Reconstruction requires an RT-based input signal** | NVIDIA DLSS page (describes RR in RT terms, states no requirement); Streamline DLSS guide (no RR section). | The DLSS **SDK** documentation's RR section, or NVIDIA's RR product page. Same access problem as O1. |
| O3 | **Reflex driver-version requirement** | `reflex/supported-products/`, `technologies/reflex/` — hardware floor present, **no driver figure anywhere**. | An NVIDIA Reflex download/driver page, or the Reflex SDK README. The circulating `45500` remains unsourced — **stop repeating it.** |
| O4 | **Streamline Reflex and the Epic Reflex plugin are incompatible** | Streamline DLSS guide, NVIDIA DLSS page. Neither addresses it. The "runtime warning in the plugin's own log" is first-party but **unread**. | Read the actual warning text out of the Reflex plugin source/binaries on disk, or the plugin README. This is a **local** check, not a web one — cheapest open item on this list. |
| O5 | **Epic's official Clang↔MSVC interop limits / whether `Windows::FlsGetValue` is resolvable** | F13 establishes Epic support and the knobs. The specific lld failure is unreproduced. | Read `WindowsTargetSettings` (`bUseClangLinker`, `MSVC Toolchain`) in the installed engine source and try the documented combination. Do **not** run a UBT build from this lane. |
| O6 | **"No supported way to ship an SM5 fallback in UE 5.8"** / **"a device profile cannot force a feature-level downgrade"** | The stated *mechanism* is refuted (F15). The two absolute claims were **not** tested — no cook was run and no Epic doc was fetched. | An Epic doc on targeted shader formats at runtime, or a real dual-target cook. **Until then keep these as UNVERIFIED absolutes; they are the kind of claim that stops a lane from trying.** |
| O7 | **The three source facts underpinning `HearingRange = 7273`** — walk loudness exactly `0.55` with no distance decay, `MaxRange == 0` on the reported event, sprint = ×3.0 loudness | `AI_TUNING.md` cites real line numbers (`GNThreat.cpp:24`, `GNCharacter.h:172`, `GNCharacter.h:225`) but this lane did **not** open `E:\GNight\Source\` (read-only-forbidden by the brief). | **A trivial read of three files.** The **highest value-per-second open item in this ledger.** See F5 for why the `MaxRange == 0` one is the only one that can actually break the number. |
| O8 | **CapsuleHalfHeight vs mesh `RelativeLocation.Z` convention** | Not reached this pass — ran out of budget after the higher-value items. | `Engine/Source/Runtime/Engine/Classes/Components/CapsuleComponent.h` (`CapsuleHalfHeight` default/comment) plus Epic's Character setup docs. The project's `-96` figure needs a source, not a convention memory. |
| O9 | **Fab "22 of 23 listings are Standard License"** | Pass 1 did not sample; not re-attempted. | Fetch N listing pages and read each licence field. Per-listing, and cheap in bulk. |
| O10 | **Whether `plause_energy`/scalability keys in `DefaultScalability.ini` target `ECVF_Scalability` cvars** | Not attempted — would require parsing 650 ini keys against engine cvar flags. | Per F2, a mismatched `sg.*` key is a **silent drop with an `ensureMsgf`**. This is the highest-value *new* audit target the project has, and it is a static check, not a runtime one. |
| O11 | **ambientCG's dedicated "License" page** (the CC0 deed text itself) | Got the first-party CC0 statement from the About text (F9). | Follow the `License` link from `ambientcg.com/index.php?language=en`. Low value now — F9 is sufficient for a legal basis. |

---

## WAVE-BY-WAVE

### Wave 1 (8 agents, claims consolidated by the orchestrator) — verdicts from pass 1, re-tested this pass

| # | Claim | Pass-1 verdict | **Pass-2 verdict** | Movement |
|---|---|---|---|---|
| 1 | `deferred - dummy variable created` ⇒ cvar is dead | asserted as load-bearing doctrine | **REFUTED** — value + priority are transferred on registration; `Set CVar` absence is also meaningless (F1, REFUTED-1) | 🔴 overturned |
| 2 | Cvar precedence `Console > ProjectSetting > SystemSettingsIni > DeviceProfile` | asserted | **REFUTED** — middle is inverted; DP **can** override `[SystemSettings]` (F2, REFUTED-2) | 🔴 overturned |
| 3 | UTF-16 `TEXT()` ⇒ binary `strings` scan invalid for cvars | asserted | **VERIFIED** from `Platform.h:1317-1332` (F6) | ✅ confirmed |
| 4 | UE 5.8 is not SM6-only; project is SM6-only by its own ini | TRUE (local) | **VERIFIED**, re-confirmed independently (F3) | ✅ confirmed |
| 5 | No supported SM5 fallback; DP cannot force feature-level downgrade | UNVERIFIED absolutes | **Mechanism REFUTED** (F15); absolutes still open (O6) | 🟡 half-refuted |
| 6 | Epic does not support clang on Windows | UNVERIFIED | **REFUTED** — Epic has a dedicated 5.8 doc page (F13) | 🔴 overturned |
| 7 | DLSS FG requires Ada+ | UNVERIFIED-from-primary | **STILL UNVERIFIED from primary**, third pass. MFG RTX-50-only **is** primary (F11) | 🟠 unchanged |
| 8 | Preset E/F deprecated; Preset L = Ultra Performance | TRUE | **VERIFIED**, re-confirmed verbatim (F14) | ✅ confirmed |
| 9 | DLSS RR requires an RT input signal | overstated | **STILL not sourced** (O2) | 🟠 unchanged |
| 10 | Reflex on GeForce 900+; the "45500 driver" claim was backwards | hardware FALSE→TRUE | **Hardware re-confirmed**; driver figure **still unsourced** (F11) | ✅ / 🟠 |
| 11 | Streamline Reflex vs Epic plugin incompatible | UNVERIFIABLE | **still open**, and it is a *local* check (O4) | 🟠 unchanged |
| 12 | Fab §2(a) $100k/12mo + retrospective top-up | TRUE | **VERIFIED verbatim**; new detail: `revenue includes any advances received or other funds raised` (F12) | ✅ strengthened |
| 13 | Fab §2(c) CC-BY not under Standard Licence | TRUE | **VERIFIED verbatim** (F12) | ✅ confirmed |
| 14 | Fab §4.c video games explicitly supported | TRUE | **VERIFIED verbatim** (F12) | ✅ confirmed |
| 15 | Fab §6(a) GPL/LGPL/CC-BY-SA combination forbidden | TRUE | **VERIFIED verbatim**; consequence **understated** (F7/F12) | ✅ strengthened |
| 16 | ambientCG CC0 wording | UNVERIFIABLE (JS-gated) | **VERIFIED from first-party**, but the *exact earlier sentence is not confirmed* (F9) | 🟢 closed |
| 17 | ambientCG has exactly 34 3D models, all food/plant | TRUE on count | **FULLY VERIFIED, itemised**, incl. 13 breads (F9, REFUTED-7) | 🟢 closed |
| 18 | `type=3DModel` silently invalid | TRUE (whole catalogue returned) | not re-tested; consistent with pass 1 | ➖ carried |
| 19 | CPML restricts outputs, not just weights | TRUE | **VERIFIED** from the full licence; re-record question **answered** (F10) | 🟢 closed |
| 20 | Silero is CC BY-NC-SA 4.0 | UNVERIFIABLE (401) | **VERIFIED** — full licence text; ShareAlike consequence is worse than stated (F7) | 🟢 closed |
| 21 | freesound requires a login to download | TRUE | **VERIFIED verbatim** (F10/FETCH LOG) | ✅ confirmed |
| 22 | 4 Bandcamp tracks not shippable | UNVERIFIABLE, "will not paraphrase" | **VERIFIED — prohibited, not merely unclear** (F8) | 🟢 closed, worse |
| 23 | `r.MegaLights.EnableForProject` doesn't support Directional Lights; ToolTip stale | contested between two agents | **ToolTip is CORRECT**; not stale; two-setting mixed path (F4, REFUTED-3) | 🔴 settled against the challenger |
| 24 | AI hearing `= HearingRange × loudness`, linear | TRUE | **VERIFIED verbatim**; `7273` arithmetic confirmed; **new second clamp found** (F5) | ✅ strengthened |
| 25 | `HearingRange = 7273` for 40 m / 120 m | asserted | **ARITHMETICALLY CORRECT**, conditional on 3 unread source facts (O7) | ✅ with a caveat |
| 26 | `CapsuleHalfHeight` should equal mesh `RelativeLocation.Z` | asserted | **not reached** (O8) | ➖ carried |

**Tally: 12 confirmed · 5 newly closed from UNVERIFIABLE · 5 refuted · 4 still open.** Four of the five refutations were load-bearing for plans other lanes are executing.

---

## NEXT RESEARCH PRIORITIES

Ranked for the next run. Cost is the unit of effort; value is project risk retired.

1. **Read the three `E:\GNight\Source` lines behind `7273` (O7).** Minutes. F5 proved the model; this proves the number. **If `MaxRange != 0`, the whole 40 m/120 m pair is wrong** and a lane's plan is built on it. Highest value-per-second item in this file.
2. **Read the Reflex plugin's incompatibility warning off disk (O4).** Local, cheap, and it settles a warning a previous agent saw but never quoted. Do not re-fetch the web for this.
3. **Audit `Config/DefaultScalability.ini` against cvar flags (O10).** 650 keys authored 2026-09-25 against an interlock (F2) that drops non-`ECVF_Scalability` targets with an `ensureMsgf`. This is the project's most likely *real* silent-no-op class, and the project has been auditing the wrong thing entirely (REFUTED-1).
4. **Get the DLSS plugin's `README.md` / SDK docs off disk (O1, O2).** The FG hardware floor and the RR requirement are both *in* the plugin package NVIDIA already points at with a plain link. Three passes have failed on the open web; the answer is in a ZIP nobody has opened. Ask the orchestrator to extract text, or fetch `developer.nvidia.com/rtx/dlss/get-started`.
5. **Write the audio verdict into `AUDIO_SOURCES.md` (F7, F8, F10).** All three licences are now sourced. The 4 Bandcamp tracks move to **prohibited**; `silero_backup\` to **CC BY-NC-SA 4.0, confirmed, with ShareAlike reaching the game**; XTTS lines to **re-record script, not an asset**. This unblocks the single largest legal blocker in the project.
6. **Settle the capsule/mesh convention (O8).** One header read plus one Epic doc. Cheap, and Grandpa currently floats.
7. **Rewire the project's cvar-audit doctrine (REFUTED-1, REFUTED-2).** A docs task, not a research task, but it is derived entirely from F1/F2 and it currently governs how every future lane verifies graphics settings.
8. **Sample Fab listings for their per-listing licence field (O9).** Bulk-fetchable. Needed before any asset is actually pulled, not before.
9. **Only then:** retry the SM5-fallback / feature-level-downgrade absolutes (O6) with an Epic doc or a real cook. These are absolute negatives that have survived three passes precisely because nobody has tested them; they are low value *unless* someone is about to give up on the Low tier because of them.
10. **Deprioritise permanently:** the exact ambientCG sentence `"You can include the raw files in your project, for example a video game"` — F9 supersedes it. Do not spend a fetch on it again.

---

## FETCH LOG

One line per fetch. Prevents re-fetching dead pages. All 2026-09-26 unless noted.

**Local engine source (free, no network — do this before any web fetch)**
- `Engine/Build/Build.version` → 5.8.3, CL 58210709, `++UE5+Release-5.8`. Confirms AGENTS.md's warning that "5.8.2" is stale.
- `Engine/Source/Runtime/Core/Private/Misc/ConfigUtilities.cpp` → **the `deferred - dummy variable created` string lives at :424.** Whole mechanism read at :322-447. → F1, REFUTED-1.
- `Engine/Source/Runtime/Core/Private/HAL/ConsoleManager.cpp` → dummy→real handoff at :3326-3346; `FindConsoleObject` ini-filter at :2570. → F1.
- `Engine/Source/Runtime/Core/Public/HAL/IConsoleManager.h` → `ECVF_SetBy*` enum + Epic's "weak to strong" comment at :152. → F2, REFUTED-2.
- `Engine/Source/Runtime/Core/Private/Windows/WindowsPlatformMisc.cpp` → `-dpcvars` / config-rules at `ECVF_SetByHotfix`, Epic's own "higher priority than deviceprofiles" comment. → F16.
- `Engine/Source/Runtime/Renderer/Private/MegaLights/MegaLights.cpp` → **not at `Private/MegaLights.cpp`**, it is under `Private/MegaLights/`. ToolTip :27-31, `DirectionalLights` :239-241, LightBuffer interlock :2658. → F4.
- `Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp` → **not at `Private/Sense/`**, it is `Private/Perception/`. Model at :140-154, second `MaxRange` clamp at :150-154. → F5.
- `.../Classes/Perception/AISenseConfig_Hearing.h` → `HearingRange` has `Units="Centimeters"`. → F5.
- `Engine/Config/Windows/DataDrivenPlatformInfo.ini` → `[ShaderPlatform PCD3D_SM5]` :36 stripped of Nanite/RT; `PCD3D_SM6` :78 full; also `PCD3D_ES3_1`, `OPENGL_PCES3_1`. → F3.
- `Engine/Source/Runtime/Core/Public/HAL/Platform.h` → `TEXT()` paste chain :1317-1332; `PLATFORM_TCHAR_IS_4_BYTES` deprecated-to-0 :317. → F6.
- `Engine/Source/Runtime/Core/Private/GenericPlatform/GenericPlatformMisc.cpp` → `GetDefaultDeviceProfileName()` returns `TEXT("Default")` :1824-1827. → F15, REFUTED-5.
- Whole-source search `GetSelectedDynamicRHIModuleName` → 2 hits, **0 call sites** (`WindowsDynamicRHI.cpp:1442`, `DynamicRHI.h:1487`). → F15.
- Whole-source search `GetDefaultDeviceProfileName` → implementations only in Generic/Android/iOS; **no Windows override**. → F15.

**NVIDIA**
- `https://raw.githubusercontent.com/NVIDIAGameWorks/Streamline/main/docs/ProgrammingGuideDLSS.md` → **200.** Streamline 2.14.1. Preset A–D/G–I/E–F wording + the K/M/L worked example. → F14. **Negative: no FG, no Reflex, no RR-requirement section. Do not re-read for those.**
- `https://developer.nvidia.com/rtx/dlss` → **200** (stealthy). Confirms: MFG hardware line present; **FG has no hardware line**; `*Last Updated: September 2026 (DLSS 4.5 Plugin Package contains SL 2.14.1 / NGX 310.9.1)`; plain `Download UE 5.8 DLSS Plugin` links with no login. → F11, F14.
- `https://www.nvidia.com/en-us/geforce/technologies/reflex/supported-products/` → **200.** `Reflex Low Latency mode is supported on GeForce 900 Series GPUs and newer*`. **No driver figure.** → F11.
- `https://www.nvidia.com/en-us/geforce/technologies/reflex/` → **200.** Nav + marketing only, ~no requirements. Low value; do not re-fetch for requirements.
- `https://www.nvidia.com/en-us/geforce/technologies/dlss/` → **200**, 863 KB raw. `DLSS Supported Hardware` lists **GPU generations only** (50/40/30/20 Series), **not per-feature**. → F11, O1.
- `https://developer.nvidia.com/rtx/dlss/faq` → **404** ("Even AI can't find this page!"). **DEAD — do not retry.** The DLSS page's "FAQ" link points somewhere else.
- `https://developer.nvidia.com/community/api/documentation/document.json?path=...clang...` → 301 bytes of HTML, not JSON. **Use the human page instead.**

**Epic**
- `https://dev.epicgames.com/documentation/en-us/unreal-engine/use-clang-to-build-microsoft-platforms-in-unreal-engine` → **200** via curl. Title confirms `Unreal Engine 5.8 Documentation`. Body + `WindowsTargetSettings` keys. → F13. **Note: the page is JS-rendered — a plain fetch yields only 22 content lines; curl + tag-strip worked, scrapling's text extraction did not.**

**Licensing**
- `https://www.fab.com/eula` → **200** (stealthy). §2(a), §2(c), §4.c, §6(a) all re-confirmed verbatim; `revenue includes any advances received or other funds raised` is new. → F12. **Always pass `Accept-Language: en-US` or the `License terms` field reads in Russian.**
- `https://ambientcg.com/index.php?language=en` → **200** via stealthy, JS rendered. `All assets are released under the Creative Commons CC0 license, making them free to use without attribution - even in commercial circumstances.` → F9. **This is the fix for pass 1's failure: the licence text is behind JS and needs a JS-capable fetch.**
- `https://ambientcg.com/lite/licensing` → **404** (pass 1). Still dead.
- `https://ambientcg.com/api/v2/full_json?type=3d-model&limit=100` → **200.** `"numberOfResults": 34`; all 34 `assetId`s extracted. → F9. (Response is pretty-printed with literal `\n` inside a JSON string — regex must tolerate `\\n`.)
- `http://web.archive.org/web/20250629003418/https://coqui.ai/cpml/` → **200.** Complete CPML 1.0.0 text. → F10. `coqui.ai/cpml` itself remains **404** (pass 1 correct).
- `https://api.github.com/repos/snakers4/silero-models/license` → **200.** Full CC BY-NC-SA 4.0 text. → F7. **This is the endpoint that worked.**
- `https://api.github.com/users/snakers4/repos?per_page=100` → **200.** How the right repo was found. Lists `silero-vad` (MIT), `silero-models` (NOASSERTION), `silero-stress`, `silero-ocr`. → F7.
- `https://bandcamp.com/terms_of_use` → **200** via curl, 104 146 bytes, title `Terms of Use | Bandcamp`. The decisive personal/non-commercial/non-sublicensable clause. → F8.
- `https://bandcamp.com/terms` → **200 but WRONG PAGE** — title `terms' collection | Bandcamp`, 1 574 bytes, a user's collection. **TRAP. Never quote this.** → REFUTED-6.
- `https://freesound.org/help/faq/` → **200.** `How do I download a sound? To download a sound, first make sure you are logged into your registered account.` Re-confirms pass 1.
- `https://huggingface.co/api/models?search=silero&limit=40` → **200.** 40 results, **none is `snakers4/silero`**. Useful as a positive control: HF's search works, so the 401s are real.
- `https://huggingface.co/api/models/snakers4/silero-vilner` → **401.** (pass 1: 401)
- `https://huggingface.co/api/models/snakers4/silero` → **401.**
- `https://huggingface.co/snakers4/silero/raw/main/README.md` → **401.** and `/LICENSE` → **401.** **401 even with a browser UA via proxy. Stop trying HF for this.**
- `https://github.com/snakers4/silero` → **404.** and `raw.githubusercontent.com/snakers4/silero/master/README.md` → **404.** The repo is **`silero-models`**, and the default branch is **`master`** not `main`.
- `https://raw.githubusercontent.com/snakers4/silero/main/LICENSE` → **404** (wrong branch *and* wrong repo).

**Searches that found nothing useful (do not repeat verbatim)**
- `"nvidia.com" DLSS Frame Generation system requirements "RTX 40 Series" site:nvidia.com` → **no results** (DDG bot detection). Re-phrase; do not retry the `site:` form.
- `DLSS Frame Generation "requires" Ada Lovelace "RTX 40" official NVIDIA FAQ` → 3 results, **all SECONDARY** (nerdschalk, gadgetsfeed, massedcompute). Useful only as consensus colour; must not be cited as NVIDIA's position.

**Tool reliability this pass**
- `scrapling_bulk_get` → excellent for raw text/JSON/API; output truncates to a file, **grep the file rather than re-fetching**.
- `scrapling_bulk_stealthy_fetch` with `solve_cloudflare: true` → the only thing that worked on JS-gated pages (ambientCG) and NVIDIA. Verbose; expect the cookie-consent tail.
- `curl.exe -x http://127.0.0.1:4444` with a browser UA → **the most reliable transport this pass.** Rescued Bandcamp after two passes of scrapling failures, and got around the HF 401s not at all. Always `curl` the GitHub API and Epic docs.
- `ConvertFrom-Json` on `dev.epicgames.com/.../document.json` → returns HTML; the docs API is not publicly JSON-readable without auth.

---

*End of verification pass 2 (2026-09-26). Pass 3: start at NEXT RESEARCH PRIORITIES #1 — it is three file reads and it guards a number that is already on its way into `GNThreat.h`. Extend this file; do not duplicate `CLAIMS_LEDGER.md`. Nothing here may be cited as verified unless it carries a quoted source and a date.*

---

# CROSS-REFERENCE — code claims are tracked in a separate ledger

**Appended 2026-09-26 by the CODE-VERIFICATION lane. Nothing above this line was modified.**

This file verifies **external** claims. It has **no code lane**, which until now left a gap:
**every `file:line` reference in every `Research/*.md` document was unverified.** That gap is
now closed by a separate document.

> ## → **`Research/CODE_CLAIMS_LEDGER.md`**
> **114 enumerated code claims**, each with the claimed line, the actual line, a
> TRUE / FALSE / PARTIAL / **STALE** verdict, and the correct statement.
> Sections: the ledger · **WRONG CLAIMS THAT NEARLY SHIPPED** · **LANE CONTRADICTIONS
> RESOLVED** · **NUMBERS HEADED FOR SHIPPED CODE** · **STILL UNVERIFIED** · method notes and
> traps · the seven "broken" claims re-verified.

**Read that file, not this one, before you trust any `file:line`.** Do not treat a `file:line`
in any Research document — including this one — as verified without checking it there.

### Three rules that ledger establishes, and that override habits elsewhere

1. **A `file:line` in a Research document is a hypothesis, not a citation.** ~60 of the 114
   rows are `STALE`: the *claim* is true and the *line* has moved. Verify the line by opening
   the file. Never propagate a line number you have not opened.
2. **A dead/broken verdict is only valid against a timestamped snapshot.** `Source/` was
   edited at 26.09 00:57–01:07, **after** every Research document was written. The single
   largest source of "false" findings here is code that was *fixed* mid-wave. The ledger
   records the exact mtime of every file it describes.
3. **`UPROPERTY(EditAnywhere)` is not Blueprint-readable** — only `BlueprintReadOnly` /
   `BlueprintReadWrite` reaches the graph. `EditAnywhere` + no C++ reader means *designer-facing
   knob*, **not** dead code. Conflating the two is this project's most frequent reasoning error.

### The load-bearing numbers are settled there, not here

| Number | Status | Where |
|---|---|---|
| `HearingRange = 7273` | **arithmetic VERIFIED**; shipped default deliberately still `4000` | §4.1 |
| `MaxRange` second ceiling | **INACTIVE** — `GNCharacter` never passes it; default `0` = no limit | §4.1 |
| `JumpZVelocity = 480`, `AirControl = 0.30` | **VERIFIED**, incl. `BaseEngine.ini:3407` gravity | §4.3 |
| `EDLSSPreset` K/M/L = 11/13/12 | **FALSE PREMISE** — symbol absent, no DLSS plugin. Do not write | §4.2 |
| `ECVF_SetByGameSetting` 0x03 vs `SetBySystemSettingsIni` 0x05 | **ini wins**; but this project writes 0x0E/0x10, so the menu **does** win | §4.4 |
| 650 `DefaultScalability.ini` keys | **TRUE**; but **10** `sg.*` groups, not the 11 `AGENTS.md` §2.5 claims | §4.5 |

### Two things a reader of this file alone will get wrong

- **Three documents still say `UGNSubtitleWidget` "does not exist"** — `ARCHITECTURE.md:315`,
  `CUTSCENE_SPECS.md:174`, `SEQUENCER_BUILD_SPEC.md:441`. The last two gate work as
  **BLOCKING**. The class is implemented (`GNSubtitleWidget.h:99` + a 133-line `.cpp`).
- **Three documents still say the loudness axis is severed.** One of them is
  **`GNCharacter.cpp:461-467` — inside the source tree itself.** It is the most dangerous stale
  claim in the project, because it is not in a document; it is in the file the next lane opens
  first, and it invites deletion of `SprintNoiseLoudnessMultiplier`, the `3.0` that
  `GDD.md:40`'s 120 m depends on.

### Still true, and still the top priority

`AGENTS.md` §3.1/§4.0's **"cannot walk in PIE"** is **stale on code reading** —
`GNCharacter.cpp:116-157` builds a mapping context and 7 input actions at runtime. It is
**UNVERIFIED in PIE** because testing it means launching the editor, which the verifying lane
is not permitted to do. **One PIE session settles todo #0.** See `CODE_CLAIMS_LEDGER.md` §2.7
and §5 U1 — that is the highest-value single follow-up in the project.

---

*Cross-reference appended 2026-09-26. Append-only: no line above this divider was altered.
Extend `CODE_CLAIMS_LEDGER.md` for code claims and this file for external ones; do not merge
them, and do not cite a `file:line` from either without the ledger's verdict.*

---

# SCALABILITY-AUDIT LANE — APPEND 2026-09-26 (Agent: SCALABILITY AUDITOR)

**Deliverable:** `Research/SCALABILITY_AUDIT.md` · **Machine-readable table:**
`Research/SCALABILITY_AUDIT_per_key_table.csv` (650 rows, one per key occurrence).
**Files touched:** `Config/DefaultScalability.ini`, `Config/DefaultDeviceProfiles.ini`
(both backed up `.bak-20260926-032934`; **comment-only edits, zero cvar values changed**).
**Append-only: nothing above the previous divider was altered.**

## TL;DR for the ledger

The scalability interlock is real, `DefaultScalability.ini` has **zero** dropped keys
(**638/638 cvar keys apply**), and all four tiers genuinely differ. **The silent-no-op class
was not in the ini — it was in the ini's comments, and in one inverted precedence rule that
had already caused a wrong safety call.**

---

## NEW VERIFIED FACTS

### F17. ⭐ The scalability interlock is REAL, and it is *not* silent — it is a `Log`-level line plus an `ensure`

- **Status:** VERIFIED from source. 2026-09-26.
- **Source:** `Engine/Source/Runtime/Core/Private/Misc/ConfigUtilities.cpp:337-346`, verbatim:
  ```cpp
  if(SetBy == ECVF_SetByScalability)
  {
      if(!CVar->TestFlags(EConsoleVariableFlags::ECVF_Scalability) && !CVar->TestFlags(EConsoleVariableFlags::ECVF_ScalabilityGroup))
      {
          FString Msg =  FString::Printf(TEXT("Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)"), Key, Value);
          ensureMsgf(false, TEXT("%s"), *Msg);
          UE_LOGF(LogConfig, Log, "%ls", *Msg);
          return;
      }
  }
  ```
- **CONFIRMS the hypothesis in REFUTED #1's closing paragraph.** The drop is a `return` at line 344.
- **⚠ PARTIAL CORRECTION to that hypothesis — the word "silent" is wrong in detail.** It is **not**
  "not an error, not a warning, and not a log line":
  - it **is** a log line — `UE_LOGF(LogConfig, Log, ...)` at `:343`, at **`Log`** verbosity, not `Warning`;
  - it **is** an ensure — `ensureMsgf(false, ...)` at `:342`, so dev/editor builds raise
    `Ensure condition failed`.
  - **What is true:** `ensureMsgf` compiles out when `DO_CHECK=0`, so in a **Shipping/Test build the
    drop is completely silent.** The defect class is real and worst in shipped builds.
- **Grep that finds it:** `Select-String -Path Saved/Logs/NightWithGrandpa.log -Pattern "can only set ECVF_Scalability"`
  Result on this project's log: **0 hits** — independently consistent with §F18.
- **Two cases the hypothesis did not spell out, now settled:**
  - **Never-registered cvar → NOT dropped.** A dummy is created carrying the value *and* the SetBy
    priority: `RegisterConsoleVariable(Key, Value, TEXT("IAmNoRealVariable"), (uint32)ECVF_Unregistered | (uint32)ECVF_CreatedFromIni | SetBy)` (`:421-422`).
  - **⚠ The interlock is ORDER-DEPENDENT.** The flag test lives only in the `if(CVar)` branch. A cvar
    not yet registered when the group is applied takes the `else` branch, so **the flag is never
    checked**, and the ini value later transfers on registration without re-checking. The interlock
    only protects cvars already registered at apply-time.

### F18. ⭐ `DefaultScalability.ini` is CLEAN — 638/638 cvar keys apply, zero dropped, zero unregistered

- **Status:** VERIFIED. 2026-09-26. Method: single pass over `Engine/Source` + `Engine/Plugins`
  (117 367 files; 3 637 containing a registration token), extracting every
  `TAutoConsoleVariable` / `FAutoConsoleVariableRef` / `RegisterConsoleVariable` statement by
  **balanced-paren walk** and reading its flags argument.
- **Per-key totals (650 occurrences / 195 unique keys):** `APPLIES 634` · `CONFIG-NOT-CVAR 12`
  (`PerfIndex*`) · **`SILENTLY DROPPED 0`** · `UNREGISTERED 4` — and all 4 are **false positives of my
  own scanner**, resolved in F19. **Effective: 638/638.**
- **The 12 `CONFIG-NOT-CVAR` keys are not cvars and do work** — read as config arrays by
  `Engine/Private/Scalability.cpp:217`: `GConfig->GetSingleLineArray(TEXT("ScalabilitySettings"), *ArrayKey, PerfIndexThresholds, GScalabilityIni);`.
  They never enter `OnSetCVarFromIniEntry`, so the interlock cannot touch them.
- **Independent corroboration, same project:** `Saved/Logs/NightWithGrandpa.log:940-1134` records a
  live `sg.*@3` application — 11 groups, **183** `Set CVar` lines, **0** interlock messages, and
  exactly one `deferred - dummy` (`pcg.Quality`, see F20).
- **The four tiers genuinely differ.** Pairwise keys-with-different-values:
  `@0`/`@1` **57** · `@1`/`@2` **85** · `@2`/`@3` **91** · `@0`/`@2` **88** · `@0`/`@3` **101** · `@1`/`@3` **124**.
  **No two tiers are identical. The tier dropdown is honest for all five target GPUs.**
  Rows applying per tier: `@0` 114 · `@1` 160 · `@2` 178 · `@3` 182.
- **One design weakness, not a defect:** `@3` is shared by High **and** Ultra (183 identical keys).
  Ultra's only differentiator is the shipped `[ResolutionQuality]` preset (100.0 vs 87). Ultra buys
  resolution, not feature level. Documented at `DefaultScalability.ini:21`; no change made.

### F19. UE resolves console-object names CASE-INSENSITIVELY — `grass.DensityScale` is not a no-op

- **Status:** VERIFIED behaviourally + by exhaustion. 2026-09-26.
- **The trap:** the only registration is **lowercase** `d` —
  `Engine/Source/Runtime/Landscape/Private/LandscapeGrass.cpp:131-135`:
  ```cpp
  static FAutoConsoleVariableRef CVarGrassDensityScale(
      TEXT("grass.densityScale"),
      GGrassDensityScale,
      TEXT("Multiplier on all grass densities."),
      ECVF_Scalability);
  ```
  while `BaseScalability.ini:966,974,982,990,998` **and this project** write the capital-D spelling
  `grass.DensityScale`. That is 4 keys in `DefaultScalability.ini` and 8 in the shipped engine file.
- **I hypothesised a case-mismatch silent no-op. The boot log refuted me:**
  `Saved/Logs/NightWithGrandpa.log:1127` → `LogConfig: Set CVar [[grass.DensityScale:1.0]]`.
  `Set CVar` is reachable only inside `if(CVar)`, so `FindConsoleVariable` **did** resolve the
  capital-D spelling against the lowercase registration.
- **Mechanism:** the registry is `TMap<FString, IConsoleObject*>` (`ConsoleManager.cpp:2581`
  `ConsoleObjects.FindRef(Name)`), hashed with the **case-folding** `FCrc::StrCrc32` (`Crc.h:43`).
- **This is inherited from Epic, not a project bug** — the same capital-D spelling ships in
  `BaseScalability.ini`, `AndroidScalability.ini` and `IOSScalability.ini`. **Leave it alone.**
- **Lesson:** a name that differs only in case is *not* a candidate dead-cvar finding. Two
  independent methods now exist to kill this class: read the registration, and grep the boot log for
  `Set CVar`.

### F20. ⭐ A FOURTH live counter-example to "dummy ⇒ dead": `pcg.Quality` defers in the log and is perfectly alive

- **Status:** VERIFIED. 2026-09-26.
- `Saved/Logs/NightWithGrandpa.log:1128` → `LogConfig: CVar [[pcg.Quality:3]] deferred - dummy variable created`.
  That reads as "dead". It is not: **`pcg.Quality` is registered at
  `Engine/Plugins/PCG/Source/PCG/Private/PCGSubsystem.cpp:61` with `ECVF_Scalability`.** The dummy
  only means the PCG module had not registered it *yet* when the scalability group was applied.
- **This extends F1 and REFUTED #1 with a case where the PCG plugin *is* enabled** (the log applies
  `/Script/PCG.PCGEngineSettings`) — so "the plugin is off" is not the only explanation for a dummy,
  and is not a safe inference from one. **Load order, not enablement.**

### F21. ⭐ HEADLINE RATIO: only 1580 of 11067 UE 5.8 cvars (14.28 %) carry `ECVF_Scalability`

- **Status:** VERIFIED. 2026-09-26. Same single-pass extraction as F18, over all 3 637
  registration-bearing files.
- | Metric | Count |
  |---|---|
  | Unique registered cvar names | **11 067** |
  | …with `ECVF_Scalability` | **1 580** |
  | …without | **9 487** |
  | **Tierable from a scalability ini** | **14.28 %** |
- **So 85.7 % of the cvar surface is invisible to the tier system — by design, not by project error.**
  But it is the number that makes the project's own rule load-bearing: **a cvar is not a scalability
  key until its flags argument has been read.** F22 is what that rule just prevented.

### F22. ⭐⭐ DLSS IS INSTALLED, IS LIVE, AND **CANNOT BE TIERED THROUGH `sg.*` AT ALL**

- **Status:** VERIFIED. 2026-09-26. This is the most actionable finding of the lane.
- **DLSS is installed as project plugins** in `E:\GNight\Plugins\`: `DLSS`,
  `DLSSMoviePipelineSupport`, `NIS`, `Streamline`, `StreamlineCore`, `StreamlineDeepDVC`,
  `StreamlineDLSSG`, `StreamlineNGXCommon`, `StreamlineReflex` — **9 plugins, 46 DLLs.**
- **Boot proof,** `Saved/Logs/NightWithGrandpa.log`: `:410` `Mounting Project plugin DLSS` ·
  `:543` `Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1` · `:570` `Loaded Streamline plugin
  version 8.8.0-SL2.14.1` · **`:652` `LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]`**.
  **⇒ `r.NGX.DLSS.Enable` is LIVE, not an inert/dummy cvar.** Any ledger row or ini comment saying
  otherwise is stale.
- **⚠ THE STRUCTURAL FACT (new, and it is the whole point of this lane):** **not one DLSS or
  Streamline cvar carries `ECVF_Scalability`.** Registration flags, read from the plugin's own source:
  | cvar | site | flags |
  |---|---|---|
  | `r.NGX.DLSS.Enable` | `DLSSUpscaler.cpp:40-46` | `ECVF_RenderThreadSafe` |
  | `r.NGX.DLSS.DenoiserMode` | `DLSSUpscaler.cpp:139-146` | `ECVF_RenderThreadSafe` |
  | `r.NGX.DLSS.Preset` | `DLSSUpscaler.cpp:66-85` | `ECVF_RenderThreadSafe` |
  | `r.NGX.DLSSRR.Preset` | `DLSSUpscaler.cpp:87` | `ECVF_RenderThreadSafe` |
  | `r.Streamline.DLSSG.Enable` | `StreamlineDLSSG.cpp:45-53` | `ECVF_Default` |
  | `r.Streamline.DLSSG.FramesToGenerate` | `StreamlineLibraryDLSSG.cpp:284` | — |
  **⇒ Writing `r.NGX.DLSS.Enable` into `[AntiAliasingQuality@3]` would be a SILENT NO-OP**, dropped
  by the F17 interlock. **DLSS must be driven from the device profile or from C++, never from an
  `sg.*` group.** This is the interlock biting in the project's own preferred direction and is the
  trap the next lane is most likely to fall into.
- **Caveat that survives:** `EAntiAliasingMethod` (`SceneUtils.h:46-53`) still has **no** DLSS member —
  `AAM_None 0, AAM_FXAA 1, AAM_TemporalAA 2, AAM_MSAA 3, AAM_TSR 4, AAM_SMAA 5`. So
  `r.AntiAliasingMethod=4` is still exactly TSR even with DLSS installed. DLSS is not an
  anti-aliasing *method* in UE 5.8; it is reached via `r.TemporalAA.Upscaler` + `r.NGX.DLSS.Enable`.
- **`r.NGX.DLSSAA.Mode` is confirmed genuinely non-existent** across `Engine/Source`,
  `Engine/Plugins` **and** `E:\GNight\Plugins\`. Real names are `r.NGX.DLSS.Preset` and
  `r.NGX.DLSSRR.Preset`. Also renamed: `r.Streamline.DLSSG.Enable` (not `…DLSSG.Enable`/`…DLSS.Enable`),
  and RR is selected by `r.NGX.DLSS.DenoiserMode=1`, not by any `r.Streamline.DLSSRR.*`.

### F23. ⭐ The four device-profile pins are HARD PINS the settings menu cannot lift

- **Status:** VERIFIED. 2026-09-26. `Config/DefaultDeviceProfiles.ini` pins, confirmed present:
  `+CVars=r.RayTracing=1` · `+CVars=r.RayTracing.Shadows=1` · `+CVars=r.Nanite.ProjectEnabled=1` ·
  `+CVars=r.Shadow.Virtual.Enable=1` · `+CVars=r.AntiAliasingMethod=4` · `+CVars=r.MSAACount=2`.
- **This CONFIRMS F2 / REFUTED #2 — the ledger was RIGHT and the ini comment was WRONG.** The
  `AGENT1 2026-09-26` note inside `DefaultDeviceProfiles.ini` claimed "a device-profile cvar is
  applied with `ECVF_SetByDeviceProfile`, which is **WEAKER** than `ECVF_SetBySystemSettingsIni`",
  and therefore filed the RT/Nanite/VSM pins as "currently harmless". **That is inverted.**
- **Authority:** `ConsoleManager.cpp:275-280` — `bool bRet = NewPri >= OldPri;` over
  `Flags & ECVF_SetByMask`, with `IConsoleManager.h:152` stating the enum is "sorted in override
  order (weak to strong)". `DeviceProfile 0x07 > SystemSettingsIni 0x05`. The engine even
  special-cases the collision at `ConsoleManager.cpp:298-302`:
  `else if (NewPri == ECVF_SetByScalability && OldPri == ECVF_SetByDeviceProfile) { … }`.
- **Consequences, now stated rather than assumed:**
  - **A settings-menu toggle for Ray Tracing or Nanite will not work** — the menu writes at
    `ECVF_SetByGameSetting 0x03` or `[SystemSettings] 0x05`, both weaker, and the value snaps back.
  - **The Low tier cannot turn ray tracing off.** `sg.* @0` sets `r.RayTracing.Scene.BuildMode=0`
    but nothing sets `r.RayTracing=0`; and even if it did, 0x02 loses to 0x07.
- **No collision *today*:** none of the six pinned names appears anywhere in `BaseScalability.ini`
  (checked all six against all 201 shipped scalability keys). The ladder touches *neighbouring*
  cvars (`r.Shadow.Virtual.MaxPhysicalPages`, `r.RayTracing.Scene.BuildMode`, …) — distinct names, so
  no `CanChange` rejection occurs. **The pins are inert with respect to the tiers, but not harmless.**
- **Left in place deliberately.** Removing the RT/Nanite pins is a design decision with visible
  consequences, and a missing fix beats a silent behaviour change. Reported as an owner decision
  (audit §4.3). Options: (a) delete the four `+CVars` lines, (b) keep them as hard capability pins
  and drop RT/Nanite from the menu, (c) add a C++ hardware guard — **only (c) also fixes the
  GTX 1080 case.**

### F24. ⭐ The project ALREADY cooks SM5 — the "SM6-only / GTX 1080 is a dead target" claim is FALSE

- **Status:** VERIFIED. 2026-09-26. **This is a fourth false claim found in the two ini files.**
- **CONFIRMS F3** (UE 5.8 still ships a live `PCD3D_SM5` platform) and then goes further.
- **The project's own config, `Config/DefaultEngine.ini:15-17`** (read-only; **not modified**):
  ```
  -D3D12TargetedShaderFormats=PCD3D_SM5
  +D3D12TargetedShaderFormats=PCD3D_SM5
  +D3D12TargetedShaderFormats=PCD3D_SM6
  ```
  **Line 15 removes SM5 and line 16 adds it straight back.** Net: the cook targets **SM5 and SM6**.
  The `-` on line 15 is a dead leftover — precisely the shape of defect that produced the false
  "SM6-only cook" claim now repeated in three places.
- **The SM5 platform's real cost**, `Engine/Config/Windows/DataDrivenPlatformInfo.ini:36-49`
  (confirms F3's "stripped only of Nanite/RT" exactly):
  `bSupportsRayTracing=false` · `bSupportsNanite=false` · `bSupportsLumenGI=true` ·
  `bSupportsDistanceFields=true` · `bSupportsGPUScene=true` · `bSupportsComputeFramework=true`.
- **⇒ The GTX 1080 is a VALID, DEGRADED target, not a dead one.** It keeps D3D12, Lumen *software* GI,
  DFAO and distance-field shadows, and TSR upscaling. It loses ray tracing, Nanite, VSM (CSM carries
  shadows instead) and all DLSS.
- **Cost of adding SM5: nothing — it is already in the cook.** Open items are owner decisions, and
  `DefaultEngine.ini` was deliberately left alone (another lane owns it): (1) delete the dead `-` on
  line 15; (2) settle the RT/Nanite pin question (F23); (3) accept the Low tier as a shipping target —
  *recommend keeping it, it is already paid for*; (4) **record the dependency**: if SM5 is ever
  removed, the GTX 1080 dies instantly and every "Low tier" claim in the docs becomes false again.
  That dependency is currently documented nowhere.

---

## NEW REFUTED CLAIMS

### 8. 🔴 "A dropped `sg.*` key produces no log line at all" — **FALSE; it logs at `Log` verbosity and raises an ensure**

- Asserted in the scalability-audit brief as "not an error, not a warning, and **not a log line**".
- **Actually `ConfigUtilities.cpp:341-343` emits `ensureMsgf(false, …)` *and*
  `UE_LOGF(LogConfig, Log, …)`** before the `return` at `:344`.
- **Why the belief is understandable and still wrong:** the line is `Log`, not `Warning`, so a
  warning-filtered read misses it; and `ensureMsgf` compiles out under `DO_CHECK=0`, so **in a
  Shipping/Test build it really is silent.** The defect class is real, but "unloggable" is not true.
- **Consequence for method:** the audit could be re-run cheaply against any log with
  `"can only set ECVF_Scalability"`. It was run (§F17) and returned 0 hits.

### 9. 🔴 "`Config/DefaultDeviceProfiles.ini` says a device profile is weaker than `[SystemSettings]`" — **FALSE, INVERTED, AND IT MATTERED**

- The `AGENT1 2026-09-26` comment block in that file asserted
  `ECVF_SetByDeviceProfile` "is WEAKER than `ECVF_SetBySystemSettingsIni`", and used that to record
  the `r.RayTracing` / `r.Nanite.ProjectEnabled` / `r.Shadow.Virtual.Enable` pins as
  **"currently harmless — if the settings menu is ever meant to drive Ray Tracing or Nanite, they
  must go too. Left alone because…"**.
- **Refuted by `ConsoleManager.cpp:280` (`NewPri >= OldPri`) + `IConsoleManager.h:152`.** See F23.
- **Why this one is the most important refutation of the pass:** the false premise is what caused a
  live safety misclassification to be filed as *resolved*. The pins are hard, and the menu cannot
  lift them. **The ledger's F2/REFUTED-2 was right; the config file was wrong.** Corrected in place,
  with the enum table and the `CanChange` quote embedded so it cannot be silently reverted.

### 10. 🔴 "`Config/DefaultScalability.ini` — 'There is NO DLSS plugin and NO Streamline plugin in this engine install'" — **FALSE**

- **Refuted by F22:** 9 DLSS/Streamline/NIS plugins, 46 DLLs, in `E:\GNight\Plugins\`, with
  `r.NGX.DLSS.Enable` **live** in the boot log.
- **The root cause of the error, worth recording:** the original verification string was
  *"verified: `Engine/Source/**`, `Engine/Config/**`, `Engine/Plugins/**`"*. **It never looked at the
  PROJECT's plugin tree.** The base engine genuinely lacks DLSS; the project does not. **Any
  "does this cvar exist" claim scoped only to `Engine/` is invalid for this project.** That is a
  methodological trap worth adding to the STANDING METHOD section.

### 11. 🟠 "All four of LO's target GPUs that can run this game have RT cores, so one RHI-keyed profile is correct for every one of them" — **FALSE twice**

- It is **five** target GPUs, and the **GTX 1080 (Pascal) has no RT cores**. See F24: it can run the
  build, and it is precisely the case this sentence waved away.
- Consequence now documented: the profile's **unconditional** `+CVars=r.RayTracing=1` and
  `+CVars=r.Nanite.ProjectEnabled=1` ask a Pascal part for features it cannot do, and the `sg.*`
  ladder **cannot** override them (F23).

---

## CORRECTIONS TO EXISTING LEDGER ROWS

- **F1 / REFUTED #1 — strengthened, not contradicted.** Added **two** independent on-disk
  counter-examples found in this project's own log: **`grass.DensityScale`** (F19, resolves
  case-insensitively despite a case-mismatched registration) and **`pcg.Quality`** (F20, defers to a
  dummy yet is registered with `ECVF_Scalability`). Both would have been misread as dead by the
  boot-log doctrine.
- **F2 / REFUTED #2 — CONFIRMED, and the config file was the thing that was wrong.** The ledger's
  ordering was correct all along. See F23 / REFUTED #9. **No change to F2's content.**
- **F3 — CONFIRMED and extended.** `DataDrivenPlatformInfo.ini:36-49` matches F3 exactly, and
  `DefaultEngine.ini:15-17` shows the project already cooks SM5. See F24.
- **F11 — STRENGTHENED with a new on-disk NVIDIA primary source.** F11 says no NVIDIA primary source
  states an FG floor after three passes. I found one more, and it is NVIDIA's own:
  `E:\GNight\Plugins\StreamlineCore\Docs\ProgrammingGuideDLSS_G.md` — the guide **shipped inside the
  plugin**. Its `### 1.0 REQUIREMENTS` (lines 41-46) is the complete list, verbatim:
  > `DLSS-G requires the following Windows versions and settings. If any requirement is not met, DLSS-G will be unavailable and Streamline will log an error:`
  > `* Minimum Windows OS version of Win10 20H1 (version 2004, build 19041 or higher)`
  > `* Display Hardware-accelerated GPU Scheduling (HWS) must be enabled via Settings : System : Display : Graphics : Change default graphics settings.`
  **No GPU, no architecture, no compute-capability floor.** Support is a runtime query —
  `slIsFeatureSupported(sl::kFeatureDLSS_G, adapterInfo)` (`:133`) and
  `slGetFeatureRequirements(sl::kFeatureDLSS_G, requirements)` (`:174-190`). The nearest thing to a
  floor is a result-code comment at `:156` — `case sl::Result::eErrorNoSupportedAdapterFound: // cannot use this adapter (older or non-NVDA)`.
  **⇒ F11's verdict stands and is now backed by a document nobody had read: the FG floor is
  `UNVERIFIABLE`, and `Ada/Blackwell only` must NOT be attributed to NVIDIA.**
- **F11 addendum — the MFG/RTX-50 claim needs a status, because the ledger states it flatly.** F11
  records MFG-is-RTX-50-only as primary-sourced from `developer.nvidia.com/rtx/dlss` ("up to five
  frames per rendered frame powered by NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell
  Generation GPUs"). That web citation is unaffected. But there is **also on-disk NVIDIA evidence
  that is weaker than a requirement and should be labelled as such**: the execution-cost table at
  `ProgrammingGuideDLSS_G.md:58-68` profiles only RTX 4090 / 5080 / 5090, and the `4x Cost (ms)`
  column is populated **only for the 50-series** (4090 rows are `-`). That is NVIDIA's own data and
  is *consistent with* MFG being RTX 50-only, but a **performance profile is not a requirement
  statement**. Recommend the ledger mark it `INFERRED (NVIDIA profiling table, no stated
  requirement)` alongside the web-sourced claim. `:533` and `:545-547` likewise say only
  "dependent on the hardware and system configuration … checking if `bIsDynamicMFGSupported` is
  `eTrue`".
- **F14 — consistent, and now with a local copy.** F14's source is the GitHub raw
  `ProgrammingGuideDLSS.md` at SL 2.14.1. The same generation of docs is on disk in
  `E:\GNight\Plugins\StreamlineCore\Docs\` (`ProgrammingGuide.md`, `ProgrammingGuideDLSS_G.md`,
  `ProgrammingGuideReflex.md`, `ProgrammingGuideDeepDVC.md`, `ProgrammingGuidePCL.md`,
  `ProgrammingGuideManualHooking.md`, `APIChangesAndImprovements.md`). **Prefer the local copy** — it
  is guaranteed to match the installed plugin. F14's "this guide has no Frame Generation section"
  note still holds for `ProgrammingGuide.md`; FG lives in `ProgrammingGuideDLSS_G.md`, which is a
  separate file and is the one to read for F11.

---

## METHOD NOTE — two scanner failures, recorded because the ledger's value depends on not repeating them

Both were caught by running positive controls before trusting any negative, exactly as the standing
rule requires. **This is the third and fourth time this project has nearly published a verdict from a
scan that scanned nothing / from a truncated window.**

1. **`Get-ChildItem -Path <dir> -Recurse -Include *.cpp -File` silently returns nothing** when rooted
   at `…\UE_5.8\Engine`, and works when rooted at a subdirectory. My first positive control for
   `r.RayTracing.Enable` failed on this, and I nearly recorded a false negative. Detected because a
   cvar I knew existed appeared "not found". **Fix:** read file contents in a loop rather than
   trusting `-Include` with `-Recurse` at a high root; always run a control you know must pass.
2. **A fixed 2500-character context window truncates cvar flags.** `r.TSR.ShadingRejection.Flickering`
   carries its `ECVF_Scalability` at `TemporalSuperResolution.cpp:174`, ~36 lines after the name
   literal at `:138`, because of a long multi-line help string. The window cut it off and I
   initially mis-classified a **real, working** scalability key as unflagged. **Fix:** extract the
   registration by **balanced-paren walk** from the constructor's opening paren, skipping string
   literals — never a fixed-size window. The type token (`TAutoConsoleVariable` / …) sits *before*
   that paren, so include ~300 chars of preceding context when testing whether a statement is a
   registration.

Controls that passed, for the record: `r.Shadow.Virtual.Enable` (flagged),
`r.TSR.ShadingRejection.Flickering` (flagged), `fx.Niagara.QualityLevel` (flagged),
`foliage.DensityScale` (flagged); and `r.RayTracing`, `r.RayTracing.Enable`,
`r.AntiAliasingMethod`, `r.Nanite.ProjectEnabled` correctly found **registered but unflagged**.

---

## WHAT THIS LANE DID **NOT** VERIFY

- **DLSS Frame Generation architecture floor — `UNVERIFIABLE`.** F11 stands, now with a fourth
  primary source. **Not restated as an NVIDIA requirement.** The menu must gate on the runtime query
  the plugin already exposes (`IsStreamlineDLSSGSupported()` / `slIsFeatureSupported`), not on a blog rule.
- **MFG = RTX 50 only — `INFERRED`,** from NVIDIA's profiling table (see F11 addendum).
- **The 7.89 MB `_staging/dlss_plugin/extracted/Documentation/DLSS_FrameGeneration_…pdf` was NOT
  read.** This model has no PDF input, and a literal-string extractor returned only ICC/image data
  because the text is CID-encoded. The plugin-shipped Markdown guide is the same NVIDIA content in a
  readable form and agrees with the PDF's section structure. **Recorded as a gap, not as agreement.**
- **`sg.*@2` vs `@3` as the dev-box default is an unresolved discrepancy.** The docs and
  `DefaultDeviceProfiles.ini:262` designate `@2` (3070 reference) as the tier every screenshot is
  judged at; the last recorded boot applied **`@3`** via auto-detect. If `@2` is intended, it is not
  currently enforced by config — it needs an explicit pin in `GNGameUserSettings` (out of this lane's
  scope; `Source/` is off-limits).
- **Per-GPU DLSS behaviour on the actual 5080 / 5070 / 4060 / 3070 — no hardware measurement.** All
  rows in the audit's DLSS table are capability inferences. Only the **Pascal exclusion** is
  source-verified (SR/RR are gated on RT cores via `UDLSSLibrary::IsRayTracingAvailable`).
- **Cook-time / package-size delta for SM5 — not measured** (no UBT run permitted). The audit's SM5
  table is a *capability* table, not a size estimate.
- **The exact `TString::operator==` definition** closing the case-insensitivity chain. Established
  behaviourally (F19) with the case-folding hash identified (`Crc.h:43`); the operator definition
  was not located. Immaterial to every verdict.
- **The 11 067-name census covers `Engine/Source` + `Engine/Plugins`, NOT `E:\GNight\Plugins`.**
  Correct for the 195 project keys (none reference a DLSS cvar), but the 14.28 % ratio describes the
  *engine* excluding 9 project plugins. DLSS was audited separately and directly (F22).

---

## TOP THREE FOR THE ORCHESTRATOR

1. **The `sg.*` ladder is clean — 638/638 keys apply, zero drops, all four tiers genuinely differ.
   That closes the silent-no-op hunt for `DefaultScalability.ini`.** The defect class moved into the
   documentation and into the device profile, where it has been fixed (comment-only edits; the
   active cvar set in both files is byte-identical to the backups, verified by `Compare-Object`).
2. **DLSS is installed and live, and cannot be tiered through `sg.*` at all** (F22). Route it to
   C++/device-profile. This is the interlock biting for real, in the direction the project wants.
3. **The one open decision that changes the product:** the four device-profile pins are unconditional
   and unbeatable by the tier ladder (F23), so **the settings menu cannot turn Ray Tracing or Nanite
   off, and the Low tier cannot turn RT off for the GTX 1080.** Owner decision, deliberately not
   silently patched. Related: the "SM6-only / GTX 1080 is a dead target" claim was **false** — SM5 is
   already cooked (F24).

---

*Appended 2026-09-26 by the SCALABILITY AUDIT lane. Append-only: no line above the previous divider
was altered. Backups of both edited configs: `Config/*.bak-20260926-032934`.*

---

## ADDENDUM A (same lane, later the same day) — **F3's final sentence is REFUTED**

I recorded F24 above as "confirms F3 and goes further". On a second, more careful read of F3's
wording, **one sentence of it is wrong and needs retracting**, so per this file's own rule
("To retract a fact, move it to `REFUTED`") I am recording the correction rather than quietly
leaving it.

**F3, line 95, verbatim:**
> `This project's SM6-only status comes from **its own `Config/DefaultEngine.ini` shader-format
> targeting**, which is a different and far more actionable claim.`

**That is REFUTED. This project is NOT SM6-only. It cooks SM5 *and* SM6.**

The decisive evidence is the **engine default**, which F3 did not check:

| Source | Line | Content |
|---|---|---|
| `Engine/Config/BaseEngine.ini` | 3411 | `+D3D12TargetedShaderFormats=PCD3D_SM5`  ← the shipped default |
| `Config/DefaultEngine.ini` | 15 | `-D3D12TargetedShaderFormats=PCD3D_SM5`  ← removes it |
| `Config/DefaultEngine.ini` | 16 | `+D3D12TargetedShaderFormats=PCD3D_SM5`  ← **puts it straight back** |
| `Config/DefaultEngine.ini` | 17 | `+D3D12TargetedShaderFormats=PCD3D_SM6` |

Array semantics: `-K=V` removes the matching `K=V` entry, `+K=V` adds one. Line 15 removes SM5 and
line 16 re-adds it, so line 15 is a **dead no-op leftover**. The effective set is
**`{PCD3D_SM5, PCD3D_SM6}`**.

**What survives of F3, and what does not:**

- **SURVIVES (unaffected, still VERIFIED):** UE 5.8 ships a live `PCD3D_SM5` platform, with Nanite and
  hardware RT stripped (`DataDrivenPlatformInfo.ini:36-49`). That part of F3 is correct and remains
  load-bearing for the *capability* table.
- **REFUTED:** the attribution of this project's SM6-only status to its own `DefaultEngine.ini`.
  The likely origin of the error is reading **line 15 in isolation** and missing line 16 — the same
  class of error as F1/REFUTED-1 (a partial read of a multi-line construct). **F3's evidence for the
  engine half is unaffected; only its conclusion about this project falls.**
- **The same false claim is propagated in `AGENTS.md` §2.5**, which states the project "narrows
  `TargetedShaderFormats` to SM6 only in its own `DefaultEngine.ini:15`, and `:17` removes D3D11
  SM5. **Никакой конфиг это не обойдёт**" and concludes the GTX 1080 is a dead target. Both halves
  of that are wrong: the format set is SM5+SM6, and `DefaultEngine.ini:15` is exactly the kind of
  config that *does* let you choose — the line simply cancels itself out.

**Why this is the most consequential correction in my lane.** An entire quality tier, and a whole
documented "decision for the owner" about whether to spend cook time on SM5, were resting on a
false premise. The cook **already includes SM5**. There is nothing to add and no new cost — the
GTX 1080 / Low tier is a valid degraded target today (`SCALABILITY_AUDIT.md` §7.3), and the only
real blockers to it are the device-profile RT/Nanite pins (F23), which are a *separate* problem with
a *separate* fix.

**Caveat, stated honestly:** I verified the **ini semantics and the resulting format set** by reading
the config chain. I did **not** run UBT or inspect a cooked build's shader directory, because this
lane is forbidden from doing so — so "SM5 shaders are actually present in a cooked build" remains
`UNVERIFIED by artefact`, even though the config unambiguously requests them. If the owner wants
that closed, it is one cook plus a look at
`Saved/Cooked/Windows/*/ShaderArchive-*.ushaderbytecode` / the `PCD3D_SM5` shader map.

**Standing-method note added by this lane:** when a config line **negates** a preceding line, read
the whole block before concluding anything from either line. `-` immediately followed by `+` of the
same key/value is a self-cancelling pair, and it has now produced two false claims in this project
from two different lanes.

---

## ADDENDUM B (same lane) — two OPEN items are now CLOSED, and one WAVE row needs correcting

The ledger carried two open items that this lane was independently commissioned to answer. Both are
closed. Recording them here so the next pass does not re-attempt them.

### O10 — **CLOSED.** `DefaultScalability.ini` keys vs `ECVF_Scalability`

- **Ledger O10 said:** "Not attempted — would require parsing 650 ini keys against engine cvar flags…
  Per F2, a mismatched `sg.*` key is a silent drop with an `ensureMsgf`. **This is the highest-value
  *new* audit target the project has**, and it is a static check, not a runtime one."
- **Answer: attempted, and the answer is CLEAN.** **638 of 638 cvar keys apply.
  `SILENTLY DROPPED = 0`.** 634 occurrences + 12 `PerfIndex*` config keys (not cvars) + 4
  `grass.DensityScale` false positives that do apply. See **F18**.
- **The check is now a reusable artefact**, not a one-off: `Research/SCALABILITY_AUDIT_per_key_table.csv`
  (650 rows: `Section | Key | Value | Verdict | Site | Flag | Consequence`), plus
  `Research/SCALABILITY_AUDIT.md` §1.5 for the engine-wide ratio (**1580 / 11067 = 14.28 %**).
- **The method note below is the reusable part.** Re-running this against a future ini requires the
  balanced-paren registration parse, not a fixed-width context window.

### O1 — **CLOSED, in the negative.** No NVIDIA primary source states an FG hardware floor

- **Ledger O1 asked for exactly this:** "The **NGX / DLSS SDK release notes or the DLSS plugin's own
  README** inside the plugin ZIP… **Ask the orchestrator to extract `README.md` from the
  already-downloaded plugin ZIP if one exists on disk.**"
- **The plugin's documentation is on disk, and it is more than a README.**
  `E:\GNight\Plugins\StreamlineCore\Docs\` contains NVIDIA's own guides, shipped inside the plugin:
  `ProgrammingGuide.md`, **`ProgrammingGuideDLSS_G.md`**, `ProgrammingGuideReflex.md`,
  `ProgrammingGuideDeepDVC.md`, `ProgrammingGuidePCL.md`, `ProgrammingGuideManualHooking.md`,
  `APIChangesAndImprovements.md`, plus a `Debugging - …` pair.
- **The answer is that O1's question has no NVIDIA answer.** `ProgrammingGuideDLSS_G.md` §1.0
  REQUIREMENTS (lines 41-46) is the complete list and contains **no GPU, architecture or
  compute-capability requirement** — only Win10 20H1+ and HAGS. Support is a **runtime query**:
  `slIsFeatureSupported(sl::kFeatureDLSS_G, adapterInfo)` (`:133`),
  `slGetFeatureRequirements(sl::kFeatureDLSS_G, requirements)` (`:174-190`).
- **⇒ F11's verdict is now confirmed against a fourth primary source, and it is the most authoritative
  one available** — the document NVIDIA ships *inside the very plugin this project installed*.
  **`Ada/Blackwell only` must not be attributed to NVIDIA.** Gate the menu on the runtime query the
  plugin already exposes (`IsStreamlineDLSSGSupported()`, `StreamlineCore.cpp:48,115,190,215`).
- **Bonus, and it partly answers O2 (DLSS-RR):** the local tree also settles the *Pascal* boundary
  with source evidence rather than inference — SR/RR are gated on RT cores via
  `UDLSSLibrary::IsRayTracingAvailable`, which is why the GTX 1080 is excluded outright while the
  RTX 3070 is not. O2's narrower "requires an RT-based input signal" wording remains open; the
  hardware floor does not.
- **A note on how to read the local PDF**, since the orchestrator may want it: the 7.89 MB
  `DLSS_FrameGeneration_Reflex_DynamicVibrance_UE_Plugins_Guide.pdf` in `_staging` **could not be read**
  by this lane (no PDF input; the text is CID-encoded so a literal-string extractor returns only
  image/ICC data). **Prefer the plugin's Markdown** — it is the same NVIDIA content, guaranteed to
  match the installed plugin version, and machine-readable.

### ⚠ WAVE-BY-WAVE table, row 4 — needs correcting

- **Row 4 currently reads:** `UE 5.8 is not SM6-only; project is SM6-only by its own ini` →
  `TRUE (local)` → `**VERIFIED**, re-confirmed independently (F3)` → `✅ confirmed`.
- **The second half of that claim is REFUTED** — see **Addendum A**. The project cooks **SM5 and SM6**;
  `DefaultEngine.ini:15` (`-…PCD3D_SM5`) is cancelled by `:16` (`+…PCD3D_SM5`), against an engine
  default of `+D3D12TargetedShaderFormats=PCD3D_SM5` at `BaseEngine.ini:3411`.
- **Corrected row 4:** `UE 5.8 is not SM6-only` → **VERIFIED (unchanged)**;
  `project is SM6-only by its own ini` → **REFUTED (Addendum A / F24)**.
  The tally line "**12 confirmed**" is therefore **13 confirmed / 6 refuted**, and this refutation is
  load-bearing: an entire quality tier and a documented owner decision were resting on it.
- **This also partially closes O6.** O6 held two absolutes open: *"No supported way to ship an SM5
  fallback in UE 5.8"* and *"a device profile cannot force a feature-level downgrade"*, with the note
  *"Until then keep these as UNVERIFIED absolutes; they are the kind of claim that stops a lane from
  trying."* The first absolute is now **REFUTED for this project** — an SM5 fallback is not only
  supported, it is **already configured and already in the cook**. The second absolute (a device
  profile forcing a *feature-level downgrade at runtime*) remains **untested** — I read config, I did
  not run a cook or a device-profile switch, and no UBT run was permitted. **Do not read Addendum A
  as closing O6's second half.**

### Two more ledger rows this lane corroborates rather than revises

- **F13 (clang).** Unaffected by this lane, but relevant to whoever picks up the DLSS plugin build
  failure: F13's advice to try `bUseClangLinker=false` with an explicit MSVC toolchain stands
  un-actioned from this lane, which is forbidden from running UBT. Still open, still cheap.
- **F15 (device-profile selector).** This lane's F23 is **consistent** with F15 and with REFUTED-5:
  the project cannot select a device profile by GPU model on Windows, which is exactly why the
  `DefaultDeviceProfiles.ini` header explains the absence of `Windows.RTX30xx` stanzas. That
  explanation is **correct and should not be "simplified"** — it is load-bearing for the whole
  per-GPU tiering design. The pins F23 identifies are a *different* issue living in the one profile
  that does exist.

---

## ADDENDUM C (same lane, self-correction) — F23's mechanism is **half wrong**, and the correction matters

I recorded F23 as "the four device-profile pins are hard `CanChange` pins the settings menu cannot
lift." **That is correct for two of the four and wrong in mechanism for the other two.** I checked the
exact flags arguments and the boot log afterwards and am recording the correction here rather than
letting a half-true claim stand in a ledger that other lanes are building on.

### The split

**Class A — genuinely `ECVF_Scalability`. The ladder *could* drive these; the 0x07 pin blocks it.**

| cvar | Registration | Flags |
|---|---|---|
| `r.RayTracing.Shadows` | `local: Engine/Source/Runtime/Renderer/Private/LightRendering.cpp:84` | `ECVF_RenderThreadSafe \| ECVF_Scalability` |
| `r.Shadow.Virtual.Enable` | `local: Engine/Source/Runtime/Renderer/Private/VirtualShadowMaps/VirtualShadowMapArray.cpp:161` | `ECVF_Scalability` |

**This is the real collision.** DeviceProfile `0x07` beats Scalability `0x02`, so **if either is ever
moved into an `sg.*` group, the device profile silently wins** — the same defect class as the
interlock, one precedence level up. Correctly placed today; the *reason* must be recorded, not assumed.

**Class B — `ECVF_ReadOnly`. The device profile is the ONLY mechanism that can set these.**

| cvar | Registration | Flags |
|---|---|---|
| `r.RayTracing` | `local: Engine/Source/Runtime/Renderer/Private/DeferredShadingRenderer.cpp:278` | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` |
| `r.Nanite.ProjectEnabled` | `local: Engine/Source/Runtime/RenderCore/Private/RenderUtils.cpp:33` | `ECVF_ReadOnly \| ECVF_RenderThreadSafe` |

**Why ini can set them but the console cannot:** `OnSetCVarFromIniEntry` tests only `ECVF_Cheat`
(`ConfigUtilities.cpp:335` and the gate at `:348`) — **it never tests `ECVF_ReadOnly`.** So the ini
path succeeds, and did: `local: Saved/Logs/NightWithGrandpa.log:648` `Set CVar [[r.RayTracing:1]]`,
`:734` `Set CVar [[r.Nanite.ProjectEnabled:1]]`.

The console/exec path is refused, and says so in the same log, 37 s later:
```
2661: [2026.09.25-20.39.35:265][  0]Error: r.PathTracing is read only!
2673: [2026.09.25-20.39.35:265][  0]Error: r.RayTracing is read only!
2675: [2026.09.25-20.39.35:265][  0]Error: r.RayTracing.EnableOnDemand is read only!
2677: [2026.09.25-20.39.35:265][  0]Error: r.Nanite.ProjectEnabled is read only!
```

### The corrected conclusion — stronger, and a different kind of problem

- **Ray Tracing and Nanite are not runtime-switchable by engine design.** A settings-menu toggle can
  never change them, at *any* ini priority, because the console path is refused outright. This is
  **not** a priority problem to be solved by editing the device profile.
- **⇒ `+CVars=r.RayTracing=1` and `+CVars=r.Nanite.ProjectEnabled=1` cannot be traded away for a menu
  toggle** without an engine-side change that drops `ECVF_ReadOnly`. The ini line is the only control
  surface that exists.
- **The real owner decision is therefore narrower:** the menu must either not advertise RT/Nanite
  toggles, or present them as restart-required, compile-time-constant choices.
- The Pascal risk is unchanged and is *not* a priority problem at all: on a GTX 1080 the ini requests
  RT and Nanite the silicon cannot provide, and no `sg.*` key can talk it back. Needs a C++ hardware
  guard or a second device profile.
- **F23's precedence finding itself is UNAFFECTED** — `DeviceProfile 0x07 > SystemSettingsIni 0x05` and
  the ledger's F2/REFUTED-2 all stand. What changes is *which* pins are precedence-limited (Class A)
  and *which* are `ReadOnly`-limited (Class B).
- **Not part of the problem:** `r.AntiAliasingMethod` (`Engine/Private/SceneUtils.cpp:91`) and
  `r.MSAACount` (`:101`) are ordinary non-scalability, non-ReadOnly cvars. Both were set from this
  device profile (`log:647`, `log:761`) and both are legitimately menu-drivable at
  `ECVF_SetByGameSetting`.

### ⚠ ACTION ITEM FOR THE CONCURRENT C++ LANE — this will bite

`Source/GrandpaNight/GNGameUserSettings.cpp` was being edited by another lane during this audit
(observed mtimes 03:35 and 03:36, after this lane's last config write at 03:32). Its header comments
independently record `Error: r.RayTracing is read only!` and state the intent to move
`r.RayTracing.Shadows` / `r.Shadow.Virtual.Enable` / `r.AntiAliasingMethod` to **"C++ owned"**, using
`ECVF_SetByGameSetting` (6 call sites) and `ECVF_SetByScalability` (1).

**Convergent, and correct for the Class A pair — with one hard warning:**

* ✅ Class A (`r.RayTracing.Shadows`, `r.Shadow.Virtual.Enable`) are **not** ReadOnly. C++ ownership at
  `ECVF_SetByGameSetting` works and is the right call.
* ✅ DLSS via `ECVF_SetByGameSetting` is right, and matches **F22**: no DLSS cvar is
  `ECVF_Scalability`, so C++ is the only place DLSS can live.
* ⛔ **Do not attempt to move `r.RayTracing` or `r.Nanite.ProjectEnabled` to C++.** They are
  `ECVF_ReadOnly`; `IConsoleVariable::Set` from C++ will be refused exactly as the console is. If
  that code is being written, it needs a `TestFlags(ECVF_ReadOnly)` guard so it degrades to
  "leave the ini value alone" instead of silently doing nothing.
* ⛔ And `ECVF_SetByScalability` used once from C++ would be **weaker** than the device profile's
  `0x07` — it would lose to it. Worth checking which cvar that call site targets.
* ℹ️ Also flagged in that file: `r.RayTracing.EnableOnDemand` (`RenderUtils.cpp:55`) is ReadOnly per
  the log, and `r.PathTracing` likewise. Neither is in any project ini.
