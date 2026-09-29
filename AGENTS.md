# AGENTS.md — Night with Grandpa (Ночь с Дедом)

> **Lean entry point.** Orientation, rules, and pointers. Everything else lives in
> `docs/topic/`. If a fact is not here, it is in a topic file — do not re-derive it.
>
> **Rewrite 2026-09-28**, truth pass 2026-09-29. The previous AGENTS.md was 320 lines mixing
> rules, current state, per-topic reference and retracted claims. It is now a lean entry point of
> orientation; the detail moved to `docs/topic/` (9 files) with its evidence intact. Nothing was
> deleted — including the retractions, which are preserved as retractions, not as silence.
> **Truth audit:** `Research/DOCS_TRUTH_AUDIT.md` · **Retractions:** `docs/topic/known-false-claims.md`

---

## 1. The project

Original first-person survival-horror game on **UE 5.8.3** (C++ + Blueprints), inspired by
FNAF 4's night-survival loop only — the story is entirely original and nothing from FNAF is used.
Setting: a rain-soaked Soviet-styled park and leather factory, 1979. The antagonist is
**Дед / Grandpa**: a Stitchwraith-style thin metal endoskeleton in a black hood, with his own
grandfather's face (`antag.png`) stretched over the metal skull. Wet face, white eyes without
pupils, an over-long jaw, a "тс-с-с" whisper.

| | |
|---|---|
| Project | `E:\GNight\NightWithGrandpa.uproject` |
| Engine | **UE 5.8.3**, `++UE5+Release-5.8`, CL **58210709** (`Engine/Build/Build.version`) |
| Toolchain | MSVC 14.44.35207, `/Ox /Ot /GL` + `/LTCG` — **the only working path** (clang is a dead end) |
| Assets | `E:\GNight` — **this is a git repo** (recovery of authored work, see `.gitignore`'s own header) |
| Languages | RU/EN bilingual, 44 XTTS-v2 voice lines + synchronised subtitles |
| Distribution | **For friends, not commercially shipped** (owner, 2026-09-28) — see `docs/topic/licensing-and-provenance.md` |
| Quality bar | "офигеть круто" per LO. No silver bullets — iterate to result. |

**C++ classes — do not break, only extend:** `GNCharacter` (FP controller, in
`Source/GrandpaNight/Character/`), `GNThreat` (AI), `GNGameUserSettings`, `GNVoiceSubsystem`,
`GrandpaNightGameMode`, plus `GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`,
`GNUIStatics`, `GNSubtitleWidget`, and 8 test files under `Source/GrandpaNight/Tests/`.

---

## 2. Hard rules

### 2.1 🚀 RUN 10 AGENTS IN PARALLEL, EVERY WAVE — AND DELEGATE THE MAIN-THREAD WORK

> **Owner rule, permanent. Revised 2026-09-29.** Supersedes the earlier "max 2 subagents",
> then "8 in one turn", then the "main thread continues its own task" wording. The main
> thread is now an ORCHESTRATOR, not a worker.

1. **All 10 launch in a single wave, together.** Not staggered, not "4 then 4". One wave,
   one batch.
2. **The main thread DELEGATES work; it does not do the work itself.** This is the change
   that matters. The orchestrator's own job is: read the state, decide the lanes, write the
   briefs, enforce file ownership, verify the returned evidence, and commit. If the
   orchestrator catches itself editing a source file, writing a research note, or running a
   long command inline, that work belongs in a lane. **The main thread must never be the
   thing that blocks while agents sit idle.**
3. **No long blocking command on the main thread.** Anything over ~30 s (an editor launch, a
   UBT build, a REAPER render, an ingest run) is a lane's job, or is launched detached via
   `Start-Process` and polled later. The turn must stay responsive.
4. **STRICT single-owner file paths per agent. Two agents must NEVER write the same file.**
   Ownership is not ceremony — it is the whole rule. This has already failed twice in this
   project:
   - two agents concurrently edited `GNCharacter.*` and `GrandpaNightGameMode.*`;
   - a PowerShell batch edit collapsed a nested array and destroyed two test files.
   Each agent's brief must name the exact paths it owns, and the orchestrator must reject any
   brief with an overlapping path before launching. Read-only lanes (research, audit,
   web-verification) are the default; a write lane must justify its file list.
5. **Exactly ONE editor lane per wave.** The Unreal editor is a single shared resource and
   **UBT refuses to run while it is open**. The editor lane therefore owns **the build OR the
   editor, never both in the same wave.** No second agent may touch the editor, MCP `:8000`,
   UBT, or `Config/`.
6. **Build-green gates the editor.** Do not open the editor on a broken build. Order is
   always **kill → build → relaunch** (see §2.3). A failed build ends the editor lane; it does
   not escalate into "let me try it in the editor anyway".
7. **No agent abandons a lane.** If a provider fails (429, empty cold-start, connection
   error), revive it through resume/steering, or **serialise** the remaining work. Silently
   dropping the lane is a failure; finishing the work serially is a legitimate fallback.
8. **One web-verification agent per wave, mandatory.** Not "search the internet a bit" — each
   claim gets a link to a primary source, confirming or refuting the other agents' findings.
9. **Read-only by default.** Agents do not touch the editor, MCP, the build, or project files
   unless their brief says so.
10. **Every agent returns `file:line` / log-line citations** and marks anything it cannot
    check as `UNVERIFIED` rather than guessing.
11. **Update the todo list after EACH agent finishes**, not at the end of the wave.
12. **The wave's output is not done until verified.** An agent's claim is a hypothesis until
    the orchestrator has seen the log line, the file diff, or the render itself.


### 2.2 📏 Units and actor scale

1. **1 UE unit = 1 cm. Always.** `2.2 m` → `220`, never `2.2`.
2. **Park meshes are authored in METRES and must sit at actor scale 100**: `SM_Ground_Park_Geo`,
   `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`. Do not "normalise" them to 1.
3. **Everything else is authored in CENTIMETRES at scale 1**: factory, tower, house, all
   `gap_props`, all imported Poly Haven and ambientCG meshes.
4. **Mesh bounds do not check scale.** The error exists only *relative to actor scale* and is
   only visible next to an object of known size. Acceptance step: place the new mesh beside
   the player capsule (164 cm) or a factory wall (9 m) and look.
5. **Never "fix" scale by reading bounds and dividing.** That mistake is already documented
   at `Research/ground_checkerboard_root_cause.md:9-12`: ground read as 120 was treated as
   120 m, "fixed" to 1, and collapsed to 1.2 m.

Full detail: `docs/topic/levels-and-art.md`.

### 2.3 🔨 Build order is not optional

A live `UnrealEditor.exe` holds the Live Coding mutex. Any UBT run after it **fails in under
a second** with `Unable to build while Live Coding is active`, `Failed (OtherCompilationError)`,
and **zero compile errors**. Nothing is wrong with the code.

**Order: kill → build → relaunch.** `E:\GNight\_staging\rebuild_and_launch.ps1` already does
exactly this (`:9-10` kills and waits 6 s, `:14` builds, `:24-32` re-arms
`PackageRestoreData.json`, `:35-51` relaunches and polls for a real HTTP 200).
**Run the script. Do not hand-roll a UBT invocation after it.**

Full detail and the log evidence: `docs/topic/build-and-toolchain.md`.

### 2.4 🧭 Navmesh agent — corrected rule

**The live value was 144 / 35**, and 144 is the *engine* default
(`Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27`:
`FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`), so **no agent value was ever
serialised on either `RecastNavMesh`**. It ran shorter than the player's 164 cm capsule — a
silent AI blocker that presents as "the AI is dumb": no error, no log line, no assert.

**The correct authored value is 44 / 192**, matched to `BP_Threat`'s collision capsule
(`Source/GrandpaNight/GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h).

**The correct config location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`.**
`ARecastNavMesh` has **no `SupportedAgents` property at all** — writing one there produces two
lines of silent no-op that read like a fix. The only nearby `SupportedAgents` is an
agent-*index selector* on `ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`), a different
thing entirely. And `RecastNavMesh.cpp:4246` says outright:
*"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use
Project Settings > NavigationSystem > SupportedAgents to change AgentRadius."*

**Rule:** author agent values in `NavigationSystemV1 > SupportedAgents`, re-bake after any
art pass, and verify with `showdebug navigation` in PIE.
Full derivation: `docs/topic/ai-and-npc.md`.

> ✅ **This one is DONE, 2026-09-29.** Authored at `Config\DefaultEngine.ini:797-798` as **44 r /
> 192 h** (matching `BP_Threat`'s capsule) and baked —
> **`NightWithGrandpa_2.log:2941`** `LogNavigationDataBuild: Display: … agent radius 44.0.`
> **Do not redo it.**
>
> **Always name the full filename, and re-check it still exists.** During one correction
> session on 29.09 the editor deleted **all ten** of the 23.x backup logs that carried the same
> line at `:2981` — roughly one file per 90 s — and the live `NightWithGrandpa.log` holds the
> bake at a line number that **moves** as the session grows (`:2997` early, `:2990` later, and
> it has since grown past 4200 lines). **A citation naming a rotating log is dead on arrival.**
> `NightWithGrandpa_2.log` is the only stable anchor: it is not the live file and it holds every
> gameplay line cited anywhere in this project.
>
> The *open* navmesh problem is different and downstream: Grandpa never leaves spawn,
> **VERIFIED** at `NightWithGrandpa_2.log:3335` and `:3342` — both chases end
> `outcome=Timeout … threatState=Wander` with `threat=(0,0,96)` — plus
> `NightWithGrandpa_2.log:3402` `Unable to find RecastNavMesh instance`. The **sub-cause is
> `UNVERIFIED`**: there is no `threat nav projection FAILED` line in any retained log, so the
> claimed `snap_radius=200cm` receipt does not exist. See `known-false-claims.md` §26.

### 2.5 🔌 MCP tool contracts — five shapes that break the editor bridge

Each cost hours. Each is a class, not a one-off. Full detail and log evidence:
`docs/topic/tooling-contracts.md`.

| # | Contract |
|---|---|
| 1 | `set_properties` `values` is a **JSON string**, and the call is **all-or-nothing** |
| 2 | Array arguments are mangled on direct calls — use the programmatic toolset |
| 3 | `CaptureViewport` requires **all six** `annotations` keys |
| 4 | Light properties live on the **component**, not the actor |
| 5 | Both `PostProcessVolume`s are `bUnbound`; brush size is irrelevant |

Plus five that behave like contracts:
- **`set_actor_transform` treats OMITTED fields as IDENTITY, not "no change".** A scale-only
  call silently zeroed 27 factory actors. Always send the complete transform.
- **Actor paths must use the world's real outer name**, or the tool returns `null`, not an error.
- **`AssetTools.create_asset` wants a factory INSTANCE, not the class.** Passing
  `unreal.MaterialFactoryNew` raises `Cannot nativize 'MaterialFactoryNew' as 'Factory'
  (ObjectProperty)`; passing `unreal.MaterialFactoryNew()` works.
  (`_staging/build/ingest_level_materials.py:1846-1849`)
- **ambientCG zip members are named `<Set>_1K-JPG_<Map>.jpg` — the separator before the
  resolution block is an UNDERSCORE.** Matching `-1K-JPG_` finds **0 of 5** entries in
  `Asphalt002_1K-JPG.zip`; `_1K-JPG_` finds all 5. A wrong-looking glob that matches nothing
  looks exactly like a failed download.
- **`TextureSampleParameter2D`'s coordinate input is `UVs` in 5.8, not the 4.x/5.0
  `Coordinates`** — measured on this build, not assumed: `in='Coordinates'` returns `False`,
  `in='UVs'` returns `True` (`ingest_level_materials.py:1339-1343`). And
  **`connect_material_expressions` returns a bare `False` on a pin-name miss with no
  diagnostic** (`:1227`, `:1293`) — it never says which names it looked for. That silence is
  what blocked 14 PBR materials, and it reads exactly like "the build did not apply". Probe the
  pin names once per session, print them, then use them.

### 2.6 Other standing rules

- **Do not break working code.** GNCharacter, GNThreat, GNGameUserSettings, GNVoiceSubsystem,
  all four levels, the 44 voice lines, the `DefaultGame.ini` fixes, the ProjectID —
  extend, never discard.
- **Purchases are forbidden.** Free/repack sources only (fmhy.net, Reddit megathreads), with
  provenance recorded. A free giveaway under a marketplace EULA is still a licence: read it
  *before* inserting the asset (`Research/megascans_asset_list.md` §11).
- **No logins without the owner's say-so.** Sketchfab returns `HTTP 401` anonymously; one free
  account would unblock the birches. **That decision is LO's, not an agent's.**
- **Truth in docs beats convenience.** Any claim not backed by a file, a command, or a boot
  log is marked `UNVERIFIED`. It is a hole in the register, not a rounding error.
- **No greyboxes, no TODO stubs, no dead code** in shipped content.
- **Eyes after every iteration.** Every geometry/material iteration on Grandpa ends with a
  verdict on a render. Since 2026-09-25 the gate is the orchestrator's **native vision** via
  `read`, not `ask-eyes.ps1`. Before judging: `view_selected` + MATERIAL shading.
- **No silver bullets.** Build/smoke/inspect after every step; fix the root cause on failure,
  never suppress.
- **HDR/fmhy/repacks** are asset sources only, never config.

---

## 3. The three traps that cannot be learned from the code

1. **Mesh scale** — park in metres, everything else in centimetres. Invisible to bounds
   checks. Rule — §2.2, detail — `docs/topic/levels-and-art.md`.
2. **Navmesh agent** — ran at 144 against a 164 cm capsule. Silent AI blocker. Rule — §2.4,
   detail — `docs/topic/ai-and-npc.md`. **Closed 29.09; do not redo.**
3. **Build after launching the editor** — fails in 0.95 s with zero compile errors. Rule — §2.3.

Plus a fourth that is not a defect but a measurement trap:

4. **Auto-exposure makes single-frame screenshots unmeasurable.** `CaptureViewport` renders one
   frame before the eye adapts, so a dark scene reads as pure black. The 26.09 "park sky is
   86.7-89% pure black" and factory "95% black" figures were **measurement artifacts, not
   defects**. Rule and measured table: `Research/CAPTURE_EXPOSURE_ARTIFACT.md`.

---

## 4. Current state (short — details in the topic files)

**Works, verified on disk or in a log:** C++ builds green (`Result: Succeeded`, four new pairs
compile and link) · controls bound in C++ (7 actions, 10 `BindAction`, verified in source) ·
night GameMode and Grandpa's AI (state machine `Wander→Stalk→Charge→Attack/Retreat` is in the
source and compiles; **only `Wander` has been observed at runtime** — the navmesh failure below
keeps him at spawn) · Grandpa imported as a SkeletalMesh with 4 AnimSequences and `BP_Threat` ·
his Idle animation demonstrably plays in PIE (`log:3304` `mode=1 live='…GN_Idle'`) · DLSS SR/RR
and Reflex working · **all 4 levels exist**, `Content/` at **278** `.uasset` (135 Art, 61 audio,
61 audio-lossy mirror, 21 `GN_Character`) · 49 synthesised SFX, 12 music cues, 44 voice lines on
disk **and imported** · **PIE runs** and a full six-hour night completes to `OnNightSurvived`.

**Does not work, or unverified:**

| Area | State |
|---|---|
| Levels | **4 of 4 exist** — `L_ParkNight` 191 663 B, `L_FactoryNight` 342 988 B, `L_TowerNight` 109 063 B, `L_HomeDawn` 102 542 B. The real gap is **partially built**, not missing: Tower/Home lack an enclosing shell and the 39-slot material plan has never been run. Audit: `Research/level_reality_audit_2026-09-29.md` |
| Park art | `UNVERIFIED` **in both directions.** The only artefact that settled "greybox" is 20 h stale; the actor roster is 12 days stale. Cite neither verdict |
| Audio in `Content/` | **61 imported** — `Content\Audio\SFX\` 49 + `Content\Audio\Music\` 12, matching the director's `registry=61 clips` (`NightWithGrandpa_2.log:3252`). The open gap is per-beat playback: `BEAT HourMark … skipped reason=no-UGNAudioDirector` (`NightWithGrandpa_2.log:3331,3336,3338,3343,3360,3371,3374`) |
| Audio in-engine | 7.1.4 is **impossible**, not "unconfigured" — `SPEAKER_Count = 8`, no height speakers |
| Settings menu | Not built. Toggle scoreboard: 14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED |
| Cutscenes / chases | **None exist.** Sequencer **can** author an event key with a payload in 5.8 — `add_event_trigger_section()` → `get_channels_by_type(MovieSceneScriptingEventChannel)` → `add_key()`. The gap is **our MCP bridge**, not the engine; payloads are strings-only from Python. `docs/topic/known-false-claims.md` §25 |
| Trees in the park | None. Birch closed on existence and licence, blocked on retrieval (`HTTP 401`) |
| Navmesh | **Agent values are authored and baked: 44/192** at `Config\DefaultEngine.ini:797-798`, bake confirmed by `agent radius 44.0` (`NightWithGrandpa_2.log:2941`; **never cite the live `NightWithGrandpa.log` by line number** — it rotates, and all ten 23.x backups were deleted by the editor on 29.09 — it read `:2997` early on 29.09 and `:2990` later). **Open:** Grandpa never leaves spawn — **VERIFIED** at `NightWithGrandpa_2.log:3335` and `:3342` (`outcome=Timeout … threatState=Wander`, `threat=(0,0,96)`) plus `:3402` `Unable to find RecastNavMesh instance`. **Sub-cause `UNVERIFIED`** — no `threat nav projection FAILED` line exists in any retained log |
| PhysicsAsset | 2 bodies on 24 bones; and `CharacterMesh` is `QueryOnly` so it cannot block the player anyway |
| PIE | **Has run, and succeeded** — 7 PIE markers, 28.09 10:22, `UEDPIE_0_L_ParkNight`; a full night ended `night survived … event=OnNightSurvived` (`log:3373`) after 360.2 s. "Has never run" is retracted — `known-false-claims.md` §12 |
| GPU crashes | **15** crash bundles, each with a `.dmp`; the two `DEVICE_HUNG` dumps are decoded by nobody, but the decoder is installed — two commands, two minutes |
| BSP builder brush | **Leave it alone.** `RepairDefaultBrush()` re-spawns the 256 cm cube on every world init and `SetNotForClientOrServer()` keeps it out of every cook. It is also named `Brush`, not `Brush_0`. `known-false-claims.md` §27 |
| HDR | Never calibrated; two displays, neither confirmed HDR-capable |
| `antag.png` | **Unresolved.** Unattributed photograph of an identifiable person, sole source of the antagonist's face |

**Highest-value unblocked next steps** (no build, no editor, no config):
1. Decode the two `.nv-gpudmp` bundles — the decoder is installed and this is the only
   undiagnosed hardware fault left. Commands: `docs/topic/build-and-toolchain.md`.
2. Take a fresh `list_actors` roster of `L_ParkNight` after a save, or open
   `_staging/shots/park_scale100.png` and `park_D_sky.png` with your eyes.

**Full per-outcome state with a blocker for each incomplete item:** `README.md` §1.3.
**Nine-item `UNVERIFIED` register:** `BUILD_REPORT.md` §0.13.9.

---

## 5. Topic file index

| File | What it holds |
|---|---|
| [`docs/topic/build-and-toolchain.md`](docs/topic/build-and-toolchain.md) | Engine version, MSVC/LTO build, the Live Coding mutex, editor MCP and its `PackageRestoreData` fix, the git recovery repo, crash inventory, decode commands |
| [`docs/topic/levels-and-art.md`](docs/topic/levels-and-art.md) | The scale defect in full, `Content/` inventory, which levels exist, art pipeline, ambientCG/Poly Haven ingest, trees, puddles, exposure rule |
| [`docs/topic/audio-and-music.md`](docs/topic/audio-and-music.md) | What UE 5.8.3 can and cannot do, format contract, 49 SFX + 12 music + 44 voice, REAPER fold-down, the zero-playback-calls finding, MetaSounds gap |
| [`docs/topic/ai-and-npc.md`](docs/topic/ai-and-npc.md) | `GNThreat` state machine, the corrected navmesh-agent derivation, Grandpa's Blender rig, physics asset, cloth prep, animation-in-PIE diagnosis |
| [`docs/topic/rendering-and-dlss.md`](docs/topic/rendering-and-dlss.md) | Hardware targets and quality tiers, the NVIDIA feature-by-feature verdict with log lines, TSR vs DLSS, cvar precedence traps, HDR |
| [`docs/topic/horror-mechanics.md`](docs/topic/horror-mechanics.md) | The core loop, player parameters, chase and cutscene specs, difficulty, movement verbs, what exists in code |
| [`docs/topic/licensing-and-provenance.md`](docs/topic/licensing-and-provenance.md) | Every licence verdict with its primary source, the "for friends" distribution decision, `antag.png`, the Sangam exclusion, asset credits |
| [`docs/topic/tooling-contracts.md`](docs/topic/tooling-contracts.md) | The five MCP contracts plus the identity-transform and null-return traps, Blender sandbox limits, VLM gate status, proxy and tooling inventory |
| [`docs/topic/known-false-claims.md`](docs/topic/known-false-claims.md) | **Retractions and known-false claims, preserved as retractions.** Read before citing anything that sounds authoritative |

### Project documents (not owned by this restructure)

| File | What |
|---|---|
| [`GDD.md`](GDD.md) | Design document. Story and lore — do not rewrite. §3 partially superseded by §8 |
| [`README.md`](README.md) | Honest status report, per-outcome state table, controls table, asset provenance |
| [`BUILD_REPORT.md`](BUILD_REPORT.md) | Build receipt and the session-by-session record. §0.13 is the latest pass |
| [`AUDIO_SOURCES.md`](AUDIO_SOURCES.md) | 51-source audio provenance registry: 44 YES / 4 NO / 3 REPLACE |
| [`Research/DOCS_TRUTH_AUDIT.md`](Research/DOCS_TRUTH_AUDIT.md) | Claim → verdict → evidence → what changed. The source of truth about the docs |
| [`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](Research/CAPTURE_EXPOSURE_ARTIFACT.md) | Why single-frame brightness readings are meaningless, with the measured proof |
| `Research/*.md` (60 files) | Research briefs. Index: `Research/RESEARCH_INDEX.md` |
| `_staging/` | Build logs, validation reports, capture evidence, scripts |
