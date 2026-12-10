# AI and NPC

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> **Truth pass 2026-12-09** (HEAD `820b5bf`). Source pointers are **HEAD** line numbers unless
> marked `worktree`; the working tree was being edited live by other lanes during this pass, so its
> numbers are a snapshot, and HEAD is the stable anchor. Every `file:line` below was re-measured in
> this session unless it is explicitly marked **history**. Status of record:
> [`docs/ROADMAP.md`](../ROADMAP.md).
> Related: [`known-false-claims.md`](known-false-claims.md) · [`build-and-toolchain.md`](build-and-toolchain.md)

## 0. Status at a glance — 2026-12-09

| Area | State | Evidence |
|---|---|---|
| Navmesh agent | ✅ authored **44 / 196** in `NavigationSystemV1 > SupportedAgents`; a 5.9 bake is logged. Surveyed per level with its sampling band: park **441/441** (`z=[20.0..290.0]`), home **418/441** (`z=[0.0..260.0]`), tower **441/441 on each ground plane z=0/100/200/280** — the w19 tower nav probe (2026-12-10) reads `PASS`, `on_mesh=441/441`, `islands=1`, and the upper planes are **sparse by measurement** (z=400/600 → 6, z=800 → 2, z=1200 → 1, z=1600 → 9, z=1960 → 10, z=2200 → 10), so E7's `0/441 at z=1050` is sparse upper geometry, not a broken bake (`_staging/roadmap/w19/tower_nav_probe.json`) | `Config/DefaultEngine.ini` (979 lines, re-read this session) `:931` header / `:976-977` entries / `:929` force-rebuild / Recast pair `:872-874`; bake `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3288`; survey `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:3696` / `:4199` / `:4231` (summaries `:4235-4237`); E7 z=1050 `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843` |
| Escalation ladder | ✅ **observed** — Charge at **58.1 s**, Stalk at **82.4 s** in the 5.9 PIE night; Charge also driven by one real sprint footstep in the packaged build | `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3885`, `:3965`; `_staging/w92_runC.log:2055` → `:2059` |
| Hearing pipeline | 🚧 Charge-from-footsteps is proven; **Stalk in a real run and the distance/occlusion maths are UNVERIFIED** | `_staging/w92_runC.log:2025` (a walk step at 0.5500 did not promote; the line carries no distance, so *why* is unmeasured) |
| Cloth | ✅ `CA_GN_Cloak` exists, is bound and simulates; E1 repaired the constraints 2026-12-07 and a **fresh process** re-opened them green | asset **1 406 888 B**, mtime 2026-12-07 11:52 (measured); `_staging/roadmap/e1_cloth_receipt.md`; `_staging/testrun_w99e1_nullrhi.log.copy:3864`/`:3866` |
| Mesh scale | ✅ the runtime derives **1.0777** from 181.9 cm → 196 cm. The **325.1 cm / 0.5906 / "1.7x oversized"** wording is **history** | `_staging/testrun_gate_final_rhi.log.copy:4832`; `_staging/unitsfix_probe_before.json` data `mesh_height_cm=181.8651`, `bone_count=25` |
| PhysicsAsset | ✅ new `GN_Grandpa_v43_PhysicsAsset` = **18 bodies / 17 constraints**, saved and read back in a fresh process (w18 E4); the old 2-body asset is still on disk | `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset` **32 699 B**, mtime 2026-12-09 14:48 (measured); `_staging/roadmap/w18/w18_wave_receipt.md` §E4 |
| Player blocking | ✅ **`Pawn → Block` lands at runtime** — the old "CharacterMesh is `QueryOnly` and Pawn ignores Pawn" is **refuted at HEAD** | `GNThreat.cpp:1020` `ApplyEndoskeletonCollision`, `:1108`; PIE `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3709` `profile=Custom enabled=3 objectType=5 pawn=2`; 6 tests Success at `_staging/testrun_w18merged_nullrhi.log.copy:6925`/`:6932`/`:6955`/`:6976`/`:6986`/`:7004` |
| Suites | ✅ **356 / 355 / 1** (`-nullrhi`) and **363 / 362 / 1** (RHI), MISSING 0, merged w18 tree 2026-12-09; the one red per population is the by-design chase-geometry test | `docs/ROADMAP.md` §2 |

## 1. `GNThreat` — the state machine

`Source/GrandpaNight/GNThreat.cpp`. States:
`Wander → Stalk → Charge → Attack / Retreat`. Hearing runs on **AI Perception**.

**Capsule:** `InitCapsuleSize(44.0f, 98.0f)` at **`GNThreat.cpp:891` (HEAD; `:892` in the live
worktree)** → **radius 44, height 196**. Commit `fabf85f` raised Grandpa from 192 to 196 cm; the
constructor comment at `:873` records why: `98, not 96: +4 cm of standing height (192 -> 196 cm),
asked for 2026-11-23.`
Player capsule: `Character/GNCharacter.cpp:55` (worktree and HEAD)
`InitCapsuleSize(34.0f, 82.0f)` → **34 / 164**.

> ⚠ **This line has been cited four different wrong ways**: as `GNThreat.cpp:44` (here until
> 30.09), as `GNThreat.cpp:563` (`AGENTS.md` §2.4), as **`:582`** (measured 30.09), and as
> **`:891`** (true at HEAD on 2026-12-07, and still `:891` at HEAD `820b5bf`; the live worktree
> reads `:892` because lanes are still inserting above it). The **height is no longer 192 either**
> — it is **196** from `fabf85f`. Re-derive both halves.

### 1.1 Perception, thresholds, and where a noise enters

- `AGNThreat::OnPerceptionUpdated` is **`GNThreat.cpp:1955`** (HEAD); its first gate is
  `:1962` `if (!bEnabled || bStagedHold || !IsValid(Actor))`.
- Both promotions are loudness-gated at **`:1988`** (`LastNoiseLoudness >= ChargeHearingThreshold`)
  and **`:1989`** (`LastNoiseLoudness >= StalkHearingThreshold`).
- Thresholds (HEAD): `StalkHearingThreshold = 0.3f` (`GNThreat.h:50`),
  `ChargeHearingThreshold = 0.75f` (`GNThreat.h:66`), `HearingRange = 4000.0f`
  (`GNThreat.h:99`). The three gait loudness values are 0.2475 crouch / 0.55 walk / 1.65 sprint —
  the pair straddles them, which is the design, not a coincidence.
- **The only two `ReportNoiseEvent` call sites in the module are player actions**:
  `GNCharacter.cpp:2957` and `:2962` (re-measured 2026-12-09). An unattended run with a silent
  player emits nothing, which is why the ladder went unobserved for weeks.
- The staged-hold seam is `GNThreat.h:219` `BeginStagedHold(...)` / `:225` `EndStagedHold()` /
  `:439` `bool bStagedHold = false;` (HEAD; implementation `GNThreat.cpp:1547`/`:1594`). It gates
  `OnPerceptionUpdated` because `UAIPerceptionComponent::Deactivate` leaves the listener registered
  on this engine — the component's own `:1957-1961` comment says so.

### 1.2 The ladder is observed — 2026-12-08 and 2026-11-05

- **PIE, 5.9, `L_ParkNight`, 360 s night (run 2):** `w10a_night2_…log.copy:3874`
  `threat state -> Charge`, and the driver line `:3885`
  `[w10a] PIE evasion chase ON at 58.1 s (state:charge), dist=3994.9 cm`; then `:3956`
  `threat state -> Stalk` and `:3965` `[w10a] PIE evasion chase ON at 82.4 s (state:stalk),
  dist=364.4 cm`. The later Stalk onsets in that log are repeats, not the first.
- **Packaged build, real input:** one sprint footstep `_staging/w92_runC.log:2055`
  `chase noise gait=sprint loudness=1.6500 sprintMult=3.00` put him into Charge on the next tick
  (`:2059` `threat state -> Charge`), with a committed move
  `:2071` `threat move request state=Charge result=RequestSuccessful dest=(-898,418,20)
  dist=2951cm accept=220.0cm … cause=ok`. That closes the "synthesised stimulus" caveat for the
  noise→Charge leg: `UAISense_Hearing` is live with a real player's footsteps.
- There is also a deterministic gate-level test,
  `NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges`, which drives the real private
  handler (`crouch 0.2475 → Wander`, `walk 0.5500 → Stalk`, `sprint 1.6500 → Charge`,
  `crouch-while-Charge → Charge`). It is the gate, not the hearing.

### 1.3 What remains UNVERIFIED

- **Stalk in a real run.** The w92 walk step at `_staging/w92_runC.log:2025`
  (`chase noise gait=walk loudness=0.5500`) did not promote him, and the line carries no distance,
  so *why* is unmeasured. Do not upgrade "the gate straddles the gaits" into "a walking player is
  stalked in the shipped build".
- **Hearing range and occlusion.** `UAISense_Hearing`'s own distance/attenuation was never
  measured end-to-end; a sprint at 3 443 cm was heard in w92, but the walk's distance is not logged.

### 1.4 Two closed defects in this class, both the same shape as a wider project pattern

- `IsAlreadyBound` guard, **`GNThreat.cpp:1495-1497`** (HEAD) — closes the 15.09 `Ensure` crash
  (`ScriptDelegates.h:1551`). **Compiled and exercised by every PIE run since; no dedicated
  assertion pins it.** Do not upgrade it to "verified".
- `bHasEnteredState` — **`GNThreat.cpp:1690` / `:1694`**, header `GNThreat.h:413` (HEAD). `State` already
  defaults to `Wander`, so `BeginPlay`'s `SetState(Wander)` used to hit the
  `if (State == NewState) return;` early-out and never reach the `MaxWalkSpeed` assignment. He
  patrolled the first night at the `ACharacter` default of **600 cm/s** while `wanderSpeed` is
  documented as **170**.

## 2. 🧭 The navmesh agent — corrected three ways

### 2.1 What was actually true (pre-2026-09-29 state, kept as history)

**The live value was 144 / 35**, and 144 is the **engine** default, not an authored project
value:

```
Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27
  const float FallbackAgentRadius = 35.f;
  const float FallbackAgentHeight = 144.f;
```
Re-read in the 5.9 tree this session (`E:\fortnite\UE_5.9`). That is the `FNavDataConfig`
default-argument pair (`NavigationTypes.h:540`, re-read:
`FNavDataConfig(float Radius = FNavigationSystem::FallbackAgentRadius, float Height =
FNavigationSystem::FallbackAgentHeight)`).

**So no agent value was serialised on either `RecastNavMesh`.** Both levels ran on the constructor
default. Corroborating (measured 2026-09-30, `_staging/navmesh/NAV_VALIDATION.md:563-566`, read
this session — **history, values since authored**): the 514-byte export block for
`RecastNavMesh-Default` in `L_ParkNight.umap` contains **exactly one float32 in the 1–1000 range
(32.0)** and no 34.0, 35.0, 144.0 or 190.0.

### 2.2 Why it matters more than either number

**A navmesh agent shorter than the pawn is a silent AI blocker that presents as "the AI is
dumb."** Nothing warns. The pawn walks a corridor the AI has no polygons for, `MoveToLocation`
resolves to nothing, and the only visible symptom is an agent that appears lazy. No error, no
log line, no assert.

Three consequences fall out of `144 < 164`:
1. **Navmesh under a 150 cm gap the player cannot pass** — the AI is given a route the player is
   not, which is worse than the reverse: it looks like a broken level, not a dumb AI.
2. **Navmesh straight through the 178 cm service-slot band** — the Tower's central mechanic
   (`Research/level_tower_spec_2026-09-27.md:1600` — *"The level's one real mechanic is a 178 cm
   gap"*). A 144 cm agent generates through it and the mechanic silently stops existing.
3. **Grandpa's capsule was never represented** — 192 cm when this was written, **196 at HEAD**
   (`fabf85f`) — so the gap between what the AI may traverse and what his body may traverse was
   unmanaged by anyone.

### 2.3 ⛔ Where a fix must and must not go

**Correct authored value at HEAD: `AgentRadius 44` / `AgentHeight 196`** — matched to the
threat's collision capsule (`GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)` = 44 r / 196 h;
commit `fabf85f`). The navmesh must represent the **largest** agent that must traverse it; the
player's 34/164 is the smaller one, and `FNavigationSystem` picks nav data by the nearest-fitting
supported agent — `UNavigationSystemV1::GetNavDataForProps`
(`NavigationSystem.cpp:2344` definition; the `BestFitNavAgent` search is `:2362-2417`; re-read in
the 5.9 tree, `Engine/Source/Runtime/NavigationSystem/Private/`). (The old `:6332` pointer named a
different function entirely.)

**Correct config location: `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`.**
That is `UNavigationSystemV1::SupportedAgents`, a `TArray<FNavDataConfig>`
(`NavigationSystem.h:423` in UE 5.9, re-read: `UPROPERTY(config, EditAnywhere, Category = Agents)
TArray<FNavDataConfig> SupportedAgents;`), the array Project Settings › Navigation System ›
Supported Agents edits.

> ⛔ **`ARecastNavMesh` has no `SupportedAgents` property at all.** Writing one there produces
> **two lines of silent no-op that read exactly like a fix** — the ini parses, the file is
> edited, nothing happens, and there is no error to notice.
>
> The only nearby `SupportedAgents` is on **`ANavMeshBoundsVolume`**
> (`NavMeshBoundsVolume.h:22`, re-read: `FNavAgentSelector SupportedAgents;`) — an
> **agent-*index selector***: it says *which* supported agent this volume applies to, not what its
> radius is. A different thing entirely, and an easy one to mistake for the right one.

> ⛔ **And the engine says so in plain text.** `RecastNavMesh.cpp:4782` (UE 5.9,
> `Engine/Source/Runtime/NavigationSystem/Private/NavMesh/RecastNavMesh.cpp`), verbatim:
> ```
> Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use
> Project Settings > NavigationSystem > SupportedAgents to change AgentRadius
> ```
> The comment above it (`:4776-4781`, re-read) explains why: a navmesh built on a hand-edited
> `AgentRadius` **gets discarded during registration with the navigation system.** The value set on
> the actor is not merely cosmetic — it is discarded, which is why the older "35/190 serialised on
> the actor" rule could not have worked even if it had been executed.

**The rule, corrected:**
1. Author agent values in **`NavigationSystemV1 > SupportedAgents`** — never on the
   `RecastNavMesh` actor.
2. Re-bake the navmesh after any art pass.
3. Verify with `showdebug navigation` in PIE, and read the live values off
   `RecastNavMesh-Default` (`nav_data_config.agent_radius` / `agent_height`) —
   the exact procedure is `_staging/navmesh/NAV_VALIDATION.md:596-613`.

### 2.4 ✅ CLOSED 2026-09-29 — and the values are now authored (pointers re-measured 2026-12-09)

⛔ **"Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet" is RETRACTED.**
The values are authored and baked. Re-measured against `Config\DefaultEngine.ini`
**2026-12-09 — the file is now 979 lines**:

- `[/Script/NavigationSystem.NavigationSystemV1]` header at **`:931`**
- `!SupportedAgents=ClearArray` at **`:976`**
- `+SupportedAgents=(Name="Default", … AgentRadius=44.000000,AgentHeight=196.000000,
  AgentStepHeight=45.000000, …)` at **`:977`**
- `bForceRebuildOnLoad=True` at **`:929`**, so the bake follows geometry instead of going stale
- the **wrong** section, for contrast: `[/Script/NavigationSystem.RecastNavMesh]` at **`:872`**
  with `AgentRadius=44.000000` / `AgentHeight=196.000000` at **`:873-874`**. Its own comment at
  `:864` reads *"THE FIX LIVES IN THE NavigationSystemV1 SECTION BELOW, not here."* Those two
  lines are a CDO agreement, not the authoring site.
- `!SupportedAgents=ClearArray` is load-bearing, not tidiness: the `:969-975` comment explains that
  `UNavigationSystemV1` seeds `SupportedAgents` with one engine entry (35/144) and a bare `+`
  appends, leaving index 0 = 35/144 and silently reverting the project on the next editor start.

> ⛔ **This pointer set has now been wrong FOUR times, and each time it was inherited.**
> `:816` / `:861` / `:862` / `:814` (pre-5.9), then `:890` / `:935` / `:936` / `:888` with the
> Recast pair at `:841-843` (the 2026-12-07 reading, 938 lines), and `docs/ROADMAP.md` §6.1 still
> carries that 938-line set. **The file has grown to 979 lines since.** The values never moved;
> only the line numbers did. **Cite the value and the section name. Re-derive the line.**

**Bake receipt (5.9):** `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3288`
`RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent
radius 44.0.` in the PIE night's own world. History: the 2026-09-29 receipt
(`Saved\Logs\NightWithGrandpa.log:3024`, that instance is gone) proved the same text under 5.8.

**The park navmesh on 5.9:** Stage A measured **441/441** on-mesh, **840/840** adjacency,
**islands 1**, agent **44/196** (`_staging/roadmap/editor_wave_receipt.md:310`); he demonstrably
walks.

### 2.5 The open items were Tower and Home — the "bake nothing" half is refuted (5.9 measured)

> ⛔ **SUPERSEDED 2026-12-08 — neither "bakes nothing" claim survives. Coverage, however, is
> Z-DEPENDENT for the tower and NOT closed.** The w10a editor survey
> (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy`, lines re-opened this session;
> grid table `editor_wave_receipt.md:308-321`):
>
> | Level | Grid | On-mesh | Islands (one-step) | Adjacency | Agent | Sampling band |
> |---|---|---|---|---|---|---|
> | `L_ParkNight` | baseline 21×21@600 | **441/441** | 1 (441 pts) | 840/840 | 44 / 196 | `z=[20.0..290.0]` (`:3696`; summary `:4235`) |
> | `L_TowerNight` | bounds 21×21 | **441/441** | 1 (441 pts) | 840/840 | 44 / 196 | `z=[-20.0..-20.0]` — **one plane only** (`:4199`; summary `:4236`) |
> | `L_HomeDawn` | baseline 21×21@400 | **418/441** | 1 (418 pts) | 792/840 | 44 / 196 | `z=[0.0..260.0]` (`:4231`; summary `:4237`) |
>
> **The tower's `441/441` is a single-plane result: all 441 samples landed at z=-20.0**
> (`:4199` `z=[-20.0..-20.0]`). It says nothing about coverage above the ground floor. A separate
> read-only probe at **z=1050** reads `tested=441 on_mesh=0` with an explicit `query_extent=300`
> (`_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`). **Both are measured;
> the honest claim is z-dependent coverage — full on-mesh near z=-20, empty at z=1050 — and this
> is a conflict awaiting the w19 nav probe (multiple planes), not a closure.**
>
> The plane sweep (11 z planes, 441 pts each) is the third measurement in the record:
> z=0/100/200/280 each project **441/441** onto the navmesh at z=**-20.0**; z=400 gives 9/441,
> z=600/800 give 2/441, z=1200 gives 1/441, z=1600/1960 give 9–11/441, z=2200 gives 11/441
> (`editor_wave_receipt.md:314-320`). It shows a complete ground floor plus small upper platforms
> and explains the recorded "bake band z 280..2210" as the **upper islands only** — but it does not
> sample z=1050 densely enough to settle the probe. Home reproduces the 5.8 baseline exactly
> (`:321`).
>
> ⚠ **Still not measured:** the tower's coverage beyond that 21×21 bounds grid, and any island
> count outside it (`editor_wave_receipt.md:320`, `:334`). The old "no floor" for Home was
> `project_point_to_navigation`'s default `query_extent=(0,0,0)` — `known-false-claims.md` §40.

`NAV_VALIDATION.md` §11 lists four unfixed volume defects. **These are the authoring record; they
have not been re-measured on 5.9**, and they no longer manifest as "no bake":
1. ~~**`L_TowerNight` and `L_HomeDawn` bake no navmesh at all**~~ (measured across 15 logs, 30.09).
   **SUPERSEDED — both bake and both were measured on 5.9.** The volume defects in (2)-(5) are
   still the recorded authoring gaps.
2. The **tower's** `NavMeshBoundsVolume` is short the yard by **400 cm in X**
   (`NAV_VALIDATION.md:21`); the 21×21 grid at ground level is fully covered anyway, so any effect
   sits outside the sampled area.
3. The **house's** volume tops out at **z 700** against a **900 cm** stairwell
   (`NAV_VALIDATION.md:329-338`) — the corridor spine is outside the volume. The bake is now
   measured (`known-false-claims.md` §40), so this is a coverage-shape question, not a "no floor"
   one.
4. Six `NavLinkProxy` are **60 cm wide against a 70 cm agent**, so `bEnabled` is a no-op for
   everyone.
5. Those same links are registered at r35/h190 when they exist **only for Grandpa**, who is
   r44/h196 at HEAD (`fabf85f`).

**The volume fixes remain owed from the art side; tuning the agent again will not help — the agent
is already correct.**

> ⛔ **Two diagnoses that both looked like this one and were wrong, now retracted:** the
> `cause=both-on-navmesh-but-no-path` string has **0 occurrences in 15 logs** (the real string is
> `cause=ok`), and "he never moves" came from **one 90-second frozen PIE sample**, which cannot
> distinguish *stuck* from *had not started yet*. He walks. `AGENTS.md` §2.4.

### 2.6 Why no test ever caught a level with no navmesh

**There is no test that asserts a navmesh exists.** That is the reason (2) above survived several
passes, and it is the same reason the 16 dead tests mattered: **16 of 85 declared tests never
executed** because they were rooted `GrandpaNight.*` instead of `NightWithGrandpa.*`, so
`Automation RunTests NightWithGrandpa` silently skipped them. Half of those 16 were the audio and
voice suites. ⛔ **That defect is CLOSED (2026-09-30): the filter is now
`Automation RunTests GrandpaNight+NightWithGrandpa`, which selects both roots — the merged w18 run
found **356** tests under `-nullrhi` (2026-12-09).** `build-and-toolchain.md` §1.2.

`NAV_VALIDATION.md` §12 holds a copy-paste block of the intended per-level values and bounds
volumes. Note that it too proposes **35/190** — see the correction above.
`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:730` additionally recommends a
`UNavigationSystemV1::ProjectPointToNavigation` call inside `SpawnThreat()` (~5 lines, works on
all four levels, same class of fix as the `IsAlreadyBound` guard), because a spawn point even
slightly inside geometry resolves unpredictably and makes `MoveToLocation` fail from an
off-navmesh start. And `BUG-T2` in the same file: `Retreat` targets 24 m straight-line off a 5 m
deck, which is a no-op on the Tower and freezes Grandpa in the player's face for the full 8 s
`RetreatDuration`.

## 3. Grandpa — the Blender rig

> **Art-side section. Last measured 2026-09/10; not re-measured in the 2026-12-09 truth pass.**
> Treat every Blender datum below as the art-pipeline record, not as a current engine fact. The
> engine-side facts that *were* re-measured are in §0, §3.3 and §4.

### 3.1 Scene inventory

- **Armature `GN_Endo`:** 24 named bones (root / pelvis / spine_01-03 / neck / head / jaw, plus
  `.L`/`.R` clavicle, upperarm, forearm, hand, fingers, thigh, shin, foot). Height ~1.82 m,
  proportions audited (arms 0.80 m, head reduced to ~7 figure-heads). ⚠ The **imported v43 mesh**
  measures **25 bones** at runtime (`_staging/unitsfix_probe_before.json` data `bone_count=25`) —
  the Blender armature inventory and the imported skeleton are not the same count.
- **Metal body:** ~55 primitive meshes (bars, joints, rib rings, pelvis plate, shoemaker's hooks)
  — all rigid-parented to bones (`parent_type = BONE`).
- **Jaw:** the `jaw` bone is correctly oriented (head at the temple `(0,-0.062,1.735)`, tail at
  the chin); `ChinPlate` / `JawRod` follow.
- **Face:** `GN_FaceMask` — a 30 × 38 grid from 478 MediaPipe landmarks of `antag.png`, UVs
  pixel-exact (0..1 over the face bbox), depth from the z-channel. Material `GN_Face` uses
  `antag.png` (1080 × 1080, AI-generated — owner ruling 2026-12-08, `docs/ROADMAP.md` P1-6).
  ⚠ **The mask's material can be lost on OBJ import** — it was reassigned by hand once. **Check
  `mats=[]` on the mask after any rebuild.**
  ⛔ **Measured constraint on this material, 2026-10-03 — pore detail and SSS are UNREACHABLE, and
  no amount of tuning changes that.** Byte scan of `Content\GN_Character\GN_Face.uasset`: it
  references **exactly two textures** (`antag_face_4k`, `antag_eye_mask_4k`), contains **no
  normal-map expression input**, and its shading model is **`MSM_DefaultLit`** (the only `MSM_`
  token present). So: **no Normal input ⇒ no normal-driven pore detail; `MSM_DefaultLit` ⇒ no
  subsurface scattering.** Both require re-authoring the material, not editing a value.
- **Hood / cloak:** `GN_Hood` (open at the front, cutout above the face) + `GN_Cloak`
  (sinusoidal folds, heavy drape to the hem), material `GN_Cloth` (black, roughness 0.85).
  ⛔ **2026-12-07 measurement: the hood is in the character mesh, not the cloth sim asset.**
  `GN_Grandpa_v43`'s `GN_Cloth` slot carries the garment **hood included** (32 449 faces,
  z 12.73–181.87 cm; z ≥ 170 cm is 100 % `head`-weighted); `CA_GN_Cloak` simulates a cape-only
  sheet (5 198 verts, z ends 144.0 cm). Cape-only is a limitation of the *simulation*, not an
  absence of geometry (`_staging/roadmap/p1_3_cap_ruling_brief.md` §3).
- **Jaw deformation:** the mask has an Armature modifier + `head`/`jaw` vertex groups (gradient
  along the mouth line at z ≈ 1.645), so the chin part of the mask moves when the mouth opens.
- **Animation verification:** `GN_Walk` fcurves are live — `thigh.L`: f1 = −0.419 / −24°,
  f11 ≈ 0.007, f21 = +0.331 / +19°, numbers checked.

### 3.2 Current scene — `Art/WIP/GN_Endo_v44.blend`

⚠ **`GN_Endo_v40.blend` is stale** (15.09 04:46; `Research/ARCHITECTURE.md:552` already called
v43 LIVE on 25.09 23:41, and v44 is newer than both). **Re-counted 2026-12-09:
`Art/WIP/*.blend` = **52** files** (the 43 this section used to say is stale; the family has grown).

Separately: the eye/mouth texture work reached **v45**
(`antag_face_4k_v45eyes.png`, `antag_eye_mask_1024_v45.png`) while the last saved `.blend` is
still **v44**.

⛔ **`Art\GN_Grandpa.blend` DOES NOT EXIST. `GN_Endo_v5.blend` DOES NOT EXIST** (nearest is
`GN_Endo_v5rc1.blend`). Do not cite either as a file.

**Render family, by date (not by number):** `viewport_v7` 14.09 07:21 → `endo_v30_pov/front`
10:52 → `joined_*` 20:21 (first join) → `joined2_*` 21:10 → `joined2_grab_f14_sym` /
`joined2_pov_rest` 21:21 → `jaw_open` / `jaw_whisper` 22:39 → `jaw2_*` 22:43 → `jaw3_*` 22:52
(+crop) → `jaw4_*` 23:01 (+crop) → **`jaw5_closed` / `jaw5_whisper` / `jaw5_open` 23:09,
`jaw5_open_crop` + `jaw5_whisper_crop` 23:10, `jaw5_gameplay` 23:13** — the freshest pair.

> **v7 is the START of that chain, not the end.** The formula "viewport_v7 is the next frame for
> the gate" hung in `AGENTS.md` for twelve days. It is 14.09 07:21; the render family moved far
> past it. **The final visual verdict is owed on `jaw5_*`, not on v7.**

### 3.3 Already imported into UE — this is not a plan

- **14.09 23:04**, `Content/GN_Character/`: `GN_Grandpa.uasset` (measured **77 400 998 B**,
  mtime Dec 6 19:56, 2026-12-09 — the `77 400 936 B` this section carried was inherited and has
  drifted), `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset`, 4 AnimSequences
  (`GN_Grandpa_Anim_GN_Endo_GN_Idle` / `Walk` / `Charge` / `Grab`), 3 materials
  (`GN_Face` / `GN_Metal` / `GN_Cloth`), `antag_face_4k.uasset` (12 448 667 B),
  `antag_eye_mask_4k.uasset`. Blueprint `BP_Threat.uasset` (79 202 B, 25.09 20:01).
- ⛔ **SUPERSEDED AT HEAD 2026-12-07 — `GN_Grandpa_v43` is the mesh that runs.** The swap is in
  C++, not in the Blueprint. Re-measured 2026-12-09 (HEAD): `GNThreat.cpp:1171-1172`
  `DesiredMeshPath = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"`, `:1187` loads it, and
  `:1191` `MeshComp->SetSkeletalMesh(V43)` applies it in `BeginPlay` — with **no branch choosing
  between two meshes and no fallback**. Measured size: `GN_Grandpa_v43.uasset` **8 135 374 B**,
  mtime Dec 9 14:48 (the E4 lane re-saved the mesh to link its new physics asset; the
  `8 135 357 B` / Dec 6 19:56 reading is one save old).
- ⚠ **The old art-plan line — "271k verts, 24 bones, 21 skin groups, 3 slots, 189 cm, import
  scale 1:1" (`Research/aaa_detail_execution_plan.md`)** — is the 2026-09 art record. The live
  asset measures **181.8651 cm** with **25 bones** (`_staging/unitsfix_probe_before.json` data;
  re-read this session). Do not quote the 189 cm figure against the shipped mesh.

**Old docs claimed the opposite** — that getting Grandpa to export was still pending. It was
already done. See [`known-false-claims.md`](known-false-claims.md).

## 4. ✅ The PhysicsAsset — rebuilt 2026-12-09, and the player is blocked

**Current state (all measured or receipted this session):**

| Fact | Value | Evidence |
|---|---|---|
| New asset | `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset`, **32 699 B**, mtime 2026-12-09 14:48 | measured on disk |
| Bodies / constraints | **18 / 17** | `_staging/roadmap/w18/w18_wave_receipt.md:473` `VERIFY SUMMARY bodies=18 constraints=17 qap=18 nc=0 neck=present fails=0`; `:474` `VERIFY PASS bodies=18 constraints=17` |
| Written and saved | 15 generated + 3 created (neck, hand_L, hand_R) | `:470` `APPLY via=batch/list passed=True shaped=18 emptied=0 created=3 missing_required=0`; `:476` `SAVED asset=…/GN_Grandpa_v43_PhysicsAsset ok=True` |
| Survives a process boundary | `RESULT rc=0 READBACK-PASS` in a fresh editor process | `:497-503` |
| Mesh link moved | `physics_asset=…v43_PhysicsAsset… linked=True cloth=3` | `:477-479` |
| Cloth untouched | `cloth=3` before and after | `:479` |

⚠ **The design's "17 required QAP bodies" premise was refuted by measurement, and this is the part
worth keeping:** attempt 1 aborted correctly with `ROSTER bodies=15 constraints=14 … neck=absent`
and refused to write, because `hand_L`/`hand_R` are welded by the same `MinBoneSize=20` rule the
design already knew welded the neck. The two hands were re-derived onto the neck's Plan-B path
(`required=False, create_if_missing=True`, parent `forearm_L/R`), giving **15 + 3 = 18 bodies /
17 constraints**. The `constraints == bodies-1` invariant is asserted (`:474`).

**The old 2-body asset is still on disk:** `GN_Grandpa_PhysicsAsset.uasset` **5 183 B** (measured;
unchanged size). Its `SkeletalBodySetup ×2` / `pelvis` + `spine_03` composition is the 2026-10
byte-scan record (`_staging/build/PHYSICS_REBUILD.md:40-46`), not re-scanned this pass. It is no
longer the v43 mesh's physics asset — the link moved to the v43 asset above.

### 4.1 ✅ The player-blocking half is CLOSED — the old "QueryOnly / Pawn ignores Pawn" is refuted

The previous text here said: *"11 perfect bodies still would not stop the player: `CharacterMesh`
is `QueryOnly` and `Pawn` ignores `Pawn`. A collision profile `GN_Endoskeleton` in `Config/` is
required."* **That is no longer the state at HEAD.**

`AGNThreat::ApplyEndoskeletonCollision()` — **`GNThreat.cpp:1020`** (HEAD), called from the
constructor (`:893`) and again in `BeginPlay` (`:1332`) — sets the engine's `PhysicsActor` profile
(`:1056`) and then narrows six channels:

```
:1108  ThreatMesh->SetCollisionResponseToChannel(ECC_Pawn,        ECR_Block);
:1109  ThreatMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
:1110  ThreatMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
:1111  ThreatMesh->SetCollisionResponseToChannel(ECC_Visibility,  ECR_Ignore);
:1112  ThreatMesh->SetCollisionResponseToChannel(ECC_Camera,      ECR_Ignore);
:1113  ThreatMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
```

Runtime receipt, PIE: `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3709`
`[GNLog] threat collision profile=Custom enabled=3 objectType=5 pawn=2 worldStatic=0
physicsBody=0`. Decoded with the enum table at `GNThreat.cpp:1343-1349`: `enabled=3` is
**`QueryAndPhysics`**, `objectType=5` is **`PhysicsBody`**, `pawn=2` is **`ECR_Block`**,
`worldStatic=0` is `ECR_Ignore`. The profile name reads `Custom`, not `PhysicsActor`, because a
per-channel write sets the name to Custom — the tests pin the *values*, not the name
(`Tests/GNNThreatCollisionTests.cpp:391-414`).

Six tests pin the whole chain and are **Success** in the merged w18 suite:
`NightWithGrandpa.GNThreat.Collision.{CapsuleSizes, GrandpaMeshesCarryPhysics, MeshBlocksPawnOnly,
MeshKeepsCollisionBodies, PhysicsActorIsTheRightBase, ProfileSurvivesBeginPlayReapply}`
(`_staging/testrun_w18merged_nullrhi.log.copy:6925`/`:6932`/`:6955`/`:6976`/`:6986`/`:7004`).
`MeshBlocksPawnOnly` is the one that proves the player is no longer ignored.

✅ **`GN_Endoskeleton` IS NOW DECLARED (2026-12-10, `7203739`).** `Config/DefaultEngine.ini:980-984`
carries a `[/Script/Engine.CollisionProfile]` section and `+Profiles=(Name="GN_Endoskeleton", …)` —
`QueryAndPhysics`, `PhysicsBody`, `Pawn → ECR_Block`, the other five channels `ECR_Ignore`, exactly
the table the code used to write by hand. `ApplyEndoskeletonCollision` (`GNThreat.cpp:1022-1114`)
tries the named profile first (`:1074-1082`) and keeps the hand-narrowed `PhysicsActor` table only
as the name-not-found fallback — which is why the w10a `profile=Custom` receipt is the fallback
branch, not the shipped path. ⛔ **History, true when written 2026-12-09:** ~~`GN_Endoskeleton` is
still absent from `Config/` … the code route deliberately uses the engine's `PhysicsActor` base …
Do not "finish the design" by adding a `GN_Endoskeleton` line.~~

## 5. The cloth — ✅ exists, bound, simulating; constraints repaired by E1

> **This section was rewritten 2026-12-09. The 2026-10-03 records are preserved below as
> retractions/history, not deleted.**

### 5.1 Current state (2026-12-09)

| Fact | Value | Evidence |
|---|---|---|
| Asset | `Content/GN_Character/CA_GN_Cloak.uasset`, **1 406 888 B**, mtime 2026-12-07 11:52 | measured on disk |
| What it is | a `ChaosClothAsset`, cape-only: **5 198 sim verts**; `head`/`jaw` are excluded from the sim | `sim_verts=5198` in `_staging/roadmap/e1_cloth_receipt.md` §2; cape-only + head-exclusion from `_staging/roadmap/p1_3_cap_ruling_brief.md` §3 as folded into `docs/ROADMAP.md` P1-3 — **not re-measured this pass** |
| Constraints | `kinematic=1482 dynamic=3716 tethers=3716 untethered_dynamic=0 bad_anchor=0 max_tether=124.668 cm hem=7.2 cm` | `_staging/roadmap/e1_cloth_receipt.md` §3; `_staging/testrun_w99e1_nullrhi.log.copy:3866` |
| Proof it persisted | a **fresh process** re-opened the on-disk asset and `SimConstraintsAreAuthored` is `Result={Success}` | `:3864` |
| Suite at that moment | **270 / 269 / 1**, MISSING 0, only the by-design chase red | `e1_cloth_receipt.md` §6 |

**The regression it repaired, kept as the receipt of the defect:** the v4 cloak re-import
(`b7f214f`) wiped the w98 tethers. At HEAD the asset was 1 401 344 B with
`tethers=3023 untethered=693 bad_anchor=3023` and the test was red —
`_staging/testrun_w99w5_nullrhi.log:3876` `Test Completed. Result={Fail}
Name={SimConstraintsAreAuthored}`, `:3878` the counts. E1 re-ran the author twice
(`file_bytes_before=1401344 file_bytes_after=1406888`, `_staging/roadmap/e1_cloth_receipt.md` §2),
and the fresh-process re-run quoted above is the acceptance gate. ⚠ Residual:
`IDEMPOTENT_BYTES=False` — equal sizes, differing bytes; logical idempotence held.

**Mesh scale — the runtime derivation, not the stale comment.** The live log is
`_staging/testrun_gate_final_rhi.log.copy:4832`
`[GNLog] threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z
-98.00`. The mesh measures **181.8651 cm** (`_staging/unitsfix_probe_before.json` data), so
`196 / 181.8651 = 1.077722`. ⛔ **The `325.1 cm` / `0.5906` / `1.7x oversized` wording is
HISTORY** — it survives in two source comments (`GNThreat.cpp:878`, `:1242` at HEAD) that were not
updated when the mesh changed, and quoting them against the shipped asset is wrong. The
constructor comment's arithmetic is stale; the runtime log is the measurement.

### 5.2 `GN_Cloth.uasset` is a MATERIAL — still true

**Confirmed on disk 2026-09-30; size re-measured 2026-12-09: 11 921 B.** It sits beside four
textures it obviously owns — `T_GNCloth_BaseColor` (1 576 057 B), `T_GNCloth_Normal`
(3 240 473 B), `T_GNCloth_ORM` (3 004 673 B), `T_GNCloth_BaseColor_Dark` (1 066 182 B). That file
set is a **material and its maps.** A `ChaosClothAsset` / `ClothingAsset` would not ship with its
own four 1–3 MB textures under the same stem. Byte-scanned: `BLEND_Opaque` / `MSM_Cloth`.

~~**There is no cloth simulation asset in this project at all.**~~ — true on 30.09; the asset now
exists (`CA_GN_Cloak`, §5.1). So every older line that reads "the cloak must drape", "the cape is
a cloth sim", or "`chaos_cloth_setup_spec` assumes a hanging sheet" was a plan against a
non-existent asset at the time. **The cloth lane did start from nothing.**

### 5.2a ⛔ Chaos Cloth was NOT STARTED — RETRACTED, kept as the 2026-10-03 record

> ⛔ **SUPERSEDED — the lane has since started, and the asset is authored, bound and simulating.**
> Every row below is a **2026-10-03** measurement and is kept as the record of the starting point.
> The current state is §5.1 and `known-false-claims.md` §37.

The single most repeated overstatement in this file's history was "the cloth is partly wired".
**It was not.** Four measurements, all 2026-10-03:

| Claim | Measured then |
|---|---|
| "Cloth assets exist" | **No `UChaosClothAsset` exists anywhere.** A name sweep of `Content\` returned **5** files matching `Cloth`/`Clothing`/`Chaos` — `GN_Cloth.uasset` plus its **four** `T_GNCloth_*` textures. Four textures and one material, zero sim assets |
| "`GN_Cloth.uasset` is a cloth asset" | It is a **`UMaterial`** (13 797 B then; 11 921 B now), byte-scanned: `BLEND_Opaque` / `MSM_Cloth`, and it carries a `T_GNCloth_Normal` map |
| "The cloth lane is staged" | `_staging\build\GNCloth*` — `GNClothAssetTests.cpp`, `GNClothCollectionAuthor.cpp/.h`, `GNClothGateTick.cpp` — was **uncompiled and untracked** at the time, with **7 documented blockers** |
| "The hood/cloak cloth sim is half-delivered" | The authored geometry was a **CLOAK only** at the sim level. §5.3's 12 744-face dome has **0 boundary edges** — a closed shell with nothing to hang |

**Outcome #9's "hood/cloak" was therefore half-delivered at best in that pass, and "delivered"
for the hood was not reachable from the sim geometry. ⛔ 2026-12-07 correction: the hood geometry
DOES exist — in the character mesh, not the sim asset (§3.1). The sim is cape-only by design.**

### 5.3 ⛔ The hood seam — historical geometry argument

Measured on the face-adjacency graph: the hood sheet has **12 744 faces / 6 372 verts /
0.4066 m² and — 0 boundary edges.** A closed dome has no free rim, so **there was nothing to hang
it from** in a cloth sim. It also **shares no vertices with the cloak**: all 840 boundary edges
belong to the cloak (824) and a 14-triangle orphan (16).

> ⚠ **`HOOD_FIX.md` read the same 0 boundary edges as good news** — "it proved the apex was not
> a hole." **Both readings are correct and they were in conflict.** The geometry had to change
> before `chaos_cloth_setup_spec` (which assumes a hanging sheet) could mean anything.

> ⛔ **UPGRADED 2026-10-03 — the blend-mode line is not "an open task", it is STRUCTURALLY
> IMPOSSIBLE until the geometry changes.** The old wording — *"`GN_Cloth` is still `BLEND_Opaque`
> and must become `BLEND_Masked` + Two Sided"* — understated it, because it reads as a two-value
> edit anyone could make in ten minutes. **The Masked tatter pass needs 2 bakes over 14 hole
> rims. Zero hole rims exist.** A blend mode cannot conjure a cut edge: flip
> `BLEND_Opaque` → `BLEND_Masked` today and you get **no tatter at all**. Byte scan of
> `GN_Cloth.uasset` confirms the starting state: `BLEND_Opaque` with shading model `MSM_Cloth`.
> **Dependency order: geometry → then blend mode.** The blend-mode edit is the *last* step of a
> job that has not started, not the whole of it.

### 5.4 ⛔ The 2026-09-30 sim-mesh measurements — historical

Two measurements from 2026-09-30, kept because they record why the exporter had to be fixed
first. **They are superseded by the E1 numbers in §5.1**:

- **The cloak sim mesh was 26.7 % pinned — 2 757 of 10 330 vertices.** The current asset measures
  5 198 sim verts with `kinematic=1482 dynamic=3716`, a different mesh and a different pin set.
- **`obj_text` wrote no vertex colours at all.** Chaos Cloth imports pin weights from **vertex
  colour R** (`GNAttribute...VertexColor.R`). With no `v` components in the OBJ, **the export step
  could not have written a single pin weight.** This was upstream of every number then in §5.

> **`PythonScriptPlugin` and `ChaosClothAsset` are already mounted — transitively.**
> `ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin` is a non-optional chain, so a
> grep of the `.uproject` text cannot see it; it mounts at `log:203` and its modules load at
> `log:424` and `log:1802`. `ChaosClothAsset` arrives via `MovieRenderPipeline`. **The only
> genuinely absent plugin is `ChaosClothAssetDataflowNodes`** (and `MeshResizing` with it).
> The "exit 3" that proved otherwise was a bug in our own check, which asked the `.uproject`
> instead of the engine. `_staging/build/UPROJECT_PATCH.md`.

## 6. Animation in PIE — the diagnosis is inverted (retracted), and the 5.9 receipt

> **The single most valuable finding of the 2026-09-28 pass: "PIE has never run on this machine"
> was FALSE.** Across the **12 `.log` files then on disk**, a 6-marker sweep (`PIE:`,
> `PlayInEditor`, `LogPlayLevel`, `RunUnderOneProcess`, `bIsRunningPIE`, `PIEInstance`) returned
> **hits = 0** — including the 17-hour session and that session's own log. Every claim of the form
> "it fails in PIE" was really a **never-PIE** observation.
> `Research/threat_anim_diagnosis_2026-09-28.md` §2.
>
> ⛔ **RETRACTED 2026-09-30 — this finding is dead.** PIE has run, repeatedly and successfully:
> 28.09 10:22 (7 PIE markers, `UEDPIE_0_L_ParkNight`, a full night to `event=OnNightSurvived` at
> 360.214 s) and again 29.09 12:58 (`night_hours=6.006 elapsed_s=360.330`). The 12-log sweep was
> accurate about **the logs it scanned** and wrong about the world. It is kept above because the
> *method* note matters: a sweep of a sample of logs is a claim about the sample.
> `known-false-claims.md` §12, §31.
>
> ✅ **5.9 receipt (2026-12-08):** a **360.010 s** PIE night on `L_ParkNight` reached
> `OnNightSurvived` with the authored pawn and a live threat; the animation path logged
> `mode=1 live='…'` thousands of times, e.g.
> `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3877`
> `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Charge' looping=1 len=1.47s mode=1
> live='GN_Grandpa_Anim_GN_Endo_GN_Charge'` and `:3952` the Idle clip the same way.

What the 28.09 pass settled, and what it refuted:

| Claim | Verdict |
|---|---|
| One root cause identified | **NO — and it cannot be, from a read-only pass** |
| `BlueprintAssignable` is the cause | **REFUTED**, and the declaration is quoted |
| `IsAlreadyBound` a live suspect | **REFUTED on mechanism** — it gates a *perception* delegate, not anim |
| `bLooping=false` still freezing Charge | **STALE — already `true`.** Re-derived 2026-12-09 (HEAD): the Charge arm of the anim resolver sets `bLooping = true` at `GNThreat.cpp:1821` (the comment there records that it used to be false and why that read as "the animation is not playing"); Attack is the only non-looping state, `:1826`; `PlayAnim(Sequence, bLooping)` is `:1840` |
| The Grab hide racing the sequence | C++ ordering already fixed; residual hide is a BP task |
| Is the C++ anim path correct? | **Yes, and the log proves it** |

**And the field everyone reaches for is a dead measurement:**
`AnimationData.AnimToPlay` **returns `None` both when the animation is broken and when it is
working** in UE 5.8 (measured then; **not re-verified on 5.9** — treat the 5.9 behaviour as
`UNVERIFIED`) — the value lives on the `SingleNodeInstance`, and
`USkeletalMeshComponent::SetAnimation()` writes it there. **Never cite `animToPlay` as evidence of
anything.** Any future diagnosis that trusts that field is reading noise.

⚠ **Historical citation warning, kept as-is:** `NightWithGrandpa.log:4215-4217` was never a
reachable range (that log was 3 646 lines on 29.09), and `live='None'` appeared in **0 of the 13**
logs then in `Saved\Logs\`. That claim, and the "it came from a harness probe" reading built on
it, are **`UNVERIFIED`**. The logs named here are **historical and rotate** — the live log is
truncated on every editor launch, so cite the text and the full filename, never a bare line number
from another session (`AGENTS.md` §2.4).

**Consequence for the plan:** the highest-value next action is no longer "one PIE session" — that
has run. It is a **packaged night** over `_ship\W18` (owed, `docs/ROADMAP.md` §2) and the
human listen (owed). The runtime-only suspects the earlier briefs listed (`IsValid` on a
component, `HasActorBegendPlay`, CDO-vs-instance, editor-only delegate binding) remain
**legitimate hypotheses that cannot be evaluated from what is on disk**.
