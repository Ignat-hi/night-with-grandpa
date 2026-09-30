# WEB VERIFICATION — 2026-09-30

**Lane:** independently verify previous agents' web-research claims against primary sources.
**Default posture:** suspicion. A snippet is not evidence; every row below carries a fetched URL
and a quoted sentence **I fetched this session**.

**No editor, no UBT, no build, no config edits.** Read-only against the repo
(`Config\DefaultEngine.ini` was *read*, never written).

---

## 0. METHOD AND ITS LIMITS — read before the table

1. **Two independent sources minimum per claim**, except where marked; a single vendor blog is
   not corroboration. Where I could only reach one, the row says so.
2. **Everything under "QUOTED" was returned by a fetch I ran this session.** I did not inherit a
   quote from a brief, a predecessor's note, or a snippet. Where the only thing I have is a search
   snippet, the row says `SNIPPET-ONLY` and is **not** counted as verified.
3. **Hard boundary on engine claims.** The UE engine source tree is **not on this machine**. So
   "the engine asserts X at `file:line`" is `UNVERIFIABLE` here unless a *vendor documentation page
   that quotes the identifier* carries it. I have separated those rows explicitly. The project's
   own `Config\DefaultEngine.ini` comments quote engine headers — those are **the project's
   claims, not mine**, and I mark them as such.
4. **Fetched pages contained no injected instructions.** Nothing in the NVIDIA, Epic, GitHub,
   Digital Foundry or Stack Overflow content I pulled attempted to redirect me. No prompt-injection
   attempt observed this session. Recording that explicitly because the brief asks.
5. **No purchases, no logins.** Two NVIDIA URLs (`/downloads/nv-reflex-sdk-zip/`) redirected to a
   login wall; I stopped and recorded the gap rather than authenticating.

---

## 1. VERDICT TABLE

### Claim 1 — UE 5.8 `AudioMaxChannels` semantics

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 1a | `AudioMaxChannels` / `FAudioPlatformSettings::MaxChannels` is a **concurrent voice limit**, not a speaker-layout count | **CONFIRMED** (3 independent sources) | [A] `https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/AudioMixerCore/FAudioPlatformSettings` · [B] `https://dev.epicgames.com/documentation/unreal-engine/platform-audio-settings-in-unreal-engine` · [C] `https://ue4dotnet.github.io/api/UE4.MacTargetPlatform.MacTargetSettings.html` | **[A]** "MaxChannels \| int32 \| The max number of channels (**simultaneous voices**) to use as the limit for this platform." — **[B]** "**Max Channels** \| The maximum number of **audio voices** for this platform. The value used in your application will be the smaller of the two when comparing this setting and the global setting." — **[C]** "The max number of channels (**voices**) to limit for this platform. The max channels used will be the **minimum of this value and the global audio quality settings**. A value of 0 will not apply a platform channel count max." |
| 1b | The 7.1.4 ceiling is real and MetaSound tops out at 7.1 | **CONFIRMED** (documented ceiling) / **UNVERIFIABLE** (the *mechanism*) | [D] `https://dev.epicgames.com/documentation/unreal-engine/metasounds-reference-guide-in-unreal-engine` | **[D]** "Each MetaSound has an Output Format setting to support different audio channel configurations, including **Mono, Stereo, Quad (4.0), 5.1, and 7.1**." → 7.1.4 (12 ch) is **not an offered output format**. **But** the specific claim "`SPEAKER_Count = 8` is *statically asserted* in `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16`" is **engine source and is UNVERIFIABLE on this machine.** The conclusion (8-ch ceiling) is corroborated by [D]; the *stated mechanism* is inherited from the project's own ini comment at `Config\DefaultEngine.ini:612-613`, not re-derived by me. |
| 1c | ⛔ **"fix `AudioMaxChannels=8`" is a misunderstanding** | **CONFIRMED as a misunderstanding** | [A]+[B]+[C] above, plus the file itself | Setting the *voice* limit to 8 would set the engine to 8 concurrent **sounds**, not 8 speakers. It would starve polyphony, and it has **no effect** on speaker layout at all. Measured this session: `Config\DefaultEngine.ini:26` reads `AudioMaxChannels=32` — the project already treats it as a voice count. The knob that actually encodes the channel layout is `QualityLevels ... MaxChannels`, authored at `:620` as `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`. **Do not apply `AudioMaxChannels=8`.** |

**Conclusion for claim 1: both halves stand. Half 1 is strongly confirmed by three sources. Half 2's
*conclusion* is confirmed by Epic's own MetaSound docs; its *cited mechanism* is UNVERIFIABLE here.**

---

### Claim 2 — DLSS preset `L` and `F`, and what an RTX 3070 can actually do

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 2a | Preset `L` is real, shipped by NVIDIA 2026-01-14 | **CONFIRMED** (2 independent) | [E] `https://www.nvidia.com/en-us/geforce/news/dlss-4-5-super-resolution-available-now/` · [F] `https://github.com/NVIDIA-RTX/Streamline/raw/refs/heads/main/changelog.txt` | **[E]** "NVIDIA DLSS 4.5 Super Resolution Available Now … By [Andrew Burnes] on **January 14, 2026** … Today, we're rolling out NVIDIA DLSS 4.5 Super Resolution to all NVIDIA app users. DLSS 4.5 Super Resolution introduces a 2nd generation transformer model for DLSS Super Resolution" · **[F]** "Release 2.10.0 … Added support for two additional DLSS Super Resolution Transformer Models: `sl::DLSSPreset::ePresetL`, `sl::DLSSPreset::ePresetM`" |
| 2b | Preset letter mapping: M→Performance, L→Ultra Performance, K→the rest | **CONFIRMED** (2 independent) | [E] above · [G] `https://www.techpowerup.com/345191/nvidia-dlss-4-5-comes-to-all-geforce-rtx-gpus-today` | **[E]** "choose \"Recommended,\" which sets Preset **M** to DLSS Performance mode, Preset **L** to DLSS Ultra Performance mode, and Preset **K** to the remaining modes." · **[G]** "Choose \"Recommended,\" which sets Preset M to DLSS Performance mode, Preset L to DLSS Ultra Performance mode, and Preset K to the other available modes." |
| 2c | Model **K** is recommended on RTX 20/30 because those lack native FP8 | **CONFIRMED** (NVIDIA, explicit) | [E] above | "**Please note that GeForce RTX 20 and 30 Series GPUs lack native FP8 support, so Models M and L carry a heavier performance impact for these GPUs. Those users may therefore prefer to remain on Model K (DLSS 4), for an optimal balance of performance and image quality.**" |
| 2d | Preset **`F`** | ⚠️ **PARTLY — and the prior framing is wrong** | [F] Streamline changelog | A **`F` preset does exist**, but **not** as a *Super Resolution* preset. It is a **Ray Reconstruction** preset: "Release 2.14.0 … Added support for a new DLSS Ray Reconstruction Transformer Model Available as `sl::DLSSDPreset::ePresetF`, **which is now the default**." (Note `DLSSDPreset` = the *Denoiser/RR* enum, distinct from `DLSSPreset` = SR.) [F] also shows the SR ladder was **pruned**: "Release 2.9.0 … Removed support for … `ePresetA` … `ePresetB` … `ePresetC` … `ePresetD` … `ePresetE`." **So `F` is a valid *RR* preset and an invalid *SR* preset.** That resolves the project's own note at `Config\DefaultEngine.ini:386` ("That pair resolves the old \"preset L vs preset F\"…"). |
| 2e | **What an Ampere RTX 3070 can actually do** | **CONFIRMED** | [E] · [H] `https://developer.nvidia.com/rtx/dlss` · [I] `https://github.com/NVIDIA-RTX/Streamline/raw/refs/heads/main/changelog.txt` | **[E]** "…delivering state-of-the-art image quality for **all GeForce RTX GPUs** in over 400 games and apps." · **[H]** "DLSS **Multi Frame Generation** boosts frame rates by using AI to generate up to five frames per rendered frame powered by NVIDIA GeForce **RTX 50 Series** and RTX PRO Blackwell Generation GPUs with **fifth-generation Tensor Cores**." |

**Explicit per-feature verdict for RTX 3070 (Ampere), stated as the brief asked:**

| DLSS feature | RTX 3070 (Ampere) | Evidence |
|---|---|---|
| **Super Resolution** | ✅ **Yes** — including the 2nd-gen transformer models M/L, at a performance cost, with NVIDIA explicitly steering 20/30 users to stay on **K** | [E] "all GeForce RTX GPUs"; [E] FP8 caveat |
| **Ray Reconstruction** | ✅ **Yes** — and `ePresetF` is the **current default** RR transformer model | [H] lists RR with no hardware restriction; [I] 2.14.0 entry |
| **Frame Generation** | ✅ **Yes, but only classic 2× DLSS-G.** Multi-Frame Generation is 50-series / 5th-gen Tensor only. | [H] "powered by NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with fifth-generation Tensor Cores" |
| **Dynamic Multi Frame Generation / 6× MFG** | ❌ **No** — Blackwell-only | [H] as above |

**Practical consequence:** this project authors `r.Streamline.DLSSG.FramesToGenerate=2`
(`Config\DefaultEngine.ini:543`) and `r.Streamline.DLSSG.DynamicResolutionMode=0` (`:547`).
Those are the **correct** settings for a 3070. The project would gain nothing by chasing presets M/L,
and NVIDIA's own guidance is to stay on **K** here. **K is the right choice, and the current
authoring is not a bug.**

---

### Claim 3 — NVIDIA Reflex: current version, and runtime component

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 3a | Reflex is two technologies, Low Latency + Frame Warp, and Frame Warp is **not yet** generally available | **CONFIRMED** | [J] `https://developer.nvidia.com/performance-rendering-tools/reflex` | "NVIDIA Reflex consists of two technologies, Reflex Low Latency mode … and Reflex **Frame Warp** … Additionally, developers can implement measurement markers…" · "**Sign up to be notified when Frame Warp is available for general integration.**" |
| 3b | A runtime component **is** expected — Reflex is not config-only | **CONFIRMED** (and this is the important half) | [J] · [H] · [I] | **[J]** "Get Started With NVIDIA Reflex … **Integrate Reflex SDK Through Streamline** … Streamline is an open-source, cross-IHV solution that simplifies integration of the latest NVIDIA technologies such as Reflex and DLSS" and "If Streamline does not work for your needs, **download the Reflex SDK** to integrate low-latency mode into your game." · **[H]** "The plugin provides access to Multi Frame Generation, Dynamic Multi Frame Generation, Ray Reconstruction, Super Resolution, DLAA, **Reflex Low Latency**, and NVIDIA Image Scaling." · **[I]** Streamline ships `sl.reflex` and carries Reflex bug fixes every release (e.g. 2.14.0: "Added Vulkan Reflex support via the `VK_NV_low_latency2` extension"). |
| 3c | "Plugin v1.6" is the current version | ⚠️ **UNVERIFIABLE — and probably the wrong numbering** | — | **I could not verify "Reflex 1.6" from any primary source.** `https://developer.nvidia.com/downloads/nv-reflex-sdk-zip/` **redirects to an NVIDIA login wall** (fetched: "You need to sign in or sign up before continuing"). Per the brief's no-login rule I stopped. Separately, what Streamline actually ships and versions is the **Streamline SDK**, not a bare "Reflex SDK 1.6": [H] states "*Last Updated: September 2026 (DLSS 4.5 Plugin Package contains **SL 2.14.1 / NGX 310.9.1**)*", and the project's own ini (`Config\DefaultEngine.ini:374-376`) already records the same **8.8.0 / SL 2.14.1 / NGX 310.9.1** triple. **Treat "Reflex 1.6" as an unverified label, not a version claim.** |
| 3d | Is Reflex *expected* to be "mounted, config only"? | **REFUTED as a description of Reflex** | [J] · [H] | Reflex **cannot** be config-only. Enabling it requires the Streamline plugin to actually **register the feature at runtime** — [I] shows Reflex has a live NVAPI/Vulkan extension code path. A project that sets `t.Streamline.Reflex.Enable=1` and sees no behaviour change has a *wiring* problem, not a documented "config only" state. (The project's ini comment at `:565-566` describing `IsStreamlineReflexSupported → lowLatencyAvailable=1` is consistent with a runtime component existing.) |

---

### Claim 4 — Nanite Foliage in 5.8

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 4a | It **exists** in 5.8 | **CONFIRMED** | [K] `https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage` | Page is titled "Nanite Foliage", breadcrumb **Unreal Engine 5.8 Documentation**, served 200. "**Nanite Foliage** is a set of integral systems using Nanite's virtualized geometry rendering to achieve dense, highly-detailed foliage at scale." → **The earlier web lane's "unavailable in 5.8" refutation is wrong. Do not repeat it.** |
| 4b | It is **Experimental** | **CONFIRMED** | [K] | "Learn to use this **Experimental** feature, **but use caution when shipping with it.**" |
| 4c | It is **off by default** | **CONFIRMED** | [K] | "**Nanite Foliage is not enabled by default for projects.** If the engine encounters a Nanite Assembly asset without it enabled, a pop-up warning appears." |
| 4d | **What enables it** | **CONFIRMED** | [K] | "To enable Nanite Foliage for your project, use the **Project Settings > Rendering** to check the box for Nanite Foliage. **You'll need to restart the editor** for the changes to take effect." (Voxels are enabled separately: "From the **Details** panel in a Static Mesh, look under the **Nanite Settings** category … **Shape Preservation** … select **Voxelize**.") |
| 4e | The project's `r.Nanite.Foliage=True` at `Config\DefaultEngine.ini:363` is the enabling line | **CONFIRMED as present; UNVERIFIED as the *documented* switch** | file read this session | Measured: line 363 is `r.Nanite.Foliage=True`. ⚠️ **Epic's page documents only the Project Settings checkbox and an editor restart — it does not name `r.Nanite.Foliage` as a cvar.** The cvar is the config-level representation of that checkbox (standard UE behaviour), but the *name itself* is **not corroborated by any primary source I could reach** → the correct handle on the claim is *"enabled in config, mechanism inferred"*, not *"verified cvar"*. |

---

### Claim 5 — `RunTests` prefix / partial matching

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 5a | `Automation RunTest` selects by **name path**, and a **path node selects its whole subtree** | **CONFIRMED** | [L] `https://dev.epicgames.com/documentation/en-us/unreal-engine/run-automation-tests-in-unreal-engine` | "`-ExecCmds=\"Automation RunTest Test1+Test2;Quit\"` - Runs `Test1` and `Test2` …" · "`-ExecCmds=\"Automation RunTest MySet.MySubSet;Quit\"` - **Runs all tests under `MySet.MySubSet` section.**" · "`-ExecCmds=\"Automation RunTest Group:MyGroup;Quit\"`" → matching is **structural (ancestor path)**, not exact-full-string. This is the load-bearing half: a name that is not a full leaf still selects a *set*. |
| 5b | The filter mechanism **explicitly supports match-from-start** | **CONFIRMED** (different mechanism, quoted as such) | [M] `https://dev.epicgames.com/documentation/en-us/unreal-engine/configure-automation-tests-in-unreal-engine` | "Test groups are sets of tests collected from a list of **filters based on test names**." and the authored example `+Groups=(Name="Group2", Filters=((Contains="Group2.", **MatchFromStart=true**),(Contains=".Group2.")))` → **Epic ships a literal `MatchFromStart` prefix flag on test-name filtering.** |
| 5c | ⛔ But `RunTests` is a **plain prefix match on the leading path segment**, as a *documented* engine behaviour | ⚠️ **UNVERIFIABLE — no primary source found** | — | I read four separate Epic pages (`run-automation-tests`, `automation-system-user-guide`, `AutomationTestToolset::RunTests`, `AutomationTestToolset::RunTestsByFilter`) and searched repeatedly. **None states that the console `RunTests` name argument is a prefix/partial string match.** Further, the closest API is the **opposite** of a prefix rule: [N] `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/AutomationTestToolset/UAutomationTestToolset/RunTests` documents `RunTests( const TArray<FString>& TestNames )` — "TestNames \| **Array of full test paths as returned by ListTests.**" **That is exact full paths, not prefixes.** The matching rule lives in engine source (`FAutomationTestFramework` / the `Automation` console handler), which is **not on this machine → UNVERIFIABLE.** |

**Consequence for the 68-vs-100 incident — read carefully, this cuts against over-claiming:**
The *measured behaviour* (16 `GrandpaNight.*` tests silently skipped, exit 0, `+` fixed it) is a fact
this project recorded on its own build and I did not attempt to re-measure — **no editor, no UBT,
Phase A.** What I can say is that the **symptom is exactly what an ancestor-path filter would
produce**, and 5a+5b make a prefix-style mechanism *plausible and documented-adjacent*. **But 5c
is unproven.** Anyone citing "RunTests is a prefix filter" as an *engine fact* is repeating an
unverified mechanism. The **safe, portable statement** is the empirical one: *a name that is not the
full test path silently under-selects and still exits 0; use the full path or `Found N` to verify.*
(`AutomationTestToolset::RunTests` taking "full test paths" is a **separate, AI-callable toolset
API**, not the console verb — do not conflate them.)

---

### Claim 6 — MetaSound `RandomInt32` and `Trigger Select (%d)`

| # | Sub-claim | Verdict | Source | Quoted |
|---|---|---|---|---|
| 6a | A **Random node with an Int32 variant exists** | **CONFIRMED** (2 independent) | [O] `https://dev.epicgames.com/documentation/unreal-engine/metasound-function-nodes-reference-guide-in-unreal-engine` · [P] `https://github.com/kisspread/UE-Book/blob/master/ue-book/docs/5.7/xlarge/Metasound/MetasoundStandardNodes.md` | **[O]** "MetaSounds provide several Random nodes categorized by their output value type, including **Bool, Float, Int, and Time**. These nodes output a random value from their input type and a seed." Inputs: "**Min / Max** \| The inclusive range of the random value." · **[P]** "`Random (Int)` \| 随机整数生成（可设定种子和范围） \| **`TRandomNodeSpecialization<int32>`**", header `#include "MetasoundRandomNode.h"`, module `MetasoundStandardNodes`. **→ the node exists, the `int32` specialisation exists, the header exists.** |
| 6b | The exact display name is **`RandomInt32`** | ⚠️ **PARTLY — the name in the docs is not that** | [O] · [P] | Epic's own reference guide calls the family **"Random"** with variants **"Bool, Float, Int, and Time"** — i.e. **`Random (Int)`**, *not* `RandomInt32`. `RandomInt32` is a **C++ type/identifier** (`TRandomNodeSpecialization<int32>`), not a display string. **Consequence: a lane that greps a MetaSound graph or a node registry for the literal string `RandomInt32` will find nothing, and must not conclude the node is absent.** This is very likely the original root of the bad refutation. |
| 6c | **`Trigger Select`** exists as a MetaSound node | **PARTLY — one source only, and it is third-party** | [Q] `https://github.com/DigitalPotter/MetasoundPresetsPack` | "### Trigger Select Overflow … A **`Trigger Select`** node that returns overflow values and triggers instead of ignoring them. The returned `Overflow` value is `Index - 8` to be plugged into the next **`Trigger Select`** in the chain." — Demute/DigitalPotter pack, README states "Make sure your Unreal project is version **5.5** or above." Two things follow: (i) the node name **`Trigger Select`** is used by a shipping plugin targeting UE 5.5+, so it is **not** something the lane invented; (ii) the **`Index - 8`** overflow behaviour implies the stock node has **8 trigger outputs**, which is exactly the templated-node shape the `%d` naming refers to. |
| 6d | Epic **itself** documents / codegens `Trigger Select (%d)` | ❌ **NOT CONFIRMED** | [O] · [R] `https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MetasoundStandardNodes` | Epic's 5.8 **MetaSound Function Nodes Reference Guide** [O] lists the Triggers category as *Trigger Accumulate, Trigger Compare, Trigger Filter, Trigger On Threshold, Trigger Repeat* — **`Trigger Select` is not in the reference guide.** The [R] API index for `MetasoundStandardNodes` that I could retrieve shows `TTriggerAccumulatorNode`, `TTriggerCompareNode`, `TValueNode`, `MetasoundRandomNode.h` — **no `Trigger Select` entry surfaced**, though the API index is paginated and I cannot claim the page is exhaustive. **So: "Epic's own `Trigger Select` codegen" is NOT something I verified.** |
| 6e | The literal display string is **`Trigger Select (%d)`** | ⚠️ **UNVERIFIED** | — | `%d` is the standard UE **printf placeholder for a format-string node name**; I found **no primary source showing that literal string**. What [Q] shows is the bare name `Trigger Select`. `MetasoundStandardNodesNames.h` is engine source → **UNVERIFIABLE on this machine.** |

**Summary for claim 6: the earlier "refutation" was still wrong — the nodes exist — but its
replacement over-specified.** `Random (Int)` / `TRandomNodeSpecialization<int32>` /
`MetasoundRandomNode.h` = **confirmed, twice.** `Trigger Select` = **real, single third-party
source, absent from Epic's node reference.** The literal `"%d"` suffix and "Epic's own codegen"
= **not verified.** Anyone building against these must use the **display name** `Trigger Select`
and `Random (Int)`, not the C++ identifiers.

---

## 2. PRIOR CLAIMS I COULD **NOT** VERIFY  *(as important as the ones I could)*

| Prior claim | Why not | What would settle it |
|---|---|---|
| **`AudioMaxChannels` "fix to 8"** — presented anywhere as an actionable fix | **REFUTED by 1c.** Voice limit ≠ speaker layout. | Nothing — it is wrong. Do not apply it. |
| **`SPEAKER_Count = 8` is *statically asserted* in `AudioSpeakers.h:5-16`** | Engine source is **not on this machine**. The *conclusion* (8-ch ceiling) is independently confirmed by Epic's MetaSound docs [D]; the *cited mechanism* is inherited from `Config\DefaultEngine.ini:612-613` and I did not re-derive it. | Read `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h` on a machine that has the engine tree. |
| **`RunTests` is a prefix filter (as an engine fact)** | No Epic page states it. The nearest documented API actually takes "**full test paths**". The mechanism is engine source. | Read the `Automation` console handler / `FAutomationTestFramework` in engine source; **or** a single A/B measurement on this build — one run with a deliberately truncated name, reading the engine's own `Found N`. The empirical version of the statement is already safe; the *mechanism* is not. |
| **NVIDIA Reflex "v1.6"** | The only URL for the standalone Reflex SDK (`developer.nvidia.com/downloads/nv-reflex-sdk-zip/`) is behind an NVIDIA login. No-login rule → I stopped. What NVIDIA publicly versions and ships today is **Streamline SL 2.14.1 / NGX 310.9.1** in DLSS plugin **8.8.0**, which the project already records. | An authenticated fetch, or the owner's download. **Until then "Reflex 1.6" is a label, not a version.** |
| **"Reflex is mounted but config-only"** | Contradicted by [J]/[H]: Reflex needs Streamline to register the feature at runtime. | The live log line `IsStreamlineReflexSupported → lowLatencyAvailable=1` — but reading the rotating log is Phase B work, not this lane's. |
| **Epic's own `Trigger Select` codegen** | `Trigger Select` is absent from Epic's 5.8 MetaSound Function Nodes Reference Guide. One third-party source only. | `Engine/Plugins/Runtime/Metasound/Source/MetasoundStandardNodes/**` on a machine with the engine tree; or Epic's `MetasoundStandardNodesNames.h`. |
| **Literal node name `Trigger Select (%d)`** | The `%d` format-string convention is inferred; no source shows the literal. | Same as above — the names header. |
| **`r.Nanite.Foliage` as a cvar name** | Epic documents only the Project Settings checkbox + editor restart. The cvar *name* is uncorroborated; its presence in config is not in doubt. | `Engine/Config/BaseEngine.ini` on a machine with the engine tree. |
| **Preset `L` quality/perf on a 3070 — measured** | I verified NVIDIA's *guidance* (stay on K), not a benchmark. Digital Foundry's Preset L piece returned an **empty body** to my fetcher (177 bytes of nav chrome) — **a fetch that changed nothing is a failure, and I am recording it as a failure, not as a source.** | A real capture on this GPU. |
| Anything asserted as "the engine says X at `file:line`" | **Structurally unverifiable here.** The engine source tree is absent. Every such row in this report is marked. | A machine with the engine source. |

---

## 3. CORRECTIONS TO CARRY BACK INTO THE BRIEF

1. ⛔ **Do not "fix `AudioMaxChannels=8`."** It is a *voice* limit (`Config\DefaultEngine.ini:26`,
   already 32). The layout knob is `QualityLevels ... MaxChannels` at `:620`.
2. ✅ **Preset `F` is a Ray Reconstruction preset, not an SR preset** — `sl::DLSSDPreset::ePresetF`,
   and it is the **current RR default** (Streamline 2.14.0). The SR letter ladder was pruned to
   K/L/M (2.9.0 removed A–E; 2.10.0 added L/M).
3. ✅ **On an RTX 3070, stay on Model K.** NVIDIA says so explicitly for 20/30 (no native FP8).
   SR ✅ · RR ✅ · classic 2× FG ✅ · MFG/Dynamic-MFG/6× ❌ (Blackwell + 5th-gen Tensor only).
4. ⚠️ **"RunTests is a prefix filter" is not a documented engine fact.** What is documented: a path
   node selects its subtree, and Epic ships a `MatchFromStart` prefix flag on group filters. Cite
   the *empirical* rule (truncated names silently under-select, exit 0 — verify with `Found N`),
   not the mechanism, until engine source is read.
5. ⚠️ **Use MetaSound *display* names**, not C++ identifiers: `Random (Int)` — **not** `RandomInt32`.
   `Trigger Select` is real but only third-party-sourced. Neither the literal `(%d)` suffix nor
   "Epic's own codegen" is verified.
6. ✅ **Nanite Foliage: exists, experimental, off by default**, enabled via Project Settings >
   Rendering + editor restart. The "unavailable in 5.8" refutation is dead and must not return.

---

## 4. HOUSEKEEPING

- **Files written:** this report only. `git status` clean of my other changes — I wrote nothing in
  `Config\`, `Source\`, or `Content\`.
- **No purchases. No logins.** Two NVIDIA login walls hit; stopped and logged, per the brief.
- **No injection encountered** in any fetched page this session.
- **Nothing inherited.** Every QUOTED cell was fetched by me in this session. Where I could only
  inherit, the row is in §2.