# RESEARCH INDEX — Night with Grandpa

> **Owner:** Agent 7 (architecture lane), 2026-09-25. **Writes:** `Research\` only.
> **Scope:** every `.md` in `E:\GNight\Research\`, indexed. Titles, byte counts and
> timestamps read off disk; the first ~14 lines of each read for scope. **The big plans were
> not re-read in full** — only section headers, grep hits and cited line ranges.
> **Standing rule for this file:** where two documents contradict, this index says which is
> right and cites the evidence. Nothing here is inherited from a report without a check.

---

## 0. Why this file exists

`E:\GNight\Research\` held **22 markdown documents** when this lane started at 23:4x and
**30** by 23:55 — three more (`LORE.md`, `GAMEPLAY_LOOP.md`, `AI_TUNING.md`) appeared at
23:47-23:49, two more (`LEVEL_BUILD_MASTER.md`, `DIFFICULTY_MODEL.md`) at 23:53-23:54, and
three of the originals **doubled or tripled in size while this index was being written.**
There is no index, no status column and no supersession graph. `AGENTS.md` and `GDD.md` were
authored 13-14 September against a project that has since gained a settings class, four
NVIDIA plugins, a chase-sprint system and two new scene enums. **Agents collide in this
project because the dependency structure lives in people's heads, not on disk.** These three
files fix that:

| File | Answers |
|---|---|
| **`ARCHITECTURE.md`** | How is it built, what depends on what, which links are broken, and why the config lies to you |
| **`BUILD_ORDER.md`** | What must happen before what, and the critical path to a beta |
| **`RESEARCH_INDEX.md`** (this file) | Which of the 25 documents to read, and which to stop believing |

---

## 1. The full table

**30 documents.** ⚠ **This folder is being written to while you read it.** It held 22 `.md`
when this lane started at 23:4x; it held **25** at 23:49; it holds **30** now. Eight
documents appeared or grew during the ~15 minutes this index was being built, and three of
them (`LORE.md`, `GAMEPLAY_LOOP.md`, `AI_TUNING.md`) roughly **doubled or tripled** after I
had already read their headers. **Re-run `Get-ChildItem Research -Filter *.md` before
quoting a count or a size from this file.** The sizes below are a 23:55 snapshot.

**Status vocabulary:** `current` = reflects disk today · `proposal` = a spec nothing is built
from yet · `stale` = describes a state that has since changed · `superseded` = a later
document overrules it · `retired` = the tool/approach it describes is no longer the gate.

| # | File | Bytes | Date (mod) | What it answers | Status | Read it if you are… |
|---|---|---|---|---|---|---|
| 1 | `ARCHITECTURE.md` | 56 860 | 25.09 23:52 | How the C++ module is wired, which links are broken, config precedence, the corrected cvar test | **current** | doing *anything* to code, config or plugins. **Start here.** |
| 2 | `BUILD_ORDER.md` | 33 460 | 25.09 23:5x | The dependency order to a playable beta; the critical path; what parallelises | **current** | about to start work and need to know what it blocks |
| 3 | `CLAIMS_LEDGER.md` | 40 831 | 25.09 23:13 | Which external facts (licences, NVIDIA hardware claims, driver gates) are settled and which were wrong | **current** — with one stale rec, see §4.2 | citing anything about licences, Fab, ambientCG, XTTS, Reflex, or the DLSS download. **Read before any legal or GPU claim.** |
| 4 | `LORE.md` | **154 556** | 25.09 23:53 | Canonical story bible, in Russian. **Grew 3.5× at 23:53** | **current** | writing dialogue, cutscenes, or anything player-facing in RU |
| 5 | `GAMEPLAY_LOOP.md` | **123 355** | 25.09 23:52 | The whole playable loop as a buildable spec: HUD, AI tuning targets, level scripting, named verification methods. **Grew 2.2× at 23:52** | **proposal** | building the loop. **§6 is the deepest audit of the C++ defects in the project** — see §4.6 |
| 6 | `AI_TUNING.md` | **72 871** | 25.09 23:54 | Threat AI tuning + difficulty curve, with the exact code locations to edit. **Grew 1.5× at 23:54** | **proposal** | tuning Grandpa, or picking up the AI work package |
| 7 | `DIFFICULTY_MODEL.md` | **21 902** | 25.09 23:53 | Player-side difficulty; the companion to `AI_TUNING.md` §B. New this session | **proposal** | the player-side half of difficulty. Cross-referenced with `AI_TUNING.md` by line |
| 8 | `LEVELS_TOWER_HOMEDAWN_SPEC.md` | 119 702 | 25.09 21:46 | How to build `L_TowerNight` and `L_HomeDawn`; BUG-T1/T2/T3; a 9-phase build order | **proposal**, ⚠ *Phase 1 already done in source* | building todo #4/#5. **Do not re-apply its Phase 1 — see §4.1** |
| 9 | `LEVEL_BUILD_MASTER.md` | **70 027** | 25.09 23:54 | **Construction plan for all four levels** — the level lane's own execution doc, referencing #8 and #10 rather than duplicating them. New this session | **proposal** | building any level. **Newer and broader than #8 — read this first, then #8 for zone detail** |
| 10 | `CUTSCENE_SPECS.md` | 60 112 | 25.09 22:05 | Sequencer specs for `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE` | **proposal**, ⚠ *FINALE blocked* | building todo #9 part 1. Shots 1,2,4,5,6,7,8 of the finale are buildable; shot 3 awaits the cap/hood ruling |
| 11 | `CHASE_SPECS.md` | 40 961 | 25.09 22:07 | `CHASE_1` / `CHASE_2` — the two chases, incl. CHASE_2's vertical pursuit + stamina | **proposal** | building todo #9 part 2, or wiring `SetChaseActive` |
| 12 | `BEAT_SHEET.md` | 27 790 | 25.09 22:01 | The whole narrative timeline in one place, every GDD claim quoted by line | **proposal** | orienting on the game in 10 minutes instead of reading 16 KB of GDD |
| 13 | `CAP_HOOD_RULING.md` | 30 337 | 25.09 22:08 | The finale contradiction: the GDD builds the ending on a cap the GDD deleted. **Needs an LO ruling.** | **proposal — BLOCKS `CS_FINALE` and possibly the cloth paint** | anyone touching Grandpa's headwear, `SEQ_CS_FINALE`, or about to paint Chaos Cloth |
| 14 | `ASSET_LICENSING_DECISION.md` | 51 235 | 25.09 22:09 | Whether the 239-row Fab list can ship; 23 listings' licence strings read verbatim | **current**, ⚠ *narrowed by ledger row 8* | shipping anything. Read **with** `CLAIMS_LEDGER.md` — the ledger found errors in it |
| 15 | `megascans_asset_list.md` | 85 336 | 25.09 22:10 | Where to get 239 textures, at what resolution, with Nanite/Substrate constraints; §11 is the authoritative gap list | **proposal** | doing the art pass (todo #10) |
| 16 | `rtx_kit_ue58_adoption_map.md` | 49 898 | 25.09 21:55 | Per-component DLSS/Reflex/DeepDVC reachability on UE 5.8 | ⚠ **superseded** — §3 only | **do not trust §3** (the DLSS login gate is false). §4–§7 still useful |
| 17 | `DOCS_TRUTH_AUDIT.md` | 45 724 | 25.09 21:49 | The audit of `AGENTS.md`/`GDD.md`/`README.md` that the docs lane fixed | **current** (that fix shipped) | wanting to know which old claims were corrected, and how |
| 18 | `LO_INTENT_SUMMARY.md` | 50 280 | 25.09 22:01 | What LO actually wants, reconstructed from transcripts, every intent traced to a quote + timestamp | **current** | deciding whether a request is a dark-mode curiosity or a real requirement. 50 KB — **read in slices** |
| 19 | `GRANDPA_VISUAL_QA.md` | 19 824 | 25.09 22:06 | The record of what the orchestrator's eyes saw on each Grandpa iteration | **current** | rendering Grandpa, or arguing about whether an iteration is done |
| 20 | `gpu_crash_rt_stability_audit.md` | 64 000 | 25.09 21:43 | Forensic analysis of the 6 crash bundles; VRAM ruled out; an RT on/off isolation protocol | **current**, verdict = CONDITIONAL | touching GPU stability. **It concludes CONDITIONAL, not "fixed"** |
| 21 | `SCALABILITY_TIERS.md` | 29 470 | 25.09 21:43 | Why `DefaultScalability.ini` + `DefaultDeviceProfiles.ini` exist; the per-tier hardware truth; the GTX 1080 verdict | **current**, ⚠ *one wording fix pending* | editing either ini, or reasoning about tiers |
| 22 | `aaa_detail_execution_plan.md` | 32 274 | 25.09 04:16 | Material passes M/C/F/E on `GN_Grandpa`, and the **§5 ordering constraint** (Chaos Cloth last, never re-import after) | **proposal**, ⚠ *eyes-gate section stale, mesh premise 15 revisions stale* | doing Grandpa's material pass, or about to re-import the mesh |
| 23 | `audio_execution_plan.md` | 40 176 | 25.09 06:19 | The audio pipeline: SoundClasses, submixes, 7.1.4, REAPER work, 3 integration constraints | **proposal**, ⚠ *contested on one number* | doing todo #11. See §3 for the `AudioMaxChannels` conflict |
| 24 | `hdr_execution_plan.md` | 23 382 | 25.09 10:22 | HDR display output + nits calibration, engine-features-only | **proposal**, ⚠ *stale header, missing brief* | doing todo #14. **The plan's content is sound; its title says 5.8.2 and it references a brief that does not exist** |
| 25 | `nvidia_stack_execution_plan.md` | 35 305 | 25.09 06:20 | DLSS/Reflex/NIS reachability on the dev box | ⚠ **STALE on two counts** | **do not trust the driver version or the "plugin unreachable" claim** |
| 26 | `rt_evidence.md` | 18 474 | 25.09 03:50 | RT/PT/Lumen baseline from the boot log; a 17-hour RT-on soak | **current as a log record**, ⚠ *§7 wrong* | needing the RT-on evidence, or the still-unrun RT-off control |
| 27 | `aaa_model_detail.md` | 8 408 | 14.09 23:18 | The short brief that `aaa_detail_execution_plan.md` expands | **superseded** by #22 | reading history. Same numbered passes, less detail |
| 28 | `antag_face_2d_to_3d.md` | 18 756 | 14.09 05:48 | Why one frontal photo cannot be photogrammetry'd, and the sculpt+projection route actually used | **current as research** | touching `GN_FaceMask`, or asking why the face is a projected grid |
| 29 | `local_vlm_for_image_qa.md` | 26 977 | 14.09 06:03 | How to run a local VLM for image QA on an 8 GB card behind a proxy | **retired as the gate** | needing a second opinion. **Not the image gate — the orchestrator's native vision is** |

*30 files; 29 rows because #1 and #2 are this lane's two siblings to ARCHITECTURE.md and are
counted once each — the `.md` total is 30 including `RESEARCH_INDEX.md` itself, which is not
listed as a row.*

**Non-markdown assets in `Research\`** (not documents, listed so nobody mistakes them for
evidence): 47 `.png` renders (`pie_walk_*`, `pie_anim_*`, `grandpa_*`, `rt_baseline_*`,
`jaw*_crop`, `viewport_v7.png`), plus `.actors_raw.txt` (a 15.09 actor roster, **stale**),
`.cvar_results.txt` (5 captured `SearchCVars` responses — **this one is load-bearing
evidence**, see `ARCHITECTURE.md` §8.3), `.mcp_app_toolset.json` and `.mcp_tools_list.json`.

---

## 2. Read these first — the shortlist

For an agent with no context and one hour:

1. **`ARCHITECTURE.md`** — the module map, the call graph, and the seven verified broken
   links. Without it you will re-derive the wiring and probably get it wrong.
2. **`BUILD_ORDER.md`** — what must precede what. This is the file that stops lanes colliding.
3. **`CLAIMS_LEDGER.md`** — the standing ledger of external facts, with 18 adversarial
   verdicts and 4 documented "claims that were wrong". Any statement about a licence, a
   download gate, or a hardware capability must be checked here first.
4. **`LO_INTENT_SUMMARY.md`** (in slices — 50 KB) — what LO actually wants, so you do not
   build the wrong thing correctly.
5. **`LORE.md`** — the story bible. Cheap to read, and it is the difference between writing
   dialogue that fits and dialogue that does not.

If your task is narrower:

| Task | Read |
|---|---|
| Building any level | **`LEVEL_BUILD_MASTER.md`** first (it is the newest and covers all four), then `LEVELS_TOWER_HOMEDAWN_SPEC.md` for zone detail |
| Building / tuning the loop | **`GAMEPLAY_LOOP.md`** — it is the single best substitute for reading the GDD, and its §6 is the deepest audit of the C++ defects in the project |
| Tuning Grandpa | `AI_TUNING.md` (AI side) + `DIFFICULTY_MODEL.md` (player side) — written to be mutually consistent, cross-referenced by line |
| Doing todo #4/#5 | `LEVELS_TOWER_HOMEDAWN_SPEC.md` only. But read `ARCHITECTURE.md` §4.1 first — **its Phase 1 is already applied in source** |
| Shipping anything | `ASSET_LICENSING_DECISION.md` for the licence strings + `CLAIMS_LEDGER.md` for the legal reasoning |

---

## 3. Do not trust these

| Document / section | Why | Trust instead |
|---|---|---|
| `rt_evidence.md` **§7 "CRITICAL FINDING — placeholder sector at world origin"** (:152-160) | **Wrong.** It claims the world-origin sector of `L_ParkNight` holds leftover UE template actors (rocket in a cage, spheres, checkered floor, one bulb) and infers the park was never built. LO states it is a **hand-built park**. The only artifact behind the claim is `Research\.actors_raw.txt`, dated **15.09 03:45** — ten days before the live map was re-saved (`GrandpaNight\Maps\L_ParkNight.umap`, 103 678 B, **25.09 20:01**). A roster dump that predates the current save by ten days is not evidence about the current file in either direction. | The level file itself. Its 103 678 B vs the orphan 41 103 B at `Content\` root is the real signal, and it is a size, not a verdict. |
| `rtx_kit_ue58_adoption_map.md` **§3 "The DLSS login-gate reality"** (:275-283) | **Wrong, and the most quotable error in the folder.** It shows `curl` output ending at `https://developer.nvidia.com/login` and concludes the plugin is behind a login wall. `CLAIMS_LEDGER.md` row 1 falsified it from the primary source: `developer.nvidia.com/rtx/dlss` carries plain `Download UE 5.8 DLSS Plugin` anchors, fetched with no cookies, and the signed-asset URL 302s to an anonymous token. **The plugin is on disk** — 9 plugin dirs, 47 `UnrealEditor-*.dll`, compiled 25.09 22:55-22:56. | `ARCHITECTURE.md` §5.2. |
| `nvidia_stack_execution_plan.md` — driver **616.92** (header) | **Stale.** Live: `Win32_VideoController.DriverVersion = 32.0.16.1714` → **617.14**, `DriverDate 2026-09-17`. `gpu_crash_rt_stability_audit.md:41-45` records the 617.14 apply at **25.09 20:03** and notes the 17-hour RT-on baseline was established on 616.92 and *has never been reproduced on 617.14*. | `gpu_crash_rt_stability_audit.md` §2 timeline. |
| `nvidia_stack_execution_plan.md` — "DLSS plugin is unreachable / login-gated"; `r.NGX.*` and `r.Streamline.*` are inert | **Stale and partly disproven.** The plugin is installed and compiled. I scanned the plugin source (297 files, 76 cvar tokens) and **every one of the 11 NVIDIA cvars the project writes has a real registration site.** The four *old names* that doc calls inert (`r.NGX.DLSSAA.Mode`, `r.Streamline.DLSS.Enable`, `r.Streamline.DLSSRR.Enable`, `r.Streamline.Reflex.Enable`) are genuinely gone — replaced, not merely dead. | `ARCHITECTURE.md` §8.2, and the caveat in §4.2 about the remaining real problem. |
| `BUILD_REPORT.md` **§4.1** "The five dead cvars" | **Stale as a conclusion, still valid as a method.** It was written at 22:07 against a 21:35 boot log, 74 minutes before the plugins were installed. Its *test* is the thing that broke — see §4.2. | `ARCHITECTURE.md` §8.3 (corrected procedure). |
| `hdr_execution_plan.md` — title says **UE 5.8.2**; it cites a brief `hdr_nits_ue58.md` | Engine is **5.8.3** (CL 58210709). The referenced brief **does not exist** in `Research\` — I listed the directory. The plan's *content* is unaffected; only its provenance line is wrong. | `BUILD_REPORT.md:15-34`. |
| `CLAIMS_LEDGER.md` recommended-corrections, the line *"The `r.NGX.DLSS.*` cvars are still confirmed inert by the bootlog — keep that"* | **Stale recommendation, same 74-minute gap.** The ledger is right that the plugin download is ungated and wrong to carry the bootlog verdict forward. | `ARCHITECTURE.md` §8.2. Everything else in the ledger stands. |
| `viewport_v7.png` as "the latest Grandpa render" | **Wrong, and it sat in `AGENTS.md` for 12 days.** `viewport_v7.png` is dated **14.09 07:21** — the **start** of the render chain, not the end. The chain ran `viewport_v7` → `endo_v30_pov/front` → `joined*` → `joined2_*` → `jaw`→`jaw2`→`jaw3`→`jaw4`→**`jaw5_closed` / `jaw5_whisper` / `jaw5_open`** (14.09 23:09-23:13). The newest visual verdict of record is in `GRANDPA_VISUAL_QA.md`. | `GRANDPA_VISUAL_QA.md`; `ARCHITECTURE.md` §6.5 for the mesh timeline. |
| `AGENTS.md` §2.3, §2.6 and `README.md` on the image gate | **Retired as doctrine.** `ask-eyes.ps1` / `llama-server` are no longer the gate. `GRANDPA_VISUAL_QA.md:3-9` states the gate is the orchestrator's native vision and that nothing is gated on the VLM. | `GRANDPA_VISUAL_QA.md`. |
| `AGENTS.md` §3.1, §4 item 0 — "controls are not bound, you cannot walk in PIE" | **Right, for a reason nobody had found.** Controls do NOT work. AGENTS.md blamed missing `IMC_*`/`IA_*` assets, but the real cause is an **ordering bug**: `AGNCharacter::BeginPlay` created the transient `UInputMappingContext` + `UInputAction`s, while `SetupPlayerInputComponent` binds them — and the engine calls `SetupPlayerInputComponent` **before** `BeginPlay` (Constructor → `PawnClientRestart` → `SetupPlayerInputComponent` → `BeginPlay`). All 7 bindings were registered against `nullptr` and nothing ever re-bound. Fixed 2026-09-26 by moving asset creation into the constructor as `InitializeInputBootstrap()` using `CreateDefaultSubobject` (`NewObject` in a constructor is a hard fatal, `UObjectGlobals.cpp:4880`). Compiles clean; **not yet PIE-verified** because the editor MCP is down (see `MCP_EDITOR_8000_DIAGNOSIS.md`). | `GNCharacter.cpp`; `AUDIO_MASTERING.md` §4 for the MCP blocker. |
| `AGENTS.md` §2.2 — `Art\GN_Grandpa.blend` and `GN_Endo_v5.blend` | **Neither file exists.** The live scene is `Art\WIP\GN_Endo_v43.blend` (25.09 23:41). There are 15 `.blend` files in `Art\WIP\`. | `ARCHITECTURE.md` §6.5. |
| `gpu_crash_rt_stability_audit.md` read as "the crashes are fixed" | Its verdict is **`Outcome-2-CONDITIONAL`**, explicitly not signed off: the isolation run has never happened, and there is **no RT-off control run at all** (`rt_evidence.md` has RT-on only). Its most useful finding is the *negative* one — VRAM pressure is conclusively ruled out (`bIsOOM=0` in all six contexts, 66 % headroom even under the worst asset sum). | Read §1 of that file before drawing any conclusion. |
| `audio_execution_plan.md` §2.4 / R1 — `AudioMaxChannels=96` | **RESOLVED 2026-09-26 — the plan is wrong; 32 is correct and is kept.** `WindowsTargetSettings` was read from `Engine/Source` as this file's own "Resolve by" note prescribed. `AudioMaxChannels` is a **simultaneous-voice cap** (`WindowsTargetSettings.h:97`, `AudioMixerTypes.h:73`), consumed into `Settings.MaxChannels` at `AudioMixer.cpp:1262-1264` with `FMax(v,0)` so **0 = uncapped**, and taken as a **minimum** against the global audio quality setting. So 96 is a no-op next to the global `MaxChannels=96`, and it is unrelated to 7.1.4 (a 12-channel *layout*). The plan's own semantics guess was marked `[UNCITED]`; it is now settled against it. Bonus: `AudioMixerMaxChannels=96` (`DefaultEngine.ini:429`) has **zero** consumers in `Engine/Source` and is probably inert. | `AudioMaxChannels_SETTLED.md` (full derivation with all three source citations). |

---

## 4. Where documents contradict each other

### 4.1 `LEVELS_TOWER_HOMEDAWN_SPEC.md` Phase 1 is already done — the spec is behind

The spec's Phase 1 (`:807-809`) reads:

> **1.1** Apply the §4.1 `EGNSceneId` extension. **One** edit, one recompile.
> **1.2** Apply §4.4 BUG-T1/T2/T3 to `GNThreat`. **One** edit, one recompile.
> **1.3** Apply §4.2's navmesh snap to `SpawnThreat()`.

**All three are already in the source.** Verified by reading the current files:

| Spec item | Spec's cited site | Current source | Verdict |
|---|---|---|---|
| 1.1 `EGNSceneId` extension | — | `GNGameTypes.h:24-25` — `TowerNight`, `HomeDawn` present | **done** |
| 1.2 **BUG-T1** — 2D beam test + 900 cm lethal range = death through the floor | `GNThreat.cpp:279-281`, `:287` (`GetSafeNormal2D()` ×2) | `GNThreat.cpp:330` uses `GetSafeNormal()` (3-D) **and** `:341-342` adds `VerticalDelta <= FlashlightVerticalLethalRange` | **done, and better than the spec's fix** — the spec itself warned at `:933` that the naive 2-D→3-D swap is insufficient |
| 1.2 **BUG-T2** — `Retreat` walks 24 m straight off a 5 m deck | `GNThreat.cpp:252-260` | `GNThreat.cpp:272-304` `FindRetreatDestination`: 3-scale ladder `{1.0, 0.5, 0.25}` (`:283`) and a reject-if-it-travelled-too-far test (`:296`) | **done** |
| 1.2 **BUG-T3** — `Stalk` acceptance radius = `AttackDistance * 2.0f` = 440 cm, wider than the deck | `GNThreat.cpp:238` | `GNThreat.cpp:238` now reads `StalkAcceptanceRadius`, a new tunable at `GNThreat.h:54` documented as *"L_TowerNight wants ~120"* | **done** |
| 1.3 navmesh snap on spawn | `GrandpaNightGameMode.cpp:35` | `GrandpaNightGameMode.cpp:38-46` `ProjectPointToNavigation` before `SpawnActor` | **done** |

**So the spec's Phase 1 collapses to "recompile"** — and that recompile has not happened
(`BUILD_REPORT.md:97-138`). Do not re-apply 1.1/1.2/1.3; they are in the file.

⚠ **But:** none of it has been observed in PIE. The spec says so itself at `:934` — *"BUG-T1/2/3
have never been observed in PIE — they are read off the source, not seen."* And its
re-verification step at `:434` (*"RE-VERIFY: 24 bones + 21 skin groups"*) has never run either.

### 4.2 The one place `CLAIMS_LEDGER.md` is now behind `ARCHITECTURE.md`

The ledger's recommended-corrections block says to keep the verdict that `r.NGX.DLSS.*` is
inert. **I am recording that I disagree, and why**, rather than silently omitting it.

- The ledger cites a boot log. The boot log is from **21:35:41**; the plugins landed at
  **22:49-22:50** (`ARCHITECTURE.md` §5.2). A log from before a plugin exists cannot be
  evidence about that plugin's cvars.
- I read the **registration sites** in the installed plugin source (297 files,
  `ARCHITECTURE.md` §5.4 and §8.2). `r.NGX.DLSS.Enable` is registered at
  `Plugins\DLSS\Source\DLSS\Private\DLSSUpscaler.cpp:40-45`. `r.NGX.DLSS.Preset` at `:48`.
  `r.NGX.DLSSRR.Preset` at `:69`. `r.Streamline.DLSSG.Enable` at
  `Plugins\StreamlineCore\Source\StreamlineCore\Private\StreamlineDLSSG.cpp:45-52`. `r.NIS.Enable`
  at `Plugins\NIS\Source\NISBlueprint\Private\NISLibrary.cpp:129`. All live.
- The ledger is **right** on the *old* names — `r.NGX.DLSSAA.Mode`,
  `r.Streamline.DLSS.Enable`, `r.Streamline.DLSSRR.Enable`, `r.Streamline.Reflex.Enable` are
  absent from the new plugin set. They were **replaced**, not merely deferred, which is what
  `DefaultEngine.ini:252-255` already records.
- **The real remaining problem is different and the ledger does not name it:**
  `r.NGX.Enable` and `r.Streamline.UnregisterReflexPlugin` are **`ECVF_ReadOnly`** and the
  project writes both into `[SystemSettings]`, where they cannot take effect
  (`ARCHITECTURE.md` §5.4). Those two lines are the ones that will mislead the next agent.

### 4.3 `SCALABILITY_TIERS.md` §1 wording — pending, from the ledger

The ledger recommends rewording "the engine is SM6-only". Correct statement: **the project**
targets SM6 only via its own `DefaultEngine.ini:15-19`; UE 5.8 still ships an SM5 shader
platform with `bSupportsNanite=false` / `bSupportsRayTracing=false`
(`Engine\Config\Windows\DataDrivenPlatformInfo.ini`, ledger row 17). The ledger also marks
"no config value can change that" as `UNVERIFIED` — no Epic doc was checked. This is a
wording fix, not a state change; the tier tables are unaffected.

### 4.4 `ASSET_LICENSING_DECISION.md` vs `CLAIMS_LEDGER.md` — the ledger wins

`ASSET_LICENSING_DECISION.md` §1 concludes *"free to download and free to ship are the same
thing on Fab"*. The ledger (row 8) finds **three** errors in that reasoning while confirming
the shipping conclusion survives:

1. The two supporting quotes are from the **non-binding summary**, which Fab's own page
   disclaims verbatim: *"This summary of the license terms is for informational purposes only
   and is not legally binding."*
2. *"Both pricing tiers grant the same scope of rights"* is **contradicted by the binding
   EULA** §2(a): Personal tier eligibility is capped at **$100 000 USD gross revenue in the
   last 12 months**, with retrospective top-up owed on request.
3. *"No attribution is owed"* is true for Standard-Licence content **only**. Fab also hosts
   CC-BY content, and §2(c) says of it *"You are not granted a Standard License to such
   Content."*
4. **New constraint neither document had:** §4.c restricts distribution to **object code
   only** with end users prevented from extracting the assets. §6.a forbids combining
   Standard-Licence content with GPL/LGPL or **CC BY-SA** content — which collides with the
   project's *believed* CC BY-NC-SA silero fallback (ledger row 13, `UNVERIFIABLE`).

**Verdict: cite the ledger for the legal reasoning, cite the licensing decision for the
23 per-listing licence strings it actually read.**

### 4.5 `AAA detail plan` vs the live Blender scene

`aaa_detail_execution_plan.md` is dated **15.09 04:16** and its §5 ordering constraint is
still correct and still load-bearing. But its premise — that `GN_Grandpa` at v40 is the
current mesh — is 15 revisions and 3 days stale
(`ARCHITECTURE.md` §6.5). Its eyes-gate section also still routes through `ask-eyes.ps1`,
which is retired (`GRANDPA_VISUAL_QA.md:3-9`).

### 4.6 Three sibling lanes independently found the same broken links I did — including the worst one

Written at 23:47–23:55, concurrently with `ARCHITECTURE.md`. **Every one of my nine
broken/dead-link findings is independently confirmed in at least one of them, at matching
`file:line`.** That is four lanes converging on the same source with the same method, which
is the strongest evidence available without a compiler.

| My finding | Independently confirmed at |
|---|---|
| `TriggerDeath()` has zero callers — **the worst one** | `GAMEPLAY_LOOP.md:742-754`, which calls it *"The most serious defect in the whole loop and it is not on any list"*, shows the same two-hit grep (`GNCharacter.h:111` DECLARED / `GNCharacter.cpp:356` DEFINED) and the same root cause at `GNThreat.cpp:136`; its fix at `:782` is `P->TriggerDeath();` |
| `StalkHearingThreshold` / `ChargeHearingThreshold` dead | `AI_TUNING.md:86` (DEAD list), `:106`, `:108` (*"Sole search hit is the declaration"*), `GAMEPLAY_LOOP.md:263-264`, `DIFFICULTY_MODEL.md:266-267` |
| `CloseProximityDistance` / `NearProximityDistance` dead | `AI_TUNING.md:86`, `:96` (*"exactly one hit each"*), `:131-132`, `DIFFICULTY_MODEL.md:252` |
| `LastNoiseLoudness` write-only, `= 1.0f` at `GNThreat.cpp:164` | `AI_TUNING.md:384`, `:446`, patch at `:522-536`; `GAMEPLAY_LOOP.md:336`; `DIFFICULTY_MODEL.md:254` |
| `MakeNoiseForAI` zero callers | `AI_TUNING.md:796` (*"KEEP, and give it one caller"*), `LEVEL_BUILD_MASTER.md:574`, `DIFFICULTY_MODEL.md:131` |
| `EGNProximity` and `EGNSceneId` zero reads | `AI_TUNING.md:797-798`, `GAMEPLAY_LOOP.md:68` (*"I grepped all 8 source files"*), `:833`, `:839` |
| `EnsureSubtitleWidget()` is an empty stub | `GAMEPLAY_LOOP.md:734`, `:859` |
| `UGNSubtitleWidget` does not exist | `GAMEPLAY_LOOP.md:849-852` — same single forward decl at `GNVoiceSubsystem.h:14` |
| Tower spec Phase 1 already applied in source | `GAMEPLAY_LOOP.md:57` — *"§4.1 'EGNSceneId extension is the one mandatory change' — **DONE**"* |

**Two places where a sibling is better than what I wrote, and I have amended my own files:**

1. **`EnsureSubtitleWidget()` should be DELETED, not implemented.** `GAMEPLAY_LOOP.md:875-876`
   rules option (a): build `WBP_Subtitle` in UMG bound to `GetActiveSubtitle()` +
   `GetSubtitleFade()`, and delete the function. Filling it in means
   `CreateWidget<UGNSubtitleWidget>` plus a new C++ class, re-coupling the subsystem to UMG
   for no gain. I had written "build a subtitle widget class" and that was the worse call —
   `BUILD_ORDER.md` T4.3 is amended.
2. **`CloseProximityDistance` / `NearProximityDistance` should be WIRED, not deleted.**
   `AI_TUNING.md:794-795` rules *"WIRE, do not remove"*, on the grounds that the level spec
   instructs designers to set them, so deleting them makes the spec wrong — and
   `LEVELS_TOWER_HOMEDAWN_SPEC.md:380` independently reaches the same conclusion from the
   other side. I had offered both options; `BUILD_ORDER.md` T3.6 now rules for wiring, with
   the proposed shape at `AI_TUNING.md:854`.
   The same logic applies to `MakeNoiseForAI`: *"KEEP, and give it one caller"*
   (`AI_TUNING.md:796`) — it is a `BlueprintCallable`, so the fix is a Blueprint call, not a
   C++ edit.

**A minor citation divergence, not a disagreement:** `AI_TUNING.md:965` and
`GAMEPLAY_LOOP.md:833` cite `EGNProximity` at `GNGameTypes.h:29-34` and I cite `:30-35`. Same
block — `:29` is the `UENUM` macro, `:30` is the `enum class`, `:35` is the closing brace.
Both are correct; I cite the declaration line, they cite the full block.

---

## 5. Counts

| Metric | Value (23:55 snapshot) |
|---|---|
| `.md` documents in `Research\` | **30** — and it was 22 when this lane started |
| Of those, new or rewritten during this task | **5 new** (`LEVEL_BUILD_MASTER.md`, `DIFFICULTY_MODEL.md`, plus my 3), **3 grown 1.5–3.5×** (`LORE.md`, `GAMEPLAY_LOOP.md`, `AI_TUNING.md`) |
| Marked `proposal` (nothing built from it yet) | **12** |
| Marked `stale` | **3** (`nvidia_stack_execution_plan.md`, `rt_evidence.md` §7, `hdr_execution_plan.md` header) |
| Marked `superseded` | **3** (`rtx_kit_ue58_adoption_map.md` §3, `aaa_model_detail.md`, one stale rec inside `CLAIMS_LEDGER.md`) |
| Marked `retired` | **1** (`local_vlm_for_image_qa.md`, as the gate) |
| Documents with a **known internal error** | **5** (§3 table) |
| Broken/unwired code links found and re-verified | **9** in C++ (`ARCHITECTURE.md` §4), **independently corroborated by 3 other lanes** (§4.6) |
| Non-markdown files | 47 `.png`, 3 evidence files (`.actors_raw.txt`, `.cvar_results.txt`, 2 MCP dumps) |
| `CLAIMS_LEDGER.md` | 18 verdict rows, 9 standing facts, 4 "claims that were wrong" |
| Crash bundles on disk | 6 (`Saved\Crashes\`), 2 `GPUCrash` still undiagnosed |
| Lane collisions avoided | The 4 lanes writing 23:47-23:55 all converged on the same 9 defects from different directions — which is the argument for this index existing |

---

## 6. `UNVERIFIED` register for this index

| Claim | Status | Why |
|---|---|---|
| `.md` count "30" | **snapshot, already known to drift** | It was 22 at 23:4x and 30 at 23:55. **Re-run `Get-ChildItem Research -Filter *.md` before citing it.** Byte counts for `LORE.md`, `GAMEPLAY_LOOP.md` and `AI_TUNING.md` are certainly stale again by now. |
| Document *internal* quality | **not assessed** | I read the first ~8-16 lines of each for scope plus grep hits on specific claims. I did **not** read `megascans_asset_list.md` (85 KB), `LEVELS_TOWER_HOMEDAWN_SPEC.md` (120 KB), `GAMEPLAY_LOOP.md` (123 KB), `LORE.md` (155 KB) or `LEVEL_BUILD_MASTER.md` (70 KB) end to end. Their listed status is about **currency**, not correctness. |
| `LEVEL_BUILD_MASTER.md` vs `LEVELS_TOWER_HOMEDAWN_SPEC.md` | **relationship read from headers only** | `LEVEL_BUILD_MASTER.md:8-16` says it is *"a construction plan, not a design document"* and routes zone detail to the spec. I have not read it, so I cannot say whether it contradicts the spec or merely indexes it. Treat the spec as the design authority and the master as the execution order. |
| Whether `L_ParkNight`'s world-origin sector is greybox or built park | **UNRESOLVED — and it is LO's call** | See §3 row 1. I have no on-disk artifact dated after 25.09 20:01 that settles it. Both readings are in circulation and I am not going to pick one from a ten-day-old roster file. |
| Whether the 25.09 source snapshot compiles | **`UNVERIFIED`** | No UBT run. |
| Whether `GPUCrash` root cause is found | **`UNVERIFIED`** | `.nv-gpudmp` never opened. |
