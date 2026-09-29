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
(`FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f` — `UNVERIFIED` in this
environment: the engine source tree is not on this machine, so the file/line cannot be
re-derived here; see `Research/ai_log_evidence_audit_2026-09-29.md` row 1). So **no agent
value was ever serialised on either `RecastNavMesh`**. It ran shorter than the player's
164 cm capsule — a silent AI blocker that presents as "the AI is dumb": no error, no log
line, no assert.

**The correct authored value is 44 / 192**, matched to `BP_Threat`'s collision capsule
(`Source/GrandpaNight/GNThreat.cpp:563` `InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h).

**The correct config location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`.**
`ARecastNavMesh` has **no `SupportedAgents` property at all** — writing one there produces two
lines of silent no-op that read like a fix. The only nearby `SupportedAgents` is an
agent-*index selector* on `ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`, `UNVERIFIED` —
engine source absent), a different thing entirely. And `RecastNavMesh.cpp:4246` says outright
*(`UNVERIFIED` — engine source absent; the sentence is restated on disk at
`Config\DefaultEngine.ini:752-755`)*: *"Changing AgentRadius directly on RecastNavMesh
instance is unsupported. Please use Project Settings > NavigationSystem > SupportedAgents
to change AgentRadius."*

**Rule:** author agent values in `NavigationSystemV1 > SupportedAgents`, re-bake after any
art pass, and verify with `showdebug navigation` in PIE.
Full derivation: `docs/topic/ai-and-npc.md`.

> ✅ **DONE, 2026-09-29.** Authored at **`Config\DefaultEngine.ini:817-818`**
> (`!SupportedAgents=ClearArray` then
> `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)`) under the
> `[/Script/NavigationSystem.NavigationSystemV1]` header at `:772`.
> ⛔ **`:797-798` is not it** — that is a comment about the async-loading lock.
>
> **Bake receipt, re-derived 2026-09-29:**
> `Saved\Logs\NightWithGrandpa.log:3024` —
> `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class
> /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
> Also `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941` (stable, 10 424 lines).
> **Do not redo it.**
>
> ### ⛔ There is no stable anchor. Name the full filename, then re-verify the line.
>
> ~~"`NightWithGrandpa_2.log` is the only stable anchor: it is not the live file and it holds
> every gameplay line cited anywhere in this project."~~
> **→ RETRACTED 2026-09-29. That file has ROTATED and holds no gameplay lines at all.** It is now
> 3 211 lines, opens `Log file open, 09/29/26 07:55:53`, and returns **0** matches for
> `LogGNLog`. Its `:3335`, `:3342`, `:3373` and `:3402` are **empty lines**, and its `:2941`
> is not the bake any more — that line moved to `:2997` and belongs to a *different session*.
>
> **The rules, which are the important part:**
>
> > **A citation is `full-filename.log:LINE` plus the exact text, and BOTH halves must come from
> > a command you ran in the current session.** Never inherit a line number from a brief, a
> > predecessor's notes, or another document. If you cannot re-verify it, write `UNVERIFIED` in
> > the sentence. **A permanent anchor in a rotating log is a fiction — and it is worse than no
> > rule, because it reads as permission not to check.**
> >
> > **A citation inherited from a brief, a predecessor's notes, or another document is not
> > evidence.** It is a claim with a file attached. On 2026-09-29 an audit of this very
> > section found **8 PAST-EOF, 4 WRONG-LINE, 1 PHANTOM-STRING and only 8 VALID** — every
> > failure was a wrong *pointer*, never a missing file.
> >
> > **Never report a zero without proving the instrument.** `rg` is not installed here, and
> > `Select-String -AllMatches` returns an **empty `.Matches`** on a string that is genuinely
> > present — a sweep using either reports "0 hits" for real evidence. Count line hits, never
> > `.Matches.Count`. Count lines with `[System.IO.File]::ReadAllLines`, never
> > `Measure-Object -Line` (it skips blank lines and under-counts).
>
> Two live hazards make this structural, not cosmetic:
> - **The editor deletes backup logs mid-session.** On 29.09 all ten of the 23.x backups carrying
>   the bake at `:2981` were removed, roughly one file per 90 s. A citation verified minutes ago
>   can die unannounced.
> - **`NightWithGrandpa.log` is truncated to a new session on every editor launch.** The
>   instance this section used to cite (its `:3836`–`:3970` band) is **gone from disk** — no
>   log on disk opens before `09/29/26 17:51:05`. The current instance is **3 631 lines**. The
>   same filename cited two hours apart gives two different answers. It is the best *current*
>   evidence, never a stable one. (Log-internal timestamps run ~5 h behind the `Log file open`
>   stamp, so an in-log `12.51` is wall-clock ~17.51 — do not read the two as one clock.)
>
> ### ⛔ RETRACTED 2026-09-29 — the "DISCONNECTION" diagnosis
>
> ~~"All three move requests log `threat_nav=on-mesh goal_nav=on-mesh … cause=both-on-navmesh-but-no-path`
> (`NightWithGrandpa.log:3920`, `:3955`, `:3959`); the fix must target **navmesh island
> disconnection**, a `TargetPoint` inside geometry, a `NavModifierVolume`, or a stale bake."~~
>
> **Three independent errors, each measured:**
> 1. `both-on-navmesh-but-no-path` occurs **zero times in all 14 logs on disk.** It is a
>    phantom string. The real line says **`cause=ok`**.
> 2. Those line numbers are **past EOF** — the live log is 3 631 lines. The quoted projection
>    text *is* real, but it lives at `NightWithGrandpa.log:3526`, not `:3907`, and there is
>    **one** move-request line in the log, not three.
> 3. **There is no disconnection.** `ISLANDS=1` with 840/840 adjacency links (§4). One island
>    holds all 441 samples and contains the threat.
>
> ### The real open defect: he does not move, and it is not navigation
>
> `_staging\nav_island_report.txt` (13:46, editor **and** PIE worlds, both pathfinding
> contexts) is the project's first genuine AI evidence, and it is healthy:
> `GRID 21x21 step=600cm on-mesh=441/441 (100%)` · `GRID adjacency: 840 tried, 840 linked
> (100%)` · `ISLANDS=1 sizes=[441]` · `island 0 … <== CONTAINS THREAT` ·
> `agent_radius=44.0; agent_height=192.0` · every `FAILED_DEST` still returns `path=Y`.
>
> `_staging\nav_patrol_report.txt` (15:43, 90 s of PIE) is where it breaks:
> `x range = 0.0 cm` · `y range = 0.0 cm` · `z range = 0.0 cm` · `max distance from start = 0 cm`
> · **`VERDICT patrols=NO`**. The `pfc_dest` column cycles through ~25 distinct Wander
> destinations while `loc` stays frozen at `(53.2, -106.4, 113.3)` to the tenth of a
> centimetre. He is issuing and accepting path requests and not stepping.
>
> Corroborating, same live run — `NightWithGrandpa.log:3540`:
> `threat move request state=Wander result=RequestSuccessful dest=(-839,-1273,20) dist=1472cm
> threat_nav=on-mesh threat_nav_travel=93cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm
> cause=ok`; and `:3559` `GetSimulationTimeStep() - Max iterations 8 hit … movement 'Falling'`.
> Note `loc z = 113.3` against a mesh floor of `z = 20` — **93.3 cm**, the same magnitude as
> `threat_nav_travel=93cm`. A capsule suspended above its own navmesh that never falls and
> never walks is the shape of the bug.
>
> **The fix must target that — not the agent values, not coverage, not islands.** Both chases
> still time out at `outcome=Timeout … threatState=Wander`
> (`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3335` / `:3342`, both VALID this session).
>
> ⛔ **`round4_nav_logpython.txt` is STALE, not contradictory.** Its `0/44` at `:168` and
> "the navmesh is still empty" at `:163` are accurate quotes of a file written at
> **07:56:18** — 5 h 50 min before the 441-sample grid that refutes it, and its own `:189-191`
> warns `>>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT.`
> It also measured 44 points on a rung ladder, a method that cannot see islands at all.
> When two measurements disagree, compare the *method* before the number. Detail:
> `known-false-claims.md` §28. Full evidence table:
> `Research/ai_log_evidence_audit_2026-09-29.md`.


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
stops him after 141 cm) · Grandpa imported as a SkeletalMesh with 4 AnimSequences and `BP_Threat` ·
his Idle animation demonstrably plays in PIE
(`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304` `mode=1 live='…GN_Idle'`;
also live at `NightWithGrandpa.log:3532`) · DLSS SR/RR
and Reflex working · **all 4 levels exist**, `Content/` at **278** `.uasset` (135 Art, 61 audio,
61 audio-lossy mirror, 21 `GN_Character`) · 49 synthesised SFX, 12 music cues, 44 voice lines on
disk **and imported** · **PIE runs** and a full six-hour night completes to `OnNightSurvived` ·
**tests 52/52 green, 0 fail** (`_staging\testrun_2026-09-29.log`).

**Does not work, or unverified:**

| Area | State |
|---|---|
| Levels | **4 of 4 exist** — `L_ParkNight` 191 663 B, `L_FactoryNight` 342 988 B, `L_TowerNight` 109 063 B, `L_HomeDawn` 102 542 B. The real gap is **partially built**, not missing: Tower/Home lack an enclosing shell and the 39-slot material plan has never been run **cleanly**. Audit: `Research/level_reality_audit_2026-09-29.md` |
| Park art | `UNVERIFIED` **in both directions.** The only artefact that settled "greybox" is 20 h stale; the actor roster is 12 days stale. Cite neither verdict |
| Audio in `Content/` | ✅ **61 imported and PLAYING.** `Content\Audio\SFX\` 49 + `Content\Audio\Music\` 12, matching `registry=61 clips` (`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252`). **The per-beat gap is CLOSED**: beds start (`NightWithGrandpa.log:3569` `music bed clip='MUS_Chase_1' … started=1`), stingers play and **voice lines play** (`:3574` `voice=EGNVoiceLineId::Grandpa01 played=1`). `no-UGNAudioDirector` is now **0** in the live log (it survives only in the 28.09 log, 9 hits). ⚠ `played=1` is the log's own claim — **a human has still not listened**; do not call audio "verified" on a log field alone |
| Audio in-engine | 7.1.4 is **impossible**, not "unconfigured" — `SPEAKER_Count = 8`, no height speakers |
| Settings menu | Not built. Toggle scoreboard: 14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED |
| Cutscenes / chases | **None exist.** Sequencer **can** author an event key with a payload in 5.8 — `add_event_trigger_section()` → `get_channels_by_type(MovieSceneScriptingEventChannel)` → `add_key()`. The gap is **our MCP bridge**, not the engine; payloads are strings-only from Python. `docs/topic/known-false-claims.md` §25 |
| Trees in the park | None. Birch closed on existence and licence, blocked on retrieval (`HTTP 401`) |
| Navmesh | ✅ **Agent values are authored AND baked: 44/192** at `Config\DefaultEngine.ini:817-818` (under the `NavigationSystemV1` header at `:772`; ⛔ **not** `:797-798`, which is a comment). Bake receipt: `Saved\Logs\NightWithGrandpa.log:3024` `LogNavigationDataBuild: Display: … agent radius 44.0.` — **never cite the live log by line number**, it rotates on every launch. **The navmesh itself is healthy and this is closed:** `_staging\nav_island_report.txt` (13:46) reports `on-mesh=441/441 (100%)`, `840/840` adjacency, `ISLANDS=1`, `agent_radius=44.0; agent_height=192.0`, every `FAILED_DEST path=Y`, in both the editor and PIE worlds. 🚧 **The open defect is NOT navigation:** `_staging\nav_patrol_report.txt` (15:43) shows 90 s of PIE with `max distance from start = 0 cm` and `VERDICT patrols=NO` — `pfc_dest` cycles ~25 Wander destinations while `loc` is frozen at `(53.2, -106.4, 113.3)`, ~93 cm above the mesh floor. Live run agrees: `NightWithGrandpa.log:3540` `cause=ok result=RequestSuccessful … threat_nav=on-mesh`, `:3559` `movement 'Falling'`. ⛔ The `cause=both-on-navmesh-but-no-path` diagnosis is **RETRACTED** — 0 hits in all 14 logs; so is `round4_nav_logpython.txt:168` `0/44`, which is **6 h stale** and self-invalidating at its own `:189-191`. §2.4 and `Research/ai_log_evidence_audit_2026-09-29.md` |
| PhysicsAsset | 2 bodies on 24 bones; and `CharacterMesh` is `QueryOnly` so it cannot block the player anyway |
| PIE | ✅ **Has run, and succeeded — twice.** 28.09 10:22, 7 PIE markers, `UEDPIE_0_L_ParkNight`, full night `event=OnNightSurvived` after 360.214 s (`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373`). **Re-verified 29.09 12:58**: full night at `NightWithGrandpa.log:3601` `night survived state=Win … night_hours=6.006 elapsed_s=360.330 event=OnNightSurvived`. "Has never run" is retracted — `known-false-claims.md` §12, §31 |
| Tests | ✅ **52 `Result={Success}` / 0 fail** (`_staging\testrun_2026-09-29.log`, counted from that file's own `Test Completed` lines). `GNTerminal` 5/5, zero `LOG CAPTURE` |
| GPU crashes | **15** crash bundles, each with a `.dmp`; the two `DEVICE_HUNG` dumps are decoded by nobody, but the decoder is installed — two commands, two minutes |
| BSP builder brush | **Leave it alone.** `RepairDefaultBrush()` re-spawns the 256 cm cube on every world init and `SetNotForClientOrServer()` keeps it out of every cook. It is also named `Brush`, not `Brush_0`. `known-false-claims.md` §27 |
| HDR | Never calibrated; two displays, neither confirmed HDR-capable |
| `antag.png` | **Unresolved.** Unattributed photograph of an identifiable person, sole source of the antagonist's face |
| Level materials | 🚧 **The 39-slot repoint did NOT run clean.** The only editor-driven `--real` run on disk ended **`build_round4_logpython.txt:906` `FAIL stage 5 had 3 failures`**, `:941` `REAL RUN COMPLETE -- 19.9 s, 0 warnings, 4 failures`, then `SystemExit: 1`. What it achieved: `:843` `stage 3: 18 built`, `:905` `stage 5: 31/34 meshes repointed`. The 3 failures are **missing geometry, not vegetation** — `SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground`, each `:871`/`:874`/`:886` `no .uasset found in /Game/Art/Tower or /Game/Art/Home`. The newest artefact, `_staging\build\level_materials_report.txt` (10:38), is a **`mode=DRY` PASS and carries no slot verdict at all**. There is **no foliage recipe and no foliage material in the project** (grep: 0), so a "three vegetation meshes remain" framing is not what the log says. Import the three `.obj` files and re-run before calling this done |

**Highest-value unblocked next steps** (no build, no editor, no config):
1. Decode the two `.nv-gpudmp` bundles — the decoder is installed and this is the only
   undiagnosed hardware fault left. Commands: `docs/topic/build-and-toolchain.md`.
2. Take a fresh `list_actors` roster of `L_ParkNight` after a save, or open
   `_staging/shots/park_scale100.png` and `park_D_sky.png` with your eyes.
3. **Settle the navmesh contradiction** — §2.4's `on-mesh` vs `round4_nav_logpython.txt:168`
   `0/44`. Nothing else in the AI lane should move until that is answered.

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
