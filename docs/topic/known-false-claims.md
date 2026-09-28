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
| the values were "explicit … serialised on the actor" | **144 is the engine constructor default, so no agent value was ever serialised at all.** `Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27` — `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`, the default-argument pair of `FNavDataConfig` (`NavigationTypes.h:539`) |
| 35/190 were the right numbers | **The correct authored value is 44/192**, matched to `BP_Threat`'s collision capsule (`GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h) |

**And the location the fix was aimed at is a config property that does not exist.**

> ⛔ **`ARecastNavMesh` has no `SupportedAgents` property at all.** Writing one there produces
> **two lines of silent no-op that read like a fix.** The only nearby `SupportedAgents` is on
> **`ANavMeshBoundsVolume`** (`NavMeshBoundsVolume.h:22`) and it is a **`FNavAgentSelector` — an
> agent-*index selector***, meaning *which* supported agent the volume applies to, not what its
> radius is. A different thing, and an easy one to mistake for the right one.
>
> The **correct** location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents` —
> `UNavigationSystemV1::SupportedAgents`, a `TArray<FNavDataConfig>` (`NavigationSystem.h:418`),
> which is what Project Settings › Navigation System › Supported Agents edits.
>
> **And the engine says it outright.** `RecastNavMesh.cpp:4246`, verbatim:
> *"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project
> Settings > NavigationSystem > SupportedAgents to change AgentRadius."*
> The comment above it (`:4240-4245`) gives the reason: a navmesh built on a hand-edited
> `AgentRadius` **is discarded during registration with the navigation system.** So the old rule
> could not have worked even if it had been executed — the value set on the actor does not
> survive.

**Replacement rule:** `AGENTS.md` §2.4 · derivation: [`ai-and-npc.md`](ai-and-npc.md) §2.
⚠ **Still `UNVERIFIED` that any agent value is correct in the running build** — nothing is
authored in `NavigationSystemV1 > SupportedAgents` yet. `BUILD_REPORT.md` §0.13.9 item 4.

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

**Omitted fields are treated as IDENTITY, not as "no change."** A scale-only call **silently
zeroed 27 factory actors** — location (0,0,0), rotation 0 — and returned success. Nothing in the
log said otherwise.

**Rule: always send the complete transform.** Read the current transform, change the one field
you mean, send all of it back. Detail: [`tooling-contracts.md`](tooling-contracts.md) §2.1.

## 5. 🎮 "PIE writes are refused"

~~"`ActorTools.set_actor_transform` returns failure against PIE actors — PIE writes are refused."~~
**→ RETRACTED.** `set_actor_transform` against
`…UEDPIE_0_L_ParkNight…GNCharacter_0` returns `true` and the pawn actually moves. That single
correction is what made it possible to stage a real proximity kill and get the antagonist to
speak **without** solving synthetic key input into the PIE window.
`Research/CLAIMS_LEDGER.md:1876-1881`.

**Related and still true, in the opposite direction:** PIE has **never run** on this machine —
0 PIE markers across all 12 logs. See §12.

## 6. 🖥 "DLSS is dead / the DLSS cvars are inert dummies"

~~"`r.NGX.DLSS.Enable` … **inert dummies** — there is no DLSS plugin, the whole DLSS contour is
dead."~~ **→ RETRACTED 2026-09-27.**

**The plugin is installed** (`E:\GNight\Plugins\DLSS`, `log:2750` `PluginBaseDir
E:/GNight/Plugins/DLSS`, `:2764` `nvngx_dlss.dll found`, package recorded in
`DefaultEngine.ini:308-311` as `2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip` with a SHA256). SR and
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
⚠ `DefaultDeviceProfiles.ini:278-280` claims VSM is in the `sg.*` groups — **false, grep gives
0 matches.**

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

## 12. 🎮 "It fails in PIE" / "PIE has never been run"

**These are not in conflict — and the second reframes the first.**

Across **all 12 `.log` files**, a 6-marker sweep (`PIE:`, `PlayInEditor`, `LogPlayLevel`,
`RunUnderOneProcess`, `bIsRunningPIE`, `PIEInstance`) returns **hits = 0** — including the
17-hour session and the current one. **PIE has never run on this machine.**

**So every claim of the form "it fails in PIE" is really a "never-PIE" observation.** The
runtime-only suspects such a brief would list (`IsValid` on a component, `HasActorBegendPlay`,
CDO-vs-instance, editor-only delegate binding) are still **legitimate hypotheses**, but **none
of them can be evaluated from what is on disk**, because the code path they would break has
never executed in a recorded session.
`Research/threat_anim_diagnosis_2026-09-28.md` §2.

> **And the field everyone reaches for is a dead measurement:** `AnimationData.AnimToPlay`
> **returns `None` both when the animation is broken and when it is working** in UE 5.8. Never
> cite it as evidence of anything.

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

## 15. 🔊 "Audio assets are in the project and simply not imported"

~~"49 SFX and 4 masters are in the project, waiting to be imported."~~
**→ SUPERSEDED — the framing understates the gap.**

**Nothing is imported, and the C++ makes zero sound-playback calls.** A grep for
`PlaySoundAtLocation|PlaySound2D|USoundBase` over `Source\GrandpaNight\*.cpp` and
`Source\GrandpaNight\Character\*.cpp` returns **0 matches**. The only audio the engine can emit
today is the voice pack, via `GNVoiceSubsystem::PlayVoiceLine` (`GNVoiceSubsystem.cpp:487`), and
only **4 of 22** voice lines have a hard-coded trigger (`GNThreat.cpp:371,376,382,387`).

**So the 61 non-voice files are unreachable from the engine, and 18 of the 22 voice lines are
unreachable too.** Import is not the blocker; **wiring is.**
`Research/audio_coverage_gap_2026-09-28.md` §0.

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

---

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
