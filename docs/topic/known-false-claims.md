# Known false claims and retractions

> Moved out of `AGENTS.md` 2026-09-28.
>
> **This project's value is that it marks `UNVERIFIED` things as `UNVERIFIED` and records
> retracted claims rather than deleting them.** A retraction silently deleted is a lie waiting
> to be re-believed by the next agent that greps the repo. **Every entry below is preserved as a
> retraction, with the evidence that killed it.**
>
> **Read this before citing anything that sounds authoritative.**
> Format: ~~struck-through claim~~ → **verdict** → **evidence** → what replaced it.

---

## 1. 🚀 The "max 2 subagents" rule

~~"Do not run more than 2 agents in parallel (LO's rule)."~~
**→ SUPERSEDED 2026-09-26, then restated 2026-09-28 as permanent.**
**"Run 8 agents in parallel every wave."** Serialisation survives **only** for repeated provider
failures (429 / empty cold-start). Current text: `AGENTS.md` §2.1.
**Why it is written so precisely now:** the vague "8 in one turn" wording produced two real
data-loss events — two agents concurrently editing `GNCharacter.*` and
`GrandpaNightGameMode.*`, and a PowerShell batch edit collapsing a nested array and destroying
two test files. Single-owner file paths, one editor lane, build-green gating and the
no-abandoned-lane rule exist to make the concurrency safe.

## 2. 🧭 The navmesh rule — wrong three ways, and the fix was in a config that does not exist

~~"Every `RecastNavMesh` in this project carries explicit `AgentRadius 35` and `AgentHeight 190`
**serialised on the actor**, and is re-baked after any art pass."~~
**→ RETRACTED 2026-09-28. The rule was wrong in three independent ways, and following it would
have produced a silent no-op that reads exactly like a fix.**

| The claim | Why it is false |
|---|---|
| the live value was 190 | **It was 144.** Height 144, radius 35 |
| the values were "explicit … serialised on the actor" | **144 is the engine constructor default, so no agent value was ever serialised at all.** `Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27` — `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`, the default-argument pair of `FNavDataConfig` (`NavigationTypes.h:540` in UE 5.9) |
| 35/190 were the right numbers | **The correct authored value is 44/196 at HEAD** (44/192 when this row was written), matched to the threat's collision capsule — `GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)` → 44 r / 196 h; commit `fabf85f`. ⛔ `GNThreat.cpp:44` and the 192 were both stale |

**And the location the fix was aimed at is a config property that does not exist.**

> ⛔ **`ARecastNavMesh` has no `SupportedAgents` property at all.** Writing one there produces
> **two lines of silent no-op that read like a fix.** The only nearby `SupportedAgents` is on
> **`ANavMeshBoundsVolume`** (`NavMeshBoundsVolume.h:22`) and it is a **`FNavAgentSelector` — an
> agent-*index selector***, meaning *which* supported agent the volume applies to, not what its
> radius is. A different thing, and an easy one to mistake for the right one.
>
> The **correct** location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents` —
> `UNavigationSystemV1::SupportedAgents`, a `TArray<FNavDataConfig>` (`NavigationSystem.h:423`
> in UE 5.9), which is what Project Settings › Navigation System › Supported Agents edits.
>
> **And the engine says it outright.** `RecastNavMesh.cpp:4782` in UE 5.9 (cited as `:4246` when
> this entry was written), verbatim:
> *"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project
> Settings > NavigationSystem > SupportedAgents to change AgentRadius."*
> The comment above it (`:4776-4781`) gives the reason: a navmesh built on a hand-edited
> `AgentRadius` **is discarded during registration with the navigation system.** So the old rule
> could not have worked even if it had been executed — the value set on the actor does not
> survive.

**Replacement rule:** `AGENTS.md` §2.4 · derivation: [`ai-and-npc.md`](ai-and-npc.md) §2.
✅ **The follow-up landed 2026-09-29 and is still in force at HEAD**: the values are authored in
`NavigationSystemV1 > SupportedAgents` — `Config/DefaultEngine.ini:935` `!SupportedAgents=ClearArray`
then `:936` `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000 …)`. A 5.8-era
park bake receipt exists (`agent radius 44.0`); ⚠ **no 5.9 runtime bake has been measured**, so
the live value on the new engine is `UNVERIFIED`. `BUILD_REPORT.md` §0.13.9 item 4.

## 3. 📷 The sky and factory brightness figures — measurement artifacts, not defects

~~"The park sky is **86.7-89% pure black** looking up."~~ → **NOT A DEFECT. Unadapted.**
~~"Park centre luminance 0.17-0.19, ~40% pure-black pixels."~~ → **NOT A DEFECT. Unadapted.**
~~"The factory interior is **~95% black** at eye level."~~ → **same artifact, almost certainly.**
~~A 45/15 lux boost applied while chasing those numbers~~ → **reverted.**

**Cause:** `r.DefaultFeature.AutoExposure` is ON by default; both levels' `PostProcessVolume_0`
is `bUnbound: true` but overrides nothing tonal, so the eye adapts at runtime.
`CaptureViewport` renders **one instantaneous frame**, and the first frames after a camera move
render the **previous** adaptation state.

**Measured proof** (L_ParkNight, identical camera pose, eye level): authored at 7 lux settled
and boosted at 15 lux settled are **visually indistinguishable** — 2 336 564 B vs 2 393 672 B.
**The park lighting was never broken.** A 6.4× intensity change (7 → 45 lux) was needed to make
the unadapted frame look blown out, which is the eye sitting at the old adaptation point.

**Rule:** hold the camera still → sleep ≥10 s or take 3+ captures → **use the last** → only then
read brightness. **Cheap settle check:** capture one pose three times and compare byte sizes; if
they differ materially, exposure is still moving.

Full table and A/B: [`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md).
Do not restate the false numbers in any document.

## 4. 🔌 The transform contract — omitted fields are IDENTITY

~~"`set_actor_transform` with only a scale is a scale-only change."~~
**→ RETRACTED 2026-09-28.**

~~**Omitted fields are treated as IDENTITY, not as "no change."**~~ A scale-only call **silently
zeroed 27 factory actors** — location (0,0,0), rotation 0 — and returned success. Nothing in the
log said otherwise.

> ⛔ **MECHANISM CORRECTED AT HEAD 2026-12-07 — the rule survives, the explanation does not.**
> On UE 5.9 an omitted field is seeded from the **declared C++ default**, not from identity:
> `PyWrapperStruct.cpp:641` `PyGenUtil::ApplyParamDefaults(...)`, with the defaults imported at
> `PyGenUtil.cpp:1514-1520`; `MakeTransform`'s `Scale` default is `FVector(1,1,1)`
> (`KismetMathLibrary.h:3945`). **An omitted scale therefore cannot become `(0,0,0)`, and the
> 27-actor zeroing is `UNEXPLAINED`** — do not cite this mechanism as its cause. **The
> operational rule is unchanged and still sound: always send the complete transform.**

> ⛔ **INCIDENT EVIDENCE PASS — 2026-10-07, committed `a2c685c` (2026-10-08). The `UNEXPLAINED`
> above is superseded, and in the direction that is easy to miss: there is ZERO evidence that any
> zeroing happened.** The earliest record of the number is `2857d31` (2026-09-28 03:36,
> `BUILD_REPORT.md` §0.13.2) and it reads **"27 factory actors set to scale 1"** — marked
> `UNVERIFIED` **at birth** by the very sentence that recorded it, because every MCP dispatch went
> through `ProgrammaticToolset.execute_tool_script`, whose arguments are never written to the log.
> Scale 1 is this project's own **correct** factory value (`docs/topic/levels-and-art.md:45`,
> re-read this session; the investigation's `:39` is now a stale pointer), so as written the
> sentence describes the rule being **applied**, not violated. **"Zeroed" and its mechanism
> entered six hours later in `b010e56`** (09:23 the same day), and the two texts contradict each
> other about *which* field was affected — `tooling-contracts.md` §2.1 says "locations and
> rotations", `AGENTS.md` implies scale — which is impossible under their own definition of
> identity (scale's identity is **1**). The investigation's corpus-wide scale-zero search returns
> **0 hits** with controls of **19** and **47**; no census of the 27 actors exists, and the only
> factory census carrying per-actor scale predates the report by three weeks and contains **0**
> zero scales. No log from the incident day survives, and even one that had would carry no MCP
> arguments. **Disposition: `UNEXPLAINED` and unrecoverable from what survives — do not supply a
> cause.** The surviving half is unchanged: omitted fields are **not** identity (an omitted field
> is seeded from the **declared C++ default**, per the correction above), and
> **`set_actor_transform` is refuted as the cause** — its signature is `(actor, xform, worldspace)`
> and it has no per-component field to omit. ⚠ The rule itself must not be deleted: its
> engine-confirmed form is about an omitted **argument**, not an omitted transform field —
> `SetActorScale3D(FVector NewScale3D)` has no C++ default (`Actor.h:1706`, re-read in UE 5.9 this
> session). Full derivation: `Research/investigate_27_actor_zeroing_2026-10-07.md` §1-§3, §5-§6;
> commit `a2c685c`.

**Rule: always send the complete transform.** Read the current transform, change the one field
you mean, send all of it back. Detail: [`tooling-contracts.md`](tooling-contracts.md) §2.1.

## 5. 🎮 "PIE writes are refused"

~~"`ActorTools.set_actor_transform` returns failure against PIE actors — PIE writes are refused."~~
**→ RETRACTED.** `set_actor_transform` against
`…UEDPIE_0_L_ParkNight…GNCharacter_0` returns `true` and the pawn actually moves. That single
correction is what made it possible to stage a real proximity kill and get the antagonist to
speak **without** solving synthetic key input into the PIE window.
`Research/CLAIMS_LEDGER.md:1876-1881`.

**Related, and now retracted in turn:** the companion claim that PIE had **never run** is itself
false — 7 PIE markers, one full six-hour night, 28.09 10:22. See §12.

## 6. 🖥 "DLSS is dead / the DLSS cvars are inert dummies"

~~"`r.NGX.DLSS.Enable` … **inert dummies** — there is no DLSS plugin, the whole DLSS contour is
dead."~~ **→ RETRACTED 2026-09-27.**

**The plugin is installed** (`E:\GNight\Plugins\DLSS`, `log:2750` `PluginBaseDir
E:/GNight/Plugins/DLSS`, `:2764` `nvngx_dlss.dll found`, package recorded in
`DefaultEngine.ini:372` as `2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip` with a SHA256; worktree,
the old `:308-311` are `r.GPUCrashDebugging` / `vr.*`). SR and
RR are active (`log:543`, `:650-654`, `:2813`, `:3643`).

**Why the original claim was wrong — a timestamp error smeared across nine lines in four docs:**
the NVIDIA plugins were installed 25.09 at **22:49-22:50**, and the boot log it cited is from
**21:35:41**, i.e. **74 minutes before** the install (`Research/ARCHITECTURE.md:721-726`).

**Second error, also retracted:** "the plugin lives behind a `developer.nvidia.com/dlss-plugin`
login gate, and the NVIDIA/DLSS-* GitHub repos 404." **False** — the plugin lives in
`E:\GNight\Plugins\` and **no NVIDIA account was required**.

Current verdict: [`rendering-and-dlss.md`](rendering-and-dlss.md) §2.

## 7. 🧪 "`deferred - dummy variable created` means a dead cvar"

~~"Anything matching `deferred - dummy variable created` is dead."~~ **→ RETRACTED 2026-09-27.**

The line literally means *"the write is deferred"*: the value and its `SetBy` priority are held
by a dummy and transferred when the cvar registers (`ConsoleManager.cpp:3326-3346`). A plugin
cvar is not registered until its module loads, which happens **after** the `[SystemSettings]`
pass — so **every** plugin cvar in this project logged `deferred` and then worked.

**The project's own proof, from the same boot log:** `t.Streamline.Reflex.Enable` logs
`deferred` at `log:659-660`, and `log:2842` proves Reflex then enabled.

**The converse matters too:** `Set CVar` is written **only on change**
(`ConfigUtilities.cpp:388`), so a cvar already at its target is not logged at all.
**A boot log cannot establish a cvar's state in either direction.** The only correct method is
`SearchCVars <name>` in the editor console.

> ⚠ **This retracted rule is still asserted as live guidance in a Research file that the
> documentation line cannot edit:** `Research/SCALABILITY_TIERS.md:279-282`. **When reading that
> file, treat line :282 as refuted.** The correct version is at
> `Research/SCALABILITY_AUDIT.md:98,200`.

## 8. 🎛 "The RT cvars are dead" — inverted, they are off at boot

~~"RT shadows / VSM / MegaLights are dead cvars."~~ **→ RETRACTED — the diagnosis was exactly
backwards.**

Their master cvars have a **C++ default of `0`** and their ini lines were **removed on 26.09**.
The correct conclusion is **"correct value, simply off at boot, and switchable only from the
settings class"** — not "dead cvar". `rtx_kit_ue58_adoption_map.md:307-322`.

Side effect of the removal: the VSM **page budget is already 4096** (`log:964`) — the project
pays for what does not run. And `rt_evidence.md:80`, which recorded `r.RayTracing.Shadows=1` as
live on 15.09, is stale — it predates the line removal.
✅ **CORRECTED 2026-12-07:** `DefaultDeviceProfiles.ini:278-280` does **not** claim VSM is in the
`sg.*` groups — it says per-tier VSM cost is `r.Shadow.Virtual.Enable` in the `[ShadowQuality@N]`
groups (0x02), which the menu outranks normally. The "claims … false, grep gives 0 matches"
sentence described a version of the file that no longer exists. The `sg.*` grouping is not
mentioned anywhere in `DefaultDeviceProfiles.ini`; the VSM cost lever it does name is
`r.Shadow.Virtual.Enable`.

## 9. 🗺 "The whole level is a greybox" / "the levels are built, not greybox"

~~"The **entire** level is a greybox, proven by screenshot."~~ (26.09, via `park_native.png`)
~~"Levels are built, not greybox."~~ (later)
**→ BOTH RETRACTED 2026-09-27. The verdict is now `UNVERIFIED` IN BOTH DIRECTIONS.**

The supporting evidence decayed on both sides:
- `Research/.actors_raw.txt` is dated **15.09** — twelve days older than the last map save.
  `Research/RESEARCH_INDEX.md:120` independently marks it **"Wrong."**
- `park_native.png` (26.09) is **20 hours older** than every subsequent change: 5 park meshes,
  20 Poly Haven props, 3 ambientCG material sets, the ground material applied, the scale fix.
  It remains true **for 26.09** and says nothing about the current state. It exists on disk
  (verified 27.09) but was **never opened**, so the checkerboard floor and the engine
  placeholder list in it are neither confirmed nor refuted.

**Close it in two cheap steps:** (1) open `_staging/shots/park_scale100.png` and `park_D_sky.png`
with your eyes; (2) a fresh actor roster with `list_actors` via MCP `:8000` **after** a fresh
save of `L_ParkNight`.

**"Goal 4 (4 levels, no greybox) is NOT met"** remains true — but for a different reason: **two
of the four levels do not exist**, not because the other two are greyboxes.

## 10. 🗺 "There is a stray duplicate map at `Content/L_ParkNight.umap`"

~~"`Content/L_ParkNight.umap` (41 103 B, 13.09) is a stray duplicate of the working map."~~
**→ FACT REFUTED 2026-09-27.**

Recursive search `Content\**\*.umap` gives **exactly 2 files**, both under `GrandpaNight\Maps\`.
**There is no `.umap` in the root `Content\` at all** — the file has presumably already been
deleted. **Nothing needs removing; the question is closed.**

**Worth recording as a process failure:** the non-existent file was "independently confirmed" in
`Research/DOCS_TRUTH_AUDIT.md:43,67,194` — three places. **Confirming a claim by re-reading the
document that made it is not verification.**

## 11. 📦 "Content holds 13 / 62 `.uasset`"

**→ SUPERSEDED 2026-09-27: it holds 72**, of which `Content/Art/Factory/` contributes **10
meshes** plus `defaultMat`. Breakdown in [`levels-and-art.md`](levels-and-art.md) §2.
**Zero of them are audio, and that has not changed.**

> ⚠ **The last sentence is superseded 2026-09-29.** `Content/` now holds **278** `.uasset`, of
> which **61 are audio**: `Content\Audio\SFX\` **49** + `Content\Audio\Music\` **12** (plus a
> `Content\Audio_Lossy\` mirror of the same 61). **Read §15 before citing either number.**

## 12. 🎮 "It fails in PIE" / "PIE has never been run"

~~Across **all 12 `.log` files**, a 6-marker sweep (`PIE:`, `PlayInEditor`, `LogPlayLevel`,
`RunUnderOneProcess`, `bIsRunningPIE`, `PIEInstance`) returns **hits = 0** — including the
17-hour session and the current one. **PIE has never run on this machine.**~~
**→ RETRACTED 2026-09-29. PIE ran, and a complete night survived. The sweep was not wrong — it
was run against a file set that did not yet contain the log that proves it.**

`Saved\Logs\` now holds **13** `.log` files, not 12. The thirteenth,
`NightWithGrandpa_2.log`, is the one carrying the run. Seven markers, all in that file, **0 in
the other twelve**:

> 🚨 **CITATION ANCHOR RETIRED 2026-09-29, LATE. The line numbers below are still correct; the
> FILENAME IS NOT.** `NightWithGrandpa_2.log` has since **rotated** — it now opens
> `Log file open, 09/29/26 07:55:53`, is 3 211 lines, and returns **0** matches for
> `[GNLog] chase` and **0** for `threat move request`. `:3335`, `:3342`, `:3373` and `:3402` in
> that file are now **empty lines**. The run survives in
> **`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`** (10 424 lines, opens
> `09/28/26 13:58:40`), at the **identical line numbers** — verified by re-reading each one this
> session. `Saved\Logs\` holds **14** `.log` files today. See **§30**.

| Line | Log text (trimmed) |
|---|---|
| `:3249` | `LogPlayLevel: PIE: StaticDuplicateObject took: (0.017606s)` |
| `:3250` | `LogPlayLevel: PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to …/UEDPIE_0_L_ParkNight` |
| `:3254` | `LogPlayLevel: PIE: World Init took: (0.006417s)` |
| `:3305-3306` | `PIE:` runtime lines (frame counter) |
| `:3405` | `LogPlayLevel: Display: Shutting down PIE online subsystems` |
| `:3413` | `LogPlayLevel: Display: Destroying online subsystem :Context_1` |

**The session is a complete, successful night — 10:22.55 → 10:31.53:**

> `[NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373]`
> `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004
> elapsed_s=360.214 event=OnNightSurvived`

Two more things the same run proves, both of which other entries had declared impossible:

- `[NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252]` `[GNLog] director up: registry=61
  clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3,
  spatial=1, path=E:/GNight/`
  — the **audio director came up inside PIE** with 61 clips. See §15.
  *(`:3252`, not `:3251` — `:3251` is an unrelated `LogUObjectHash: Compacting FUObjectHashTables`
  line. Corrected 2026-09-29; the line is also quoted in full here, the earlier citations
  truncated it at `spatial=1`.)*
- `[NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304]` `[GNLog] threat anim play
  'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1
  live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` — **Grandpa's animation plays.** See §26.

**What replaces it.** The runtime-only suspects this entry listed (`IsValid` on a component,
`HasActorBegendPlay`, CDO-vs-instance, editor-only delegate binding) are **now evaluable and
several are already refuted** — see §26. `Research/threat_anim_diagnosis_2026-09-28.md` §2
supplied the "never-PIE" reading this entry now retracts.

**Why it is worth an entry rather than a deletion:** the sweep pattern was never at fault. It
returned 0 because the run had not happened yet, and the honest 2026-09-28 conclusion ("we
cannot evaluate this from disk") read exactly like a finding. **A null result measured against
an incomplete file set is indistinguishable from a real null** — see standing rule 11.

> ⚠ **The `AnimationData.AnimToPlay` note carried over from the original entry was correct, and
> stays correct.** `PlayAnimation`
> never writes that legacy struct in 5.8, so the field reads `None` on a *working* animation.
> `:3304` is the proof: `live=` — read from the `UAnimSingleNodeInstance` — is populated. The
> probe is dead in both directions and must never be cited as evidence of anything.
>
> **Not on disk, so not cited as evidence:** the line
> `audio director up director='GNAudioDirector_0' resolve=GetGameInstance->GetSubsystem (NOT
> GEngine->GetWorldContexts()[0])` does **not** appear in any of the 13 current logs — a sweep for
> `audio director` and `GetGameInstance` returns 0. *(The count **13 is stale — 14 today**, and the
> file set has turned over since; see §30. The `0` stands for the set that was swept, not for
> all time.)* The `:3252` line above carries the same
> conclusion from a line that is verifiably present. **Marked `UNVERIFIED`; do not quote the
> resolve line as a log citation.** The quoted text is a **live format string** at
> `GrandpaNightGameMode.cpp:1004` (worktree; `:196` is a blank comment line, `:982` at HEAD),
> not a log observation — the binary *could* emit it, but never
> did in any retained session. `Saved\Logs\` is also actively rotating — a
> `…-2026.09.28-23.14.04.log` quoted by
> `Research/bpthreat_anim_2026-09-29.md` §6.3 no longer exists on disk.

## 13. ⛔ The 30 m factory floor gap — refuted, and acting on it would have created one

~~"`L_FactoryNight` has a roughly 30 m missing perimeter band: the walls sit at `x/y = ±6000`
while the ground plane spans only about `±3000`."~~
**→ REFUTED. Acting on it would have created a real hole in the floor.**

Measured, not assumed:
- floor = `StaticMeshActor_10`, mesh `/Engine/BasicShapes/Plane`, actor scale `(120, 120, 1)`
- `get_bounds` on `Plane` returns `min(-50,-50,0) / max(50,50,0)` — the base mesh is
  **100 × 100 cm, i.e. ±50**, not ±100
- 100 cm × 120 = **12 000 cm, so the floor spans ±6 000** — exactly meeting the four walls
  (`StaticMeshActor_11..14`, Cubes at ±6 000)

The error was reading the wall positions correctly but forgetting the actor scale entirely.
**Lesson: an inherited claim about geometry is a hypothesis, not a fact — read the bounds before
editing the level.** `Research/CLAIMS_LEDGER.md:1891-1906`.

> ⚠ **⚠ UNRESOLVED CONTRADICTION, reported not resolved.** A similar "~30 m uncovered perimeter"
> claim appears in `BUILD_REPORT.md` §0.8 and is still carried as an open defect in
> `README.md` §1.3 outcome 4. **The two entries were never reconciled.** One of them is the
> false claim refuted above; the other may be a different measurement. **This documentation pass
> did not resolve which**, and the `BUILD_REPORT.md` §0.8 item was left in place rather than
> deleted on a guess. Close it by re-measuring on the current build.

## 14. 🔊 "7.1.4 needs configuring" / "it is a target, unconfigured"

**→ RETRACTED as a goal, 2026-09-27. 7.1.4 is *impossible*, not unconfigured.**

`Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` — `SPEAKER_Count = 8`, and the
enum contains **no height speaker at all**. Twelve channels cannot be represented by any plugin,
because there is nothing to represent them in. Not "hard", not "needs a plugin" — the enum has
eight members. See [`audio-and-music.md`](audio-and-music.md) §1.

> ✅ **RE-CONFIRMED 10-01, and a near-miss next to it is now named.** The speaker ceiling stands
> and is re-derived in this file's own config comment at `DefaultEngine.ini:612-613`.
>
> ⛔ **The config comment this note used to quote has since been REWRITTEN to retract itself —
> dated correction 2026-12-07.** The old `Config\DefaultEngine.ini:618-620` read: *"MaxChannels=96
> was aspirational and unroutable. **8 is the real ceiling and is also what `SPEAKER_Count` gives
> us, so the two now agree instead of lying.**"* followed by
> `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`. **That text is gone.** The worktree
> config now says the opposite in its own comment: `:616` reads *"THE TWO 8s ARE UNRELATED, AND
> SAYING THEY 'AGREE' WAS THE BUG"*, and `:620` reads *"comment that used to sit here ('8 is the
> real ceiling…')"*. The live `QualityLevels` line is
> `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` at **`:649`**, and the platform
> value is `AudioMaxChannels=32` at **`:22`**.
>
> **The principle that made the old comment dangerous still stands, and is now the config's own
> wording:** `AudioMaxChannels` / `FAudioPlatformSettings::MaxChannels` is a **concurrent voice
> limit** — how many sounds may be live at once — **not a speaker-layout count.** The layout
> ceiling is `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`), and the two are unrelated quantities
> that happen to share a number. The `MaxChannels` inside a `QualityLevels` entry is a voice cap
> too (`FAudioQualitySettings`, `AudioSettings.h:89-90`).
>
> **So "fix `AudioMaxChannels=8`" is a misunderstanding and must not be applied.**
> `Research\web_verify_wave_2026-09-30.md:38`, `:40`, `:156` (3 independent sources).
> `Config/**` is not this file's to edit — **reported, not changed.**
>
> **Lesson:** two settings that hold the same number are not the same setting, and a comment
> asserting that they "agree" can make a coincidence load-bearing for a year. See §24.

## 15. 🔊 "Audio assets are in the project and simply not imported"

~~"49 SFX and 4 masters are in the project, waiting to be imported."~~
**→ SUPERSEDED — the framing understates the gap.**

**Nothing is imported, and the C++ makes zero sound-playback calls.** A grep for
`PlaySoundAtLocation|PlaySound2D|USoundBase` over `Source\GrandpaNight\*.cpp` and
`Source\GrandpaNight\Character\*.cpp` returns **0 matches**. The only audio the engine can emit
today is the voice pack, via `GNVoiceSubsystem::PlayVoiceLine` (`GNVoiceSubsystem.cpp:541` in the
worktree; `:487` is a manifest-log comment), and
only **4 of 22** voice lines have a hard-coded trigger (`GNThreat.cpp:1562,1567,1573,1578`,
dispatched at `:1590`; the old `:371,376,382,387` are folded-log lines).

**So the 61 non-voice files are unreachable from the engine, and 18 of the 22 voice lines are
unreachable too.** Import is not the blocker; **wiring is.**
`Research/audio_coverage_gap_2026-09-28.md` §0.

> ⚠ **"Nothing is imported" is superseded 2026-09-29 — the count and the wiring are both wrong
> now.** `Content\Audio\SFX\` **49** + `Content\Audio\Music\` **12** = **61** audio `.uasset` are
> on disk, and the director came up **inside PIE** with all 61:
> `[NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252]` `[GNLog] director up: registry=61
> clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3,
> spatial=1, path=E:/GNight/`.
> *(`:3252`, corrected 2026-09-29; the earlier `:3251` citation landed on an unrelated
> `LogUObjectHash` line. Filename corrected again 2026-09-29 — see §30.)* The registry count
> matching the folder count is the receipt. **What remains open is not import and not registry
> resolution but per-beat playback** — the same session logs
> `BEAT HourMark … skipped reason=no-UGNAudioDirector` at
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3331,3336,3338,3343,3360,3371,3374`,
> so the beats are not reaching the director. **That gap is a fresh one, and this entry does not
> close it.** See §12 for the run.

> 🚨 **THE PARAGRAPH ABOVE IS NOW SUPERSEDED AGAIN, 2026-09-29 (late), BY A LIVE PIE RUN.**
> The `no-UGNAudioDirector` gap **is closed — the beats now fire, the beds start, and the VOICE
> LINES PLAY.** Do not read it as an open defect. Measured on
> `Saved\Logs\NightWithGrandpa.log` this session:
>
> | Line | Text |
> |---|---|
> | `:3934` | `[GNLog] music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1` |
> | `:3939` | `[GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1` |
> | `:3949` | `[GNLog] music bed clip='MUS_Chase_2' gain_db=-8.00 fade=4.00 ear=0 started=1` |
> | `:3952` | `[GNLog] BEAT name=ChaseTwoStart gdd=GDD.md:174 music=MUS_Chase_2@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1` |
> | `:3970` | `[GNLog] BEAT name=DawnWin gdd=GDD.md:53 music=none stinger=STG_Win_Dawn@-3.0dB sfx=none voice=none played=1` |
>
> `played=1` on a beat that carries a `voice=` id is the receipt that **`GNVoiceSubsystem` produces
> audible output** — the subsystem this file's §15 called the only audio the engine could emit,
> and the one `AGENTS.md` §4 said had "never produced audio". **The 9 `no-UGNAudioDirector` hits
> in the 28.09 log are the only ones in `Saved\Logs\`; the live log has 0.**
> ⚠ **`played=0` is not a failure.** The `HourMark` beat logs `played=0` at
> `NightWithGrandpa.log:3930,3943,3945,3957,3960,3965` because that beat has
> `music=none stinger=none sfx=none-no-clock-tick-asset voice=none` — there is no asset assigned
> to it, and the beat is logging its own emptiness honestly. Read the payload before reading
> `played=0`.

## 16. 🔊 "The Music lane is pending" / `Audio/Voice_Upgrade/` is mid-flight

~~"`E:\GNight\Audio\Voice_Upgrade\` may be mid-flight."~~
**→ RETRACTED 2026-09-28. The directory does not exist at all.** Not empty, not partial — the
directory is not on disk, and no `.tools` script references it. **Status: absent, not mid-flight.**
Every evaluation of that lane must be re-run from zero.

Separately, the **music** lane *is* done: 12 of 12 cues rendered and format-verified with
ACE-Step 1.5 (MIT), `Research/music_generation_2026-09-28.md`. **Musical quality is `UNVERIFIED` —
nobody has listened.**

## 17. 🎨 "Grandpa still has to be exported and imported"

~~"Remaining: get Grandpa to export."~~ **→ RETRACTED. It was already done, 14.09 23:04.**

`GN_Grandpa.uasset` (77 400 936 B), skeleton, PhysicsAsset, 4 AnimSequences, 3 materials,
`antag_face_4k`, `antag_eye_mask_4k` — all in `Content/GN_Character/`. Blueprint `BP_Threat`
on 25.09. Old docs asserted the opposite; the actual remaining work is **PIE playback**.

Also retracted in the same area: **the current Blender scene is `GN_Endo_v44.blend`, not v40**
(`ARCHITECTURE.md:552` was already calling v43 LIVE on 25.09 23:41, and v44 is newer than both).
⛔ **`Art\GN_Grandpa.blend` and `GN_Endo_v5.blend` DO NOT EXIST** — do not cite either as a file.

## 18. 👁 "`viewport_v7` is the next frame for the gate"

**→ RETRACTED. It hung in `AGENTS.md` for twelve days.** v7 is dated **2026-09-14 07:21**, and
the render family moved far past it: `endo_v30_*` 10:52 → `joined_*` 20:21 → `joined2_*` 21:10
→ `jaw_*` 22:39 → `jaw5_*` **23:13**. **v7 is the start of the chain, not the end.** The owed
verdict is on `jaw5_*`.

Related: the first qwen3-vl look at v5 returned garbage because it was an **unframed viewport**,
not because the scene was bad. **Before any render goes on trial: `view_selected` + MATERIAL
shading.**

## 19. 📉 "This is not a git repository — just a working directory"

**→ RETRACTED 2026-09-28. `E:\GNight` IS a git repository**, and its `.gitignore` documents its
own purpose in its header: recovery of authored work — C++, config, cooked content, docs and
the scripts that generated the content. Not an archive of every byte; everything excluded is
either regenerable by a command in the repo or downloadable from a source the docs already
record. **"If you add a path, put the reason next to it. 'Excluded' is a claim that someone can
reconstruct it; without a reason it is just data loss."** Full inventory:
[`build-and-toolchain.md`](build-and-toolchain.md) §4.

## 20. 📄 "The docs said 5.8.2 and the launcher update was never propagated"

~~"Every doc said 5.8.2 and none was updated after the 2026-09-20 launcher upgrade."~~
**→ PARTIALLY RETRACTED 2026-09-27.** The tail of the claim is false: all three were brought to
**5.8.3** on 25.09 (`README.md:13`, `GDD.md:5`, `BUILD_REPORT.md:1`, `:20`).

**What remains true:** 5.8.2 / CL 56702186 describes the *previous* engine, and
`Research/hdr_execution_plan.md:15` still records it. **Do not write "5.8.2".**

## 21. 📄 "PythonScriptPlugin and ChaosClothAsset are missing"

~~"`PythonScriptPlugin` is absent from the `.uproject`; the harness's `exit 3` proves it."~~
~~"`ChaosClothAsset` is absent from the build."~~ **→ BOTH REFUTED — they are mounted
transitively, and the `exit 3` is a bug in our own check.**

`PythonScriptPlugin` is enabled through the non-optional chain
`ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin`, so **a grep of the `.uproject`
text cannot see it**. It mounts at `log:203` and its modules load at `log:424`
(`PythonScriptPluginPreload`) and `log:1802`. `ChaosClothAsset` arrives via
`MovieRenderPipeline`.

**The only genuinely absent plugin is `ChaosClothAssetDataflowNodes`** (and `MeshResizing` with
it), and the risk table says its effect is **NIL** — all three modules are already in the build.
`_staging/build/UPROJECT_PATCH.md:23-64`, `:61-64` (the check asks the ini, not the engine),
`:79-109`, `:671-676`, risk table `:603`.

## 22. 📄 "The OBJ smoothing-group warning is live on every import"

**→ IN DOUBT — the cited evidence does not support it. Not retracted, because no OBJ import
ran to close it.**

Two independent problems:
1. The message comes from `CheckSmoothingInfo`, whose **only two callers are FBX-SDK paths**
   (`FbxStaticMeshImport.cpp:1737`, `FbxSkeletalMeshImport.cpp:1801`), and
   `Generic_Mesh_NoSmoothingGroup` occurs in **exactly one place in the engine**,
   `FbxMainImport.cpp:3253`. **UE 5.8 has no `ObjFactory` at all** — OBJ goes through
   `UInterchangeOBJTranslator`, which contains **zero** smoothing handling.
2. The cited log lines are **not in `NightWithGrandpa.log` at all** — they are in
   `NightWithGrandpa-backup-2026.09.27-08.16.32.log`, and every one is prefixed **`FBXImport:`**
   and reads *"В этой сцене **FBX** не найдена информация группы сглаживания"*.

⚠ **No OBJ import ran in that session, so this is doubt, not closure.** Write `s 1` anyway as
insurance; the success criterion is **"5 meshes reimported and actors point at `_v3`"**, not
"fewer warnings". `INGEST.md:380-410`, `:525`.

## 23. 📄 "`gc.AssetClustreringEnabled` is a typo to fix" → the fix was backwards

The typo'd key was real, and so was the config **regression** it caused: the "fix" turned
asset clustering **off**. `BUILD_REPORT.md` §4.3 — a **proven regression**, found by re-verifying
someone else's fix.

## 24. 📄 "Raise `AudioMaxChannels` 8 → 96"

~~`Research/audio_execution_plan.md`: "raise `AudioMaxChannels` 8 → 96".~~
**→ RETRACTED. The instruction must be deleted, not executed.**

It was born from a value of 8 that is no longer in the file (raised to 32 on 25.09) and from a
false premise that this is a channel limit. **96 next to `MaxChannels=96` is a category error** —
mixing a voice cap with a device channel count. `WindowsTargetSettings.h:96-99`,
`AudioMixerTypes.h:73`. **32 stays. No action.**
`Research/AudioMaxChannels_SETTLED.md`.

> ✅ **RE-CONFIRMED 10-01 with a sharper statement, because "no action" was right for the wrong
> reason and that is how the next person gets it wrong.** `AudioMaxChannels=32` at
> `DefaultEngine.ini:22` is a **concurrent voice limit** (worktree; the old `:26` is
> `ReverbPlugin=Resonance Audio`). The speaker-layout ceiling is
> `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`) and is **not adjustable by this setting at all** —
> it is an enum size. `Research\web_verify_wave_2026-09-30.md:38`, `:40`, `:156`.
>
> **"32 stays" because nobody should have been touching it, not because 32 is the right channel
> count.** There is no channel count in `AudioMaxChannels` to be right about. See §14 for the
> near-miss sitting in the config's own comment.

## 25. 🎬 "Sequencer cannot author an event key with a payload — engine limitation"

~~"**None exist.** Sequencer cannot author an event key with a payload — engine limitation."~~
**→ RETRACTED 2026-09-29. The engine does it. Our MCP bridge does not, and those two failures
look identical from a Python shell.**

The full chain is exposed in 5.8 and every link is documented by Epic:

| Call | Exists in 5.8 Python? |
|---|---|
| `MovieSceneEventTrack.add_event_trigger_section()` | **yes** |
| `MovieSceneSection.get_channels_by_type(MovieSceneScriptingEventChannel)` | **yes** |
| `MovieSceneScriptingEventChannel.add_key()` | **yes** |
| `MovieSceneEvent.set_editor_property("payload_variables", {...})` | **yes** |

The channels are reached **through the section itself**. `MovieSceneScriptingSection` and
`SequencerScriptingUtility` do **not** exist in 5.8 — their doc pages 404 — which is very likely
what produced the original "the engine can't" reading. Use `get_channels_by_type(...)`, which is
name-independent; do not guess `get_channel("EventChannel")`.

**Two real limits, both worth recording, neither of which is the engine's:**

1. **Payload values are strings from Python.** `MovieSceneEventPayloadVariable` exposes exactly
   one property, `value` (`FString`). An int payload is `value="3"`. A real object reference
   (e.g. a `USoundWave`) needs the C++ `FMovieSceneEventPayloadVariable::ObjectValue`, a
   `FSoftObjectPath` that is **not** a UPROPERTY and therefore invisible to Python.
2. **A payload is inert until it is bound to an Event Endpoint** in the sequence's Director
   Blueprint, and parameter names must match the endpoint's. Authoring the key from a script does
   not trigger the Blueprint recompile that regenerates the signature.

**Replacement:** Event Track + string `payload_variables` + a Director Blueprint endpoint, one
endpoint per action. No C++ needed for the 3 planned cutscenes. Research and full citation
index: [`Research/sequencer_event_58_2026-09-29.md`](../../Research/sequencer_event_58_2026-09-29.md).
**The gap belongs in the bridge, not in the engine** — record it there next time.

## 26. 🦴 "BP_Threat needs a `BlueprintAssignable` delegate" / "the anim BP event node is missing"

~~"The anim delegate lacks `BlueprintAssignable`."~~ ~~"The Blueprint event node is not bound."~~
**→ BOTH RETRACTED 2026-09-29. There is no anim delegate at all, and the Blueprint was never in
the path. The animation plays.**

| Belief | Reality |
|---|---|
| an anim delegate is missing `BlueprintAssignable` | **`GNThreat.h` has no anim delegate.** Zero `DECLARE_DYNAMIC_*` in the class; the module's only dynamic multicast delegate is voice, `GNVoiceSubsystem.h:91` (declaration; `:191` is the `BlueprintAssignable` property — worktree, the old `:79` is a `UENUM` line) |
| a BP event node must be bound | the handover is **`BlueprintImplementableEvent`** — `GNThreat.h:304-311` (the three at `:304`/`:307`/`:310`) — invoked **unguarded** at `GNThreat.cpp:1654` (`OnAttackLunge`), `:1684` (`OnScaredOff`), `:1693` (`OnStateChanged`), so an unimplemented one is a legal no-op. The old `:246-253` is a UHT/test-access comment and `:501,463,492` are nav-projection string fragments |
| `animToPlay=None` means the animation is broken | **a FALSE NEGATIVE.** It reads `AnimationData.AnimToPlay`, which `PlayAnimation` never writes in 5.8 |

> ✅ **CONFIRMED AND EXTENDED 2026-10-01 — this entry's conclusion is right and its evidence is
> thin. `known-false-claims.md` §42 replaces the single log line with a 360-second PIE
> measurement: 24 831 `threat anim play` lines, **24 831 `mode=1`, zero `mode=2`, zero
> `live='None'`** (`_staging\H_runH_allgn.log`, L3302 → L28264). ⛔ **CORRECTED 2026-12-07:**
> `PlayAnim` **IS now a `UFUNCTION`** — `GNThreat.h:226` is
> `UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")` and `:227` is the declaration; it was
> a plain C++ method when this entry was written, so "C++-only" is withdrawn. Its call sites are
> `GNThreat.cpp:1749`/`:2170`, definition `:1752` (worktree; the old `:1151`/`:1426` are comments
> and face-yaw code). There is still no anim
> `BlueprintAssignable` to add — so the delegate hypothesis is **moot, not merely refuted**.
>
> 🔴 **And §42 names the defect that was hiding behind this one: the anim thrashes Idle↔Walk at
> 68.97 switches/second** (24 829 switches over 360 s). The hysteresis at
> `GNThreat.cpp:2144-2172` (`PlayAnim(..., true)` at `:2170`) is not holding. **That is now the project's only known animation
> defect** — and nobody found it while looking for `animToPlay=None`.
>
> ⛔ **The citation at `:531` is a rotating-log citation and this file's own standing rule 14
> applies to it.** It was still resolvable on 10-01; the §42 measurement is preferred because it
> is a PIE run rather than a 29.09 session.

**It demonstrably plays** — `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304`:

> `[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`

`mode=1` is `AnimationSingleNode` (`GNThreat.cpp:1788`
`ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);`) and `live=` is read back off the
`UAnimSingleNodeInstance` (`GNThreat.cpp:1802-1809`, `SingleNodeInstance` / `LiveAsset` and the
`mode=%d live='%s'` log) — the only field that proves **playback**
rather than intent. Read the log, not the property. See §12 for why the run itself was
previously denied.

**The real blocker is the navmesh, not the animation** — but 🚨 **the log line this entry
cited as the receipt for that does not exist.**

> 🚨 **RETRACTED 2026-09-29.** The line
> `threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0) snap_radius=200cm`
> **appears in 0 of the 13 retained logs.** Swept this session:
> `snap_radius` → 0, `nav projection` → 0, `rungs=` → 0 across all of `Saved\Logs\*.log`.
> The quoted text is a **source comment** at `GrandpaNightGameMode.cpp:1379-1380` in the worktree
> (`:314-315` at HEAD; the old `:313-315` are the PlayerStart naming comment)
> (`// PIE logged this line verbatim, twice…` — itself a false claim) and is repeated at
> `GNThreat.cpp:51-57` (exact text `:55`; the old `:46` is `}` and `:127-128` are
> `EGNNavRequestCause::Ok` cases). The **live format string** at
> `GrandpaNightGameMode.cpp:1511` (HEAD `:1486`; the old `:406` is a `BP_Threat_C_0` comment)
> emits **`rungs=(%.0f,%.0f,%.0f)cm reason=%s`**, *not*
> `snap_radius=` — so the current binary **cannot** produce the quoted line. What was quoted
> is a hand-edited mutation of a real format string, which is why it survived review.

**The conclusion survives; the chain's first link did not.** "Grandpa never leaves spawn"
is **VERIFIED** on disk, without the invented receipt:

- `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3335` — `chase end beat=CHASE_1_YardSprint
  outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96)
  contact=2970cm threatState=Wander`
- `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3342` — same shape,
  `beat=CHASE_2_TowerClimb`, `threat=(0,0,96)`, `threatState=Wander`
- `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3402` —
  `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create
  UCrowdManager instance`

He never moved off `(0,0,96)` and both chases timed out in `Wander`. So the *mechanism*
(MoveToLocation never lands → stuck in Wander → only Idle ever plays) remains the best
explanation and the visible symptom and the actual defect are still different things.
⚠ **The sub-cause is `UNVERIFIED`:** no `threat nav projection FAILED` line exists in any
retained log, so whether the projection is the blocker is inferred from the `Wander`/`Timeout`
evidence, not observed. Bounds-volume coverage vs. a stale bake remains open — the agent size is
already correct (§2 of this file's navmesh entry is about *where* to author it; the value is
authored and baked, `agent radius 44.0` at
`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941`). Full derivation,
module-wide delegate inventory and the BP `.uasset` string-table analysis:
[`Research/bpthreat_anim_2026-09-29.md`](../../Research/bpthreat_anim_2026-09-29.md).

> 🚨🚨 **BOTH PARAGRAPHS ABOVE ARE NOW SUPERSEDED, 2026-09-29 (late). Three separate claims in
> them are false, and the sweep that killed the fabricated line is itself now out of date.**
> Measured on `Saved\Logs\NightWithGrandpa.log` this session:
>
> 1. **`nav projection` → 1, not 0.** A **real, successful** projection line exists:
>    `:3907` `[GNLog] threat nav projection threat='BP_Threat_C_0' requested=(0,0,96)
>    projected=(53,-106,20) moved=1 rung=0 searched_extent=200cm travelled=141cm`.
>    `moved=1` and `travelled=141cm`. **The projection is not the blocker — it works.**
> 2. **"He never moved off `(0,0,96)`" is now false.** In this run he **does** move, to
>    `(53,-106,20)`. The live chase lines carry `threat=(53,-106,20)`, not `(0,0,96)`:
>    `:3942` and `:3956`, both still `outcome=Timeout … threatState=Wander`. So he moves 141 cm
>    and then stops. **The symptom is real; the sentence describing it was wrong.**
> 3. **The 28.09 chase lines are cited to the wrong file.** All three
>    (`NightWithGrandpa_2.log:3335/:3342/:3402`) are now **empty lines** in a rotated file.
>    Repointed to `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`, same numbers, each
>    re-read this session. See §30.
>
> **What replaces "the sub-cause is UNVERIFIED":** the fault is **disconnection, not
> projection, and not the agent value.** See **§28**.

## 27. 🧱 "BSP `Brush_0` must be deleted from the levels"

~~"`Brush_0` is still present — the 256 cm default starter cube … it should be deleted."~~
**→ RETRACTED 2026-09-29. It cannot be deleted, and it does not need to be. It is also not
named `Brush_0`.**

`UWorld::InitWorld` calls `UWorld::RepairDefaultBrush()` on **every editor world init**
(`World.cpp:2571-2572`, inside `#if WITH_EDITOR`), which re-spawns the cube whenever the
reserved slot is empty — `constexpr float HalfSize = 128.0f` (`World.cpp:2330`), i.e. the 256 cm
cube. `World.h:1751` declares it with **no arguments**: there is no opt-out, no ini switch, no
commandlet flag. The engine says why, at `World.cpp:2308-2309`, and again at `:2370-2371`:
*"The default brush is legacy but has to exist for some old bsp operations."*

**The delete does reach the file and the file is written** — `ULevel::Serialize` filters nulls
(`Level.cpp:709-711`) — the brush simply comes back on the next load. Anyone reading that as
"the save didn't work" will loop forever.

**And it cannot reach a packaged build anyway.** `SetNotForClientOrServer()` (`World.cpp:2322`),
which `Brush.h:102-104` defines as *"a builder or otherwise does not need to be loaded into the
game"*, and `NeedsLoadForClient()` / `NeedsLoadForServer()` both return
`!IsNotForClientOrServer()` (`Brush.h:160-168`) ⇒ false. It is **editor-only by construction**,
and hidden in the editor too (`World.cpp:2371`). Real CSG BSP geometry is a different thing and
does cook.

**A second, independent bug in the same call:** the actor's object name is **`Brush`**, not
`Brush_0`. The literal string `Brush_0` is absent from both `.umap` files (`IndexOf = -1`), and
`remove_from_scene` needs the full `refPath`, not a bare name — the same trap as `AGENTS.md`
§2.5. **Correcting the identifier will not stop the resurrection, but it stops the call
silently no-opping on an actor that does not exist.**

**Rule:** if a clean outliner is wanted, use the shipped **Geometry** outliner category, which
already filters `ABrush` (`LevelEditorOutlinerSettings.cpp:301`). Do not spend lanes on it.
Source: [`Research/bsp_brush_deletion_2026-09-29.md`](../../Research/bsp_brush_deletion_2026-09-29.md).

## 28. 🧭 "Grandpa is off-navmesh" / "there is no navmesh under Grandpa"

~~"Grandpa is **off-navmesh**; the antagonist cannot project to the navmesh, so `MoveToLocation`
fails from his spawn point."~~ ~~"The navmesh is **empty under the geometry**, so the fix did not
take."~~
**→ RETRACTED 2026-09-29 (late). He projects. Both endpoints are on-mesh. The fault is
DISCONNECTION.**

This is the project's **first real AI diagnostic**, produced by a live PIE run on
`L_ParkNight`. Every move request the night issued is logged, and all three say the same thing.
`Saved\Logs\NightWithGrandpa.log`:

- `:3920` `dest=(-5,1461,20) dist=1569cm … threat_nav=on-mesh threat_nav_travel=0cm
  goal_nav=on-mesh goal_nav_travel=74cm probe=200cm cause=both-on-navmesh-but-no-path`
- `:3955` `dest=(1814,1215,20) dist=2201cm … threat_nav=on-mesh threat_nav_travel=0cm
  goal_nav=on-mesh goal_nav_travel=105cm probe=200cm cause=both-on-navmesh-but-no-path`
- `:3959` `dest=(810,1502,20) dist=1778cm … threat_nav=on-mesh threat_nav_travel=0cm
  goal_nav=on-mesh goal_nav_travel=113cm probe=200cm cause=both-on-navmesh-but-no-path`

The engine's own words, on every one: *`both endpoints project, so this is disconnection rather
than coverage: separate navmesh islands, a goal inside geometry the walkability filter rejects,
or a stale bake`.*

**The projection is separately proven to work** — `NightWithGrandpa.log:3907`:
`[GNLog] threat nav projection threat='BP_Threat_C_0' requested=(0,0,96) projected=(53,-106,20)
moved=1 rung=0 searched_extent=200cm travelled=141cm`. `moved=1`, `travelled=141cm`, **at rung 0
(the 200 cm rung)**. So "cannot project" is not merely unsupported — it is contradicted by a
line showing a successful projection on the first try.

**What the fix must target, and what it must not:**

| Target | Why |
|---|---|
| **navmesh island disconnection** | The stated `cause`. Both endpoints land on *some* polygon; `travel=0` on the threat side and a valid `goal_nav_travel` say there is no **path** between them. |
| **the goal `TargetPoint` sitting inside geometry** | Named by the log. A goal the walkability filter rejects projects to a nearby spot and then strands the path. |
| **`ANavModifierVolume` / `NavArea_Null` coverage** | The likeliest concrete island-maker: a modifier volume in the park would carve a hole and split the mesh. |
| **a stale bake** | Named by the log. The then-current log showed the bake (`RebuildAll building NavData … agent radius 44.0.`), but a bake predating the last art pass is not refuted by the existence of a later one. ⚠ The specific line is gone — the live log reopens on every launch (AGENTS §2.4); cite the text, never the line. |
| ⛔ **the agent values** | **NOT the cause.** 44/196 is authored at HEAD (44/192 at the time of that run), and the bake was in that very run: `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` Do not reopen §2 of this file on the strength of a failure that is downstream of it. (The `:3836` this row used to carry is past EOF today — the log reopens on every launch.) |

**Also retracted here:** "Grandpa never leaves spawn" (see §26). In this run he **does** leave
it — `(0,0,96)` → `(53,-106,20)`, 141 cm — and *still* times out in `Wander`
(`NightWithGrandpa.log:3942`, `:3956`). The accurate sentence is **"he moves 141 cm and then
stops"**, not "he never moves".

> ⚠ **UNRESOLVED CONFLICT, reported not resolved — and it matters.** `README.md` §1 carries the
> opposite measurement for the same build, from an editor-side sweep that ran *later* the same
> day (`_staging\round4_nav_logpython.txt`, modified 07:56:18, after the 06:50 PIE run):
> `:168` `L_ParkNight 100.0% 100.0% 0/44 0/44`, and `:163` verbatim
> `The navmesh is still empty under the geometry, so the fix did not take.`
> **0/44 park points project, while the live PIE run says `threat_nav=on-mesh` and
> `goal_nav=on-mesh`.** Both cannot be true of the same build. Note the sweep flags its own
> contract at `:144` and `:162` — **`(return shape: bare)`** — which is the same "a tool returning
> empty has more often been called wrong" shape as standing rule 5. **The next lane to touch
> navigation must settle which measurement is right before changing anything.** Do not resolve it
> by preferring the newer file.

## 29. 📏 "`probe=200cm` / `snap_radius=200cm` is `UNVERIFIED` — no receipt exists"

~~"The 200 cm nav-snap receipt could not be found in any log, so it is `UNVERIFIED`."~~
**→ RESOLVED 2026-09-29 (late). The receipt EXISTS. It is spelled `probe`, and the log-line
format changed.**

The earlier session was right to mark it `UNVERIFIED`, and for the right reason: the quoted text
existed only in a **source comment** (`GrandpaNightGameMode.cpp:1379-1380` in the worktree,
`:314-315` at HEAD; the old `:313-315` is the PlayerStart naming comment, itself a false claim
— see §26). There was no line to find. **That has changed.** The value is now real runtime output,
and the binary emits it under two different names depending on which line is logging:

| Name | Where | Verified |
|---|---|---|
| `searched_extent=200cm` | the nav-projection line | `NightWithGrandpa.log:3907` |
| `probe=200cm` | the move-request line | `NightWithGrandpa.log:3920`, `:3955`, `:3959` |

**`snap_radius=200cm` remains a fabrication** — 0 matches across all 14 logs in `Saved\Logs\`.
It is not the spelling. It never was.

> ⚠ **The log-line format changed, and that is the reason the old sweep returned 0.** A sweep
> for `snap_radius` cannot match a binary that writes `probe`/`searched_extent`, and standing
> rule 12 applies with full force: *a property, pin or parameter name is versioned, not
> universal.* **Probe the emitted names once per build, then cache them.** A "0 hits" for a field
> name in a format string is not evidence about the value.

## 30. 📌 "`NightWithGrandpa_2.log` is the only stable anchor" — RETRACTED, and it was corrupting citations project-wide

~~"`NightWithGrandpa_2.log` is the only stable anchor: it is not the live file and it holds every
gameplay line cited anywhere in this project."~~
**→ RETRACTED 2026-09-29 (late). The file ROTATED. It holds no gameplay lines at all.**

This was `AGENTS.md` §2.4's rule, and it was the single most load-bearing false statement in the
project: it was cited *as a licence not to check*, so it silently redirected dozens of citations
onto a file that no longer contains them.

**Measured today:**

| File | Lines | Opens | `[GNLog] chase` |
|---|---|---|---|
| `NightWithGrandpa.log` (live) | 4 363 | `09/29/26 11:21:04` | **4** |
| `NightWithGrandpa_2.log` | 3 211 | `09/29/26 07:55:53` | **0** |
| `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 10 424 | `09/28/26 13:58:40` | **4** |

In the rotated `NightWithGrandpa_2.log`, `:3335`, `:3342`, `:3373` and `:3402` are **empty
lines**. `:2941` no longer holds the bake either — that line is now at `:2997`, and it belongs
to a **different session** (`[2026.09.29-02.56.33:799]`), which is exactly the kind of
same-line-different-content swap that makes a bare `:NNNN` citation worthless.

**The lines survived, and by luck of the rotation at the IDENTICAL line numbers,** in
`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`. Every one re-read this session:

| Citation | Verified text |
|---|---|
| `:2941` | `RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` |
| `:3335` | `[GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander` |
| `:3342` | `[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander` |
| `:3373` | `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived` |
| `:3402` | `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance` |

**The rule that replaces it — there is no permanent anchor, and a rotating log cannot have one:**

> **Name the full filename, then re-open the file and confirm the line is still in it. Both
> halves. A citation is `full-filename.log:LINE` plus the exact text, and both must come from a
> command run in the current session.** Never inherit a line number from a brief, a predecessor's
> notes, or this file. If you cannot re-verify it, write `UNVERIFIED` in the sentence — a hole in
> the register is cheap, a confident wrong number is not.

**Two further facts that make this a live hazard, not a tidy-up:**

1. **The editor deletes backup logs *during* a session.** Observed on 29.09: all ten of the
   23.x backups that carried the same bake line at `:2981` were removed, roughly one file per
   90 seconds. **A citation verified minutes ago can die unannounced.** Copy anything you intend
   to cite out of `Saved\Logs\` immediately, or cite a file you have just re-read *and* expect to
   still exist.
2. **The live log's line numbers MOVE as the session grows** — the same content sat at `:2997`
   early and `:2990` later on 29.09. So `NightWithGrandpa.log` is not a safe anchor either. It is
   the best *current* evidence, not a stable one.

**`Saved\Logs\` holds 14 `.log` files** (measured this session). The count in §11, §12 and §15
above is **stale** and is superseded by this entry.

## 31. 🎮 "PIE has not run / no night has completed" and "the voice subsystem has never produced audio"

~~"PIE has not completed a night."~~ ~~"`BEAT … skipped reason=no-UGNAudioDirector`" is the
current state — beats do not reach the director.~~ ~~"The voice subsystem has never produced
audio."~~
**→ ALL THREE RETRACTED 2026-09-29 (late), by a live PIE run on `L_ParkNight`.**

**A full six-hour night completed on 29.09**, `Saved\Logs\NightWithGrandpa.log:3967`:

> `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.246 event=OnNightSurvived`

PIE markers in the same run: `:3855` `PIE: StaticDuplicateObject took: (0.008093s)`, `:3856`
`PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
to /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight (0.008153s)`, `:3861` `PIE: World Init
took: (0.003471s)`.

**Audio: the beats fire, the beds start, and the voice lines play.** See §15 for the full table.
The two lines that matter most, because they are what §15 previously called unreachable:

> `NightWithGrandpa.log:3939` `[GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1`
> `NightWithGrandpa.log:3952` `[GNLog] BEAT name=ChaseTwoStart gdd=GDD.md:174 music=MUS_Chase_2@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1`

**And the test suite is fully green** — `_staging\testrun_2026-09-29.log` (501 227 B,
29.09 07:59:47): **52** `Test Completed. Result={Success}`, **0** non-Success. Counted by sweeping
that file's own `Test Completed. Result={…}` lines, not inherited. `GNTerminal` is **5/5** and the
string `LOG CAPTURE` appears **0 times** (was 4).

⚠ **`UNVERIFIED`, and it is not a small gap:** this run proves the director is reached and that
`played=1` is logged **with a voice id attached**. It does **not** prove a human heard 44 XTTS
lines with correct RU/EN subtitles. `played=1` is the log's own claim about itself, in the same
family as the fabricated `snap_radius` line — it is *corroborated* here by the absence of any
`no-UGNAudioDirector` line and by the beds starting, which is a different code path, but the
**audible output itself is still a listen-it claim.** Do not upgrade this entry to "audio verified"
on the strength of a log field.

---

## 32. ⛔ "The 44 voice lines are XTTS-v2, and therefore CPML" — 30.09

~~"All 44 voice lines are **Coqui XTTS-v2** output. `AUDIO_SOURCES.md` confirmed against the
model card `huggingface.co/coqui/XTTS-v2`, `license_name: coqui-public-model-license`, so all 44
are under **CPML = NON-COMMERCIAL**, and the project cannot be sold."~~

**The files are VoxCPM2. Established by SHA256, not inferred** — and that voids the *argument*,
not merely the label.

**The damage is bigger than a mislabel.** The entire commercial-releasability analysis of the
voice pack was derived from the model card of software that **did not produce these files**. So:

- `GDD.md` header and §5, `audio-and-music.md` §5/§6, `build-and-toolchain.md` §4/§5 and
  `licensing-and-provenance.md` §0/§1 all carried **CPML** next to these 44 files. All corrected
  in place, all marked as an unverified basis rather than silently swapped for a new licence.
- The **conclusion** may well survive on a different licence. **It is not established.** A licence
  that has never been read is a hole in the register, and §806 standing rule 2 applies.
- **Do not write "CPML" next to these files again** until someone has read the real VoxCPM2 card.

**The lesson is the one the project keeps re-learning, in a new costume:** a licence attached to a
*model name* is only as good as the evidence that this model made the file. A name in a table is
not a hash. Everything in this project that is "own generation" should carry a **content hash or a
generator version**, not a model label — the 49 SFX and 12 ACE-Step cues are clean precisely
because they are pinned to a commit.

**Corroborated from a second direction (filesystem, not inference):**
`Audio\Voice_Upgrade\` holds `voxcpm2\`, `voxcpm2_pilot\`, `download_voxcpm2.py`,
`render_voxcpm2.py`, `swap_to_voxcpm2.py`, `meas_voxcpm2.json` — and
**`_archive_xttsv2_cpml_20260928\`**. The pack was swapped to VoxCPM2 and the CPML output was
archived, not deleted. **Answer the licence question from that archive.**

> ✅ **RE-VERIFIED 10-01: the verdict is right, the split is 43 + 1, and there is a live landmine
> that will put the defect back.** `AUDIO_SOURCES.md:35` carries the measured split —
> **43 VoxCPM2 + 1 procedural, Apache-2.0**, 0 unmatched, 0 ambiguous, live-vs-archived **0/44**,
> 48 000 Hz on all 44. `AUDIO_SOURCES.md:17-24` states the same in prose. Nothing here needs
> changing except the emphasis below.
>
> 🔴 **The file is machine-generated and the generator was caught hardcoding the CPML text.**
> `E:\GNight\.tools\audio\build_audio_sources.py` was **304 lines** and hardcoded the retracted
> licence at **`:95`**, **`:97-100`** (*"Coqui XTTS-v2 … Coqui Public Model License (CPML) …
> CPML is NON-COMMERCIAL"*), **`:215`** (*`44 x voice WAV | CPML, non-commercial`*), **`:221`**,
> **`:247`**, **`:268`**. I read all six lines myself at ~12:5x on 01-10 and **every one of the
> five line numbers `AUDIO_SOURCES.md:49-54` claimed was correct.**
>
> ✅✅ **SUPERSEDED THE SAME SESSION, ~13:06 — the generator is fixed, and the fix is better than
> the defect was.** Measured after: **383 lines**, with `_VOXCPM2_LICENCE` at `:101-111` citing the
> HF model card's `license: apache-2.0` **and an HF revision hash**
> (`32279effe8c19989596f05d353d1447f51d9e915`) as chain of custody; `_VOICE_PROV` at `:112-118`
> asserting *"**There is NO Coqui model and NO CPML anywhere on the playback path**"*; the archived
> pack reclassified `SUPERSEDED, does not ship` at `:256` and `:307-309`; and `--check` /
> `--force` plus a `REFUSING to overwrite` guard at `:176-178`, `:362`, `:371`, so the silent
> overwrite that could have destroyed the hand-authored rows **no longer exists**.
>
> ⚠ **The residual risk is the lossy half, not the licence half.** The generator emits **fewer**
> lines than the file (the 51-row skeleton from `audio_audit.json`, without the corrections, the
> audibility section or the addendum), so **`--force` deletes hand-authored documentation while
> writing *correct* licence text** — which is the easiest kind of data loss to mistake for a
> successful regeneration. Flagged in `AUDIO_SOURCES.md` next to the re-run instructions.
> **A second owner is warranted for that, not for the licence.**
>
> **Lesson, and it is a coordination failure wearing a documentation costume:** an owning lane
> correctly held `.tools\audio\build_audio_sources.py` and **also wrote `AUDIO_SOURCES.md`, which
> this lane owns.** Two lanes held one file for twenty minutes and neither knew. Nothing was lost,
> because a failed `oldString` match forced a re-read before writing — **and a failed match is
> information, not an obstacle.** See `Research\truth_pass_2026-10-01.md` §10.1.

## 33. ⛔ "68 of 68 tests pass" read as "the suite is green" — 30.09

~~"`_staging\testrun_pc.log`: **68 `Result={Success}`, 0 fail. The automation suite is green."~~

**Both numbers are true and the conclusion is wrong.** Measured this session:

| | Count |
|---|---:|
| Tests declared across the 11 files in `Source/GrandpaNight/Tests/` | **85** |
| Rooted `NightWithGrandpa.*` | **69** |
| Rooted **`GrandpaNight.*`** — a typo'd prefix, skipped by the filter | **16** |
| Found by `Automation RunTests NightWithGrandpa` (`testrun_pc.log:596`) | **68** |
| Completed / passed / failed | **68 / 68 / 0** |

**`RunTests` matches by prefix. A mismatched prefix is a silent skip** — the 16 do not fail, do
not warn, and appear in no count, so the suite reports green. The 8 skipped audio tests and the
8 skipped voice tests are the **entire audio and voice verification surface**, which is exactly
the surface nobody can otherwise see. The 17th non-runner,
`NightWithGrandpa.Menu.Widget.SettingsRenders`, is correctly rooted and *was* run alone —
`testrun_settings_render.log:3086` `Result={Success}`.

**So: 17 of 85 do not run under the standard filter; 16 of them have never run at all.**

**Method note, because this is the second time a suite count was wrong here:** the
`GrandpaNight.` vs `NightWithGrandpa.` difference is one character of case-adjacent prefix. It
was invisible because the log never prints the tests it did *not* select. **Any count of tests
that comes from a log line is a count of tests that were found** — the denominator has to come
from the source, and the two must be compared deliberately or they will never meet.

> ⛔ **SUPERSEDED 10-01 by §46 — and the fix held, which is the point.** The corrected command
> `Automation RunTests GrandpaNight+NightWithGrandpa` (the `+` is load-bearing) has been in use
> since 30.09 16:00 and it did select both roots. The current measurement is **`Found 161`, 156
> Success, 5 Fail** — the 16 formerly-dead tests execute, and **the suite is no longer green**,
> because five characterisation tests are red on purpose. **This entry's lesson generalised
> exactly as written and then stopped being the headline:** the prefix trap is closed; what is
> open is that 5 real defects are shipping red.

## 34. ⛔ "There are no cutscenes" / "there are cutscenes with bindings=1" — 30.09

~~"**None exist.** There is not a single level-sequence, camera or director actor in `Content` —
of 72 `.uasset`, **zero** are cutscene assets."~~ → **RETRACTED.** Three sequences exist:
`Content\GrandpaNight\Cutscenes\CS_01_Gate` (17 699 B), `CS_02_Factory` (17 842 B), `CS_03_Dawn`
(17 815 B).

But the replacement is **not** a clean win, and the contradiction is recorded rather than
resolved (standing rule 16):

- One check reports **`bindings=1` with a bound camera cut** for all three.
- An earlier check reported **`binding_count 0`**.
- **Both stand. Neither is withdrawn.** They cannot both be true of the same three files, and one
  editor inspection settles it.

⚠ **And there is a name collision that produced the confusion.** `GDD.md` §11 names three
cutscenes `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`. Three assets match those names — at
**4.0–8.2 MB**, in **`Content\Audio\Music\`**: `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`,
`CS_FINALE_Escape_Dawn`. **Those are the music beds** (invented names, documented as such in
`audio-and-music.md` §3), **not sequences.** A `CS_*` glob returns **9 files across 3 groups**
and distinguishes nothing. The real sequences are named after the three *phases*, not the beats.

**Lesson:** "does X exist" was answered by a glob that returned assets with the right names and
the wrong type, and separately by a count (`of 72 .uasset`) taken when the directory held a
seventh of its current contents. **Match on type and path, never on name alone.**

> ⛔ **AND THE WHOLE QUESTION IS MOOT, 10-01 — see §44.** The three sequences exist; **the system
> that would play them does not.** `PlayCutscene` has **zero callers**, `AGNShotDirectorActor` is
> **never spawned** (only `TActorIterator`'d at `GrandpaNightGameMode.cpp:3103-3105` in the
> worktree; HEAD `:3078`; the old `:1819-1821` is post-sunrise code), and
> `GNCutsceneReceiver.cpp:940` (worktree; `:789` is a `Cast`/`TObjectPtr` comment) states the
> payload is INERT until a Director Blueprint binds an
> Event Endpoint. **`bindings=1` and `binding_count 0` are both still on the record and neither is
> withdrawn** — standing rule 16 is about not resolving contradictions, and this is not a
> resolution. It is a demotion: **the contradiction stopped being load-bearing.** A camera cut is
> not a cutscene, and settling the binding count would not make one play.

> ⛔ **SUPERSEDED AT HEAD 2026-12-07 — the cuts now exist, are bound, and play.** All three
> assets load with `cut_tracks=1 (root-list only=0) counted_cuts=1` and the totals read
> `sections=3 bound=3` (`_staging/testrun_w99w5_nullrhi.log:4483-4486`); `CameraCutsAreBound`
> is Success (`:4481`) and the assertions are non-vacuous (`GNCutsceneEndpointTests.cpp:389-407`).
> The `binding_count 0` half was an instrument that walked the root track list — §50. And the
> system is no longer inert: `SpawnCutsceneEndpoint()` has a caller since `8bd1597`
> (`AGENTS.md` §4), with `mirrored_events=6` proven in PIE at `79c43d0`.

## 35. ⛔ "L_TowerNight and L_HomeDawn do not exist" — 30.09

~~"`L_TowerNight` and `L_HomeDawn` **do not exist as `.umap` at all.**"~~ (and the 27.09 sizes
`103 678 B` / `75 180 B`, self-reported and marked `UNVERIFIED`) → **RETRACTED.** All four maps
exist. Re-measured from disk 30.09: `L_ParkNight` **216 250 B**, `L_FactoryNight` **263 119 B**,
`L_TowerNight` **156 333 B**, `L_HomeDawn` **145 245 B**.

**The retired figures were wrong by ~2×, and they were figures the file had already disowned** by
tagging them `UNVERIFIED`. A number you admit you did not measure is not a number you may print.

**What exists is not the same as what works:** Tower and Home **bake no navmesh at all**, and
both still lack the enclosing shell their specs require. "The map exists" and "the map is
playable" are two claims and this file used to conflate them in both directions.

> ⛔ **BOTH HALVES OF THAT PARAGRAPH ARE NOW WRONG, 10-01. Superseded by §39 and §40.**
>
> **Every size in the line above is stale.** Measured from disk 2026-10-01:
> `L_ParkNight` **666 675 B**, `L_FactoryNight` **445 803 B**, `L_TowerNight` **219 482 B**,
> `L_HomeDawn` **195 999 B**. Only Home is close to the old figure, and Home is the one that
> changed least — **the park nearly tripled, and nobody noticed.** That is standing rule 20 in
> its purest form: a value that never moved cited at a line that moved, except here the value
> moved too and the document did not.
>
> **"Tower and Home bake no navmesh at all" is refuted for Home**: 418/441 grid points project,
> with a 441/441 park control licensing the instrument (§40). For **Tower the claim is still
> `UNVERIFIED` in both directions** — the tower lane's own report measures the *bake band*
> (`z 280..2210`) disagreeing with the *ground floor* (`z 0`) and says in terms that its flood
> is *"a geometric upper bound on the navmesh, not the navmesh"*. **The accurate Tower statement
> is: the recorded bake band and the ground floor disagree, and the live bake is unmeasured.**
> Do not replace one unverified claim with another.
>
> **"Both still lack the enclosing shell" survives for Tower.** For Home the gameplay lane
> measured **0 spine-shaped assets** in `Content/Art/Home` and found the orphan markers
> `TP_Stairwell` and `Zone_Corridor` — *the names outlived the geometry*, which is a missing
> mesh, not a wrong shell claim. `gameplay_home_2026-09-30.md` §1b.

> ⛔ **BOTH NOW BAKE — SUPERSEDED AT HEAD 2026-12-07.** Tower:
> `_staging/pie_L_TowerNight.log:3218` `RebuildAll building NavData … agent radius 44.0`
> (⚠ `:2907` is the park's bake, logged for world `L_ParkNight`); §52 of this file. Home:
> 418/441 on-mesh with a 441/441 park control — §40. What remains true is the sharper half:
> **coverage fraction and island count are `UNVERIFIED`**, and the enclosing shells are still
> missing.

## 36. ⛔ "Full LTO" — 30.09

~~"MSVC … `/Ox /Ot /GL` compile + `/LTCG` link, **full LTO** (`bAllowLTCG = true` in both
`Target.cs`)."~~ → **SOFTENED, not retracted.** The flags are genuinely in the response files, so
the intent is real. But **no LTCG line appears in any build log on disk**, and the Shipping link
consumes **22 prebuilt engine import libraries** — prebuilt third-party code is not compiled under
`/GL`, so whole-program optimisation cannot span it.

**"LTO enabled for project code" is defensible. "Full LTO" is not, and the bare phrase is the
kind that survives three hops into a summary and hardens into a fact.** Same shape as the
"in principle / not proven" caution already recorded for the build in `README.md`.

> ✅ **RE-VERIFIED 10-01 and still `UNPROVEN`. Not re-litigated, re-checked.** `_staging\b20.log`
> — `Result: Succeeded`, 0 errors, 01-10 06:14:59. The same three facts hold: `/GL` and `/LTCG`
> are in the response files, **no log line shows LTCG running**, and the Shipping link consumes
> **22 prebuilt engine import libraries**. ⛔ **A successful build is not evidence that the link
> mode did anything**, and the build log that says `Result: Succeeded` is the log a reader will
> quote.

### ⛔ 36a. "`UNPROVEN`" was itself wrong — the claim is REFUTED, and the 22 belongs to another link — 10-04

**`UNPROVEN` is not the right verdict, and it was reached by reading the wrong file.** All three
"facts" above were read out of a *build log*, and a link **response file** answers all three
directly. Measured this session on
`Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`
(**1 378 lines**, counted with `[System.IO.File]::ReadAllLines`):

| Claim | Verdict | Measured |
|---|---|---|
| "`/GL` and `/LTCG` are in the response files" | ✅ **CONFIRMED** | link rsp **`:15`** is exactly `/LTCG`; the Shipping *compile* rsp `Shipping\Core\SharedPCH.Core.Cpp20.h.obj.rsp` carries `/Ox`, `/Ot`, `/GL`, `/GF`, `/Oi`, `/Ob2` |
| "`/O2`" | ✅ **CONFIRMED ABSENT** | `/O2` occurs **0** times in the link rsp and **0** times in the compile rsp. The optimisation level is `/Ox /Ot`. **Do not read "whole-program optimised" as `/O2`** — it is not, and never was |
| "the Shipping link consumes **22 prebuilt engine import libraries**" | ⛔ **RETIRED — WRONG LINK** | the Shipping link consumes **123** `.lib` entries, of which **ZERO** are engine modules. `_staging\b20.log`, the file this claim was read from, is **31 lines long** and is an **Editor**-target build; the 22 belongs to the **Editor** link's `UnrealEditor-*.lib` set. ⛔ **`b20.log` cannot measure the Shipping link at all** — it is the wrong log for the claim, which is exactly why it read clean and said nothing |
| "**full** LTO" | ⛔ **REFUTED** | the link consumes **1 162** `.obj` in this lane's read — another pass counts **1 161**, so **the object count is `UNRESOLVED`** (`_staging/roadmap/v_conflicts.md` #17; a link response file or a fresh `/VERBOSE` link settles it) — and `/GL`-status lives **inside** each object, never in the response file. **The "35 LTCG / 1 126 non-LTCG" split is `UNVERIFIED`.** What *is* established: engine code arrives as those `.obj` and **0** engine-module import libraries, so **LTO does not cross the engine boundary at all** |

**Zero engine modules, with the instrument proven on a positive control.** The engine-module sweep
(basename matching `^(UnrealEditor|UnrealGame|Engine|Core|CoreUObject|EngineSettings)` over all
123 libs) returns **0** — and the same sweep returns **56** non-`ThirdParty/` libs, including four
*engine SDK* libraries (`Runtime/OodleDataCompression/…/oo2core_win64.lib`,
`Runtime/UEJpegComp/Lib/uejpeg_w64.lib`, `Runtime/RadAudioCodec/SDK/Lib/radaudio_decoder_win64.lib`,
`Runtime/BinkAudioDecoder/SDK/BinkAudio/Lib/binka_ue_decode_win64_static.lib`) plus 24 Windows SDK
libs. **The sweep finds engine-SDK libraries and misses only engine *modules* — which is the claim.**

**The honest replacement sentence, and it is shorter than the one it replaces:** *the project module
is whole-program optimised (`/GL` + `/LTCG`); LTO does not cross the engine boundary, because the
engine is linked as 1 162 objects and zero engine-module import libraries.* **"Full LTO" must not
be quoted again, and neither may "`/O2`".**

**Two of my own measurements were wrong before they were right, and both are this file's standing
rules happening to me.** (1) A bare `/GL` substring search over the link rsp returned **5** "hits"
— **all five false positives inside paths** (`GLTFExporter`, `GlobalConfigurationData`,
`GLTFCore`). An unanchored flag search over a response file counts filenames. (2) The build log the
original claim cites is 31 lines and measures a different target. **Both errors are §29 and §30: the
instrument answered a question nobody asked it.**

**Gaps, stated rather than filled.** The **35 / 1 126 LTCG split is `UNVERIFIED` here** — no object
carries a readable LTCG attribute without a linker-aware tool, and the **Editor** link's response
file **does not exist on this machine** (`*.exe.rsp` under `Intermediate\Build\Win64` returns the
Shipping file and nothing else), so the **22** cannot be re-derived here either. ⛔ **Quote 123, 0
and `/Ox /Ot`. The object count (1 161 vs 1 162) and the LTCG split are `UNRESOLVED` — settle
them from a link response file or a fresh `/VERBOSE` link, and do not quote either count as
current.**

## 37. ⛔ "GN_Cloth is a cloth asset" / "the cloak is pinned 26.7%" — 30.09

> ⛔ **SUPERSEDED AT HEAD 2026-12-07 — a cloth asset DOES exist and is bound; its CONSTRAINTS
> are the open defect.** `Content/GN_Character/CA_GN_Cloak.uasset` is a `ChaosClothAsset`
> (1 401 344 B at HEAD; the E1 repair lane's working-tree save measures **1 406 888 B**, mtime
> 2026-12-07 11:52). `GN_Cloth.uasset` remains the material (11 921 B). The w98 repair that
> authored 4 330 tethers on a 1 275 734 B asset was **wiped by the v4 cloak re-import
> (`b7f214f`)**: the suite reads `tethers=3023 untethered=693 bad_anchor=3023`
> (`_staging/testrun_w99w5_nullrhi.log:3878`) and `SimConstraintsAreAuthored` is **red**
> (`:3876`). **The repair is not current until it is committed:** an E1 re-run against the
> uncommitted working-tree asset measures **270 found / 269 Success / 1 Fail**, with
> `SimConstraintsAreAuthored` **Success** and `tethers=3716`
> (`_staging/testrun_w99e1_nullrhi.log.copy:3864`, `:3801`), and the asset at 1 406 888 B.
> ⛔ **It measures the working tree, not HEAD.** Existence is green at HEAD:
> `AssetIsAClothAssetNotAMaterial` `:3818`, `AssetHasSimulationData` `:3811`,
> `SimStaysFiniteAndSeated` `:3928`.

~~"`GN_Cloth` … material … the cloak is a cloth sim; the sim mesh is 26.7% pinned (2 757 of
10 330 verts)."~~ → **Partly retracted, and the pin figure needs re-measuring before use.**

**`GN_Cloth.uasset` is a MATERIAL** — 11 921 B at HEAD (13 797 B when this entry was written) —
sitting beside four textures it owns
(`T_GNCloth_BaseColor` 1 576 057 B, `T_GNCloth_Normal` 3 240 473 B, `T_GNCloth_ORM`
3 004 673 B, `T_GNCloth_BaseColor_Dark` 1 066 182 B).
~~**There is no cloth simulation asset in the project at all.**~~ **SUPERSEDED — `CA_GN_Cloak`
exists (see the HEAD block above).** ~~So every line reading "the cloak must drape" or "`chaos_cloth_setup_spec`
assumes a hanging sheet" is a plan against an asset that does not exist. The lane starts from
nothing.~~ → **SUPERSEDED: see the HEAD block above — `CA_GN_Cloak` exists now; the cloth lane
started after this entry was written.**

**The 26.7 % pin figure is now suspect, and that is the more useful half.** **`obj_text` writes
no vertex colours at all.** Chaos Cloth imports pin weights from **vertex colour R**. With no
`v` components in the OBJ, **the exporter cannot have written a single pin weight** — so the
2 757 figure is very likely counting something other than pins. **Re-measure before tuning.**

**Lesson:** a percentage needs its denominator and its *source channel* named. A pin-weight
number with no statement of where the weights were read from is a number that survived a missing
file.

## 38. ⛔ "The render gate needs no written procedure" — an absence, recorded 30.09

Not a false claim but a **missing** one, and the project does not normally record its own gaps.
Before 30.09, **the render-verification workflow existed only as a habit in `ask-eyes.ps1` and a
bullet in `AGENTS.md` §2.6.** It had no procedure, no acceptance questions, and no record of what
it had caught.

**It is the highest yield-per-minute check in the project.** It found three defects that **63
green assertions had certified as fine**: a settings page that renders as a single label with
**no way back out** (a soft-lock), a tick strip that is near-illegible light-grey on light-grey,
and title text clipped at the left viewport edge. **The procedure is now `AGENTS.md` §4.1.**

**Lesson:** *a passing assertion is a claim about a field; a render is the only claim about the
screen.* Both must exist before a UI feature is called done. The 63 assertions were correct and
the screen was still broken — that combination is not a contradiction, it is two different
questions.

## 39. ⛔ "`L_ParkNight` has a PlayerStart" / "a full night completed, so the level is playable" — 10-01

~~"PIE ran and a full six-hour night completed to `OnNightSurvived` — `night_hours=6.006
elapsed_s=360.330 event=OnNightSurvived`." The park is playable.
(`NightWithGrandpa.log:3601`.)~~

**→ The receipt is a night with NO PAWN. `AGENTS.md` §4 and §12 of this file both carried it as
verified gameplay evidence; it is a clock test.**

`_staging\H_runG_allgn.log` (mtime 2026-10-01 07:07:21), on `L_ParkNight`:

```
LogGameMode: FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating
LogGameMode: Warning: SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter
              at Rotation: Pitch 0.000000 Yaw 0.000000 Roll -0.000000
[GNLog] chase end beat=CHASE_1_YardSprint outcome=Captured elapsed=0.33s of 20.0s
         player=(0,0,0) … contact=0cm threatState=Wander stamina=0.00/6.00
[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Captured elapsed=0.33s of 26.0s
         player=(0,0,0) … contact=0cm threatState=Wander stamina=0.00/6.00
```

Same shape in `_staging\H_runK_allgn.log` at `elapsed=0.04s`. `player=(0,0,0)` is the world
origin; `contact=0cm` with `outcome=Captured` is **a capture of nothing** — the lose-gate fired
on zero distance because there was no distance. **The night still won**, because the win
resolves on `CurrentGameHour >= 6.0f` (`GrandpaNightGameMode.cpp:1812`
`ResolveWin(FName(TEXT("dawn_timer")));` — worktree; HEAD `:1787`; the old `:950-961` is the
audio-director two-step helper) and a world with no
pawn satisfies that perfectly.

**Fixed, with a receipt tight enough to be a coordinate match:**
`_staging\levelL_verify.json` gives `L_ParkNight` two starts, the new one
**`PlayerStart_1` at (−2500, 4400, 124)**. `_staging\H_runH_allgn.log` (mtime 07:22:07) then
logs `player=(-2500,4400,100)` on both beats — the authored x/y with a 24 cm capsule offset —
with `FindPlayerStart` and `Couldn't spawn Pawn` **both absent** from that run's line set, and
`contact=1201cm`, `outcome=Timeout`. `_staging\H_runI_allgn.log` is a third receipt
(`player=(-1717,1983,101)`, both beats `Timeout`).

**Lesson:** *a receipt was accepted because the line it sat on said the right word.* Nobody
asked what the world contained. **A win condition that reads a clock is satisfied by an empty
world**, so "the night completed" is a claim about the timer until a pawn is in it.

## 40. ⛔ "`L_HomeDawn` has no floor" / "its meshes carry no collision data" — 10-01

~~"`tested=1681 histogram={"no-floor": 1681} accepted=0 surfaces=0` — **NO POINT PASSED - nothing
placed. Home's meshes present no upward-facing walkable surface in the probed area.**"~~
(`_staging\levelL_home_report.json`.) Escalated to a root cause in
`_staging\commit_msg_three_levels.txt:40-54`: *"17 of its 19 meshes DECLARE BlockAll … the
components are configured but the static meshes carry no collision data … That is ONE root
cause explaining TWO symptoms: why Home's navmesh never bakes and why its PlayerStart is
rejected … Home cannot be made playable by a PlayerStart alone."*

**→ RETRACTED 10-01. Home has a walkable navmesh. Three rounds of work were aimed at a floor
that was there.**

**The cause is the instrument's own default, quoted from the engine's docstring** by
`_staging\homecol_final2.json:5`:

```
X.project_point_to_navigation(world_context_object, point, nav_data, filter_class,
                              query_extent=[0.000000, 0.000000, 0.000000]) -> Vector or None
```

**`query_extent` defaults to `(0,0,0)`, and a zero extent matches nothing.** Every `no-floor`
caller passed the default, so the function returned `None` 1 681 times in a row and each `None`
was re-read as a fact about geometry.

**The correction, licensed by a control** (`_staging\homecol_final4.json:10`):

```
HOME 21x21@400 tested=441 on_mesh=418 adjacency=0/792 ISLANDS=418 sizes=[1,1,1,1,1,1] z=[0.0..260.0]
```

with the park control at **441/441** — the instrument is sound. And the independent argument,
which needs no instrument at all: **Recast can only generate from collision geometry, so 418
projecting points is itself proof the `SM_Home_*` meshes carry collision.** A third
confirmation in `_staging\homecol_pie.json`: `"navmesh floor under the start (700,400):
[700.0, 400.0, 0.0]"`, and the authored `PlayerStart_0` **projects at z=0.0**.

⚠ **`adjacency=0/792` and `ISLANDS=418` in that same line are artefacts, and the lane said so**
(`homecol_close.py:34-36`): 418 islands is what a broken pathfinder produces when every query
fails. **A true island count for `L_HomeDawn` is `UNVERIFIED`.** 418/441 on-mesh is sound; the
island structure is not measured.

**Lesson, and it is a class not an anecdote — see §41:** *a default-valued instrument parameter,
read as a property of the world.* The value never moved; the caller's argument list did.

## 41. ⛔ Four instruments that lie — measured, 10-01

| Tool | Reading | Reality | Receipt |
|---|---|---|---|
| `line_trace_single` | `no-floor`, `impact_normal.z` unverifiable | **0/5 hits in the PARK**, whose navmesh is measured 441/441 and whose floor is at z=20. **Broken.** | `_staging\homecol_truth.json` — *"Every no-floor reading in this session is void."* |
| `find_path_to_location_synchronously` | `ISLANDS=418`; adjacency 0/840 | **0 of 840 grid-adjacent pairs link in the PARK**, where the documented value is 840/840. **Broken.** | `homecol_close.py:31-36` |
| `get_simple_collision_count` / `get_convex_collision_count` | "19 meshes have `simple=0`, therefore no collision" | **They contradict each other on all 19, and the negative control came back non-empty:** a mesh built deliberately as `REAL_no_collision` reports **`convex=1`**. **Neither is evidence.** | `_staging\homecol_apply.json` (`simple==0: 19`, all `convex=1`); `_staging\homecol_probe3.json` M4 |
| `get_can_ever_affect_navigation` | (called as a capability check) | **Does not exist in 5.8 Python.** All 19 Home meshes: `'StaticMeshComponent' object has no attribute 'get_can_ever_affect_navigation'`. | `_staging\levelL_home_diag.json`; called at `levelL_home_diag.py:91` |

Plus one that fails the **other** way, and is therefore more dangerous:

> **`find_actors(name=…)` filters on LABEL, not actor name.** `_staging\commit_msg_three_levels.txt:59-63`:
> *"It returned 'PlayerStart count0' for Tower - a level that demonstrably has two. **Trusting it
> would have 'confirmed' a missing PlayerStart on a level that has one**, and led to a redundant
> or misplaced placement. I caught it only because an empty-name census contradicted it."*

**Lesson:** a broken trace fails toward *"the world is fine"*; a label-filtered census fails
toward *"the level is missing something"*, **and the fix for that is a level edit.** The
instruments that point at your own work are the ones to distrust hardest.

## 42. ⛔ "`animToPlay=None, mode=AnimationBlueprint`" — the defect does not exist — 10-01

~~The animation is broken because the mesh is left in `AnimationBlueprint` mode with
`animToPlay=None`.~~ **→ NO SUCH CONDITION OCCURS. And the delegate hypothesis is moot, because
there is nothing to bind.**

`E:\GNight\_staging\H_runH_allgn.log` (4 638 187 B, 28 278 lines) is a **PIE** run on
`L_ParkNight` — its own log carries `LogPlayLevel: PIE: Created PIE world by copying editor
world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to
/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight`. Counted from that file's own lines:

| Measure | Value |
|---|---:|
| `[GNLog] threat anim play` lines | **24 831** (L3302 → L28264) |
| … `GN_Idle` / `GN_Walk` | 12 416 / 12 415 |
| … **`mode=1`** | **24 831** |
| … **`mode=2`** | **0** |
| … **`live='None'`** | **0** |
| window | **360 s** — the whole night |

`mode=1` is `AnimationSingleNode`, set at `GNThreat.cpp:1788`
(`SetAnimationMode(EAnimationMode::AnimationSingleNode)`); `live=` is read off the
single-node instance at `GNThreat.cpp:1802-1809` (`SingleNodeInstance` / `LiveAsset` and the
`mode=%d live='%s'` log). Worktree pointers: the old `:1190`/`:1204`/`:1206-1211` are
mesh-name and log-severity comments. L3302 verbatim:
`threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`.
Three further PIE runs agree (`H_runI` 12 932 / `H_runK` 3 748 / `H_runL` 492, all `mode=1`,
all 0 `live='None'`).

⛔ **A caveat that must travel with the number.** In the *automation* run
`_staging\testrun_wave_full.log` the same line prints `mode=1 live='None'` 5 times out of 5.
That is a headless test world with no mesh resolved. **A receipt is only as good as the world it
came from** — the same lesson as §39 in a different hat.

**The delegate hypothesis is moot, and here is why.** ⛔ **CORRECTED 2026-12-07: `PlayAnim` IS a
`UFUNCTION` now** — `GNThreat.h:226` is `UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")`
and `:227` the declaration; it was a plain C++ method when this paragraph was written, so
"not a `UFUNCTION`" is withdrawn. Its two call sites are `GNThreat.cpp:1749`/`:2170`, definition
`:1752` (worktree; the old `:1151`/`:1426` are comments and face-yaw code). What still holds:
`GNThreat.h:205-207` says in its own words *"There is also no
`BlueprintAssignable` delegate on … the handover is a `BlueprintImplementableEvent` call-out,
not a binding"*; and the header lists the absence at `GNThreat.h:201` (*"absent: `PlayAnim`,
`PlayAnimForState`, and the category `Grandpa|Anim`"* — the old `:200` is the asset-name line
directly above). The only
`BlueprintImplementableEvent`s on the class are State/Attack/Retreat
(`GNThreat.h:304`/`:307`/`:310`; the old `:276`/`:279`/`:282` are `UPROPERTY` lines) — **none is
anim.**

### 🔴 THE DEFECT THAT REPLACED IT: the animation thrashes Idle↔Walk at 68.97 switches/second

**24 829 Idle↔Walk switches across 360 s.** The hysteresis at `GNThreat.cpp:2144-2172` (ending
in `PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true)` at `:2170`) **is not
holding** (worktree; the old `:1401-1427` is face-yaw code). A
2.97 s idle clip and a 1.30 s walk clip, each restarted about every 14 ms, read as a
**vibrating** antagonist rather than a walk, for the entire night. One 27-line block.

**Lesson:** a wrong hypothesis is not merely harmless while it is wrong. It **occupies the place
where the right answer would have been looked for.** For a session the search was for
`animToPlay=None` while the actual fault fired 69 times a second, and nobody counted.

## 43. ⛔ "Stalk/Charge are unproven at runtime" / "unreachable by construction" — `Charge` IS observed; hearing boundaries CERTIFIED in PIE (GAP-19 attempt 16); `Stalk` on a real player footstep in a packaged build remains unobserved — 10-01, corrected 12-16, corrected 12-17

~~"Stalk/Charge are unproven at runtime — they are unreachable by construction."~~
**→ PARTIALLY REFUTED 2026-11-05 in packaged builds: `Charge` IS observed with real input; the
unreachability held only for a pawn that emits no noise. The hearing boundaries (range /
occlusion) were CERTIFIED 2026-12-17 in PIE on `L_ParkNight` through the real
`UAISense_Hearing::ReportNoiseEvent` path — GAP-19 attempt 16, 11/11 arms — and the boundary
model is ruled by design (GAP-19 R-A: binary gate, no occlusion). What stays unobserved is
`Stalk` from a real player's footstep in a packaged build.**

**What is refuted — `Charge` on real input, packaged builds.** `UAISense_Hearing` is live with a
real player's input:

- `_staging/w92_runC.log:2055` — `chase noise gait=sprint loudness=1.6500 sprintMult=3.00`
  (real `LeftShift`+`W`; `:2054` `chase sprint engaged stamina=6.00 pool=6.00 speed=400`) →
  `:2059` **`threat state -> Charge`** one millisecond later, same tick → `:2071`
  `threat move request state=Charge … dist=2951cm accept=220.0cm`; `:2089` back to `Wander`
  12.014 s after `:2059` (`Research/w92_end_of_night_2026-11-05.md:106-132`, `:126-128`).
- `_staging/w93_lure_run.log:2046` — `chase lure … loudness=2.00 reach=8000cm hearing_range=4000cm`
  (loudness **derived** as `ChaseLureReachCm / HearingRangeCm`, `GrandpaNightGameMode.cpp:2915`,
  `:2918`; reach `GrandpaNightGameMode.h:337`) → `:2054` **`threat state -> Charge`** 103 ms
  later → `:2065` move request `dist=4747cm`; run B `_staging/w93_lure_run2.log:2051` lure →
  `:2059` `Charge` 103 ms later → `:2071` `dist=6862cm`
  (`Research/w93_chase_lure_2026-11-05.md:254-258`, `:279-282`).

So the old coverage claim "the honest claim is *the gate*, not *the hearing*" is superseded for
the positive leg: a real footstep and a derived-loudness lure are both heard through
`UAISense_Hearing::ReportNoiseEvent`.

**What remains unproven:**

1. **`Stalk` from a real player's footstep in a packaged build — never observed.** The walk step
   at `_staging/w92_runC.log:2025` (`chase noise gait=walk loudness=0.5500 sprintMult=3.00`)
   did not promote him, and that line carries no distance, so *why* is `UNVERIFIED`
   (`Research/w92_end_of_night_2026-11-05.md:198-202`); 0 `threat state -> Stalk` lines in
   `_staging/w92_runC.log`, `_staging/w93_lure_run.log` and `_staging/w93_lure_run2.log`.
   What IS measured: through the real `UAISense_Hearing::ReportNoiseEvent` path in PIE on
   `L_ParkNight`, a walk-loudness noise inside its 1650 cm reach promotes Wander→Stalk and never
   Charge (GAP-19 attempt 16, arms M1/M5: `heard 1`, `state_after stalk`, `no_charge true`) —
   `_staging/roadmap/w26/w26_gap19_receipt.md` §4. The headless gate test
   `NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges`
   (`Tests/GNThreatPerceptionTests.cpp:308-309`) drives the private handler with a synthesised
   stimulus, not real input (`_staging/roadmap/w22/gap19_hearing_occlusion_design.md:166`).
2. **The hearing boundaries — MEASURED IN PIE 2026-12-17 (GAP-19 attempt 16 PASS), not in a
   packaged build.** The engine's `UAISense_Hearing` implements **no occlusion, no line trace, no
   distance curve and no falloff at all**: the gate is binary `Distance <= HearingRange × Loudness`
   (`Research/hearing_attenuation_probe_2026-10-06.md:7`, `:46-48`), `LoSHearingRange` is
   `UE_DEPRECATED(5.2)` and read nowhere (`:50-72`), and the only occlusion trace in the whole
   `AIModule` sits in the unused legacy `PawnSensingComponent` (`:94-127`).
   **GAP-19 was RULED R-A on 2026-12-10 — keep the binary gate by design** (`docs/ROADMAP.md` §6.5).
   Attempt 16 certified the model through the real sense path in PIE: gait loudness crouch
   0.185625 / walk 0.4125 / sprint 1.2375; reach = 4000 × loudness — walk 1650 cm bracketed
   1625 heard / 1675 not; sprint 4950 cm bracketed 4925 heard / 4975 not; crouch at 742.5 cm
   keeps Wander; give-up 14.0096 s after a Stalk noise; a blocked noise is still heard 5/5
   (35 of 123 bearings blocked — the binary gate, R-A confirmed); `GAP19 VERDICT: PASS arms=11
   passed=11 failed=0 void=0 heard_mode=sense mismatches=0`
   (`_staging/roadmap/w26/w26_gap19_receipt.md`; result
   `_staging/roadmap/w24/gap19/gap19_pie_result.json` 31 763 B sha256 `f8c60ca5…`). The earlier
   w24 run `INSTRUMENT FAILED` (PASS 5 / FAIL 1 / VOID 5, `_staging/roadmap/w24/w24_gap19_receipt.md`)
   is history: attempts 12–15 and the four driver edits are recorded in the w26 receipt §2-§3.
   What stays `UNVERIFIED` is only the boundary *from a real player's footstep in a packaged
   build* — w92/w93 observed sprint→Charge (reach 4950 cm covers its 2 951 cm) but never
   bracketed a rejection with a logged distance.


**The gate analysis of 10-01 was correct and is still true of an idle pawn** — it is why six
recorded chase beats with players at `(0,0,0)` and `stamina=0.00/6.00` observed nothing.
`AGNThreat::OnPerceptionUpdated` is `GNThreat.cpp:2120`; both promotions are loudness-gated at
`:2152-2154`, `Charge` at `:2162`, `Stalk` at `:2166` (thresholds `GNThreat.h:56` 0.30, `:72`
0.75). `ReportNoiseEvent` has one owner in `AGNCharacter` (`Character/GNCharacter.cpp:2957`,
`:2962`); footsteps / landing / dying torch / breath are player actions (`:2957`, `:1215`,
`:2872`, `:2388`; constants `Character/GNCharacter.h:1677`, `:1702`, `:1184`, `:1142`), and the
w93 chase lure is the one scheduled emitter, reported at the player's position through
`ReportChaseLureNoise` (`GrandpaNightGameMode.cpp:2918`, `Character/GNCharacter.cpp:2972`).
**A pawn that does not move emits nothing** (except a beat's own lure). The flashlight-beam kill
(`GNThreat.cpp:2538` `SetState(EGNThreatState::Attack)` inside `TransitionCheck`, `:2481`) still
needs the beam on the player; the proximity kill (`:2597`, states Wander/Stalk/Charge and not
hiding, `:2588-2592`) does **not** need a heard player — an idle spawn player was killed in
`_staging/w92_runA.log:2218` (`elapsed_s=190.189`, `outcome=Caught`) and
`_staging/w92_runB.log:2291` (`elapsed_s=254.440`).

**And `expectedState` is a logged field, not a command.** `GrandpaNightGameMode.cpp:2870` is the
`chase start … expectedState=%s` `UE_LOG` inside `StartChaseBeat` (definition `:2805`), fed from
the beat rule's `ExpectedThreatState` (`GrandpaNightGameMode.h:144`; rows `:161`, `:172`), and
**never written to the threat actor by anything.** Reading `expectedState=Charge` as "the game
wanted him in Charge" reads a column header as data.

**Lesson:** *"unproven"* and *"unreachable"* are different words and the project paid for the
confusion. A runtime observation is evidence about a gate; only a reading of the gate tells you
the observation was always going to come out that way — and a sample that never emits noise
cannot test the hearing.

## 44. ⛔ "The cutscenes exist with `bindings=1`" — the assets exist, the system is INERT — 10-01

**`PlayCutscene` has ZERO callers.** Whole-module grep: `GNShotDirector.cpp:142` is the
*definition* (worktree; HEAD `:140`; the old `:139` is a `// Public API` banner);
`GNShotDirector.h:185` the declaration (the old `:161` is a
`UPROPERTY(EditAnywhere…)` line); every other hit is a comment or a
`UPROPERTY` naming it. **Not one call site.**

**The director actor is searched for, never spawned.** `AGNShotDirectorActor` appears 20 times:
19 are its own out-of-line definitions, and the twentieth is
`GrandpaNightGameMode.cpp:3103-3105` (worktree; HEAD `:3078`; the old `:1819-1821` is
post-sunrise code) — a **`TActorIterator`**, i.e. a *search* for an actor
expected to already exist, inside a "stop any live cutscene" path. There is no
`SpawnActor<AGNShotDirectorActor>` in the module. **The class that plays the cutscenes has never
been placed in any of the four levels.**

**And the receiver says the payload is inert, in its own log line**
(`GNCutsceneReceiver.cpp:940` in the worktree; `:789` is a `Cast`/`TObjectPtr` comment):

> `[GNLog] cutscene console: no UGNCutsceneReceiver in the world - a payload is INERT until a
> Director Blueprint adds an Event Endpoint on the sequence's event track and points it at
> OnCutsceneEvent`

⛔ **Citation correction:** this line is in `GNCutsceneReceiver.**cpp**:940` in the worktree
(`:789` at the time of the original correction), not `.h:789`. The
header carries the contract (`:26`, `:67`, `:114`, `:139`, `:144`); this string is in the
implementation. **Filing a citation against the wrong file is how a citation dies quietly.**

**This also moots §34's unresolved `bindings=1` / `binding_count 0` contradiction.** Whether the
camera-cut binding is present no longer decides anything, because nothing calls the function
that would use it. **A camera cut is not a cutscene.** §34's standing is unchanged — the
contradiction is still on the record — but it is no longer the question anyone was asking.

**Lesson:** *an asset existing is not a system existing.* Three `.uasset` files, a 500-line
director class, and a receiver component, with **zero** of them connected. `AGENTS.md` §4 listed
the cutscenes as "🚧 3 cutscenes now exist"; that is true and it is not a cutscene.

> ⛔ **SUPERSEDED AT HEAD — the Sequencer path is connected.** `8bd1597` gave
> `AGrandpaNightGameMode::SpawnCutsceneEndpoint()` a caller in `BeginPlay`, and a 360 s PIE night
> logs `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` (`79c43d0`).
> ⚠ `PlayCutscene` on `AGNShotDirectorActor` still has zero callers, and that is deliberate: it
> is a separate C++ shot-list system, not the Sequencer endpoint. `AGENTS.md` §4.

## 45. ⛔ "`EditorStartupMap`" — never documented anywhere, and it cost a week — 10-01

Not a false claim but a **trap that was never written down**, which is the worse failure. It is
now `AGENTS.md` §2.5 item 0 and §3 trap 7.

`Config\DefaultEngine.ini`, re-read this session:

```
:2   GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
:3   EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight
```

**Under `-ExecutePythonScript` the editor boots the park regardless of what the script believes
it is measuring.** `_staging\homecol_pie.py:12-13` — *"Because the editor boots cold
(EditorStartupMap is the park) and Home is loaded from disk here, reading PlayerStart_0 back in
this session IS the from-disk verification."*

**Five rounds of "floor" work were aimed at the wrong map** (§40). The run that finally got it
right is the one that added `map_name_assert`, now in every `levelL_*.json`:

```json
"editor_world_name": "L_HomeDawn",
"map_name_assert":   "L_HomeDawn",
```

**Rule: `load_level` explicitly, then assert `World->GetMapName()` three independent ways** —
`get_current_level()`, the engine's own `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>` copy line,
and a literal `GetMapName()` print. **And load once.** `homecol_pie.py:9-14` records the cost of
the other mistake: swapping worlds inside a slate post-tick callback caused
`EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"` and killed the run
that was supposed to verify the fix.

**Lesson:** *a default that points at a specific asset is a setting, not a neutral starting
point.* `GameDefaultMap` is what a player gets. `EditorStartupMap` is what **every measurement
in the project** gets unless it overrides it — and nothing in the project did, for a week.

## 46. ⛔ "100 tests, 100 pass, 0 fail" — 10-01

~~`Found 100 automation tests … 100 Success, 0 Fail, EXIT CODE: 0` (`_staging\testrun_full_100.log`).
The suite is green.~~ **→ SUPERSEDED. `Found 161`, 156 Success, 5 Fail. The `+` is load-bearing and
always was (§33).**

Counted by me with `[System.IO.File]::ReadAllLines`, counting **lines** — never
`.Matches.Count`, never `Measure-Object -Line`:

| Run | Log | `Found` | Success | Fail |
|---|---|---:|---:|---:|
| `-nullrhi`, all four `Gameplay*` files compiled | `_staging\testrun_wave_full.log` (721 127 B, 5 077 lines) | **L913** `Found 161 automation tests based on 'GrandpaNight+NightWithGrandpa'` | **156** | **5** |
| `-nullrhi`, those four renamed aside | `_staging\testrun_b29_nullrhi.log` | **L730** `Found 123` | 123 | 0 |
| RHI up, those four renamed aside | `_staging\testrun_b28_rhi.log` | **L838** `Found 129` | 127 | 2 |

**The 6-test difference is the render tests, and under `-nullrhi` they are not *skipped* — they
are never listed**, so they cannot appear in any count: `RendersPixels 0 · SettingsRenders 0 ·
RendersWithMeasuredContrast 0 · RendersThePatch 0 · MainHoverRendersTheAnimatedState 0 ·
PausePageRenders 0`, 0 occurrences each, whole file.

⛔ **The two numbers are one matched pair and must be quoted as a pair.** `Found 161` has **no
RHI-up counterpart on disk**, so "161 vs 129" is not a comparison — it is two different mornings.
**Pairing a count from one run with a delta from another is the §2.4 hazard wearing a lab coat.**

**The 5 failures are real defects, red on purpose** — they are the characterisation tests the
four gameplay lanes wrote on 30.09, which were authored to turn red when the level is fixed so
the finding must be rewritten rather than silently invalidated:

| Line in `testrun_wave_full.log` | Test path |
|---:|---|
| 3501 | `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` |
| 3579 | `NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` |
| 4525 | `NightWithGrandpa.Home.Assets.StairwellSpineIsNotAuthored` |
| 4645 | `NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured` |
| 5042 | `NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` |

`EXIT CODE -1` is UE's expected non-zero exit **because** tests failed; it is not an abort.
Build: `_staging\b20.log`, `Result: Succeeded`, 0 errors. ⛔ **Full LTO stays `UNPROVEN` (§36) —
`/GL` and `/LTCG` are in the flags, no log line shows LTCG running, and the link consumes 22
prebuilt engine import libraries.**

**Lesson:** a green automation run is a statement about the tests that were **found**, never
about the tests that exist (§33, standing rule 17). A red run is at least honest about its
denominator — **five red tests carry more information than a hundred green ones whose filter
was never checked.**

---

## 47. ⛔ `mesh yaw-180` is "hard state that must survive" — it is a doc claim with no measurement — 10-04

~~"`BP_Threat anim graph + saved Walk pins + mesh yaw-180`" — listed under **"Hard state that must
survive — do not touch"**.~~ (`Research\WAVE_BRIEF_2026-09-30.md:41`, header `:36` "Hard state that
must survive - do not touch".)

**→ RETRACTED. The line is real; the protection is not. A yaw-180 was never established by anything,
so "must survive" describes a fear, not a measurement.**

**A corrected float64 scan of the asset, run this session.** `Content\GN_Character\BP_Threat.uasset`
(**77 735 B**, mtime 2026-09-30 11:39:56), byte-pattern search for the IEEE-754 bit patterns:

| Pattern | Exact occurrences |
|---|---|
| float64 `+180.0` | **1** |
| float64 `-180.0` | **0** |
| float32 `180.0` | 0 |

**The instrument is proven by its own non-zero in the same run** (one `+180.0`), which is what
standing rule 11 asks for — a null is only as good as a nearby hit. ⛔ **`−180` never appears, so
"yaw-180" was never the authored value in that direction.**

**⛔ The brief's companion claim — "125 commits contain no yaw line for `BP_Threat` or `GNThreat.cpp`
" — is REFUTED as measured, and I am recording the refutation rather than the number.** This repo
has **147** commits (`git rev-list --count HEAD`; `git log --format=%H --all` also returns 147), and
only **10** touch `Content/GN_Character/BP_Threat.uasset` or `Source/GrandpaNight/GNThreat.cpp`.
Diffing those 10 yields **138** lines matching `yaw|rotation|AddLocalRotation`. Commit **`e1b2a494`**
is titled *"Correct the face yaw: -90, applied in BeginPlay as an absolute assignment"* and its own
message contains `66236f2 added a +90 deg mesh-component yaw` and
`GNFaceYawCompensationDeg  90.0f -> -90.0f`. ⛔ **There is a yaw commit. "No commit contains a yaw
line" is false, and the "125" is not reproducible against any count in this repository.**

**What the face actually measures — two independent routes, agreeing to 0.000°.**
`_staging\build\_face_yaw_pie_logcopy.txt:3381-3389` (a PIE run, not the editor):

```
:3381  rig-frame face azimuth (measured, orientation)   +90.000 deg
:3384  mesh component rel_yaw in PIE (measured)         -90.000 deg
:3387  => actor-frame face azimuth                      +0.000 deg
```

Route 2 agrees, in a different artefact: `_staging\build\eyes_emissive_ladder_pie_result.json:399`
— `rel_yaw -90.000 -> derived face az +0.000  delta 0.000`. And `_commit_msg_eyes_flicker.txt:8-10`
states the arithmetic: `face azimuth = rig(+90.000) + rel_yaw` → editor `90 + 180 = 270`, PIE
`90 + (−90) = 0`, *"his nose"*. **So `+90.000°` off-nose in the rig frame, two routes, `delta 0.000`
— that part of the brief is CONFIRMED.** The refuted part is the *protection*, not the measurement.

**Lesson:** *a "do not touch" list is a claim about history, and history is the only thing that can
establish it.* The mechanism is §29 in a different costume — the protected slot was occupied by a
wrong belief, so nobody looked for the commit that would have justified it. **A byte-scan of the
asset settles what a commit list cannot.**

## 48. ⛔ A C++ constructor cannot set a Blueprint child's component rotation — 10-04

~~"`AddLocalRotation(+90)` in `AGNThreat`'s constructor corrects the face yaw."~~ →
**→ REFUTED. It never reached the only actor the game spawns.** The fix must be an **absolute
assignment in `BeginPlay`**, and the reason is engine-structural, not a mistake in the code.

**The measurement, two actors side by side on this build**
(`Research\face_yaw_verdict_2026-10-03.md:89-94`):

| spawn | mesh `relative_rotation.yaw` |
|---|---|
| plain `AGNThreat` (no Blueprint) | **90.0** |
| `BP_Threat_C` (the Blueprint the game spawns) | **180.0** |

`face_yaw_verdict_2026-10-03.md:96-99`, verbatim: *"A Blueprint instance re-initialises its
components from the Blueprint archetype **after** the native constructor runs, so a relative rotation
written in the constructor is **discarded on `BP_Threat`**. The committed `+90` therefore produced 90
on a bare C++ actor and **left `BP_Threat_C` on its authored 180** — the one antagonist the game ever
spawns."*

**The engine line that does it, read this session.** `Runtime\CoreUObject\Private\UObject\UObjectGlobals.cpp`:

- `:4109` `PostConstructInit();` — called from the `FObjectInitializer` constructor, i.e. **after**
  the class constructor has run.
- `:4134` `void FObjectInitializer::PostConstructInit()`
- `:4163` `const bool bIsDeferredSubObject = Obj->HasAnyFlags(RF_InheritableComponentTemplate);`
  — *"`when this sub-object was created it's archetype object (the super's sub-obj) may not have
  been created yet`"* (`:4166-4170`)
- `:4233` `if (bShouldInitializePropsFromArchetype)`
- `:4242` `UObject* Defaults = ObjectArchetype ? ObjectArchetype : BaseClass->GetDefaultObject(false);`
- **`:4243` `InitProperties(Obj, BaseClass, Defaults, bCopyTransientsFromClassDefaults);`**

**`:4243` is the overwrite.** It runs after every constructor, so a constructor-written component
transform on a Blueprint-derived actor is not "set too early", it is **replaced**.

⛔ **The commit message records the second half of the trap, and it is the expensive half:**
`3f088603` — *"the committed +90 yaw compensation failed to reach the shipping actor … BeginPlay runs
AFTER the … The same trap is recorded at `Research/face_yaw_verdict_2026-10-03.md:109-111`."* And
`:99-101`: the commit's own `BeginPlay` receipt *"would have reported `applied=0`; it never ran,
because the frames it was checked against were captured in the editor world, where `BeginPlay` does
not execute."* **The fix existed, was correct, and was verified in a world where it cannot run** —
the same defect class as §45.

**Replacement rule:** *any per-instance component state on a `BP_`-derived actor is written in
`BeginPlay`, as an assignment, never in the constructor as an accumulation.* `AddLocalRotation`
compounds; `BeginPlay` must assign.

## 49. ⛔ The eye gate spent 20+ runs photographing a rect that could not pass its own band — 10-04

~~"Criterion 1 in band ⇒ the eyes are animating."~~ **→ the criterion was measuring the wrong
pixels, and the criterion itself is only satisfiable by a spatially flat patch.**

**Half 1 — the band can only be passed by a flat patch.** `_staging\build\_commit_msg_eyes_flicker.txt`
(criterion 1 = `(max-min)/mean`), measured over the same 24 frames at a 1.319 s sampling interval:

| rect | criterion 1 | verdict |
|---|---|---|
| pair patch `(734,439,60,60)` — E3's literal "60×60 both eyes" | **0.37801** | ✅ **PASS** |
| on-eye patch `(776,466,10,6)`, **nested inside** the pair patch | **0.00300** | ⛔ **FAIL** — *"the dead-LED reading"* |

`:32-35`, verbatim: *"**E4's band requires `min >= 0.55*max`, so it is satisfiable only by a spatially
flat patch**; a 60x60 patch holding two eyes also holds the dark hood between them, and criterion 1
passes by picking up the mask field the level lights, not the emissive."* And `:30-31`: *"between the
series extremes **the eye core moved +0.476% while the surround moved +63.29%**."* ⛔ **The passing
rect passed on the surround; the failing rect is the one actually on the eye.** `:38-39`: *"Objective
#7's "pixel-verified" is **STILL FALSE**, now for a measured reason rather than a wrong aim."*

**Half 2 — `MaterialExpressionTime` was not ignoring pause, and both nodes say so.**
`_staging\build\eyes_flicker_time_base_result.json:422` and `:428`, `"bIgnorePause": false`, **two
nodes**, and `:552-553`
`"Time: {\"override_period\": false, \"period\": 0.0, \"bIgnorePause\": false, \"bIgnoreGlobalTimeDilation\": \"UNVERIFIED\"}"`.

**Half 3 — the in-band numbers, which do NOT match the figures I was handed.** Same family of
artefact, `_staging\build\eyes_emissive_ladder_pie_result.json`:

| line | `c1_mid` | `c1_in_band` |
|---|---|---|
| `:520-525` | **0.12411** | **false** |
| `:557-562` | **0.29037** | **true** |
| `:594-599` | **0.29476** | **true** |
| `:631-636` | **0.27779** | **true** |
| `:668-673` | **0.25297** | **true** |
| `:705-710` | **0.29918** | **true** |

⛔ **The failing value is 0.12411 and the in-band cluster is 0.25297–0.29918.** The figures I was
briefed with — "0.02–0.05 FAIL stopped" and "0.285 IN BAND running" — **do not appear in any
artefact on disk.** Quoting them would be exactly this file's standing rule 20.

⛔ **GAPS, left open rather than filled.** I could **not** verify: (a) the `GetTimeSeconds()`-reads-
exactly-0.0-across-30-samples figure; (b) the "real time advanced 33.16 s" figure; (c) the
"20+ runs" count; (d) the "vertebral stack at the back of the hood" framing — the source says
*"the dark hood **between** them"*, which is a different location and I will not upgrade it. **A
sweep for `33.1[0-9]`, `GetTimeSeconds`, `vertebral` and `IN BAND` across `_staging` and `Research`
returned no matching receipt.** The pause finding above stands on its own two receipts; the
"photographing a paused game" framing is **`UNVERIFIED`** and is not asserted here.

**Lesson:** *a criterion whose band can only be met by a spatially flat subject will pass on the
surround and fail on the subject.* The pass was real, the verdict was wrong, and only a **nested**
second rect exposed it — a control that is a subset of the thing it audits.

## 50. ⛔ `UMovieScene` keeps the camera-cut track in a DEDICATED field — so the test could not go green — 10-04

~~"Both counters walked the root track list, so `cut_tracks=0` on a correctly authored asset is a
suspicious reading."~~ → **→ REFUTED IN THE OTHER DIRECTION, and it is worse than a stale reading:
on this engine the counters **could not** have gone green, whatever the asset contained.**

**The engine's own comment, verbatim, at the cited line.**
`Engine\Plugins\MovieScene\SequencerScripting\Source\SequencerScripting\Private\ExtensionLibraries\MovieSceneSequenceExtensions.cpp:87`:

```cpp
// Have to check camera cut tracks separately since they're not in the root tracks array (why?)
```

⛔ **That file is a PLUGIN, not `Engine\Source`.** A sweep of `Engine\Source` for
`MovieSceneSequenceExtensions.*` returns **nothing**; the file lives at
`Engine\Plugins\MovieScene\SequencerScripting\…`. **An earlier lane that searched only
`Engine\Source` would have concluded the citation was fabricated.** It is real, in a directory the
search never looked in. (Compare §29: a wrong hypothesis occupies the slot where the right answer
would have been found.)

**The same compensation appears three times in that one file**, not once: `:62-64`, `:87-92`,
`:116-120`. And the branch that creates it, `:141-148`:

```cpp
if (TrackType->IsChildOf(UMovieSceneCameraCutTrack::StaticClass()))
    return MovieScene->AddCameraCutTrack(TrackType);   // dedicated field
else
    return MovieScene->AddTrack(TrackType);             // root Tracks[]
```

**The dedicated field, verified by line:**

- `Runtime\MovieScene\Public\MovieScene.h:758` `UMovieSceneTrack* GetCameraCutTrack() const;`
- `Runtime\MovieScene\Private\MovieScene.cpp:1357` `UMovieSceneTrack* UMovieScene::AddCameraCutTrack( … )`
  — `:1369` `CameraCutTrack = NewObject<UMovieSceneTrack>(this, TrackClass, NAME_None, RF_Transactional);`
  and **`:1366-1373` never touches `Tracks[]`**
- `Runtime\MovieScene\Private\MovieScene.cpp:1379-1382` `UMovieSceneTrack* UMovieScene::GetCameraCutTrack() const { return CameraCutTrack; }`
- **The arithmetic proof:** `Runtime\MovieScene\Private\MovieSceneTimeHelpers.cpp:133`
  `int32 TotalNumTracks = MovieScene->GetTracks().Num() + (MovieScene->GetCameraCutTrack() ? 1 : 0);`
  — the cut track is **added to the count separately**, which is only necessary if `GetTracks()`
  does not contain it.

**And the alternative hiding-place is closed, with a control.** `GetMasterTracks` — **0** hits across
`Runtime\MovieScene`; the control `GetTracks()` — **48** hits, same sweep, same method. ⛔ **A null
with a non-zero beside it is a null you may quote.**

The project's own derivation is at `Source\GrandpaNight\GNCutsceneEndpoint.cpp:179-200`, and
`Research\cutscene_camcuts_spec_2026-10-04.md:768` closes the same door: *"`UMovieScene::GetMasterTracks`
could hide the cut track | **NOT AVAILABLE on 5.8** | `MasterTracks_DEPRECATED` at `MovieScene.h:1424`;
`GetTracks()` at `:706`; no `GetMasterTracks`"*.

**Lesson:** *a test that reads a container the engine does not put the subject in cannot fail, and
therefore cannot pass either.* The consequence is sharper than "the test was weak": **`Result={Success}`
on `CameraCutsAreBound` carried no information about the assets at all.**

## 51. ⛔ `AGENTS.md` §2.4's line numbers are ALL stale — every one — 10-04

~~"`Config\DefaultEngine.ini` … `[/Script/NavigationSystem.NavigationSystemV1]` header **`:816`** …
`!SupportedAgents=ClearArray` **`:861`** … agent values **`:862`** … `[/Script/NavigationSystem.RecastNavMesh]`
header `:766` … 864 lines."~~ → **→ ALL FIVE POINTERS ARE WRONG. Re-read this session, counted with
`[System.IO.File]::ReadAllLines`:**

| cited | actually holds |
|---|---|
| "864 lines" | **898 lines** |
| `:816` = `NavigationSystemV1` header | `:816` = `; polygon at all, so the antagonist stood inert for the whole night with` — **a comment** |
| `:861` = `!SupportedAgents=ClearArray` | `:861` = `; This line pins ENavigationBuildLock::AsyncLoadLock (0x20) ON.  UNavigationSystemV1::` — **a comment** |
| `:862` = agent values | `:862` = `; Build() early-returns at NavigationSystem.cpp:4460 while it is held, logging` — **a comment** |
| `:766` = `RecastNavMesh` header | `:766` = **empty** |

**The real pointers:** `:850` `[/Script/NavigationSystem.NavigationSystemV1]` · `:895`
`!SupportedAgents=ClearArray` · `:896` `+SupportedAgents=(Name="Default", … AgentRadius=44.000000,
AgentHeight=192.000000 …)`.

**The values are correct and the bake is real — only the pointers moved.** At 10-04, `:896`
carried **44 / 192**, and `Config\DefaultEngine.ini:814`'s `bForceRebuildOnLoad=True` forced the
re-bake. ⛔ **Re-pointed 2026-12-07: at HEAD the setting is `:888`** (`bForceRebuildOnLoad=True`;
`:814` is now an `FNavDataConfig` comment), and the `SupportedAgents` pair the block above calls
`:895-896` is `:935-936` under the `[/Script/NavigationSystem.NavigationSystemV1]` header at
`:890`, with `AgentHeight=196.000000`. ⛔ **A reader following `AGENTS.md` §2.4 to `:816` lands on a comment and would reasonably
conclude the navmesh config is missing.** That is the most expensive possible failure mode for a
stale pointer: it does not look like an error, it looks like an absence.

This is standing rule 20's fourth instance and its largest: *a value that never moved can still be
cited at a line that moved.* **Re-read `DefaultEngine.ini` before citing any line in it.**

> ⛔ **RE-POINTED AGAIN AT HEAD 2026-12-07 — the file is now 938 lines, and the 10-04 "real
> pointers" are themselves dead.** `bForceRebuildOnLoad=True` **`:888`** ·
> `[/Script/NavigationSystem.NavigationSystemV1]` **`:890`** · `!SupportedAgents=ClearArray`
> **`:935`** · `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=196.000000 …)` **`:936`** ·
> `[/Script/NavigationSystem.RecastNavMesh]` **`:841`**, with its do-not-author pair
> **`:842-843`**. The height moved 192 → 196 (`fabf85f`); the rest is the same value at another
> line. **The lesson is the one this section teaches: the pointers moved again, the values did
> not.**

## 52. ⛔ "`L_TowerNight` is `UNVERIFIED` in both directions" — REFUTED, the tower bakes — 10-04

~~"`L_TowerNight` is still `UNVERIFIED` in both directions — and the sharpest true claim is narrower
than either old one: the **recorded** bake band (`z 280..2210`) **disagrees with the ground floor**
(`z 0`), and the live bake has not been measured."~~ → **→ REFUTED. The tower bakes. The
"disagreement" compared the navmesh's bounds to the level's floor.**

`_staging\pie_L_TowerNight.log:2907`, verbatim:

```
[2026.10.01-11.43.52:661][  0]LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
```

and again at **`:3218`** after the world swap. Supporting lines in the same file: `:2914` and `:3220`
`ANavigationData::RebuildAll load time: 0.07s` / `0.10s`, and `:3236`
`FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 7.67s` — **a generator that
spent 7.67 s producing tiles is a generator that ran.**

⛔ **The instrument control, which is what makes this a measurement:** the same line's
`agent radius 44.0` is the authored §51 value. **A bake reporting the project's own agent radius is
a bake of this project's navmesh, not a leftover.**

**What the old "disagreement" actually was.** A Recast navmesh is generated **above** the walkable
surface — its bounds legitimately sit higher than a floor's `z`. Reading `z 280..2210` off the
navmesh and `z 0` off the ground floor and calling them contradictory compares **two different
objects'** extents. ⛔ **That is the §13 species applied to a navmesh: a geometric bound on the
mesh, read as a claim about the level.**

⚠ **Scope, so this does not over-claim.** This closes *"the tower does not bake"*. It does **not**
measure the tower's on-mesh coverage fraction, its island count, or whether its floor plan is
complete. Those remain `UNVERIFIED`, and §51's stale pointers mean the tower's *config* has never
been re-read at the lines now in force.

## 53. ⛔ `bCanJump=False` is INERT — and what actually stops the antagonist jumping — 10-04

~~"`Config\DefaultEngine.ini:896` sets `bCanJump=False`, so the antagonist cannot jump."~~
(worktree 2026-12-07: `bCanJump=False` is inside the `+SupportedAgents=(…)` entry at **`:936`**;
`:896` is `bShouldDiscardSubLevelNavData=True`) →
**→ REFUTED as a mechanism. The config line is real and it does nothing.**

**Measured sweep of the engine source** (`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`, `*.h` + `*.cpp`
— ⛔ **`C:\Users\Ignat\UE5.8` exists but is an EMPTY directory** (measured 2026-12-07; no 5.8
engine tree on this machine), so this is a 5.8-era sweep that cannot be reproduced at HEAD;
the engine source now lives at `E:\fortnite\UE_5.9\Engine\Source`, CL 60738873):

| what | count |
|---|---|
| `*.h` + `*.cpp` files under `Engine\Source` | **41 752** |
| lines containing `bCanJump` | **21** |
| of those, in `Runtime\NavigationSystem` | **0** |

⛔ **The zero is quoted with its control: the same sweep returned 21 non-zero hits**, so the absence
is a finding and not a broken search. (Two of the 21 are the unrelated identifiers
`bCanJumpToNativeFunction` / `bCanJumpToNativeVariable`; the navigation-side hits are
`Runtime\Engine\Classes\AI\Navigation\NavigationTypes.h:390` — the *field* — and
`NavMovementInterface.h:152` `return GetNavAgentPropertiesRef().bCanJump;`, both under
`Runtime\Engine`, **not** `Runtime\NavigationSystem`.)

**And the field is overwritten in the constructor the project already uses.**
`Runtime\Engine\Private\Components\CharacterMovementComponent.cpp:808` in UE 5.9 (`:801` in
5.8), verbatim:

```cpp
NavAgentProps.bCanJump = true;
```

**What actually stops him, verified this session:**
`Source\GrandpaNight\GNThreat.cpp:965` at HEAD (`:694` when this entry was written)

```cpp
GetCharacterMovement()->JumpZVelocity = 0.0f;
```

— beside `:963` `MaxWalkSpeed = WanderSpeed;` and `:964` `bCanWalkOffLedges = false;` at HEAD
(`:692`/`:693` in the 5.8-era file). **Three lines in one constructor, and only one of the three
is a navmesh-agent capability.**

⛔ **Correction to the figures I was handed, recorded because the register is the point:** the
sweep is **21** hits over **41 752** files, not *17 over 18 681*. I could not reproduce either number
from the brief; I report what my own instrument returned, and the control proves the null.

**Lesson:** *a config field that a constructor assigns unconditionally is documentation, not
behaviour.* `bCanJump` is written by `CharacterMovementComponent`'s own constructor, so a project
config value for it is read by nothing. **Read the constructor before believing a config line that
sounds like a switch.**

## 54. ⛔ `ReverbVolume` is not a UE 5.8 class — and its zero is a renamed class, not an absence — 10-04

~~"A name-table scan for `ReverbVolume` across the four `.umap` returns 0 — the reverb zones are not
authored as reverb volumes."~~ → **→ REFUTED. `ReverbVolume` is not a 5.8 class name at all, so the
zero measures a rename.**

**The class is `AAudioVolume`:** `Runtime\Engine\Classes\Sound\AudioVolume.h:152`
`class AAudioVolume : public AVolume` (forward-declared `:21`, listed in `World.h:2004`
`TArray<class AAudioVolume*> AudioVolumes;`).

**The rename is in the engine, in writing.**
`Runtime\CoreUObject\Private\UObject\CoreRedirects.cpp:3945-3946`, verbatim:

```cpp
CLASS_REDIRECT("ReverbVolume", "/Script/Engine.AudioVolume");
CLASS_REDIRECT("ReverbVolumeToggleable", "/Script/Engine.AudioVolume");
```

⛔ **`ReverbVolume` exists in 5.8 only as a `CLASS_REDIRECT` source name.** Sweeping
`Engine\Source` for it returns exactly those **2** hits and nothing else — **so a null from an
engine sweep is reported with its own control (2) rather than as an absence of a class.**

**The `.umap` scan, with the control that makes it mean something.** All four maps, ASCII name scan:

| pattern | `L_ParkNight` | `L_TowerNight` | `L_FactoryNight` | `L_HomeDawn` | total |
|---|---|---|---|---|---|
| `ReverbVolume` | 0 | 0 | 0 | 0 | **0** |
| `AudioVolume` | 8 | 8 | 6 | 12 | **34** |

✅ **The instrument is proven on a known-positive in the same sweep and the same four files** —
`AudioVolume` returns 34. ⛔ **Without that control the `0` reads as "no zones authored", which is
the opposite of the truth.**

**Lesson:** *a name that was redirected still resolves, and a sweep for the old name returns a clean
zero over a fully-populated asset.* This is §25's third instance and §13's general form: **a 404'd
class read from the outside as "the capability is missing."** **Always sweep for the current name
in the same run.**

## 55. ⛔ "The 13 reverb zones are inaudible" — all four assumed causes are irrelevant, and the real defect is an ordering bug — 10-04

~~"`reverb_plugin_effect: None`, no native master reverb, and `bIsUISound` — so the zones do
nothing."~~ → **→ REFUTED. The zones are LIVE. Three of the four named causes are irrelevant to
reverb, and the fourth misread a struct default as a setting.**

| assumed cause | verdict | evidence |
|---|---|---|
| "no native master reverb" | ⛔ **irrelevant** | master reverb is engine built-in; a null `ReverbEffect` is the normal path, not a disabled one |
| "`reverb_plugin_effect: None` means no reverb" | ⛔ **that IS the default** | `Runtime\Engine\Classes\Sound\ReverbSettings.h:84` `, ReverbPluginEffect(nullptr)` in the `FReverbSettings` constructor (`:78`) |
| "`bIsUISound` suppresses it" | ⛔ **`bIsUISound` is a PAUSE flag** | `Runtime\Engine\Classes\Components\AudioComponent.h:222` `/** Whether or not this sound plays when the game is paused in the UI */`, `:224` `uint8 bIsUISound : 1;`. **36 hits project-wide; not one is in any reverb path.** Its consumers are pause (`AudioDevice.cpp:4570` `if (!WaveInstance->ShouldStopDueToMaxConcurrency() && (bGameTicking || WaveInstance->bIsUISound))`, `:7762`), concurrency (same line), and pitch (`Runtime\AudioMixer\Private\AudioMixerSource.cpp:1417` `if (!WaveInstance->bIsUISound)` → `:1419` `Pitch *= AudioDevice->GetGlobalPitchScale().GetValue();`) |

**Reverb resolves PER LISTENER, by position — so a zone cannot be globally "off".**
`Runtime\Engine\Private\AudioDevice.cpp:4923` `void FAudioDevice::UpdateAudioVolumeEffects()`, `:4934`
`for (FListener& Listener : Listeners)`, and **`:4937`**

```cpp
GetAudioVolumeSettings(Listener.WorldID, Listener.Transform.GetLocation(), NewPlayerAudioVolumeSettings);
```

— into `FAudioDevice::GetAudioVolumeSettings(const uint32 WorldID, const FVector& Location, …)`
at **`:3616`**. ⚠ **`AudioDevice.cpp:3627`, cited alongside it, is inside that function but is an
audio-**occlusion** test** (`Proxy.BodyInstance->GetSquaredDistanceToBody(…)`), not the per-listener
dispatch. **`:4937` is the load-bearing line; `:3627` is not evidence of anything reverb.**

**The real defect: an attenuation-ordering bug, and the arithmetic is the engine's own.**
`Source\GrandpaNight\GNAudioDirector.cpp:2416-2500` (worktree; HEAD `:2414-2498`;
`:1853-1904` is music-trim / ear-mode code). The engine constructor,
`Runtime\Engine\Private\SoundAttenuation.cpp:73-77`, verbatim:

```
:73  , ReverbWetLevelMin(0.3f)
:74  , ReverbWetLevelMax(0.95f)
:75  , ReverbDistanceMin(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X))
:76  , ReverbDistanceMax(UE_REAL_TO_FLOAT(AttenuationShapeExtents.X) + FalloffDistance)
:77  , ManualReverbSendLevel(0.0f)
```

⛔ **`:75-76` read `AttenuationShapeExtents` and `FalloffDistance` at construction time — when both
are still zero.** The project then assigns the shape at `:2445`
(`Settings.AttenuationShapeExtents = FVector(FalloffCm, 0.0f, 0.0f);`), *after* those two lines have
run, and nothing refreshes them. `ReverbSendMethod` defaults to Linear (`SoundAttenuation.cpp:35`
`, ReverbSendMethod(EReverbSendMethod::Linear)`), so the degenerate ramp is the branch taken.
`Runtime\Engine\Private\SoundWave.cpp:3910-3915`:

```
:3910  const float Denom  = FMath::Max(ReverbSendRadialRange.Y - ReverbSendRadialRange.X, 1.0f);
:3911  const float Alpha  = FMath::Clamp((… - ReverbSendRadialRange.X) / Denom, 0.0f, 1.0f);
:3915  … FMath::Lerp(ParseParams.ReverbSendLevelRange.X, ParseParams.ReverbSendLevelRange.Y, Alpha) …
```

With `Min = Max = 0`: `Denom = 1`, `Alpha = 1` for any distance ≥ 1 cm, so `SendLevel = Lerp(0.3, 0.95, 1.0)
= 0.95`. ⛔ **Every spatialised source sent at MAXIMUM wetness at EVERY distance, permanently.** The
fix is `:2498-2500` (`ReverbInnerCm = AttenuationShapeExtents.X; ReverbDistanceMin = ReverbInnerCm;
ReverbDistanceMax = ReverbInnerCm + FalloffDistance;`) — **derived from the two fields the branches
above set, so each number has one owner.**

`GNAudioDirector.cpp:2473` (worktree; HEAD `:2471`; the old `:1876-1879` is an `AudioComponent.h`
low-pass comment) states the reason nobody caught it, and it belongs in this file:
*"Too wet and completely flat — never absent — which is exactly why it presented as 'the reverb
sounds wrong' rather than 'there is no reverb', and why nobody described 0.95-everywhere as
silence."* **A defect pinned at maximum is not an absence, and an absence-shaped search never finds
it.**

## 56. ⛔ `bEnableReverbSend` is read only inside `UpdateAttenuation` — so setting it false would be dead code — 10-04

~~"`bEnableReverbSend` is read at exactly one place, `ActiveSound.cpp:2055`, inside
`UpdateAttenuation`."~~ → **→ the CONCLUSION is confirmed and the COUNT is wrong. It is read at two
sites, and the fix is therefore "do not write it at all".**

Full engine sweep for `bEnableReverbSend`, **8 hits, and they separate into three kinds**:

| site | kind |
|---|---|
| `Runtime\Engine\Classes\Sound\SoundAttenuation.h:182` | the field |
| `Runtime\Engine\Private\SoundAttenuation.cpp:23` `, bEnableReverbSend(true)` | ctor default — **true** |
| `Runtime\Engine\Private\SoundAttenuation.cpp:87` `bEnableReverbSend = SoundAttenuationEditorSettings->bEnableReverbSend;` | editor-settings copy |
| `Runtime\Engine\Private\SoundAttenuation.cpp:220` | `operator==` |
| `Editor\DetailCustomizations\…\AttenuationSettingsCustomizations.cpp:501` | details-panel binding |
| **`Runtime\Engine\Private\ActiveSound.cpp:2055`** | **read #1** |
| **`Runtime\Engine\Private\ActiveSound.cpp:2213`** | **read #2 — not in the brief** |
| `Runtime\Engine\Classes\Sound\SoundAttenuationEditorSettings.h:18` | editor settings default |

⛔ **Both reads are in the same function.** `ActiveSound.cpp:2031`
`void FActiveSound::UpdateAttenuation(float DeltaTime, FSoundParseParameters& ParseParams, int32 ListenerIndex, const FSoundAttenuationSettings* SettingsAttenuationNode)`;
walking backwards from `:2213` for a column-0 `FActiveSound::` definition reaches the **same `:2031`**,
and there is no other top-level function between `:2031` and `:2213`. **So "exactly one place" is
wrong by one site and right by one function** — and the function is the part that matters.

**And the dry path provably never reaches it.** `ActiveSound.cpp:1182`
`if (bHasAttenuationSettings || bAudioLinkSpatializeAllSoundsCVar)` → **`:1184`**
`UpdateAttenuation(DeltaTime, ParseParams, ClosestListenerIndex);`, with the `else` at `:1187-1192`
setting `ParseParams.ReverbSendMethod = EReverbSendMethod::Manual;`. `bHasAttenuationSettings` is
false whenever `bAllowSpatialization` is false, because
`Runtime\Engine\Private\Components\AudioComponent.cpp:488` and `:752` both read
`bAllowSpatialization ? GetAttenuationSettingsToApply() : nullptr` and **`:826`** sets
`NewActiveSound.bHasAttenuationSettings = (AttenuationSettingsToApply != nullptr);`.

`GNAudioDirector.cpp:2523` (worktree; HEAD `:2521`; the old `:1926-1929` is the `EAR mode=…` log)
reaches the same conclusion and phrases it well: *"bEnableReverbSend
is read at exactly one place, ActiveSound.cpp:2055, inside UpdateAttenuation — which this path never
calls — so setting it false in the dry block would be **dead code wearing the costume of a fix**.
Measured on this build, not assumed."* ⛔ **Keep the conclusion, correct the count, and carry the
one-line correction into that comment next time it is next to the code.**

**Lesson:** *"exactly one place" is a count, and a count is the easiest claim in a codebase to be
one off.* The **function** was the load-bearing half and it held.

## 57. ⛔ `DirectoriesToAlwaysStageAsNonUFS` resolves against `Content\`, and its config section is `Game` — 10-04

~~"`DirectoriesToAlwaysStageAsNonUFS` in `DefaultEngine.ini` stages the loose audio."~~ →
**→ REFUTED twice over: the path is resolved against the wrong root, and the section is read from
the wrong file. The one-liner now sitting in three source comments is a silent no-op.**

**1 — it is `Content\`-relative.**
`Engine\Source\Developer\DeveloperToolSettings\Classes\Settings\ProjectPackagingSettings.h`
(**687 lines**):

- `:596` `* Note: These paths are relative to your project Content directory`
- `:598` `UPROPERTY(config, EditAnywhere, Category=Packaging, AdvancedDisplay, meta=(DisplayName="Additional Non-Asset Directories To Copy", RelativeToGameContentDir))`
- `:599` `TArray<FDirectoryPath> DirectoriesToAlwaysStageAsNonUFS;`

⛔ **`RelativeToGameContentDir` on `:598` is the declaration, and `:596` is the engine saying the
same thing in prose.** A value written as if it were project-root-relative resolves to a path that
does not exist, and **a staging path that does not exist stages nothing, silently.**

**2 — the section is `config=Game`, so `DefaultEngine.ini` is inert.**
`ProjectPackagingSettings.h:178` `UCLASS(MinimalAPI, config=Game, defaultconfig)` — the class body
begins `:179` `class UProjectPackagingSettings`. ⛔ **`config=Game` means `DefaultGame.ini`.** Every
`[...ProjectPackagingSettings]` key written into `DefaultEngine.ini` is read by nothing.

**3 — and `DirectoriesToNeverStage` does not exist in 5.8.** Sweep of `Engine\Source` (`*.h`, `*.cpp`):

| pattern | hits |
|---|---|
| `DirectoriesToNeverStage` | **0** |
| `DirectoriesToAlwaysStageAsNonUFS` *(control)* | **2** — `ProjectPackagingSettings.h:599` and `:615` |

✅ **The zero is quoted with its control in the same sweep by the same method**, so it is a finding.
⛔ **Writing a key for a property that does not exist is §25 and §41 in one line: it produces no
error and no warning.**

**Lesson:** *a config key has three independent ways to be inert — the wrong file, the wrong root,
and a property name that never existed — and all three look identical from the ini.*

## 58. ⛔ The camera-cut script was not idempotent — it grew a dead camera per run and the test could not see it — 10-04

~~"The camera-cut stage is idempotent: a re-run reuses the asset."~~ →
**→ REFUTED. It purged stale TRACKS and never stale BINDINGS, so every run appended one. The run
reported 0 failures.**

`_staging\build\author_cutscenes.py:1506`, verbatim: **"2026-10-04: A RE-RUN LEFT AN ORPHANED
CAMERA BINDING, AND THE RUN REPORTED "0 FAILURES"."** Measured across two runs of that file on the
same three assets, `:1510-1511`:

```
:1510  wave24b (29.09)  : "binding CREATED ... (bindings 0 -> 1)"   x3
:1511  this run (04.10) : "binding CREATED ... (bindings 1 -> 2)"   x3
```

and the fresh-process read-back at `:1515-1517`: `binding_count=2`, **BOTH** named
`"CS_01_Gate_Cam"`, **BOTH** carrying a `MovieSceneSpawnTrack` + `MovieScene3DTransformTrack` with
**the same 24 keys at the same four frames** — and exactly **ONE** camera cut, pointing at one of
them.

`:1519-1520`, verbatim: *"So the second binding is an **ORPHAN**: a spawnable that **still spawns a
CineCameraActor when the sequence plays**, that **no cut ever selects**, and that **nothing in the
run reported**."*

**The cause is structural, `:1522-1525`:** *"this stage REMOVES a stale CameraCutTrack and a stale
EventTrack at the top … but there was **no matching removal for a stale BINDING**, so every run adds
one and none is ever reclaimed. The file is not idempotent, and an asset that grows a dead camera
per run is not a re-author — it is an append."*

**And the acceptance test is blind to it by construction, `:1528`:** *"CameraCutsAreBound **counts
ROOT tracks** (`GNCutsceneEndpoint.cpp:189`), so an extra binding **cannot make it red**. Only a
fresh process that enumerates `binding.get_tracks()` sees it."* ✅ **`:189` re-read this session** —
`Source\GrandpaNight\GNCutsceneEndpoint.cpp:189` sits inside the block `GNCutsceneEndpoint.cpp:179-200`
headed *"THE CAMERA CUT TRACK IS NOT IN `MovieScene->GetTracks()`, AND THAT IS BY ENGINE DESIGN."*
**The blind spot and §50 are the same defect seen from two ends.**

**The fix, `:1531-1539`:** purge, not reuse — *"Reuse would need a reliable way to identify the
camera binding — its display name is the only handle available and this file **renames bindings right
after creating them**, so name-matching would be matching against its own output"* →
`:1536` `removed = _purge_camera_bindings(seq)`.

⚠ **Correction to the figures I was handed.** The source records the transitions **`0 -> 1`** and
**`1 -> 2`**. A **`2 -> 3`** step is the obvious next instance of the same mechanism but **that string
is not in the file**, and I will not cite it. ⛔ **Every asset carried at most 2 bindings as
measured — "3 orphan bindings" is not what the receipt says.**

**Lesson:** *idempotency is a property of the whole write, and purging half the artefacts is not
purging.* And a test scoped to a container the subject is not in (§50) reports green **by
construction**, not by luck.

## 59. ⛔ A frame-0 key could never be mirrored — so the player was NEVER locked during any cutscene — 10-04

~~"`MirroredEventCount` — a test asserts this is `> 0`, not `== 0`."~~ →
**→ REFUTED. `> 0` was green over a real defect: the player was never input-locked during any of the
three cutscenes, and the criterion could not have noticed.**

The retraction is already written into the source, which is the best receipt available.
`Source\GrandpaNight\GNCutsceneEndpoint.h:228-238` (worktree; the old `:163-169` is the
`PlayCutsceneByName` doc comment), verbatim:

> **"? WAS "A test asserts this is > 0, not == 0" - RETRACTED, because that criterion was green over a
> real defect. Every PIE log in this project's history reads `mirrored_events=6` against
> `event_keys=7`: the mirror was dropping `event_index=0` on all three cutscenes, and `> 0` never
> noticed. The dropped key is `SetGameplayFlag GN_InputLocked`, so THE PLAYER WAS NEVER LOCKED
> DURING ANY CUTSCENE."**

**The mechanism, and the arithmetic that makes it unavoidable.**
`GNCutsceneEndpoint.h:331-340` (worktree; the old `:236-243` is the EQUALITY criterion comment):
*"`MirroredUpToSeconds` was seeded `0.0`. So the first window was
`(0.0, Now]`: a key authored at exactly t = 0.0 evaluated `0.0 > 0.0` → false and was DROPPED, and
because every later window's `From` is `> 0` (Tick sets `From := To`, `:395`) no later window could
ever admit it. The dropped key was `event_index=0`, which on CS_01_Gate is `SetGameplayFlag
GN_InputLocked` — the author wrote "lock the player before frame 0 evaluates, not after"
(`author_cutscenes.py:269-270`), so the one key that could lock the player before the cutscene was the
one the window ate."*

**The half-open predicate, re-read this session.**
`Source\GrandpaNight\GNCutsceneEndpoint.cpp:958` (worktree; the old `:711` is
`FMovieSceneSequencePlaybackSettings Settings;`), verbatim:

```cpp
return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;
```

with `:950-957` explaining why neither `>= From` nor `> To` is admissible. **⛔ `958` is where the
`0.0 > 0.0` false is evaluated — the comparison was never the bug.**

**The fix is the SEED, not the comparison.** `GNCutsceneEndpoint.cpp:869`
`MirroredUpToSeconds = FirstWindowOpenBoundSeconds;` (worktree; the old `:659` is a refusal-branch
`UE_LOG`) with
`GNCutsceneEndpoint.h:354` `static constexpr double FirstWindowOpenBoundSeconds = -1.0e9;` and
`:424` `double MirroredUpToSeconds = FirstWindowOpenBoundSeconds;` (the old `:257`/`:317` are a
doc comment and unrelated code). `GNCutsceneEndpoint.cpp:1123-1129` (quote at `:1125-1127`; the old
`:810-812` is script-table loading):
*"a key at t=0 evaluated `0.0 > 0.0` false, and no later window could admit it. **The fix is the
SEED** (`FirstWindowOpenBoundSeconds`), not this test — `>= From` would double-fire every key landing
on a shared boundary."*

**And the criterion was replaced, not weakened.**
`GNCutsceneEndpoint.h:236-238` (worktree; the old `:171-173` is the `StopCutscene` doc):
*"The criterion is now an **EQUALITY** against the asset's
`CountEventKeys`, and the dispatched index SET must additionally be `{0 .. event_keys-1}`, each
once. A tally alone cannot see a doubled dispatch."* `Tests\GNCutsceneEndpointTests.cpp:1748-1749`
(worktree; the old `:1544-1546` is a `UWorld::CreateWorld` null check):
*"it held at **6 of 7** for every run in this project's history, and the dropped one was
`event_index=0` = `SetGameplayFlag GN_InputLocked`."*

⚠ **Two corrections to the identifiers and figures I was handed, recorded because they would not
survive a reader.** (1) **The flag is `GN_InputLocked`, dispatched by `SetGameplayFlag` — the strings
`ACTION_SET_FLAG` and `FLAG_INPUT_LOCKED` appear nowhere in `Source\GrandpaNight`.** The engine
name would have been unfalsifiable in a repo-wide grep. (2) **The log-occurrence count does not
reproduce.** Sweeping `Saved\Logs` + `_staging` (**980** `*.log`/`*.copy`/`*.sample` files, counting
lines with `[System.IO.File]::ReadAllLines`): `mirrored_events=6` = **51** lines, not 39; across
**53** distinct files. `event_keys=7` = **477** lines (it is printed once per plan line, not once
per run, so it is not a run counter). ⛔ **`Saved\Logs` rotates and the editor deletes backups
mid-session (§30, standing rule 14) — a log-occurrence count is a measurement of a file set, and
this one is quoted with its file set.**

**Lesson:** *a criterion that asks "did anything happen" cannot see "the first thing did not".*
`> 0` was satisfied by 6 of 7. **The denominator was the missing half of the assertion**, and the
same shape as §46's `Found N` / `N Success`: **compare against what exists, not against zero.**

## 60. ✅ CONFIRMED, NOT ADDED — `query_extent=(0,0,0)` is still stated as a rule — 10-04

Item re-checked rather than added, because a duplicate retraction is how this file grows a second
version of the truth. **§40 and standing rule 22 already carry it and both are intact as of this
edit** — §40's rule text reads *"**`query_extent` defaults to `(0,0,0)`, and a zero extent
matches nothing**"* (quoted there from the engine's own docstring at
`_staging\homecol_final2.json:5`, with the licensed control at `_staging\homecol_final4.json:10`
— `on_mesh=418`, park control 441/441), and standing rule 22 opens *"A default-valued instrument
parameter is a measurement of the caller, not of the world."* **Nothing in §47-§59 disturbs it,
and no second copy was added.**

⛔ **And this section is itself standing rule 20's next victim, caught in the act.** The first draft
of this paragraph cited the rule as `known-false-claims.md:1145`. That was the line number **before
§47-§59 were inserted above it**; §40's text now sits further down the file. **A pointer written
inside the file that the pointer lives in is the shortest-lived citation there is**, so it has been
replaced by a section number plus the quoted sentence — which cannot rot. **This is why §51 exists,
and it is why no entry in §47-§59 cites another entry of §47-§59 by line number.**

---

## 61. Two readings of one packaged night were wrong the same way - a number was trusted without a control - 10-26

Both were written as findings in `Research\beta0_receipt_2026-10-23.md`, and both were refuted by the
very files they came from:

1. **"The night measures mean 4.73/255, close to black."** Re-measured on a fresh packaged run, the
   first frame after PLAY is **mean 28.61** and the night holds at **30.2-30.3**
   (`_staging\w45_veil_measure.py`, content area `x 4..1276, y 31..720` = 876 408 px). The 4.73 came
   from a frame aimed up into the palm canopy, and a full 360 s night at that pose measures **4.32 on
   every one of its 19 samples** (`beta0_canopy_view.png` vs `beta0_night_settled.png` at 28.61).
   **A whole-frame mean is a statement about where the camera points, not about how the scene is lit.**
   The explanation stacked on top of it - "the first frame is the un-adapted exposure, so the opening
   second is darker" - died with it: at +4 s the frame is **28.61**, at +20 s **30.33**, at 360 s
   **30.26**. There was no gap to explain.
2. **"`PrintWindow` returned a torn frame: the window caption was repeated six times."** A pixel scan
   of the title band finds exactly **one** caption - glyph ink confined to `x <= 136`, **zero**
   non-white pixels past `x = 200` - and **155 of 155 captures across six runs** pass
   `_staging\w45_tear_check.py`. The repetition was *seen*, not measured. **A near-black frame is
   exactly where the eye supplies structure**, and "the OS caption drawn six times" is the kind of
   detail that feels too specific to have been invented.

**Rule:** a global statistic and a visual impression are both claims that need a control before they
earn a sentence. Both controls here were one command: a second pose for the mean, and a column scan for
the caption.

## Standing rules that keep this file from needing another entry

1. **A retraction is never a silent deletion.** Struck through, with the evidence, in place.
2. **`UNVERIFIED` is not "probably true".** It is a hole in the register, with a closing command.
3. **The boot log cannot establish a cvar's state in either direction** — see §7.
4. **A dark frame is not evidence of a dark object** — see §3 and
   [`tooling-contracts.md`](tooling-contracts.md) §5.
5. **A tool returning empty has more often been called with the wrong parameter name than asked
   a question the data cannot answer.**
6. **An inherited claim about geometry is a hypothesis, not a fact** — see §13.
7. **Re-reading the document that made a claim is not verifying it** — see §10.
8. **A screenshot is an artefact with a timestamp, not a statement about the present** — see §9.
9. **Nothing is claimed done without evidence in the table.** A deferred or unverified item is
   **not complete** under the project's own AUDIT rule. The register:
   `BUILD_REPORT.md` §0.13.9.
10. **The truth audit is the source of truth about the docs themselves**:
    [`Research/DOCS_TRUTH_AUDIT.md`](../../Research/DOCS_TRUTH_AUDIT.md).
11. **A `0` from a sweep is only as good as the file set it swept.** Re-count the files
    immediately before believing a null — 12 logs became 13, and the thirteenth held the proof —
    see §12.
12. **A property, pin or parameter name is versioned, not universal.** 5.8 spells
    `TextureSampleParameter2D`'s coordinate input `UVs`, not the 4.x/5.0 `Coordinates`, and
    `connect_material_expressions` answers a wrong name with a bare `False` and no diagnostic —
    `AGENTS.md` §2.5. **Probe the name once per build, then cache it.**
13. **All three of §25-§27 are the same shape: a name that did not exist, believed to be a thing
    that did not work.** A 404'd class, a deleted graph node, a `Brush_0` in a call that names
    `Brush`. **Each read from the outside as "the capability is missing." Prove an absence at the
    source — the engine header, the asset's name table, the archive's entry list — never at the
    call site, and never from a name you have not just looked up.**
14. **A log citation has two halves and both expire. Name the full filename, then re-open the file
    and confirm the line is still in it** — see §30. `Saved\Logs\` rotates, the live log's line
    numbers move as the session grows, and the editor has been observed **deleting backup logs
    mid-session at roughly one per 90 seconds.** A citation verified minutes ago can die
    unannounced. **A permanent anchor in a rotating log is not a rule, it is a fiction** — and it
    is worse than no rule, because it is phrased as permission not to check.
15. **A `0` from a sweep is only as good as the field name you swept for** — see §29. `snap_radius`
    returned 0 across all 14 logs while `probe=200cm` and `searched_extent=200cm` were both in the
    live one, because the binary had renamed the field. **Read the live format string, or read a
    real emitted line, before believing an absence.** Standing rule 12 and standing rule 11
    together: a null from an incomplete sweep *and* a null from a stale field name look
    identical, and both read like a finding.
16. **When two measurements of the same build disagree, report the disagreement — do not resolve
    it by preferring the newer one** — see §28. An editor-side sweep said the park navmesh was
    empty (`0/44`); a PIE run thirty minutes earlier said both endpoints were `on-mesh`. One of
    them is wrong and this documentation pass did not establish which. **A confident merge of a
    contradiction is a new fabrication, and it is the most expensive kind**, because it destroys
    the evidence that one side was ever wrong. §34 is the same rule applied to a single
    artefact rather than two measurements.
17. **A count taken from a log is a count of what was found, never of what exists** — see §33.
    `RunTests` is a prefix filter; 16 of 85 tests were named `GrandpaNight.*`, were silently
    skipped, and the suite still reported green. **A green run is a statement about the tests
    that matched, not about the tests that were written.** Get the denominator from the source
    and compare the two on purpose.
18. **A percentage needs its denominator *and its source channel*.** "26.7 % pinned" was cited
    for months while the exporter that would have written the pin weights wrote no vertex colours
    at all — see §37. **A weight, a hash, a count or a length with no stated provenance channel is
    a number that can outlive its own input.** Ask where the number was *read*.
19. **A name in a table is not a hash.** §32: a whole licence verdict was derived from a model
    *name* until someone checked the bytes and found a different model. **Anything "own
    generation" should carry a content hash or a generator version.** The 49 SFX and 12 ACE-Step
    cues are licence-clean precisely because they are pinned to a commit; the voice pack was
    pinned to a label.
20. **A value that never moved can still be cited at a line that moved** — §2.4's agent values,
    `GNThreat.cpp`'s `InitCapsuleSize` (`:44` and `:563` were both wrong; it is `:582`), three
    `GDD.md` line pointers, and every config line in `DefaultEngine.ini` after a block of
    comments was added. **Every one of these was a correct value with a stale pointer, which is
    the project's single most-repeated failure.** Cite the value *and* where you read it, and
    re-read it — do not inherit the number.
21. **A check is not a diagnosis.** §38 is the general form of the "he does not move" retraction:
    a gate that found a real defect (illegible tick strip) is still not a test suite, and an
    assertion that passes is still not a screen. **A passing assertion is a claim about a field;
    a render is the only claim about the screen.**
22. **A default-valued instrument parameter is a measurement of the caller, not of the world.**
    `query_extent=(0,0,0)` produced 1 681 confident `None`s and three rounds of work on a floor
    that was there — §40. The returned value was never wrong; the caller's argument list was.
23. **Prove the instrument on a world you already know, before you use it on one you do not.**
    The park is this project's control: navmesh 441/441, floor at z=20. A tool that returns
    zero *there* has told you about itself — §41, and the whole design of the `homecol_*`
    harness, which runs the park first and refuses to report a number if the park fails.
24. **A negative control that comes back non-empty invalidates the tool, not the world.**
    A mesh built deliberately as `REAL_no_collision` reported `convex=1` — §41. If you did not
    build the control, you did not measure the instrument.
25. **A count that will justify a level edit must come from a full census.**
    `find_actors(name=…)` filters on **label** and fails toward *manufacturing work* — §41. It is
    the one instrument in this project that reports a defect where there is none, and its output
    is a `.umap` edit.
26. **A log field that records an expectation is not a command.** `expectedState=Charge` is
    `UE_LOG` text — §43. Column headers are not data.
27. **An asset existing is not a system existing.** Three sequences, a director class with zero
    callers, and a receiver whose payload is inert by its own log line — §44.
28. **Assert which map you are in, or do not believe the number.** `EditorStartupMap` is the
    park — §45. **Load once**; swapping worlds in a tick callback leaks and kills the run.
29. **A wrong hypothesis occupies the place where the right answer would have been looked for.**
    §42: the search was for `animToPlay=None` while the real fault fired 69 times a second. A
    false lead is not inert — it is a searchlight pointed at the wrong wall.
30. **"Unproven" and "unreachable" are different words.** §43. A runtime observation is evidence
    about a gate; only reading the gate tells you the observation was always going to come out
    that way. **A default that satisfies itself proves nothing.**
31. **A test scoped to a container the engine does not put the subject in cannot fail, so it cannot
    pass either.** `UMovieScene` keeps the camera-cut track in a dedicated field
    (`MovieSceneSequenceExtensions.cpp:87`) — §50. `CameraCutsAreBound` counted root tracks and
    reported `Success` on assets with no cut track at all. **`Result={Success}` from a test whose
    subject it structurally cannot see carries no information.**
32. **Any per-instance state on a `BP_`-derived actor is written in `BeginPlay`, as an assignment.**
    `FObjectInitializer::PostConstructInit` re-initialises from the archetype *after* the
    constructor (`UObjectGlobals.cpp:4243`) — §48. `AddLocalRotation` in a constructor compounds and
    is then discarded; on `BP_Threat_C` the constructor's `+90` never existed.
33. **A config field that a constructor assigns unconditionally is documentation, not behaviour.**
    `bCanJump` is set `true` at `CharacterMovementComponent.cpp:808` in UE 5.9 (`:801` in 5.8)
    whatever the ini says — §53. What actually stops the antagonist is `GNThreat.cpp:965`
    `JumpZVelocity = 0.0f` at HEAD (`:694` in 5.8). **Read the constructor before believing a
    config line that sounds like a switch.**
34. **A config key has three independent ways to be inert, and all three look identical from the
    ini.** Wrong file (`config=Game` → `DefaultGame.ini`, §57), wrong root
    (`RelativeToGameContentDir`, §57), or a property name that never existed
    (`DirectoriesToNeverStage`, 0 hits, §57). **None of them produces an error.**
35. **A criterion whose band can only be met by a spatially flat subject will pass on the surround
    and fail on the subject.** `min >= 0.55*max` over a 60×60 two-eye patch read 0.378 while the
    10×6 on-eye rect nested inside it read 0.003 — §49. **Audit a patch with a rect nested inside
    it**; that control is what exposed it.
36. **A defect pinned at MAXIMUM is not an absence, and an absence-shaped search never finds it.**
    Every reverb send sat at `Lerp(0.3, 0.95, 1.0) = 0.95` forever, which read as "too wet", not
    "silent" — §55. ⛔ **`0.95-everywhere` was never described as silence, and that is why it
    survived.**
37. **Read a link response file, not a build log, for anything about linking.** §36a. The Shipping
    link's flags, object count and library set are all in one `.exe.rsp`; the 31-line log it was
    read from measures a *different target*. **And an unanchored flag search over a response file
    counts filenames** — a bare `/GL` returned 5 hits, every one inside a path like `GLTFExporter`.
38. **`DefaultEngine.ini` is 938 lines at HEAD and none of §2.4's five pointers survive.** §51.
    `:888` `bForceRebuildOnLoad`, `:890` the `NavigationSystemV1` header, `:935`/`:936`
    ClearArray + `SupportedAgents` (44/**196**), `:841` the `RecastNavMesh` header with its
    wrong pair `:842-843`. **The values never moved except the height (192 → 196, `fabf85f`);
    the pointers moved twice** — which is why this file keeps a rule about it.
39. **Cite the denominator, or the criterion is decoration.** `> 0` held at 6 of 7 for every run in
    the project's history while the player was never locked during any cutscene — §59. `Found N` is
    the same gap — §46. **A tally cannot see a doubled dispatch or a dropped first element; a set
    and an equality can.**
40. **A name that was redirected still resolves, and a sweep for the old name returns a clean zero.**
    `ReverbVolume` is a `CLASS_REDIRECT` source name for `AudioVolume`
    (`CoreRedirects.cpp:3945-3946`) — §54. **Sweep for the current name in the same run** and quote
    the control beside the zero.
41. **A search directory is part of the claim.** `MovieSceneSequenceExtensions.cpp` is real, at the
    cited line, verbatim — inside `Engine\Plugins`, not `Engine\Source` (§50). **A citation
    "unfound" in the wrong subtree is not a phantom; and a phantom-looking citation is not
    evidence of absence.**

---

## Append 2026-12-09 — retractions folded from the 2026-10 → 2026-12 truth passes

> **Preamble.** This section was folded by the docs-known-false lane from the documents of record
> (`AGENTS.md` §4, `docs/ROADMAP.md`, and the w17/w18 receipts). **Every entry's evidence was
> re-opened in this session** — the files, lines and the render below were read, counted or viewed
> here, not inherited from the brief that named them. Numbering continues from §61. Two candidates
> were already in the register, so they are recorded in §60's **CONFIRMED, NOT ADDED** form
> (§66, §67) rather than duplicated — a duplicate retraction is how this file grows a second
> version of the truth. Engine pointers were re-read under `E:\fortnite\UE_5.9` this session.
> The one `UNVERIFIED` item is a fact about the world (what removed a scale), not a pointer.

### 62. 🦴 "The 100× bone scale is the live cloth fault, and the unitsfix reimport is owed" — REFUTED 2026-12-08

~~"The Grandpa bind chain carries a 100× bone scale (metre→cm baked as bone scale at FBX import;
composed rows 100/100/100 both meshes, runtime `spine02 s=(100,100,100)`, `ClothGeometryScale=1.0`),
which freezes the 128 infinite-mass pins 100× off-seat and drags the sheet apart 216→5934 cm.
**FIX = reimport `Art/GN_Grandpa_v43.fbx` with correct units + re-bind the cloak.**"~~

**→ REFUTED 2026-12-08 at the reimport run's own positive control — nothing was imported, and
nothing was owed.**

- `_staging\unitsfix_probe_before.json:6` `"mesh_height_cm": 181.8651`; `:20` `"bone_count": 25`;
  `:49-175` every one of the 25 `local_scale` entries reads `[1.0, 1.0, 1.0]`. The file lists all
  25 bones and **not one differs**.
- The runtime gate agrees, from the same tree's RHI suite:
  `_staging\testrun_gate_final_rhi.log.copy:4755`
  `refbone scale gate: max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25`;
  `:4832` `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00`.
- `_staging\roadmap\editor_wave_receipt.md:409` — Stage C heading: "**STOPPED at §3.1's positive
  control; nothing imported**". `:430` the table's positive-control row reads expectation
  `≈ (100,100,100)` against **measured `(1,1,1)`**; `:431` "**1.0 on all 25** ⇒ composed = 1.0 for
  any parent chain"; `:433` the runbook's own stop condition fires; `:469` "**Nothing more is owed
  on Stage C**".

**What replaced it:** the live asset's bones are 1.0 and the mesh measures **181.8651 cm**, so the
196 cm capsule is reached by a **1.0777 component scale** (`GNThreat.cpp` derives it from the two
bounds), not by repairing a 100× chain. Importing the candidate would re-import the same
181.8651 cm geometry and delete and recreate the four working animations (`:463-466`).
⛔ **What removed the 100×, and when, stays `UNVERIFIED`** — `:456-459` records that the runtime
line reads 1.00 in every suite log back to 2026-11-07 and that `w116` is not the explanation.
**Do not invent a cause**; the register keeps the hole open rather than filling it.

### 63. 👁 "There is no hood geometry" — FALSE at HEAD, 2026-12-08

~~"The authored geometry is a CLOAK only — there is no hood geometry — so the hood/cloak beat is
half-delivered at most."~~

**→ REFUTED.** The hood is not a separate asset; it is geometry inside the joined character mesh,
in `GN_Grandpa_v43`'s `GN_Cloth` material slot.

- `_staging\roadmap\p1_3_cap_ruling_brief.md:16` — §0's heading: "Premise check — the **'no hood
  geometry'** constraint is stale". `:25` the row itself: "There is **no hood geometry** on the
  character | ⛔ **FALSE at HEAD** | The hood is part of `GN_Grandpa_v43`'s `GN_Cloth` material
  slot: **32,449 faces, z 12.73–181.87 cm**", described by the v4 import receipt as *"the garment,
  **hood included**"* (`w299_cloak_budget_2026-11-22.md:24-28`), bottom edge **z 147.4** against
  the cape rim at z 144.0 (`w167_grandpa_cape_2026-11-10.md:182`).
- `Research\evidence\w300_ship_front_196cm.png` — **viewed with the `read` tool this session**:
  the shipped frame shows the pointed black hood over the face. The claim is refuted by the
  product's own render, not only by a document.

**What survives, and it is narrower:** `:24` the cloth **asset** simulates a cape only (5,198
verts / 9,258 tris, z 12.728–144.002); `:40` *"What is genuinely absent is a **hood bone**, and a
**hood in the simulation** — not the hood."* **Replacement wording: the garment is delivered;
cape-only is a limitation of the simulation, not an absence of geometry.** Any sentence that says
"there is no hood" is now a false claim about a shipped asset.

### 64. 🧵 "`bShouldTick` gates Chaos Cloth ticking in UE 5.9" — the name does not exist

~~"`bShouldTick` is the Chaos Cloth tick gate; set it to stop the simulation."~~

**→ REFUTED — 0 hits, proven against a live control in the same tree.** `bShouldTick` returns
**0 matches** across `E:\fortnite\UE_5.9\Engine\Plugins\ChaosClothAsset`, while the control term
`SimulationDataCheckFinite` returns **10 matches** in that same tree — so the zero is an absence of
the name, not a dead search path (standing rule 15).

- **The real tick gate is a CVar:** `p.ClothPhysics`, default `1`, declared
  `...\Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp:59`
  (`TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, … ECVF_Scalability)`);
  `p.ClothPhysics.LODThreshold` sits at `:60`.
- **The finite check is a bool + CVar:** `bSimulationDataCheckFinite = true` at
  `...\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothSimulationProxy.cpp:55`,
  its CVar `p.ChaosClothAsset.SimulationDataCheckFinite` at `:56`, and the
  `if (bSimulationDataCheckFinite)` sites at `:959`, `:981`, `:1003`.

**Replacement:** gate ticking with `p.ClothPhysics 0`; keep
`p.ChaosClothAsset.SimulationDataCheckFinite` **on** or the non-finite warning and its `ensure`
are both compiled out of the branch and the failure goes silent. **A property name that does not
exist cannot be a switch** — probe the name at the engine source before believing a config line.

### 65. 🔊 "44 of 61 audio assets breach −4 dBTP, and 5 clip" — the 44 is a different asset class

~~"44 of 61 breach −4 dBTP and 5 clip."~~ **→ REFUTED, from the receipt that did the import.**

- `_staging\W6_RECEIPT.md:75` — the originals measure "**7 OVER_CEILING** (worst
  `MUS_Ambient_Factory` at **−0.08 dBTP**, i.e. at full scale) and **1 NO_DC**"; `:76` the shipped
  tree is **61/61 PASS**.
- `:78` — the receipt's own correction, verbatim: *"it says '44 breach −4 dBTP and 5 clip'. On
  **my 61** it is **7 and 0**. '44' is the *voice-line* count — a different asset class (the
  archive-only 12-channel WAVs, not in `Content/Audio/`). No clipping anywhere."*
- **Honest limit, stated in the same receipt** (`:82-83`): the attempt to decode the
  uasset-embedded PCM was **inconclusive 0/61**, and it says so. The chain that holds is: the
  engine's own recorded source path (61/61) + the payload actually changed (61/61) + those files
  verify 61/61 — **not** a sample-level read of the asset.

**Replacement:** over the 61 non-voice assets, **7 were over the ceiling and 0 clipped**; the
figure **44** belongs to the 44 voice lines and must never be quoted against the music/SFX set.
**Two asset classes, two counts, one number reused across them** — this is standing rule 18's
shape (a count with no stated source channel).

### 66. 🔌 "`set_actor_transform` treats omitted fields as identity / it zeroed the 27 factory actors" — CONFIRMED, NOT ADDED

**Already the register's §4**, including its 2026-12-07 mechanism correction. Re-checked this
session, not re-added:

- §4 still quotes `PyWrapperStruct.cpp:641` `PyGenUtil::ApplyParamDefaults(...)` and
  `MakeTransform`'s `Scale` default `FVector(1,1,1)`.
- Re-verified at the engine source this session:
  `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h:3945` reads
  exactly `static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));`.
- Corroboration, same conclusion from a different lane:
  `Research\standing_rule_corrections_2026-10-07.md:43` the signature is
  `(actor, xform, worldspace)`; `:46` *"There is no `location`/`rotation`/`scale`"* to omit;
  `:71` the 27-zeroed-actors incident is **`UNEXPLAINED`**.
  ⚠ *(Superseded — §4's 2026-10-07 evidence block, committed `a2c685c`, records that the incident
  is `UNEXPLAINED` and unrecoverable and that there is ZERO evidence of any zeroing. The `:71`
  pointer is kept here as history.)*

**No second copy was added.** §4 carries it; §4's operational rule — *always send the complete
transform* — is unchanged and still sound.

### 67. 🧪 "The suite is 178/178" (or any suite count quoted without a receipt) — CONFIRMED, NOT ADDED

**The rule is already in the register three times** — §33 ("68 of 68 tests pass" read as "the
suite is green"), §46 ("100 tests, 100 pass, 0 fail") and standing rule 17 ("a count taken from a
log is a count of what was found, never of what exists"). What this entry records is the current
receipt that supersedes the old pair:

- `docs\ROADMAP.md:219` — the suite of record on the merged w18 tree, 2026-12-09: **356 found /
  355 Success / 1 Fail** (`-nullrhi`) and **363 / 362 / 1** (RHI), both MISSING 0; the one red is
  the documented by-design chase-geometry test. **Never pair the two populations** — the 7-test
  gap is the render roster, which `-nullrhi` never lists.
- `docs\ROADMAP.md:186-188` states the rule in its own words: *"no new count exists until the
  merged build+suite lane runs and counts its own `Test Completed` lines."*

**178/178 and 184/184 were a 2026-10-01 receipt and were true of that day; quoting them as current
is the error, not a retraction of the run.** ⚠ This lane did **not** re-run the suite — the counts
above are quoted from the document of record, not measured here. **Count only from the current
run's own `Test Completed` lines, and date every count you quote.**

### 68. 🦴 "`GN_Grandpa_v43` is unused, and `BP_Threat` chooses the mesh" — REFUTED

~~"v43 is not the operative mesh; the Blueprint's editor reference decides which mesh runs."~~

**→ REFUTED from C++, worktree read this session** (`Source\GrandpaNight\GNThreat.cpp`, 2 624
lines):

- `:1172-1173` hard-codes the path:
  `DesiredMeshPath = TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")`.
- `:1188` `LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath)`; `:1192`
  `MeshComp->SetSkeletalMesh(V43)`.
- `:1180-1187` is an **idempotency guard, not a choice** — its own comment reads *"Already v43 --
  either the Blueprint set it, or BeginPlay ran twice"* — and a failed `LoadObject` leaves the mesh
  as-is (`:1188` is an `else if` with no fallback arm). **There is no branch choosing between two
  meshes and no fallback.**

**Replacement:** the mesh on screen is v43 **by C++ construction**. The `BP_Threat` editor
reference is irrelevant to what runs, and "v43 is unused" is a claim about the editor, not about
the game. The two defects v43 addressed (the jaw rod bisecting the face; the mask reading as a
flat photo card) are therefore in the shipped path — whether they *look* right remains a
render-gate question, not a code one.
