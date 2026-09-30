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

**Related, and now retracted in turn:** the companion claim that PIE had **never run** is itself
false — 7 PIE markers, one full six-hour night, 28.09 10:22. See §12.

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
> `GrandpaNightGameMode.cpp:196`, not a log observation — the binary *could* emit it, but never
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
| an anim delegate is missing `BlueprintAssignable` | **`GNThreat.h` has no anim delegate.** Zero `DECLARE_DYNAMIC_*` in the class; the module's only dynamic multicast delegate is voice, `GNVoiceSubsystem.h:79` |
| a BP event node must be bound | the handover is **`BlueprintImplementableEvent`** — `GNThreat.h:246-253` — invoked **unguarded** at `GNThreat.cpp:501,463,492`, so an unimplemented one is a legal no-op |
| `animToPlay=None` means the animation is broken | **a FALSE NEGATIVE.** It reads `AnimationData.AnimToPlay`, which `PlayAnimation` never writes in 5.8 |

**It demonstrably plays** — `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304`:

> `[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`

`mode=1` is `AnimationSingleNode` (`GNThreat.cpp:596`) and `live=` is read back off the
`UAnimSingleNodeInstance` (`GNThreat.cpp:610-611`) — the only field that proves **playback**
rather than intent. Read the log, not the property. See §12 for why the run itself was
previously denied.

**The real blocker is the navmesh, not the animation** — but 🚨 **the log line this entry
cited as the receipt for that does not exist.**

> 🚨 **RETRACTED 2026-09-29.** The line
> `threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0) snap_radius=200cm`
> **appears in 0 of the 13 retained logs.** Swept this session:
> `snap_radius` → 0, `nav projection` → 0, `rungs=` → 0 across all of `Saved\Logs\*.log`.
> The quoted text is a **source comment** at `GrandpaNightGameMode.cpp:313-315`
> (`// PIE logged this line verbatim, twice…` — itself a false claim) and is repeated at
> `GNThreat.cpp:46` and `:127-128`. The **live format string** at
> `GrandpaNightGameMode.cpp:406` emits **`rungs=(%.0f,%.0f,%.0f)cm reason=%s`**, *not*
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
| **a stale bake** | Named by the log. The bake at `NightWithGrandpa.log:3836` is real and current, but a bake predating the last art pass is not refuted by the existence of a later one. |
| ⛔ **the agent values** | **NOT the cause.** 44/192 is authored and baked, and the bake is in this very run: `NightWithGrandpa.log:3836` `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` Do not reopen §2 of this file on the strength of a failure that is downstream of it. |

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
existed only in a **source comment** (`GrandpaNightGameMode.cpp:313-315`, itself a false claim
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

## 36. ⛔ "Full LTO" — 30.09

~~"MSVC … `/Ox /Ot /GL` compile + `/LTCG` link, **full LTO** (`bAllowLTCG = true` in both
`Target.cs`)."~~ → **SOFTENED, not retracted.** The flags are genuinely in the response files, so
the intent is real. But **no LTCG line appears in any build log on disk**, and the Shipping link
consumes **22 prebuilt engine import libraries** — prebuilt third-party code is not compiled under
`/GL`, so whole-program optimisation cannot span it.

**"LTO enabled for project code" is defensible. "Full LTO" is not, and the bare phrase is the
kind that survives three hops into a summary and hardens into a fact.** Same shape as the
"in principle / not proven" caution already recorded for the build in `README.md`.

## 37. ⛔ "GN_Cloth is a cloth asset" / "the cloak is pinned 26.7%" — 30.09

~~"`GN_Cloth` … material … the cloak is a cloth sim; the sim mesh is 26.7% pinned (2 757 of
10 330 verts)."~~ → **Partly retracted, and the pin figure needs re-measuring before use.**

**`GN_Cloth.uasset` is 13 797 B and is a MATERIAL**, sitting beside four textures it owns
(`T_GNCloth_BaseColor` 1 576 057 B, `T_GNCloth_Normal` 3 240 473 B, `T_GNCloth_ORM`
3 004 673 B, `T_GNCloth_BaseColor_Dark` 1 066 182 B). **There is no cloth simulation asset in the
project at all.** So every line reading "the cloak must drape" or "`chaos_cloth_setup_spec`
assumes a hanging sheet" is a plan against an asset that does not exist. The lane starts from
nothing.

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
